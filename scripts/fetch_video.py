"""Download a talk recording from a share page (Frame.io and similar) and save it, compressed, into a talk folder.

Run by the "Fetch a talk recording" workflow on GitHub, which has open internet access:
    python scripts/fetch_video.py <share-url> <talk-folder-name>

It opens the share page in a headless browser, finds the video stream the player loads (or the page's
Download button), downloads the best quality, re-encodes it to H.264 720p under 95 MB (GitHub's limit is
100 MB per file), saves it as content/keynotes/<talk>/recording.mp4 and adds 'video: recording.mp4' to the talk.
"""
import json, re, subprocess, sys
from pathlib import Path
from playwright.sync_api import sync_playwright

URL, TALK = sys.argv[1], sys.argv[2]
ROOT = Path(__file__).resolve().parent.parent
FOLDER = ROOT / "content" / "keynotes" / TALK
WORK = Path("/tmp/video"); WORK.mkdir(exist_ok=True)
LIMIT_MB = 95
assert (FOLDER / "index.md").exists(), f"No talk folder {FOLDER}"


def short(u):
    return u.split("?")[0][:140]


def capture():
    """Returns (downloaded_file or None, candidate stream URLs, referer)."""
    found = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        ctx = b.new_context(viewport={"width": 1440, "height": 900}, accept_downloads=True,
                            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36")
        page = ctx.new_page()

        def on_response(r):
            ct = (r.headers.get("content-type") or "").lower()
            u = r.url
            if (ct.startswith("video/") or "mpegurl" in ct or "dash+xml" in ct
                    or re.search(r"\.(mp4|m4v|mov|m3u8|mpd)(\?|$)", u, re.I)):
                found.append(u)
        page.on("response", on_response)
        page.goto(URL, wait_until="domcontentloaded", timeout=90000)
        page.wait_for_timeout(12000)
        page.screenshot(path=str(WORK / "page.png"))
        print("Page title:", page.title())

        # 1. A Download button, if the share allows downloads
        for label in ["Download", "Download file", "Download original"]:
            btn = page.get_by_role("button", name=re.compile(label, re.I))
            if btn.count():
                try:
                    with page.expect_download(timeout=30000) as dl:
                        btn.first.click()
                        page.wait_for_timeout(2000)
                        # Some players open a menu of qualities; take the first option offered
                        opt = page.get_by_role("menuitem")
                        if opt.count():
                            opt.first.click()
                    f = WORK / ("download_" + (dl.value.suggested_filename or "video.mp4"))
                    dl.value.save_as(str(f))
                    print("Downloaded via button:", f.name, f.stat().st_size // 1048576, "MB")
                    b.close()
                    return f, found, URL
                except Exception as ex:
                    print("Download button did not give a file:", ex)

        # 2. Otherwise play the video and capture what the player streams
        for sel in ["button[aria-label*='Play' i]", "[data-testid*='play' i]", "video"]:
            el = page.locator(sel)
            if el.count():
                try:
                    el.first.click(timeout=5000)
                    break
                except Exception:
                    pass
        page.evaluate("() => document.querySelectorAll('video').forEach(v => { v.muted = true; v.play().catch(() => {}); })")
        page.wait_for_timeout(15000)
        srcs = page.evaluate("() => [...document.querySelectorAll('video, video source')].map(v => v.currentSrc || v.src).filter(Boolean)")
        found += [s for s in srcs if s.startswith("http")]
        page.screenshot(path=str(WORK / "playing.png"))
        b.close()
    return None, list(dict.fromkeys(found)), URL


def pick(urls):
    """Prefer an HLS/DASH master or the largest progressive mp4; skip thumbnails and short previews."""
    for pat in (r"master.*\.m3u8|\.m3u8", r"\.mpd", r"original|source|1080|720", r"\.mp4|video"):
        for u in urls:
            if re.search(pat, u.split("?")[0] + " " + u, re.I) and "thumb" not in u.lower():
                return u
    return urls[0] if urls else None


def run(cmd):
    print("+", " ".join(cmd)[:300])
    subprocess.run(cmd, check=True)


def main():
    raw, urls, ref = capture()
    print("Stream candidates:", json.dumps([short(u) for u in urls], indent=1))
    if not raw:
        u = pick(urls)
        if not u:
            sys.exit("Could not find a video on the page. Check the screenshots in the workflow's artifacts: the link may need a "
                     "password or sign-in, or downloads may be turned off for this share.")
        run(["yt-dlp", "--no-playlist", "-f", "bv*+ba/b", "--merge-output-format", "mp4", "--add-header", f"Referer:{ref}",
             "-o", str(WORK / "raw.%(ext)s"), u])
        raw = next(WORK.glob("raw.*"))

    dur = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(raw)],
                               capture_output=True, text=True, check=True).stdout.strip())
    print(f"Source: {raw.stat().st_size / 1048576:.0f} MB, {dur / 60:.1f} minutes")
    if dur < 60:
        sys.exit(f"The captured video is only {dur:.0f} seconds long, so it is probably a preview, not the recording.")

    out = FOLDER / "recording.mp4"
    budget_kbps = LIMIT_MB * 8 * 1024 / dur          # total bitrate that fits the size limit
    v_kbps = int(min(2500, budget_kbps - 96 - 20))   # leave room for audio and container overhead
    if v_kbps < 250:
        sys.exit(f"The recording is {dur / 60:.0f} minutes long; it won't fit under {LIMIT_MB} MB at a watchable quality.")
    for attempt in range(3):
        run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(raw), "-vf", "scale='min(1280,iw)':-2", "-c:v", "libx264", "-preset", "veryfast",
             "-crf", "23", "-maxrate", f"{v_kbps}k", "-bufsize", f"{2 * v_kbps}k", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "96k", "-ac", "2", "-movflags", "+faststart", str(out)])
        mb = out.stat().st_size / 1048576
        print(f"Encoded at up to {v_kbps} kbps: {mb:.1f} MB")
        if mb <= LIMIT_MB:
            break
        v_kbps = int(v_kbps * LIMIT_MB / mb * 0.92)
    else:
        sys.exit("Could not get the video under the size limit.")

    md = FOLDER / "index.md"
    s = md.read_text()
    if not re.search(r"^video:", s, re.M):
        s = s.replace("\n---\n", "\nvideo: recording.mp4\n---\n", 1)
        md.write_text(s)
    print("Saved", out.relative_to(ROOT))


main()
