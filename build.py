#!/usr/bin/env python3
"""Static site generator for vinodbijlani.me (GitHub Pages).

    python build.py            # builds into ./_site
    python build.py out_dir    # builds somewhere else

Everything the site shows lives in ./content:
    profile.yml          who you are, links, the career route
    experience.yml       roles, each with its projects
    articles.yml         articles published elsewhere (Forbes, CDOTrends ...)
    books.yml, papers.yml, patents.yml
    keynotes/<slug>/index.md   one folder per talk; drop photos into keynotes/<slug>/photos/
    blog/<date>-<slug>.md      blog posts (from LinkedIn), each with an infographic in its front matter

No database, no server: the output is plain HTML that any static host can serve.
"""
import html, json, re, shutil, sys, datetime as dt
from pathlib import Path

import markdown
import yaml

ROOT = Path(__file__).resolve().parent
CONTENT = ROOT / "content"
OUT = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else ROOT / "_site"
SITE_URL = "https://www.vinodbijlani.me"
e = html.escape
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
IMG_EXT = {".jpg", ".jpeg", ".png", ".webp", ".gif"}


# ------------------------------------------------------------------ helpers
def load_yaml(name):
    return yaml.safe_load((CONTENT / name).read_text(encoding="utf-8")) or []


def read_md(path):
    text = path.read_text(encoding="utf-8")
    meta, body = {}, text
    m = re.match(r"^---\s*\n(.*?)\n---\s*\n?(.*)$", text, re.S)
    if m:
        meta = yaml.safe_load(m.group(1)) or {}
        body = m.group(2)
    return meta, body


def md(text):
    return markdown.markdown(text or "", extensions=["extra", "sane_lists"])


def date_key(d):
    s = str(d or "")
    parts = (s.split("-") + ["0", "0"])[:3]
    try:
        return tuple(int(p) for p in parts)
    except ValueError:
        return (0, 0, 0)


def date_display(d):
    y, m, day = date_key(d)
    if not y:
        return ""
    if m and day:
        return f"{day} {MONTHS[m-1]} {y}"
    if m:
        return f"{MONTHS[m-1]} {y}"
    return str(y)


def slugify(s):
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")[:70]


class Page:
    """Knows its own depth so every link and asset path can be relative (works on any host)."""
    def __init__(self, path):
        self.path = path                       # e.g. "speaking/2026-10-x/index.html"
        self.depth = path.count("/")

    def rel(self, target):
        if target.startswith(("http://", "https://", "mailto:", "#")):
            return target
        return "../" * self.depth + target


# ------------------------------------------------------------------ data
PROFILE = load_yaml("profile.yml")
EXPERIENCE = load_yaml("experience.yml")
ARTICLES = sorted(load_yaml("articles.yml"), key=lambda a: date_key(a.get("date")), reverse=True)
BOOKS = load_yaml("books.yml")
PAPERS = sorted(load_yaml("papers.yml"), key=lambda a: date_key(a.get("date")), reverse=True)
PATENTS = load_yaml("patents.yml")


def load_keynotes():
    items = []
    for d in sorted((CONTENT / "keynotes").glob("*/index.md")):
        meta, body = read_md(d)
        folder = d.parent
        photos = sorted(p for p in (folder / "photos").glob("*") if p.suffix.lower() in IMG_EXT) if (folder / "photos").exists() else []
        order = [str(x) for x in (meta.get("order") or [])]
        if order:  # photos listed in 'order' come first, in that order
            photos.sort(key=lambda ph: order.index(ph.name) if ph.name in order else len(order))
        cover = [ph for ph in photos if ph.name == meta.get("cover")]
        photos = cover + [ph for ph in photos if ph not in cover]  # the cover is shown first everywhere
        meta.update(slug=folder.name, body=body.strip(), photos=photos, folder=folder)
        items.append(meta)
    return sorted(items, key=lambda k: date_key(k.get("date")), reverse=True)


def load_posts():
    posts = []
    for f in sorted((CONTENT / "blog").glob("*.md")):
        meta, body = read_md(f)
        if meta.get("draft"):
            continue
        meta.setdefault("date", f.name[:10])
        meta["slug"] = re.sub(r"^\d{4}-\d{2}-\d{2}-", "", f.stem)
        meta["body"] = body.strip()
        posts.append(meta)
    return sorted(posts, key=lambda p: date_key(p.get("date")), reverse=True)


import hashlib
ASSET_V = hashlib.sha1((Path(__file__).parent / "assets" / "site.css").read_bytes() + (Path(__file__).parent / "assets" / "site.js").read_bytes()).hexdigest()[:8]
KEYNOTES = load_keynotes()
GALLERY = load_yaml("gallery.yml") if (CONTENT / "gallery.yml").exists() else []
GALLERY_GROUPS = {}
for _g in GALLERY:
    GALLERY_GROUPS.setdefault(_g.get("group") or "On stage", []).append(_g)
for _name, _items in GALLERY_GROUPS.items():
    _items.sort(key=lambda g: not g.get("cover"))
POSTS = load_posts()
N_INVENTIONS = sum(len(g["inventions"]) for g in PATENTS)
N_FILINGS = sum(len(i["filings"]) for g in PATENTS for i in g["inventions"])
OFFICES = sorted({f[0] for g in PATENTS for i in g["inventions"] for f in i["filings"]})
_FILING_YEARS = sorted(int(f[1][-4:]) for g in PATENTS for i in g["inventions"] for f in i["filings"])
FIRST_FILING, LAST_FILING = _FILING_YEARS[0], _FILING_YEARS[-1]
AI_SINCE = int(PROFILE.get("ai_since", FIRST_FILING))
OFFICE_NAMES = dict(US="United States", WO="WIPO (PCT)", EP="Europe", JP="Japan", CN="China", KR="Korea", GB="United Kingdom", DE="Germany")
YEARS = dt.date.today().year - int(PROFILE.get("career_start", 1998))
N_FORBES = sum(1 for a in ARTICLES if a.get("outlet") == "Forbes" and a.get("type") == "article")

URLS = {"home": "index.html", "experience": "experience.html", "stack": "stack.html", "speaking": "speaking/index.html", "blog": "blog/index.html",
        "publications": "publications.html", "books": "books.html", "papers": "papers.html", "patents": "patents.html"}
NAV = [("experience", "Experience"), ("stack", "AI Stack"), ("speaking", "Speaking"), ("blog", "Blog"), ("publications", "Publications"),
       ("books", "Books"), ("papers", "Papers"), ("patents", "Patents")]


# ------------------------------------------------------------------ layout
# ------------------------------------------------------------------ structured data for search engines and AI assistants
import json as _json
PERSON_ID = SITE_URL + "/#person"


def person_ld():
    """schema.org Person: who Vinod is, in a form search engines and AI crawlers read directly."""
    return {
        "@context": "https://schema.org", "@type": "Person", "@id": PERSON_ID,
        "name": PROFILE["name"], "url": SITE_URL + "/", "image": f"{SITE_URL}/{PROFILE['stage_photo']}",
        "jobTitle": PROFILE["title"], "description": PROFILE["headline"],
        "worksFor": {"@type": "Organization", "name": PROFILE["company"], "url": "https://www.hpe.com"},
        "address": {"@type": "PostalAddress", "addressLocality": PROFILE["location"].split(",")[0], "addressCountry": "AU"},
        "knowsAbout": PROFILE.get("topics", []),
        "award": ["IBM Master Inventor", "The Open Group Distinguished Architect", "Forbes Technology Council member"],
        "sameAs": list(PROFILE["links"].values()),
    }


AUTHOR_REF = {"@type": "Person", "@id": PERSON_ID, "name": PROFILE["name"], "url": SITE_URL + "/"}


def ld_script(data):
    if not data:
        return ""
    items = data if isinstance(data, list) else [data]
    return "".join('<script type="application/ld+json">' + _json.dumps(d, ensure_ascii=False).replace("</", "<\\/") + "</script>\n" for d in items)


def layout(pg, current, title, description, body, image=None, jsonld=None):
    nav = "".join(
        f'<li><a href="{pg.rel(URLS[s])}"{" aria-current=\"page\"" if s == current else ""}>{e(label)}</a></li>'
        for s, label in NAV)
    full_title = PROFILE.get("home_title", PROFILE["name"]) if current == "home" else f"{title} · {PROFILE['name']}"
    links = PROFILE["links"]
    canonical = SITE_URL + "/" + ("" if pg.path == "index.html" else pg.path.replace("index.html", "").replace(".html", ""))
    og_img = f'<meta property="og:image" content="{SITE_URL}/{image}">' if image else ""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">{f'<meta name="google-site-verification" content="{e(PROFILE["google_verification"])}">' if PROFILE.get("google_verification") else ""}
<title>{e(full_title)}</title>
<meta name="description" content="{e(description)}">
<link rel="canonical" href="{e(canonical)}">
<link rel="icon" href="{pg.rel('favicon.ico')}" sizes="48x48">
<link rel="icon" href="{pg.rel('assets/icons/favicon.svg')}" type="image/svg+xml">
<link rel="icon" href="{pg.rel('assets/icons/favicon-32.png')}" type="image/png" sizes="32x32">
<link rel="apple-touch-icon" href="{pg.rel('assets/icons/apple-touch-icon.png')}">
<meta name="theme-color" content="#14202B">
<meta property="og:title" content="{e(full_title)}">
<meta property="og:description" content="{e(description)}">
<meta property="og:type" content="website">
<meta property="og:url" content="{e(canonical)}">
{og_img}
<meta name="twitter:card" content="summary_large_image">
<meta name="author" content="{e(PROFILE['name'])}">
{ld_script(jsonld)}<link rel="alternate" type="application/rss+xml" title="{e(PROFILE['name'])} blog" href="{pg.rel('feed.xml')}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Bricolage+Grotesque:opsz,wght@12..96,400;12..96,600;12..96,700;12..96,800&family=IBM+Plex+Sans:wght@400;500;600&family=IBM+Plex+Mono:wght@400;500&display=swap" rel="stylesheet">
<link rel="stylesheet" href="{pg.rel('assets/site.css')}?v={ASSET_V}">
</head>
<body>
<script>document.documentElement.classList.add('js')</script>
<nav class="site-nav" aria-label="Main">
  <div class="wrap">
    <a class="brand" href="{pg.rel('index.html')}">{e(PROFILE['name'])}<span class="dash" aria-hidden="true"></span></a>
    <button class="menu-btn" type="button" aria-controls="site-menu" aria-expanded="false" aria-label="Open menu"><span></span><span></span><span></span></button>
    <div class="menu-panel" id="site-menu">
      <button class="menu-close" type="button" aria-label="Close menu">×</button>
      <ul><li class="menu-home"><a href="{pg.rel('index.html')}"{' aria-current="page"' if current == 'home' else ''}>Home</a></li>{nav}</ul>
    </div>
  </div>
  <div class="menu-scrim" hidden></div>
</nav>
{body}
<div class="wrap">
  <section class="contact" aria-label="Contact">
    <div>
      <h2>Invite {e(PROFILE['name'].split()[0])} to speak, write or advise.</h2>
      <p>Keynotes, panels and executive briefings on AI factories, sovereign AI and AI economics. Send a message on LinkedIn.</p>
    </div>
    <div class="cta" style="margin-top:0">
      <a class="btn primary" href="{e(links['linkedin'])}">Connect on LinkedIn</a>
    </div>
  </section>
</div>
<footer>
  <div class="wrap">
    <span class="mono">© {dt.date.today().year} {e(PROFILE['name'])} · {e(PROFILE['location'].split(',')[0])}</span>
    <div class="links">
      <a href="{e(links['linkedin'])}">LinkedIn</a>
      <a href="{e(links['forbes'])}">Forbes Technology Council</a>
      <a href="{e(links['scholar'])}">Google Scholar</a>
      <a href="{e(links['researchgate'])}">ResearchGate</a>
      <a href="{pg.rel('feed.xml')}">RSS</a>
    </div>
  </div>
</footer>
<script src="{pg.rel('assets/site.js')}?v={ASSET_V}" defer></script>
</body>
</html>
"""


def page_art(pg, key):
    """Right-hand header image for a section page, from profile.yml page_photos."""
    ph = (PROFILE.get("page_photos") or {}).get(key)
    if not ph:
        return ""
    pos = f' style="object-position:{e(ph["pos"])}"' if ph.get("pos") else ""
    img = f'<img src="{pg.rel(served_photo(ph["src"]))}" alt="{e(ph.get("alt", ""))}"{pos} fetchpriority="high">'
    if ph.get("link"):
        href = ph["link"] if ph["link"].startswith("http") else pg.rel(ph["link"])
        img = f'<a href="{e(href)}">{img}</a>'
    cls = "head-art natural" if ph.get("fit") == "natural" else "head-art"
    return f'<figure class="{cls}">{img}</figure>'


def page_head(num, title, intro, facts, art="", note=""):
    f = "".join(f"<span><b>{e(str(n))}</b>{e(label)}</span>" for n, label in facts)
    text = f"""<div class="head-text">
  <div class="crumb"><span class="stop">{num}</span><span class="mono">{e(PROFILE['name'])} · {e(title)}</span></div>
  <h1>{e(title)}</h1>
  <p class="intro">{intro}</p>
  {f'<div class="facts">{f}</div>' if f else ''}
</div>"""
    if art:
        # numbers sit under the title and intro, in the same style as the home page
        nums = "".join(f'<div class="stat"><b>{e(str(n))}</b><span>{e(label)}</span></div>' for n, label in facts)
        if f:
            # a note sits inside the numbers row as a wider cell (e.g. outlet or theme names)
            wide = f'<div class="stat stat-wide">{note}</div>' if note else ""
            text = text.replace(f'<div class="facts">{f}</div>', f'<div class="stats compact head-stats{" has-wide" if note else ""}">{nums}{wide}</div>')
        return f'<header class="page-head with-art"><div class="wrap head-grid">{text}<div class="head-side">{art}</div></div></header>'
    return f'<header class="page-head"><div class="wrap">{text}</div></header>'



def row(url, side, h3, desc=""):
    inner = f'<div class="side">{side}</div><h3>{h3}{f"<span class=desc>{desc}</span>" if desc else ""}</h3>'
    if url:
        external = url.startswith("http")
        return f'<a class="row" href="{e(url)}">{inner}<span class="arrow" aria-hidden="true">{"↗" if external else "→"}</span></a>'
    return f'<div class="row">{inner}<span class="arrow"></span></div>'


def _seo_slug(text):
    return re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")


def photo_out_name(k, photo):
    """Served file name for a talk photo: name, event and year, so image search can tell who and where.
    The file in content/ keeps its short name (01.jpg); captions, cover and order still use that name."""
    m = re.match(r"(\d{4})-\d{2}-(.+)", k["slug"])
    event, year = (m.group(2), m.group(1)) if m else (k["slug"], "")
    owner = _seo_slug(PROFILE["name"])
    stem = _seo_slug(photo.stem)
    return "-".join(x for x in (owner, event, year, stem) if x) + photo.suffix.lower()


def keynote_photo_rel(k, photo):
    return f"speaking/{k['slug']}/photos/{photo_out_name(k, photo)}"


def gallery_out_name(g):
    f = Path(g["file"])
    num = re.sub(r"\D", "", f.stem) or _seo_slug(f.stem)
    return f"{_seo_slug(PROFILE['name'])}-{_seo_slug(g.get('group') or 'on-stage')}-{num}{f.suffix.lower()}"


def gallery_rel(g):
    return "gallery/" + gallery_out_name(g)


def served_photo(rel):
    """Map a content path such as speaking/<talk>/photos/02.jpg (used in profile.yml) to its served name."""
    m = re.match(r"speaking/([^/]+)/photos/([^/]+)$", rel or "")
    if m:
        k = next((k for k in KEYNOTES if k["slug"] == m.group(1)), None)
        ph = next((ph for ph in (k or {}).get("photos", []) if ph.name == m.group(2)), None)
        if ph:
            return keynote_photo_rel(k, ph)
    m = re.match(r"gallery/([^/]+)$", rel or "")
    if m:
        g = next((g for g in GALLERY if g["file"] == m.group(1)), None)
        if g:
            return gallery_rel(g)
    return rel


# ------------------------------------------------------------------ infographic
def infographic(ig):
    """Renders the side panel for a blog post from its front-matter description."""
    if not ig:
        return ""
    kind = ig.get("type", "steps")
    parts = [f'<div class="ig-title mono">Infographic</div><h3>{e(ig.get("title", ""))}</h3>']
    if ig.get("lead"):
        parts.append(f'<p class="ig-lead">{e(ig["lead"])}</p>')
    if ig.get("stat"):
        s = ig["stat"]
        parts.append(f'<div class="ig-stat"><b>{e(str(s["value"]))}</b><span>{e(s["label"])}</span></div>')
    items = ig.get("items", [])
    if kind == "steps":
        parts.append('<ol class="ig-steps">' + "".join(
            f'<li><b>{e(str(i.get("label", "")))}</b><span>{e(str(i.get("text", "")))}</span></li>' for i in items) + "</ol>")
    elif kind == "stats":
        parts.append('<div class="ig-stats">' + "".join(
            f'<div><b>{e(str(i["value"]))}</b><span>{e(i["label"])}</span></div>' for i in items) + "</div>")
    elif kind == "compare":
        cols = []
        for c in ig.get("columns", []):
            cols.append(f'<div class="ig-col"><b>{e(c["heading"])}</b><span class="sub">{e(c.get("sub", ""))}</span><ul>'
                        + "".join(f"<li>{e(str(x))}</li>" for x in c.get("items", [])) + "</ul></div>")
        parts.append('<div class="ig-compare">' + '<div class="plus" aria-hidden="true">+</div>'.join(cols) + "</div>")
    elif kind == "bars":
        lo, hi = float(ig.get("min", 0)), float(ig.get("max", max([float(i["value"]) for i in items] or [1])))
        bars = []
        for i in items:
            v = float(i["value"])
            pct = max(2.0, min(100.0, (v - lo) / (hi - lo) * 100 if hi > lo else 100))
            bars.append(f'<li><span class="lbl">{e(i["label"])}</span><span class="track"><span class="bar" style="width:{pct:.1f}%"></span></span><b>{e(str(i.get("display", i["value"])))}</b></li>')
        parts.append('<ul class="ig-bars">' + "".join(bars) + "</ul>")
    if ig.get("foot"):
        parts.append(f'<p class="ig-foot">{e(ig["foot"])}</p>')
    return '<aside class="infographic" aria-label="Infographic">' + "".join(parts) + "</aside>"


# ------------------------------------------------------------------ pages
def journey_html(heading, show_city=True):
    """Career journey, oldest first; from the 'ai: start' stop onwards the track turns amber."""
    stops, in_ai = [], False
    for j in PROFILE.get("journey", []):
        in_ai = in_ai or j.get("ai") == "start"
        cls = " ".join(c for c in ("ai" if in_ai else "", "ai-start" if j.get("ai") == "start" else "", "now" if j.get("now") else "") if c)
        tag = f'<span class="ai-tag">AI since {e(str(j["year"]))}</span>' if j.get("ai") == "start" else ""
        place = f'<span class="city">{e(j["place"])}</span>' if show_city and j.get("place") else ""
        stops.append(f'<li class="{cls}"><span class="yr">{e(str(j["year"]))}</span>{tag}<span class="role">{e(j.get("what", ""))}</span>'
                     f'<span class="org">{e(j.get("org", ""))}</span>{place}</li>')
    if not stops:
        return ""
    return (f'<section class="journey" aria-label="{e(heading)}"><div class="sec-head"><span class="stop">→</span><h2>{e(heading)}</h2></div>'
            f'<ol style="--n:{len(stops)}">{"".join(stops)}</ol>'
            f'<p class="journey-key mono"><span class="k-pre"></span>Infrastructure and architecture <span class="k-ai"></span>Building AI solutions, since {AI_SINCE}</p></section>')


def hl(k, cls=""):
    """Extra class and badge for a talk marked 'highlight: true'."""
    return (f"{cls} is-hl".strip(), '<span class="hl-badge mono">Featured</span>') if k.get("highlight") else (cls, "")


def build_home():
    pg = Page("index.html")
    first, last = PROFILE["name"].split(" ", 1)

    seen, with_photos = set(), []
    for k in KEYNOTES:  # one session per event on the home page
        if k["photos"] and not k.get("graphic") and k["event"] not in seen:
            seen.add(k["event"]); with_photos.append(k)
    by_slug = {k["slug"]: k for k in KEYNOTES}
    featured = [by_slug[x] for x in PROFILE.get("flagship_talks", []) if x in by_slug] or with_photos[:3] or KEYNOTES[:3]
    talks = []
    for k in featured:
        img = f'<img src="{pg.rel(keynote_photo_rel(k, k["photos"][0]))}" alt="{e(PROFILE['name'] + ' speaking at ' + k['event'])}" loading="lazy">' if k["photos"] else '<div class="ph" aria-hidden="true"></div>'
        c, badge = hl(k, "talk-card")
        talks.append(f'<a class="{c}" href="{pg.rel("speaking/" + k["slug"] + "/index.html")}">{img}<div class="body">{badge}<span class="mono">{e(date_display(k.get("date")))} · {e(k.get("role", ""))}</span><h3>{e(k["title"])}</h3><p>{e(k["event"])}</p></div></a>')

    by_url = {a["url"]: a for a in ARTICLES if a.get("url")}
    posts_by_slug = {p["slug"]: p for p in POSTS}
    # Featured perspectives can be articles or papers (e.g. the ICE whitepaper)
    pick_pool = dict(by_url)
    for w in PAPERS:
        if w.get("url"):
            pick_pool.setdefault(w["url"], {"url": w["url"], "title": w["title"], "date": w.get("date"),
                                            "outlet": f"Whitepaper · {w['publisher']}" if w.get("publisher") else "Paper"})
    picks = [pick_pool[u] for u in PROFILE.get("featured_articles", []) if u in pick_pool] or [a for a in ARTICLES if a.get("type") == "article"][:3]
    selected = "".join(
        f'<a class="feat-art" href="{e(a["url"])}"><span class="mono outlet">{e(a["outlet"])}</span><h3>{e(a["title"])}</h3>'
        + f'<span class="mono when">{e(date_display(a["date"]))} · Read ↗</span></a>' for a in picks)
    ideas = []
    for n, idea in enumerate(PROFILE.get("signature_ideas", []), 1):
        links = []
        a = by_url.get(idea.get("article"))
        if a:
            links.append(f'<a class="idea-read" href="{e(a["url"])}"><span class="mono">Read in {e(a["outlet"])}</span>{e(a["title"])} ↗</a>')
        p = posts_by_slug.get(idea.get("post"))
        if p:
            links.append(f'<a class="idea-more" href="{pg.rel("blog/" + p["slug"] + "/index.html")}">On the blog: {e(p["title"])} →</a>')
        t = next((k for k in KEYNOTES if k["slug"] == idea.get("talk")), None)
        if t:
            links.append(f'<a class="idea-read" href="{pg.rel("speaking/" + t["slug"] + "/index.html")}"><span class="mono">{e(t.get("role") or "Talk")} · {e(t["event"])}</span>{e(t["title"])} →</a>')
        if idea.get("book"):
            links.append(f'<a class="idea-more" href="{pg.rel(URLS["books"])}">The book: Own Your AI →</a>')
        ideas.append(f'<article class="idea{" is-hl" if idea.get("highlight") else ""}"><span class="idea-no mono">{n:02d}</span><h3>{e(idea["name"])}</h3>'
                     f'<p class="idea-line">{e(idea["line"])}</p>'
                     f'<div class="idea-links">{"".join(links)}</div></article>')
    ideas_html = f"""<section class="block ideas-block"><div class="wrap">
  <div class="sec-head"><span class="stop">→</span><h2><em class="accent-word">Ideas</em> shaping enterprise AI</h2></div>
  <div class="ideas">{"".join(ideas)}</div>
</div></section>""" if ideas else ""
    book = next((b for b in BOOKS if b.get("featured")), None)
    book_html = ""
    if book:
        bl = "".join(f'<a class="btn{" primary" if i == 0 else ""}" href="{e(l["url"])}">{e(l["label"])}</a>' for i, l in enumerate(book.get("links", [])))
        book_html = f"""<section class="block"><div class="wrap"><div class="book-feature">
  <a class="cover-link" href="{e(book["links"][0]["url"])}"><img class="cover-img" src="{pg.rel("assets/img/own-your-ai-cover.webp")}" alt="Own Your AI book cover"></a>
  <div><span class="mono">New book · {e(str(book["year"]))}</span><h2>{e(book["title"])}</h2><p class="muted">{e(book["authors"])}</p><p>{e(book["description"])}</p><div class="cta">{bl}</div></div>
</div></div></section>"""

    explore = [
        ("experience", len(EXPERIENCE), "Experience", "Roles and the projects delivered in each, from Mumbai to Melbourne.", "roles"),
        ("stack", "12 kW → 12 MW", "The AI Stack", "How I design AI factories, from agents and models down to GPUs, fabrics, cooling and power.", "AI factory designs"),
        ("speaking", len(KEYNOTES), "Speaking", "Keynotes, panels and papers across Asia Pacific, the Middle East and the US.", "talks"),
        ("blog", len(POSTS), "Blog", "Field notes on AI factories, token economics and governance, with infographics.", "posts"),
        ("publications", len(ARTICLES), "Publications", f"Including {N_FORBES} Forbes Technology Council articles.", "publications"),
        ("books", len(BOOKS), "Books", "Own Your AI, plus chapters with Springer, Elsevier, IGI Global and Nova Science.", "titles"),
        ("patents", N_FILINGS, "Patents", f"{N_INVENTIONS} inventions filed in {len(OFFICES)} patent offices.", "filings"),
    ]
    cards = "".join(f'<a href="{pg.rel(URLS[s])}"><h3>{e(t)} <span aria-hidden="true">→</span></h3><p>{e(d)}</p><span class="mono">{n} {e(u)}</span></a>' for s, n, t, d, u in explore)

    hero_img = ""
    if PROFILE.get("stage_photo"):
        hero_img = f'<figure class="stage-photo"><img src="{pg.rel(PROFILE["stage_photo"])}" alt="{e(PROFILE["name"])} presenting a keynote on stage" width="1100" height="732" fetchpriority="high"></figure>'
    elif PROFILE.get("photo"):
        hero_img = f'<img class="portrait" src="{pg.rel(PROFILE["photo"])}" alt="{e(PROFILE["name"])}" width="240" height="298">'
    body = f"""<header class="hero" id="top"><div class="wrap">
  <div class="hero-top">
    <div class="hero-text"><div class="mono kicker">{e(PROFILE['kicker'])}</div>
    <h1>{e(first)}<span class="last">{e(last)}</span></h1>
    <p class="role"><strong>{e(PROFILE['title'])}, {e(PROFILE['company'])}.</strong> {e(PROFILE['headline'])}</p>
    <div class="cta">
      <a class="btn primary" href="{pg.rel(URLS['speaking'])}">Speaking</a>
      <a class="btn" href="{pg.rel(URLS['blog'])}">Read the blog</a>
    </div></div>
    <div class="hero-side">{hero_img}
      <div class="stats compact">
        <div class="stat"><b>{YEARS}</b><span>years since {PROFILE.get('career_start')}</span></div>
        <div class="stat"><b>{len(KEYNOTES)}</b><span>keynotes, panels and talks</span></div>
        <div class="stat"><b>{len(ARTICLES)}</b><span>articles and expert panels</span></div>
        <div class="stat"><b>{len(BOOKS)}</b><span>books and chapters</span></div>
        <div class="stat"><b>{N_FILINGS}</b><span>patent filings</span></div>
      </div>
    </div>
  </div>
</div></header>
<main>
{ideas_html}
<section class="block"><div class="wrap">
  <div class="sec-head"><span class="stop">→</span><h2><em class="accent-word">On Stage.</em> Moving AI Forward</h2><p class="sec-sub">Selected keynotes and conversations with leaders building the future of AI.</p><div class="more"><a href="{pg.rel(URLS['speaking'])}">All {len(KEYNOTES)} keynotes, panels and talks →</a></div></div>
  <div class="talk-grid">{''.join(talks)}</div>
</div></section>
{book_html}
<section class="block"><div class="wrap">
  <div class="sec-head"><span class="stop">→</span><h2><em class="accent-word">Perspectives</em> That Matter</h2><div class="more"><a href="{pg.rel(URLS['publications'])}">All {len(ARTICLES)} publications →</a></div></div>
  <div class="feat-arts">{selected}</div>
</div></section>
<section class="block"><div class="wrap">
  <div class="sec-head"><span class="stop">→</span><h2>Explore further</h2></div>
  <div class="explore subtle">{cards}</div>
</div></section>
<section class="block"><div class="wrap">{journey_html("Administrator to AI leader", show_city=False)}</div></section>
</main>"""
    first_photo = next((keynote_photo_rel(k, k["photos"][0]) for k in KEYNOTES if k["photos"]), None)
    website = {"@context": "https://schema.org", "@type": "WebSite", "name": PROFILE["name"], "url": SITE_URL + "/", "author": AUTHOR_REF}
    return pg, layout(pg, "home", "Home", f"{PROFILE['name']}: {PROFILE['title']}, {PROFILE['company']}. {PROFILE['headline']}", body, first_photo,
                      [person_ld(), website])


def build_experience():
    pg = Page("experience.html")
    items = []
    for r in EXPERIENCE:
        projects = ""
        if r.get("projects"):
            cards = []
            for p in r["projects"]:
                meta = " · ".join(str(x) for x in [p.get("client", ""), p.get("when", "")] if x)
                cards.append(f"""<article class="card{' feature' if p.get('feature') else ''}">
  <div>{f'<span class="mono">{e(meta)}</span>' if meta else ''}<h3 style="margin-top:6px">{e(p['name'])}</h3></div>
  <p>{e(p['body'])}</p>
  <div class="outcome"><b>{e(str(p['big']))}</b><span>{e(p['small'])}</span></div>
</article>""")
            projects = f'<div class="grid2 projects">{"".join(cards)}</div>'
        items.append(f"""<li id="role-{len(items) + 1}" class="{'now' if r.get('now') else ''}">
  <div class="tl-head"><h3>{e(r['title'])}</h3><span class="tl-org">{e(r['org'])}</span></div>
  <div class="tl-meta">{e(r['years'])} · {e(r['place'])}</div>
  <p class="tl-body">{e(r['summary'])}</p>
  {projects}
</li>""")
    orgs = []
    for r in EXPERIENCE:
        if r["org"] not in orgs:
            orgs.append(r["org"])
    n_projects = sum(len(r.get("projects", [])) for r in EXPERIENCE)
    journey = journey_html("Career journey", show_city=True)
    body = page_head("01", "Experience", f"{YEARS} years from server administration to leading AI practice across Asia Pacific. Building AI solutions since {AI_SINCE}, with the projects delivered along the way.",
                     [(YEARS, "years"), (len(EXPERIENCE), "roles"), (f"Since {AI_SINCE}", "building AI solutions")], page_art(pg, "experience")) + \
        f'<main class="inner"><div class="wrap">{journey}<div class="sec-head" style="margin-top:56px"><span class="stop">→</span><h2>Roles and projects</h2></div><ul class="logos" aria-label="Organisations">{"".join(f"<li>{e(o)}</li>" for o in orgs)}</ul><ol class="timeline">{"".join(items)}</ol></div></main>'
    return pg, layout(pg, "experience", "Experience", f"Career and projects of {PROFILE['name']}: HPE, IBM, Kroger, Northwestern Mutual, Citibank and Kvaerner.", body)


def talk_kinds(k):
    r = (k.get("role") or "").lower()
    kinds = [x for x, words in (("keynote", ("keynote",)), ("panel", ("panel", "moderat")), ("webinar", ("webinar", "online"))) if any(w in r for w in words)]
    if "webinar" in (k.get("event") or "").lower() or (k.get("city") or "") == "Online":
        kinds.append("webinar")
    return sorted(set(kinds)) or ["talk"]


def first_para(text, limit=260):
    para = re.sub(r"\s+", " ", (text or "").strip().split("\n\n")[0])
    para = re.sub(r"[*_`#>\[\]]|\(https?://[^)]*\)", "", para)
    return para if len(para) <= limit else para[:limit].rsplit(" ", 1)[0] + "…"


def photo_figure(pg, src, caption, event, credit=None, credit_url=None):
    cred = ""
    if credit:
        cred = f'<a class="credit" href="{e(credit_url)}">{e(credit)} ↗</a>' if credit_url else f'<span class="credit">{e(credit)}</span>'
    return (f'<figure class="ph"><a href="{pg.rel(src)}" data-lightbox aria-label="Enlarge: {e(caption)}">'
            f'<img src="{pg.rel(src)}" alt="{e(caption)}" loading="lazy"></a>'
            f'<figcaption><strong>{e(event)}</strong><span>{e(caption)}</span>{cred}</figcaption></figure>')


GROUP_BLURB = {
    "Technical presentations": "Sessions on AI platforms, sovereign AI and the AI factory, presented with Red Hat and HPE.",
    "Conference photographs": "With colleagues and partners at conferences and HPE exhibits.",
}


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")


def captioned_grid(pg, photos):
    """photos: list of (src, caption, event, credit_label, credit_url)."""
    n = len(photos)
    cls = n if n <= 4 else "many"
    return f'<div class="photo-grid detail n{cls}">' + "".join(photo_figure(pg, *ph) for ph in photos) + "</div>"


def build_photo_group(name, items):
    pg = Page(f"speaking/photos/{slugify(name)}/index.html")
    grid = captioned_grid(pg, [(gallery_rel(g), g.get("caption", ""), name, None, None) for g in items])
    art = f'<figure class="head-art"><img src="{pg.rel(gallery_rel(items[0]))}" alt="{e(items[0].get("caption", ""))}" fetchpriority="high"></figure>'
    body = f"""<header class="page-head with-art"><div class="wrap head-grid"><div class="head-text">
  <div class="crumb"><a class="stop" href="{pg.rel(URLS['speaking'])}" aria-label="Back to speaking">←</a><span class="mono">Photo archive · {len(items)} photos</span></div>
  <h1 class="h1-sm">{e(name)}</h1>
  <p class="intro">{e(GROUP_BLURB.get(name, ''))}</p>
</div>{art}</div></header>
<main class="inner"><div class="wrap">{grid}</div></main>"""
    return pg, layout(pg, "speaking", name, f"{name}: photos of {PROFILE['name']}.", body, gallery_rel(items[0]))


STACK = yaml.safe_load((CONTENT / "stack.yml").read_text(encoding="utf-8"))


def build_stack():
    """The AI Stack: building blocks, 12 kW to 12 MW, and an anonymised token factory case study."""
    pg = Page("stack.html")
    S = STACK
    layers = S["layers"]
    idx = {l["key"]: i for i, l in enumerate(layers)}
    n = len(layers)
    nsvc = len(S["services"])
    # services: the narrowest (GPU-as-a-service) sits next to the stack
    brackets = []
    for j, sv in enumerate(S["services"]):
        f = idx[sv["from"]]
        brackets.append(f'<button type="button" class="bracket" data-from="{f}" data-svc="{j}" data-name="{e(sv["name"])}" '
                        f'aria-label="{e(sv["name"])}: show the layers it includes" '
                        f'style="grid-column:{nsvc - j};grid-row:{f + 1} / {n + 1}"><i>{e(sv["name"].replace("-as-a-service", "-aaS"))}</i></button>')
    rows = "".join(
        f'<div class="layer l-{l["key"]}" data-i="{i}" title="{e(", ".join(l["items"]))}" style="grid-column:{nsvc + 1};grid-row:{i + 1};--d:{(n - 1 - i) * 80}ms">'
        f'<b>{e(l["name"])}</b></div>' for i, l in enumerate(layers))
    stackviz = f"""<figure class="stack-mini" aria-label="Building blocks of an agentic AI factory">
<figcaption class="mono">Building blocks of an agentic AI factory</figcaption>
<div class="stackviz" style="--svc:{nsvc}">{''.join(brackets)}{rows}</div>
<p class="stack-now mono" aria-live="off">Tap a bracket to see what each service includes</p>
</figure>"""

    steps = []
    for k, st in enumerate(S["scale"], 1):
        steps.append(f"""<article class="scale-step" style="--w:{k * 25}%;--d:{(k - 1) * 120}ms">
  <div class="scale-bar"><span></span></div>
  <p class="scale-power">{e(st['power'])}</p><h3>{e(st['name'])}</h3><p class="scale-what">{e(st['what'])}</p>
  <ul>{''.join(f'<li>{e(x)}</li>' for x in st['design'])}</ul>
</article>""")

    C = S["case"]
    did = "".join(f"<li>{e(x)}</li>" for x in C["did"])
    def node(title, sub="", step=None, cls=""):
        st = f' data-step="{step}"' if step is not None else ""
        return f'<div class="an {cls}"{st}><b>{e(title)}</b>{f"<span>{e(sub)}</span>" if sub else ""}</div>'
    edge = "".join(node(t, s_, 0 if i == 0 else None) for i, (t, s_) in enumerate([
        ("End users", "Apps · APIs"), ("Operator network", "Internet"), ("Firewall", "HA pair"),
        ("Load balancer", "HA pair"), ("Web app firewall", "Planned"), ("Border gateway", "400G")]))
    chips_ = lambda xs: "".join(f"<span>{e(x)}</span>" for x in xs)
    arch = f"""<figure class="arch" aria-label="Deployment architecture of a sovereign token factory, with product names removed">
<div class="az az-edge" data-step="0"><p class="az-h mono">Edge and security</p>
  <div class="aflow">{edge}</div>
  <div class="an an-side"><b>Admin access</b><span>HTTPS console · 1G out-of-band</span></div>
</div>
<p class="alink l-front"><span>400G front-end</span></p>
<div class="az az-platform"><p class="az-h mono">AI platform · token factory</p>
  <div class="aplat">
    <div class="an an-card"><b>Platform hosts · HA</b><span>Three virtualisation hosts for token-factory controllers, guardrail engine, observability, registry, jump host and management</span></div>
    <div class="an an-card an-wide"><b>Data plane · token factory pods on the GPU cluster</b>
      <div class="abar ab-gw" data-step="1"><b>AI gateway</b> OpenAI-compatible API · keys · quotas · metering</div>
      <div class="abar ab-gr" data-step="2"><b>Guardrails</b> inline prompt and response checks</div>
      <div class="aruntimes" data-step="3"><span class="mono">Model runtimes</span>{chips_(["Inference microservices", "Distributed inference", "Open-source LLM serving"])}</div>
    </div>
    <div class="an an-card"><b>Kubernetes control plane</b><span>Three masters, highly available</span></div>
    <div class="an an-card"><b>Fabric and storage management</b><span>InfiniBand fabric manager · storage and cluster management</span></div>
  </div>
</div>
<p class="alink l-sched"><span>schedules GPU workers</span></p>
<div class="az az-compute">
  <div class="an an-card an-gpu" data-step="4"><b>GPU compute · bare-metal Kubernetes workers</b>
    <div class="aspec">{chips_(["8 GPUs per node", "800G east-west per GPU", "2 × 400G north-south DPU", "Local NVMe", "GPU partitioning", "Storage client on every node"])}</div></div>
  <div class="an an-card an-sto" data-step="5"><b>Parallel file system · all-flash NVMe</b>
    <div class="aspec">{chips_(["POSIX", "S3", "NFS", "GPU-direct storage", "2 × 400G per node"])}</div></div>
  <div class="an an-card an-plan"><b>Kubernetes backup</b><span>Planned</span></div>
</div>
<div class="alinks"><p class="alink l-ew"><span>800G east-west</span></p><p class="alink l-ns"><span>400G north-south</span></p><p class="alink l-st"><span>400G storage</span></p><p class="alink l-oob"><span>1G out-of-band</span></p></div>
<div class="az az-fabric"><p class="az-h mono">Network fabric</p>
  <div class="afab">
    <div class="an an-card f-ew" data-step="4"><b>East-west GPU back-end</b><span>800G InfiniBand · rail-optimised leaf–spine</span></div>
    <div class="an an-card f-ns" data-step="5"><b>North-south converged</b><span>400G Ethernet for storage, management and API · leaf–spine</span></div>
    <div class="an an-card f-oob"><b>Out-of-band management</b><span>1G management and BMC for every server</span></div>
  </div>
</div>
<div class="az az-shared"><p class="az-h mono">Operator-provided services</p>
  <div class="aspec">{chips_(["Identity · SSO · MFA", "DNS", "NTP", "PKI", "Secrets vault", "SIEM", "SMTP relay", "Vulnerability scanning", "Image scanning"])}</div>
</div>
<figcaption class="arch-trace" aria-live="off"><span class="mono">Follow a request</span><b data-trace>Watch a request move through the factory.</b></figcaption>
</figure>"""

    body = page_head("02", "The AI Stack", e(S["intro"]),
                     [(f"Since {AI_SINCE}", "building AI solutions"), ("12 kW → 12 MW", "AI factory designs")], art=stackviz)
    body += f"""<main class="inner stack-page"><div class="wrap">
<section class="stack-sec">
  <div class="sec-head"><span class="stop">→</span><h2><em class="accent-word">From 12 kW</em> to 12 MW</h2>
    <p class="sec-sub">The same principles at every size. What changes is power density, cooling, the fabric and how the factory is governed.</p></div>
  <div class="scale">{''.join(steps)}</div>
</section>
<section class="stack-sec">
  <div class="sec-head"><span class="stop">→</span><h2><em class="accent-word">Case study.</em> {e(C['title'])}</h2>
    <p class="sec-sub">{e(C['who'])}. {e(C['summary'])}</p></div>
  <div class="case-grid"><div><p class="mono case-k">What I designed</p><ul class="case-did">{did}</ul>
    <p class="case-note">Product and customer names are left out. Speeds and topology are as deployed.</p></div></div>
  {arch}
</section>
</div></main>"""
    return pg, layout(pg, "stack", "The AI Stack", "How Vinod Bijlani designs AI factories from 12 kW to 12 MW: the building blocks of an agentic AI factory and a sovereign token factory case study.", body)


def build_speaking():
    pg = Page("speaking/index.html")
    years = sorted({str(date_key(k.get("date"))[0]) for k in KEYNOTES})
    cities = []
    for k in KEYNOTES:
        c = (k.get("city") or "").replace("ICC ", "")
        if c and c != "Online" and c not in cities:
            cities.append(c)
    n_photos = sum(len(k["photos"]) for k in KEYNOTES) + len(GALLERY)
    counts = {}
    for k in KEYNOTES:
        for kind in talk_kinds(k):
            counts[kind] = counts.get(kind, 0) + 1
    labels = [("all", "All", len(KEYNOTES)), ("keynote", "Keynotes", counts.get("keynote", 0)), ("panel", "Panels", counts.get("panel", 0)),
              ("webinar", "Webinars", counts.get("webinar", 0)), ("talk", "Other talks", counts.get("talk", 0))]
    chips = "".join(f'<button type="button" data-kind="{k}" aria-pressed="{"true" if k == "all" else "false"}">{e(l)}<span>{n}</span></button>' for k, l, n in labels if n)
    finder = f"""<div class="finder" role="search">
  <label for="tl-q">Search talks, events, cities and topics</label>
  <input id="tl-q" type="search" placeholder="Try: sovereign, Sydney, panel, 2021" autocomplete="off" aria-controls="tl-results">
  <div class="filters" role="group" aria-label="Filter by format">{chips}</div>
  <p id="tl-status" class="mono" role="status"></p>
</div>"""

    # On stage: one cover photo per event, linking to the event page with every photo
    events = []
    for k in KEYNOTES:
        if not k["photos"] or k.get("graphic"):  # graphic: a title card or diagram, not an event photo
            continue
        page = pg.rel("speaking/" + k["slug"] + "/index.html")
        cover = k["photos"][0]
        alt = (k.get("captions") or {}).get(cover.name) or k["event"]
        n = len(k["photos"])
        meta = " · ".join(x for x in (date_display(k.get("date")), (k.get("city") or "").replace("ICC ", ""), k.get("role", "")) if x)
        li = f'<a class="ev-li" href="{e(k["linkedin"])}">LinkedIn post ↗</a>' if k.get("linkedin") else ""
        c, badge = hl(k, "ev-card")
        events.append(f"""<article class="{c}" data-record data-kind="{' '.join(talk_kinds(k))}">
  <a class="ev-cover" href="{page}"><img src="{pg.rel(keynote_photo_rel(k, cover))}" alt="{e(alt)}" loading="lazy"><span class="ev-count mono">{n} photo{'s' if n != 1 else ''}</span></a>
  <div class="ev-body">{badge}<span class="mono">{e(meta)}</span>
    <h3><a href="{page}">{e(k['title'])}</a></h3>
    <p class="event-name">{e(k['event'])}</p>
    <p class="ev-sum">{e(first_para(k['body'], 170))}</p>
    <div class="ev-foot"><a class="ev-more" href="{page}">View event and {n} photo{'s' if n != 1 else ''} →</a>{li}</div>
  </div>
</article>""")

    # Archive photos without a specific event: one cover per group, linking to the group page
    archive = []
    for name, items in GALLERY_GROUPS.items():
        page = pg.rel("speaking/photos/" + slugify(name) + "/index.html")
        g0 = items[0]
        archive.append(f"""<article class="ev-card" data-record data-kind="talk keynote panel webinar">
  <a class="ev-cover" href="{page}"><img src="{pg.rel(gallery_rel(g0))}" alt="{e(g0.get('caption', ''))}" loading="lazy"><span class="ev-count mono">{len(items)} photos</span></a>
  <div class="ev-body"><span class="mono">Photo archive</span><h3><a href="{page}">{e(name)}</a></h3>
    <p class="ev-sum">{e(GROUP_BLURB.get(name, ''))}</p>
    <div class="ev-foot"><a class="ev-more" href="{page}">View {len(items)} photos →</a></div></div>
</article>""")

    # Full archive of talks by year
    by_year = {}
    for k in KEYNOTES:
        by_year.setdefault(str(date_key(k.get("date"))[0]), []).append(k)
    parts = []
    for y, talks in by_year.items():
        lis = []
        for k in talks:
            kinds = talk_kinds(k)
            if k["photos"]:
                thumb = f'<img class="thumb" src="{pg.rel(keynote_photo_rel(k, k["photos"][0]))}" alt="{e(PROFILE['name'] + ' speaking at ' + k['event'])}" loading="lazy">'
            else:  # designed tile until a photo is added to the talk's folder
                place = (k.get("city") or "").replace("ICC ", "") or ("Online" if "webinar" in kinds else "")
                fmt = {"keynote": "Keynote", "panel": "Panel", "webinar": "Webinar"}.get(next((x for x in kinds if x != "talk"), ""), "Talk")
                thumb = (f'<div class="thumb tile" aria-hidden="true"><span class="t-fmt">{e(fmt)}</span>'
                         f'<b>{e(str(date_key(k.get("date"))[0]))}</b><span class="t-line"></span><span class="t-place">{e(place)}</span></div>')
            badges = "".join([f'<span class="chip">{e(x.capitalize())}</span>' for x in kinds if x != "talk"]
                             + [f'<span class="chip hot">{len(k["photos"])} photo{"s" if len(k["photos"]) > 1 else ""}</span>' if k["photos"] and not k.get("graphic") else "",
                                '<span class="chip">LinkedIn</span>' if k.get("linkedin") else ""])
            summ = first_para(k["body"], 180)
            c, badge = hl(k, "talk-row")
            lis.append(f"""<li data-record data-kind="{' '.join(kinds)}"><a class="{c}" href="{pg.rel('speaking/' + k['slug'] + '/index.html')}">
  <div>{badge}<div class="tl-head"><h3>{e(k['title'])}</h3></div>
  <div class="tl-meta">{e(date_display(k.get('date')))} · {e(k.get('role', ''))}{(' · ' + e(k['city'])) if k.get('city') else ''}</div>
  <p class="tl-body">{e(k['event'])}</p>{f'<p class="tl-sum">{e(summ)}</p>' if summ else ''}<div class="chips">{badges}</div></div>{thumb}</a></li>""")
        parts.append(f'<div class="year-group" data-group><div class="year-mark">{y}</div><ol class="timeline" style="margin-bottom:12px">{"".join(lis)}</ol></div>')

    jump = '<nav class="jump mono" aria-label="On this page"><a href="#events">On stage</a><a href="#all-talks">All talks</a><a href="#archive">Photo archive</a><a href="photos/index.html">All photos</a></nav>'
    body = page_head("03", "Speaking", "Keynotes, panels, papers and executive round tables on AI factories, sovereign AI, AI economics and smart cities. Each event lists the date, city, role, what was discussed and where to read more.",
                     [], page_art(pg, "speaking")) + f"""
<main class="inner"><div class="wrap">{jump}
<div id="tl-results">
<div class="sec-head" id="events"><span class="stop">→</span><h2><em class="accent-word">On Stage.</em> Moving AI Forward</h2></div>
<div class="ev-grid" data-group>{"".join(events)}</div>
<div class="sec-head" id="all-talks" style="margin-top:64px"><span class="stop">→</span><h2>All keynotes, panels and talks</h2></div>
{"".join(parts)}
<div class="sec-head" id="archive" style="margin-top:64px"><span class="stop">→</span><h2>Photo archive</h2></div>
<div class="ev-grid" data-group>{"".join(archive)}</div>
<p class="empty" hidden>No talks match. Try a different word or clear the search.</p>
</div></div></main>"""
    return pg, layout(pg, "speaking", "Speaking", f"Keynotes, panels and talks by {PROFILE['name']} on AI factories, sovereign AI and agentic AI, with photos and event details.", body)


def video_embed(k):
    v = str(k.get("video") or "")
    if v.lower().endswith((".mp4", ".webm")) and (k["folder"] / v).exists():
        pf = Path(v).with_suffix(".jpg").name  # a still from the video, if saved next to it
        poster = f' poster="{e(pf)}"' if (k["folder"] / pf).exists() else (f' poster="photos/{e(photo_out_name(k, k["photos"][0]))}"' if k["photos"] else "")
        label = k.get("video_label") or "Recording"
        return (f'<h2 class="sub-h" id="recording">{e(label)}</h2><div class="video"><video controls preload="metadata" playsinline{poster} '
                f'aria-label="{e(label + ": " + k["title"])}"><source src="{e(v)}" type="video/{v.rsplit(".", 1)[1].lower()}"></video></div>')
    m = re.search(r"(?:v=|youtu\.be/)([\w-]{11})", v)
    if not m:
        return ""
    return (f'<h2 class="sub-h">Recording</h2><div class="video"><iframe src="https://www.youtube-nocookie.com/embed/{m.group(1)}" '
            f'title="{e(k["title"])}" loading="lazy" allow="accelerometer; encrypted-media; gyroscope; picture-in-picture; fullscreen" '
            'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>')


def build_all_photos():
    """Every speaking photo on one page, grouped by talk: one URL that lets search engines find them all."""
    pg = Page("speaking/photos/index.html")
    talks = [k for k in KEYNOTES if k["photos"] and not k.get("graphic")]
    n = sum(len(k["photos"]) for k in talks) + sum(len(v) for v in GALLERY_GROUPS.values())
    sections = []
    for k in talks:
        caps = k.get("captions") or {}
        place = " · ".join(x for x in (date_display(k.get("date")), k.get("city")) if x)
        grid = captioned_grid(pg, [(keynote_photo_rel(k, ph), caps.get(ph.name) or f"{PROFILE['name']} at {k['event']}", k["event"], None, None)
                                   for ph in k["photos"]])
        sections.append(f"""<section class="ph-talk"><h2 class="sub-h"><a href="{pg.rel('speaking/' + k['slug'] + '/index.html')}">{e(k['title'])}</a></h2>
<p class="mono ph-meta">{e(PROFILE['name'])} · {e(k.get('role') or 'Speaker')} · {e(k['event'])}{(' · ' + e(place)) if place else ''}</p>{grid}</section>""")
    for name, items in GALLERY_GROUPS.items():
        grid = captioned_grid(pg, [(gallery_rel(g), g.get("caption", ""), name, None, None) for g in items])
        sections.append(f"""<section class="ph-talk"><h2 class="sub-h"><a href="{pg.rel('speaking/photos/' + slugify(name) + '/index.html')}">{e(name)}</a></h2>
<p class="mono ph-meta">{e(PROFILE['name'])} · photo archive</p>{grid}</section>""")
    first = talks[0]
    body = f"""<header class="page-head"><div class="wrap"><div class="head-text">
  <div class="crumb"><a class="stop" href="{pg.rel(URLS['speaking'])}" aria-label="Back to speaking">←</a><span class="mono">Speaking · {n} photos · {len(talks)} talks</span></div>
  <h1 class="h1-sm">Speaking photos</h1>
  <p class="intro">{e(PROFILE['name'])} on stage at keynotes, panels and conferences, newest first. Each set links to the talk's page.</p>
</div></div></header>
<main class="inner"><div class="wrap">{"".join(sections)}</div></main>"""
    return pg, layout(pg, "speaking", "Speaking photos", f"Photos of {PROFILE['name']} speaking at keynotes, panels and conferences: {n} photos from {len(talks)} talks.",
                      body, keynote_photo_rel(first, first["photos"][0]))


def build_keynote(k):
    pg = Page(f"speaking/{k['slug']}/index.html")
    gallery = ""
    if k["photos"]:
        caps = k.get("captions") or {}
        cred = k.get("photo_credit") or ({"label": "Vinod Bijlani on LinkedIn", "url": k["linkedin"]} if k.get("linkedin") else {})
        n = len(k["photos"])
        gallery = (f'<h2 class="sub-h">Photos <span class="mono">· {n}</span></h2>'
                   + captioned_grid(pg, [(keynote_photo_rel(k, ph), caps.get(ph.name) or k["event"], k["event"], cred.get("label"), cred.get("url")) for ph in k["photos"]]))
    links = list(k.get("links") or [])
    v = str(k.get("video") or "")
    if v.lower().endswith((".mp4", ".webm")) and (k["folder"] / v).exists():  # hosted here: play it on the page
        links = [dict(l, url="#recording") if l.get("label", "").lower().startswith("watch") else l for l in links]
    if k.get("linkedin"):
        links.insert(0, {"label": "Read the LinkedIn post", "url": k["linkedin"]})
    btns = "".join(f'<a class="btn{" primary" if i == 0 else ""}" href="{e(l["url"])}">{e(l["label"])}</a>' for i, l in enumerate(links))
    related = [p for p in POSTS if k["slug"] in (p.get("keynotes") or [])]
    rel_html = ""
    if related:
        rel_html = '<h2 class="sub-h">Related blog posts</h2><ul class="rows">' + "".join(
            f'<li>{row(pg.rel("blog/" + p["slug"] + "/index.html"), f"<span class=mono>{e(date_display(p["date"]))}</span>", e(p["title"]))}</li>' for p in related) + "</ul>"
    art = ""
    if k["photos"]:
        cap = (k.get("captions") or {}).get(k["photos"][0].name) or k["event"]
        art = f'<figure class="head-art"><img src="photos/{e(photo_out_name(k, k["photos"][0]))}" alt="{e(cap)}" fetchpriority="high"></figure>'
    body = f"""<header class="page-head{' with-art' if art else ''}"><div class="wrap{' head-grid' if art else ''}"><div class="head-text">
  <div class="crumb"><a class="stop" href="{pg.rel(URLS['speaking'])}" aria-label="Back to speaking">←</a><span class="mono">{e(k.get('role', ''))} · {e(date_display(k.get('date')))}{(' · ' + e(k['city'])) if k.get('city') else ''}</span></div>
  <h1 class="h1-sm">{e(k['title'])}</h1>
  <p class="intro">{e(k['event'])}</p>
  {f'<div class="cta">{btns}</div>' if btns else ''}
</div>{art}</div></header>
<main class="inner"><div class="wrap"><div class="prose">{md(k['body'])}</div>{video_embed(k)}{gallery}{rel_html}</div></main>"""
    img = keynote_photo_rel(k, k["photos"][0]) if k["photos"] else None
    city = str(k.get("city") or "")
    ev = {"@context": "https://schema.org", "@type": "Event", "name": f"{k['title']} ({k['event']})", "startDate": str(k["date"]),
          "url": f"{SITE_URL}/speaking/{k['slug']}", "performer": AUTHOR_REF, "description": f"{k.get('role') or 'Talk'} by {PROFILE['name']} at {k['event']}.",
          "eventStatus": "https://schema.org/EventScheduled"}
    if city.lower() == "online":
        ev["eventAttendanceMode"] = "https://schema.org/OnlineEventAttendanceMode"
        ev["location"] = {"@type": "VirtualLocation", "url": f"{SITE_URL}/speaking/{k['slug']}"}
    elif city:
        ev["eventAttendanceMode"] = "https://schema.org/OfflineEventAttendanceMode"
        ev["location"] = {"@type": "Place", "name": city, "address": city}
    if img:
        ev["image"] = f"{SITE_URL}/{img}"
    return pg, layout(pg, "speaking", k["title"], f"{k['event']}: {k['title']}", body, img, ev)



# ------------------------------------------------------------------ infographics library (under the blog)
INFOGRAPHICS = sorted(load_yaml("infographics.yml") or [], key=lambda i: date_key(i.get("date")), reverse=True)
IG_TOPICS = ["AI infrastructure", "Data centres", "AI economics", "Enterprise & agentic AI", "AI security & governance", "Sustainability"]
IG_THUMB_W = 640


def ig_thumb(i):
    return f"blog/infographics/thumbs/{i['slug']}.webp"


def ig_page(i):
    return f"blog/infographics/{i['slug']}/index.html"


def ig_alt(i):
    return f"{i['title']}: infographic by {PROFILE['name']}. {i.get('description', '')}".strip()


def ig_ld(i):
    return {"@context": "https://schema.org", "@type": "ImageObject", "name": i["title"], "description": i.get("description", ""),
            "contentUrl": f"{SITE_URL}/{i['src']}", "thumbnailUrl": f"{SITE_URL}/{ig_thumb(i)}", "url": f"{SITE_URL}/{ig_page(i).replace('index.html', '')}",
            "datePublished": str(i.get("date")), "creator": AUTHOR_REF, "author": AUTHOR_REF, "creditText": PROFILE["name"],
            "copyrightNotice": f"© {PROFILE['name']}", "keywords": i.get("topic", "")}


def ig_card(pg, i, heading="h3"):
    return (f'<a class="ig-card" href="{pg.rel(ig_page(i))}"><span class="ig-img"><img src="{pg.rel(ig_thumb(i))}" alt="{e(ig_alt(i))}" loading="lazy" width="{IG_THUMB_W}"></span>'
            f'<span class="mono">{e(date_display(i.get("date")))} · {e(i.get("topic", ""))}</span><{heading}>{e(i["title"])}</{heading}></a>')


def build_infographics_index():
    pg = Page("blog/infographics/index.html")
    counts = {t: sum(1 for i in INFOGRAPHICS if i.get("topic") == t) for t in IG_TOPICS}
    buttons = f'<button type="button" aria-pressed="true" data-topic="all">All<span>{len(INFOGRAPHICS)}</span></button>' + "".join(
        f'<button type="button" aria-pressed="false" data-topic="{e(t)}">{e(t)}<span>{n}</span></button>' for t, n in counts.items() if n)
    cards = "".join(f'<li data-topic="{e(i.get("topic", ""))}">{ig_card(pg, i)}</li>' for i in INFOGRAPHICS)
    body = f"""<header class="page-head"><div class="wrap"><div class="head-text">
  <div class="crumb"><a class="stop" href="{pg.rel(URLS['blog'])}" aria-label="Back to the blog">←</a><span class="mono">Blog · {len(INFOGRAPHICS)} infographics</span></div>
  <h1 class="h1-sm">Infographics</h1>
  <p class="intro">Every infographic {e(PROFILE['name'])} has published on LinkedIn, newest first: AI factories, data centre capacity, token and AI economics, agentic AI, and AI security and governance. Each one has its own page with a short summary and links to the post behind it.</p>
</div></div></header>
<main class="inner"><div class="wrap"><div class="filters" role="group" aria-label="Filter by topic">{buttons}</div>
<ul class="ig-grid" data-filterable>{cards}</ul></div></main>"""
    ld = {"@context": "https://schema.org", "@type": "CollectionPage", "name": f"Infographics by {PROFILE['name']}", "url": f"{SITE_URL}/blog/infographics/",
          "author": AUTHOR_REF, "hasPart": [ig_ld(i) for i in INFOGRAPHICS]}
    return pg, layout(pg, "blog", "Infographics", f"{len(INFOGRAPHICS)} infographics by {PROFILE['name']} on AI factories, data centre capacity, AI economics, agentic AI and AI governance.",
                      body, ig_thumb(INFOGRAPHICS[0]) if INFOGRAPHICS else None, ld)


def build_infographic(i):
    pg = Page(ig_page(i))
    posts = {p["slug"]: p for p in POSTS}
    post = posts.get(i.get("post"))
    links = []
    if post:
        links.append(f'<a class="btn primary" href="{pg.rel("blog/" + post["slug"] + "/index.html")}">Read the blog post: {e(post["title"])}</a>')
    li = i.get("linkedin") or (post or {}).get("linkedin")
    if li:
        links.append(f'<a class="btn" href="{e(li)}">Discuss on LinkedIn</a>')
    links.append(f'<a class="btn" href="{pg.rel("blog/infographics/index.html")}">All infographics</a>')
    k = INFOGRAPHICS.index(i)
    nxt = INFOGRAPHICS[k - 1] if k > 0 else None
    prv = INFOGRAPHICS[k + 1] if k + 1 < len(INFOGRAPHICS) else None
    pager = '<nav class="pager" aria-label="More infographics">' + \
        (f'<a href="{pg.rel(ig_page(prv))}"><span class="mono">← Older</span>{e(prv["title"])}</a>' if prv else "<span></span>") + \
        (f'<a class="next" href="{pg.rel(ig_page(nxt))}"><span class="mono">Newer →</span>{e(nxt["title"])}</a>' if nxt else "<span></span>") + "</nav>"
    body = f"""<header class="page-head"><div class="wrap">
  <div class="crumb"><a class="stop" href="{pg.rel('blog/infographics/index.html')}" aria-label="Back to all infographics">←</a><span class="mono">Infographic · {e(date_display(i.get('date')))} · {e(i.get('topic', ''))}</span></div>
  <h1 class="h1-sm">{e(i['title'])}</h1>
  <p class="intro">{e(i.get('description', ''))}</p>
  <div class="cta">{"".join(links)}</div>
</div></header>
<main class="inner"><div class="wrap">
<figure class="ig-full"><a href="{pg.rel(i['src'])}" data-lightbox aria-label="Enlarge: {e(i['title'])}"><img src="{pg.rel(i['src'])}" alt="{e(ig_alt(i))}" fetchpriority="high"></a>
<figcaption class="mono">{e(i['title'])} · {e(PROFILE['name'])}</figcaption></figure>
{pager}</div></main>"""
    return pg, layout(pg, "blog", i["title"], f"{i['title']}: infographic by {PROFILE['name']}. {i.get('description', '')}", body, i["src"], ig_ld(i))


def write_ig_thumbs():
    """A still of each infographic's first frame for the gallery: small, fast, and indexable as its own image."""
    from PIL import Image
    dest = OUT / "blog" / "infographics" / "thumbs"
    dest.mkdir(parents=True, exist_ok=True)
    for i in INFOGRAPHICS:
        src = OUT / i["src"]
        im = Image.open(src)
        im.seek(0)
        im = im.convert("RGB")
        im.thumbnail((IG_THUMB_W, IG_THUMB_W * 3))
        im.save(dest / f"{i['slug']}.webp", "WEBP", quality=80)


SERIES_NAME = "My Thoughts on AI factory build-outs"
STRANDS = [
    ("buildout", "The global buildout", "Where data centre capacity sits today, where it is heading by 2030, and how much of the pipeline will actually be delivered."),
    ("factory", "Inside the AI factory", "From data halls to rack-scale AI: power, cooling, orchestration and the move to the edge."),
    ("economics", "The economics of AI factories", "What a token, a FLOP and a megawatt really cost, and where each workload should run."),
]


def post_visual(pg, p):
    """Infographic image if the post has one, otherwise a tile built from its infographic headline."""
    if p.get("image"):
        return f'<img class="pv" src="{pg.rel("blog/" + p["image"])}" alt="{e(p['title'] + ' by ' + PROFILE['name'])}" loading="lazy">'
    ig = p.get("infographic") or {}
    stat = (ig.get("stat") or {}).get("value")
    if stat:
        inner = f'<span class="mono">{e(ig.get("title", "Infographic"))}</span><b>{e(str(stat))}</b>'
    else:
        inner = f'<span class="mono">Infographic</span><b class="sm">{e(ig.get("title", ""))}</b>'
    return f'<div class="pv pv-tile" aria-hidden="true">{inner}<span class="pv-line"></span></div>'


def build_blog_index():
    pg = Page("blog/index.html")
    series = [p for p in POSTS if p.get("series") == "dc"]
    strands = []
    for key, name, blurb in STRANDS:
        ps = sorted([p for p in series if p.get("strand") == key], key=lambda p: date_key(p["date"]))
        if not ps:
            continue
        cards = "".join(
            f'<a class="dc-card" href="{pg.rel("blog/" + p["slug"] + "/index.html")}">{post_visual(pg, p)}'
            f'<div class="body"><span class="mono">{e(date_display(p["date"]))}</span><h4>{e(p["title"])}</h4><p>{e(p.get("summary", ""))}</p></div></a>'
            for p in ps)
        strands.append(f'<div class="strand"><div class="strand-head"><h3>{e(name)}</h3><p>{e(blurb)}</p></div><div class="dc-grid">{cards}</div></div>')
    cats = []
    for i, (key, name, blurb) in enumerate(STRANDS):
        ps = sorted([p for p in series if p.get("strand") == key], key=lambda p: date_key(p["date"]), reverse=True)
        if not ps:
            continue
        lis = "".join(f'<li><a href="{pg.rel("blog/" + p["slug"] + "/index.html")}"><span class="mono">{e(date_display(p["date"]))}</span>{e(p["title"])}</a></li>' for p in ps[:3])  # newest three
        cats.append(f"""<article class="focus-card{' dark' if i == 0 else ''}">
  <div class="focus-top"><span class="focus-num mono">0{i + 1}</span></div>
  <h3>{e(name)}</h3><p>{e(blurb)}</p>
  <ul class="focus-list">{lis}</ul>
</article>""")
    hub = f"""<section id="data-centres">
  <div class="sec-head"><span class="stop">→</span><h2>{e(SERIES_NAME)}</h2></div>
  <p class="focus-note">Notes on the shift from data centres to AI factories, in three parts.</p>
  <div class="focus-grid three">{"".join(cats)}</div>
</section>"""
    rows = "".join(
        f'<li><a class="post-row" href="{pg.rel("blog/" + p["slug"] + "/index.html")}">'
        + f'<div><span class="mono">{e(date_display(p["date"]))}</span><h3>{e(p["title"])}</h3><p>{e(p.get("summary", ""))}</p>'
        + '<div class="chips">' + "".join(f"<span class=chip>{e(t)}</span>" for t in (p.get("tags") or [])[:3]) + '</div></div>'
        + post_visual(pg, p) + '</a></li>' for p in POSTS)
    ig_strip = ""
    if INFOGRAPHICS:
        ig_strip = (f'<section id="infographics"><div class="sec-head" style="margin-top:64px"><span class="stop">→</span><h2>Infographics</h2>'
                    f'<div class="more"><a href="{pg.rel("blog/infographics/index.html")}">All {len(INFOGRAPHICS)} infographics →</a></div></div>'
                    f'<p class="focus-note">Every infographic from LinkedIn in one place, each with its own page.</p>'
                    f'<div class="ig-grid strip">{"".join(ig_card(pg, i) for i in INFOGRAPHICS[:8])}</div>'
                    f'<p class="ig-more"><a class="btn" href="{pg.rel("blog/infographics/index.html")}">Browse all {len(INFOGRAPHICS)} infographics</a></p></section>')
    body = page_head("04", "Blog", "Field notes from customer conversations, conferences and the AI infrastructure build-out, each with an infographic summary.",
                     [(len(POSTS), "posts")], page_art(pg, "blog"),
                     '<span class="mono">Themes</span>' + " · ".join(f'<a href="#data-centres">{e(name)}</a>' for _, name, _ in STRANDS) + ' · <a href="infographics/index.html">Infographics</a>') + \
        f'<main class="inner"><div class="wrap">{hub}<div class="sec-head" style="margin-top:64px"><span class="stop">→</span><h2>All posts</h2></div><ul class="post-list">{rows}</ul>{ig_strip}</div></main>'
    return pg, layout(pg, "blog", "Blog", f"Blog posts by {PROFILE['name']} on data centres, AI factories, token economics, sovereign AI and governance.", body)


def build_post(p):
    pg = Page(f"blog/{p['slug']}/index.html")
    tags = "".join(f'<span class="chip">{e(t)}</span>' for t in (p.get("tags") or []))
    related = list(p.get("related") or [])
    if p.get("linkedin"):
        related.insert(0, {"label": "Discuss on LinkedIn", "url": p["linkedin"]})
    rel = ""
    if related:
        rel = '<div class="post-links"><span class="mono">Read more</span>' + "".join(f'<a href="{e(l["url"])}">{e(l["label"])} ↗</a>' for l in related) + "</div>"
    side_image = ""
    if p.get("image"):
        src = pg.rel("blog/" + p["image"])
        side_image = (f'<figure class="ig-figure"><a href="{src}" data-lightbox><img src="{src}" alt="{e(p.get("image_alt", p["title"]))}"></a>'
                      f'<figcaption class="mono">Infographic · tap to enlarge</figcaption></figure>')
    idx = POSTS.index(p)
    nxt = POSTS[idx - 1] if idx > 0 else None
    prv = POSTS[idx + 1] if idx + 1 < len(POSTS) else None
    pager = '<nav class="pager" aria-label="More posts">' + \
        (f'<a href="../{e(prv["slug"])}/index.html"><span class="mono">← Older</span>{e(prv["title"])}</a>' if prv else "<span></span>") + \
        (f'<a class="next" href="../{e(nxt["slug"])}/index.html"><span class="mono">Newer →</span>{e(nxt["title"])}</a>' if nxt else "<span></span>") + "</nav>"
    body = f"""<header class="page-head"><div class="wrap">
  <div class="crumb"><a class="stop" href="{pg.rel(URLS['blog'])}" aria-label="Back to the blog">←</a><span class="mono">{e(date_display(p['date']))} · {e(PROFILE['name'])}</span></div>
  <h1 class="h1-sm">{e(p['title'])}</h1>
  {f'<p class="intro">{e(p["summary"])}</p>' if p.get('summary') else ''}
  <div class="chips" style="margin-top:16px">{tags}</div>
  {f'<a class="series-link" href="{pg.rel(URLS["blog"])}#data-centres">Part of the series: {e(SERIES_NAME)} →</a>' if p.get("series") == "dc" else ''}
</div></header>
<main class="inner"><div class="wrap"><div class="post-grid">
  <article class="prose">{md(p['body'])}{rel}</article>
  <div class="side-col{' has-image' if p.get('image') else ''}">{side_image}{infographic(p.get('infographic'))}</div>
</div>{pager}</div></main>"""
    post_img = ("blog/" + p["image"]) if p.get("image") else None
    art = {"@context": "https://schema.org", "@type": "BlogPosting", "headline": p["title"], "datePublished": str(p.get("date")),
           "author": AUTHOR_REF, "publisher": AUTHOR_REF, "url": f"{SITE_URL}/blog/{p['slug']}", "mainEntityOfPage": f"{SITE_URL}/blog/{p['slug']}",
           "description": p.get("summary", p["title"]), "keywords": ", ".join(p.get("tags") or [])}
    if post_img:
        art["image"] = f"{SITE_URL}/{post_img}"
    return pg, layout(pg, "blog", p["title"], p.get("summary", p["title"]), body, post_img, art)


FEATURED_OUTLETS = ["World Economic Forum", "Forbes", "The Business Times (Singapore)", "Singapore Business Review", "CDOTrends", "Forbes Brasil"]


def build_publications():
    pg = Page("publications.html")
    topics = {}
    for a in ARTICLES:
        topics[a["topic"]] = topics.get(a["topic"], 0) + 1
    topics = dict(sorted(topics.items(), key=lambda t: -t[1]))
    buttons = f'<button type="button" aria-pressed="true" data-topic="all">All<span>{len(ARTICLES)}</span></button>' + "".join(
        f'<button type="button" aria-pressed="false" data-topic="{e(t)}">{e(t)}<span>{n}</span></button>' for t, n in topics.items())
    label = {"article": "Article", "panel": "Expert panel", "interview": "Interview", "whitepaper": "Whitepaper"}
    rows = "".join(
        f'<li data-topic="{e(a["topic"])}">' + row(a.get("url", ""),
            f'<span class="mono">{e(a["outlet"])} · {e(date_display(a["date"]))}</span><span class="chips"><span class="chip{" hot" if a.get("type") == "article" and a["outlet"].startswith("Forbes") else ""}">{label.get(a.get("type"), "Article")}</span></span>',
            e(a["title"]), e(a.get("note", ""))) + "</li>" for a in ARTICLES)
    outlets = len({a["outlet"] for a in ARTICLES})
    # Spotlight: AI factories and sovereign AI, the two themes of the body of work
    forbes_all = [a for a in ARTICLES if a["outlet"] == "Forbes"]
    forbes_articles = [a for a in forbes_all if a.get("type") == "article"]
    by_url = {x["url"]: x for x in ARTICLES if x.get("url")}
    cards = []
    for i, f in enumerate(PROFILE.get("publication_focus", [])):
        items = [by_url[u] for u in f.get("articles", []) if u in by_url][:3]
        lis = "".join(f'<li><a href="{e(a["url"])}"><span class="mono">{e(a["outlet"])} · {e(date_display(a["date"]))}</span>{e(a["title"])}</a></li>' for a in items)
        cards.append(f"""<article class="focus-card{' dark' if i == 0 else ''}">
  <div class="focus-top"><span class="focus-num mono">0{i + 1}</span></div>
  <h3>{e(f["name"])}</h3><p>{e(f["blurb"])}</p>
  <ul class="focus-list">{lis}</ul>
</article>""")
    spotlight = (f'<div class="sec-head"><span class="stop">→</span><h2>Focus areas</h2></div>'
                 f'<p class="focus-note">Most of this writing appears in Forbes, where Vinod is a member of the Forbes Technology Council: {len(forbes_articles)} articles and {len(forbes_all) - len(forbes_articles)} expert panels. '
                 f'<a href="{e(PROFILE["links"]["forbes"])}">Forbes profile ↗</a></p>'
                 f'<div class="focus-grid three">{"".join(cards)}</div>')
    body = page_head("05", "Publications", "Articles, interviews and expert panels on token factories, AI security, AI data centres and sovereign AI for the Forbes Technology Council, CDOTrends, The Business Times and more.",
                     [(len(ARTICLES), "publications")], page_art(pg, "publications"),
                     '<span class="mono">Published in</span>' + " · ".join(e(o) for o in FEATURED_OUTLETS) + f" and {outlets - len(FEATURED_OUTLETS)} more") + \
        f'<main class="inner"><div class="wrap">{spotlight}<div class="sec-head" id="all-publications" style="margin-top:64px"><span class="stop">→</span><h2>All publications</h2></div><p class="note" style="margin:0 0 24px"><strong>Looking for the blog?</strong> Posts written for this site are on the <a href="{pg.rel(URLS["blog"])}">blog</a>.</p><div class="filters" role="group" aria-label="Filter by topic">{buttons}</div><ul class="rows" data-filterable>{rows}</ul></div></main>'
    return pg, layout(pg, "publications", "Publications", f"Articles by {PROFILE['name']} for the World Economic Forum, Forbes, CDOTrends and more.", body)


def _publisher_list():
    names = []
    for b in BOOKS:
        pub = (b.get("publisher") or "").replace(" Publishers", "")
        if pub and "Self" not in pub and pub not in names:
            names.append(pub)
    order = ["Elsevier", "Springer", "IGI Global", "Nova Science"]
    names.sort(key=lambda n: order.index(n) if n in order else len(order))
    return ", ".join(names[:-1]) + " and " + names[-1] if len(names) > 1 else "".join(names)


def build_books():
    global BOOK_PUBLISHERS
    BOOK_PUBLISHERS = _publisher_list()
    pg = Page("books.html")
    cards = []
    for b in BOOKS:
        if not b.get("publisher") and not b.get("description"):
            cards.append(f'<article class="card"><span class="mono">{e(b["kind"])}</span><h3>{e(b["title"])}</h3></article>')
            continue
        meta = " · ".join(str(x) for x in [b.get("publisher"), b.get("year")] if x)
        links = "".join(f'<a class="btn{" primary" if i == 0 else ""}" href="{e(l["url"])}">{e(l["label"])} ↗</a>' for i, l in enumerate(b.get("links") or []))
        cover = (f'<a class="card-cover" href="{e(b["links"][0]["url"])}"><img src="{pg.rel(b["cover"])}" alt="{e(b["title"])} cover"></a>'
                 if b.get("cover") else "")
        cards.append(f"""<article class="card{' feature' if b.get('featured') else ''}{' with-cover' if cover else ''}">{cover}
  <div><span class="mono">{e(b['kind'])} · {e(meta)}</span><h3 style="margin-top:6px">{e(b['title'])}</h3>{f'<p class="role-line">{e(b["book"])}</p>' if b.get('book') else ''}{f'<p class="role-line">{e(b["authors"])}</p>' if b.get('authors') else ''}</div>
  <p>{e(b.get('description', ''))}</p>
  {f'<div class="cta" style="margin-top:auto">{links}</div>' if links else ''}
</article>""")
    n_books = sum(1 for b in BOOKS if b["kind"] == "Book")
    body = page_head("06", "Books", f"Own Your AI, a playbook on sovereign AI, and invited chapters for {BOOK_PUBLISHERS} on smart and sustainable buildings, resilient smart cities, health and STEM education.",
                     [], f'<figure class="head-art natural"><img src="{pg.rel("assets/img/vinod-own-your-ai-wide.webp")}" alt="Vinod Bijlani holding a launch copy of Own Your AI at the HPE stand, NVIDIA GTC 2026"></figure>') + \
        f'<main class="inner"><div class="wrap"><div class="grid2">{"".join(cards)}</div></div></main>'
    return pg, layout(pg, "books", "Books", f"Books and chapters by {PROFILE['name']}, including Own Your AI.", body)


def whitepaper_card(wp):
    rel = f'<a class="btn" href="{e(wp["related"]["url"])}">Read on CDOTrends ↗</a>' if wp.get("related") else ""
    return (f'<article class="wp-card"><div><span class="mono">Whitepaper · {e(wp.get("publisher", ""))} · {e(date_display(wp["date"]))}</span>'
            f'<h3>{e(wp["title"])}</h3><p class="wp-authors">{e(wp.get("authors", ""))}</p><p>{e(wp.get("summary", ""))}</p></div>'
            f'<div class="wp-side"><ul>' + "".join(f"<li>{e(x)}</li>" for x in wp.get("covers", [])) + '</ul>'
            f'<div class="cta" style="margin-top:0"><a class="btn primary" href="{e(wp["url"])}">Read the whitepaper ↗</a>{rel}</div></div></article>')


def build_papers():
    pg = Page("papers.html")
    wps = [q for q in PAPERS if q.get("type") == "whitepaper"]
    rows = "".join(f'<li>{row(p.get("url", ""), f"<span class=mono>{e(date_display(p["date"]))}</span>", e(p["title"]), e(p["venue"]))}</li>' for p in PAPERS if p not in wps)
    featured = ""
    if wps:
        featured = ('<div class="sec-head"><span class="stop">→</span><h2>Whitepapers</h2></div>' + "".join(whitepaper_card(w) for w in wps)
                    + '<div class="sec-head" style="margin-top:56px"><span class="stop">→</span><h2>Conference and journal papers</h2></div>')
    body = page_head("07", "Papers", "Whitepapers on the AI-centred enterprise, and conference and journal papers on smart buildings, net zero, 5G traffic management and intelligent transport.",
                     [(len(PAPERS) - len(wps), "papers"), (len(wps), "whitepaper" if len(wps) == 1 else "whitepapers"), (sum(1 for q in PAPERS if "IEEE" in q["venue"]), "IEEE")], page_art(pg, "papers")) + \
        f'<main class="inner"><div class="wrap">{featured}<ul class="rows">{rows}</ul></div></main>'
    return pg, layout(pg, "papers", "Papers", f"Papers by {PROFILE['name']}.", body)


def build_patents():
    pg = Page("patents.html")
    parts = []
    for g in PATENTS:
        cards = []
        for inv in g["inventions"]:
            fl = "".join(f'<a href="https://patentscope.wipo.int/search/en/detail.jsf?docId={e(d)}" title="{e(OFFICE_NAMES.get(o, o))}"><b>{e(o)}</b><span>{e(str(dt_))}</span></a>' for o, dt_, d in inv["filings"])
            n = len(inv["filings"])
            cards.append(f'<article class="patent"><h3>{e(inv["title"])}</h3><div class="count">{n}<small>{"filing" if n == 1 else "filings"}</small></div><div class="filings">{fl}</div></article>')
        parts.append(f'<div class="group-title">{e(g["group"])} <span class="mono">{len(g["inventions"])} inventions</span></div><div class="grid2">{"".join(cards)}</div>')
    body = page_head("08", "Patents", f"AI, machine learning and data analytics inventions since {AI_SINCE}: smart transportation, retail, interactive media and networks, filed with IBM from {FIRST_FILING} to {LAST_FILING}. IBM Master Inventor.",
                     [], f'<figure class="head-art patent-art" aria-hidden="true"><div class="pa-lead"><b>Since {AI_SINCE}</b><span>inventing in AI, machine learning and analytics</span></div><div><b>{N_FILINGS}</b><span>patent filings</span></div><div><b>{N_INVENTIONS}</b><span>inventions</span></div><div><b>{len(OFFICES)}</b><span>patent offices</span></div><p class="mono">IBM Master Inventor · {" · ".join(OFFICES)}</p></figure>') + \
        f'<main class="inner"><div class="wrap">{"".join(parts)}<p class="note">Each filing links to its record on WIPO Patentscope.</p></div></main>'
    return pg, layout(pg, "patents", "Patents", f"Patents by {PROFILE['name']}, IBM Master Inventor.", body)


def redirect(path, target, label):
    pg = Page(path)
    t = pg.rel(target)
    return pg, f"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><title>{e(label)} · {e(PROFILE['name'])}</title>
<meta http-equiv="refresh" content="0; url={e(t)}"><link rel="canonical" href="{SITE_URL}/{target.replace('.html', '')}"><meta name="robots" content="noindex"></head>
<body><p>This page has moved to <a href="{e(t)}">{e(label)}</a>.</p></body></html>"""


def build_404():
    pg = Page("404.html")
    body = page_head("?", "Page not found", f'The page you were looking for has moved. Try <a href="/speaking/">Speaking</a>, the <a href="/blog">blog</a> or <a href="/">the home page</a>.', [])
    return pg, layout(pg, "", "Not found", "Page not found", body)


def build_feed():
    items = "".join(f"""<item><title>{e(p['title'])}</title><link>{SITE_URL}/blog/{p['slug']}</link><guid>{SITE_URL}/blog/{p['slug']}</guid>
<pubDate>{dt.date(*date_key(p['date'])).strftime('%a, %d %b %Y 00:00:00 +0000')}</pubDate><description>{e(p.get('summary', ''))}</description></item>""" for p in POSTS)
    return f"""<?xml version="1.0" encoding="UTF-8"?><rss version="2.0"><channel><title>{e(PROFILE['name'])}</title><link>{SITE_URL}</link>
<description>{e(PROFILE['headline'])}</description>{items}</channel></rss>"""


IMG_SRC = re.compile(r'<img\b[^>]*?\bsrc="([^"]+)"')


def page_images(path, content):
    """Absolute URLs of the images on a page, so Google Images can find them through the sitemap."""
    import posixpath
    seen = []
    for src in IMG_SRC.findall(content):
        src = html.unescape(src).split("?")[0]
        if src.startswith(("http://", "https://", "data:")):
            continue
        url = SITE_URL + "/" + posixpath.normpath(posixpath.join(posixpath.dirname(path), src)).lstrip("/")
        if url not in seen:
            seen.append(url)
    return seen


def last_changed(*paths):
    """Date of the last commit that touched any of these paths (needs full git history; falls back to today)."""
    import subprocess
    try:
        out = subprocess.run(["git", "log", "-1", "--format=%cs", "--", *map(str, paths)], cwd=ROOT,
                             capture_output=True, text=True, timeout=20).stdout.strip()
        return out or dt.date.today().isoformat()
    except Exception:
        return dt.date.today().isoformat()


def page_sources(path):
    """The content a page is built from, so its sitemap date only changes when that content does."""
    parts = path.split("/")
    if path == "speaking/photos/index.html":
        return [CONTENT / "keynotes", CONTENT / "gallery", CONTENT / "gallery.yml"]
    if parts[0] == "speaking" and len(parts) == 3 and (CONTENT / "keynotes" / parts[1]).exists():
        return [CONTENT / "keynotes" / parts[1]]
    if parts[0] == "speaking" and len(parts) > 2 and parts[1] == "photos":
        return [CONTENT / "gallery", CONTENT / "gallery.yml"]
    if parts[0] == "blog" and len(parts) > 1 and parts[1] == "infographics":
        return [CONTENT / "infographics", CONTENT / "infographics.yml"]
    if parts[0] == "blog" and len(parts) == 3:
        return sorted((CONTENT / "blog").glob(f"*{parts[1]}.md")) or [CONTENT / "blog"]
    return [CONTENT]  # home and listing pages change whenever anything is added


def build_sitemap(pages):
    """pages: list of (path, html). Lists each page plus the images on it."""
    urls = ""
    for path, content in pages:
        imgs = "".join(f"<image:image><image:loc>{e(u)}</image:loc></image:image>" for u in page_images(path, content))
        urls += f"<url><loc>{SITE_URL}/{path.replace('index.html', '').replace('.html', '')}</loc><lastmod>{last_changed(*page_sources(path))}</lastmod>{imgs}</url>"
    return ('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" '
            f'xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">{urls}</urlset>')


AI_CRAWLERS = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "Claude-User",
               "Google-Extended", "PerplexityBot", "Perplexity-User", "Applebot-Extended", "Bingbot"]


def build_robots():
    """Everything is public. AI search, assistant and training crawlers are named explicitly so it's clear they're welcome."""
    rules = "User-agent: *\nAllow: /\n\n" + "".join(f"User-agent: {b}\nAllow: /\n\n" for b in AI_CRAWLERS)
    return f"# {PROFILE['name']}: all content may be read, indexed and cited.\n{rules}Sitemap: {SITE_URL}/sitemap.xml\n"


def build_llms_txt():
    """/llms.txt: a plain-text summary and map of the site for AI assistants (llmstxt.org format)."""
    P = PROFILE
    L = [f"# {P['name']}", "", f"> {P['title']}, {P['company']}, based in {P['location']}. {P['headline']}", ""]
    for para in P.get("bio", []):
        L += [para, ""]
    L += ["Topics: " + "; ".join(P.get("topics", [])) + ".", ""]
    L += ["## Profiles", ""] + [f"- [{dict(linkedin='LinkedIn', forbes='Forbes Technology Council', scholar='Google Scholar', researchgate='ResearchGate').get(k, k.title())}]({v})" for k, v in P["links"].items()] + [""]
    L += ["## Pages", "",
          f"- [Home]({SITE_URL}/): who Vinod is and what he works on",
          f"- [Experience]({SITE_URL}/experience): career since {P.get('career_start', 1998)}, roles and projects; building AI solutions since {AI_SINCE}",
          f"- [The AI Stack]({SITE_URL}/stack): how Vinod designs AI factories from 12 kW to 12 MW, the building blocks of an agentic AI factory, and an anonymised sovereign token factory case study",
          f"- [Speaking]({SITE_URL}/speaking/): {len(KEYNOTES)} keynotes, panels and talks",
          f"- [Blog]({SITE_URL}/blog/): {len(POSTS)} posts on data centres, AI factories and AI economics",
          f"- [Publications]({SITE_URL}/publications): {len(ARTICLES)} articles and interviews (World Economic Forum, Forbes, CDOTrends and more)",
          f"- [Books]({SITE_URL}/books): {len(BOOKS)} books and chapters, including Own Your AI",
          f"- [Papers]({SITE_URL}/papers): papers and whitepapers",
          f"- [Patents]({SITE_URL}/patents): {N_INVENTIONS} inventions, {N_FILINGS} filings", ""]
    L += ["## Talks", ""] + [
        f"- [{k['title']}]({SITE_URL}/speaking/{k['slug']}): {k.get('role') or 'Talk'}, {k['event']}" + (f", {k['city']}" if k.get("city") else "") + f", {k['date']}"
        for k in KEYNOTES] + [""]
    L += ["## Blog posts", ""] + [f"- [{p['title']}]({SITE_URL}/blog/{p['slug']}): {p.get('date')}" for p in POSTS] + [""]
    L += ["## Selected articles", ""] + [
        f"- [{a['title']}]({a['url']}): {a['outlet']}, {a.get('date')}" for a in ARTICLES if a.get("url") and a.get("type") != "panel"] + [""]
    L += ["## Books", ""] + [f"- {b.get('title')}" + (f" ({b.get('publisher')}, {b.get('year')})" if b.get("publisher") else "") for b in BOOKS] + [""]
    return "\n".join(L)


_A_TAG = re.compile(r'<a\s([^>]*?)href="(https?://[^"]+)"([^>]*)>', re.I)


def external_links_new_tab(html):
    """Links to other sites open in a new tab; links within this site stay in the same tab."""
    def fix(m):
        before, url, after = m.group(1), m.group(2), m.group(3)
        if url.startswith(SITE_URL) or "target=" in before + after:
            return m.group(0)
        return f'<a {before}href="{url}"{after} target="_blank" rel="noopener">'
    return _A_TAG.sub(fix, html)


# ------------------------------------------------------------------ main
def main():
    if OUT.exists():
        shutil.rmtree(OUT)
    (OUT / "assets").mkdir(parents=True)
    for f in (ROOT / "assets").iterdir():
        if f.is_file():
            shutil.copy(f, OUT / "assets" / f.name)
        elif f.is_dir():
            shutil.copytree(f, OUT / "assets" / f.name)

    pages = [build_home(), build_experience(), build_stack(), build_speaking(), build_blog_index(), build_publications(),
             build_books(), build_papers(), build_patents(), build_404()]
    pages += [build_keynote(k) for k in KEYNOTES]
    pages += [build_photo_group(n, items) for n, items in GALLERY_GROUPS.items()]
    pages.append(build_all_photos())
    pages += [build_post(p) for p in POSTS]
    if INFOGRAPHICS:
        pages.append(build_infographics_index())
        pages += [build_infographic(i) for i in INFOGRAPHICS]
    # Old Wix addresses keep working
    pages += [redirect("roles.html", "experience.html", "Experience"), redirect("projects.html", "experience.html", "Experience"),
              redirect("certifications.html", "experience.html", "Experience"), redirect("letter-of-appreciation.html", "index.html", "Home")]

    for pg, content in pages:
        content = external_links_new_tab(content)
        out = OUT / pg.path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(content, encoding="utf-8")
    for k in KEYNOTES:
        if k["photos"]:
            dest = OUT / "speaking" / k["slug"] / "photos"
            dest.mkdir(parents=True, exist_ok=True)
            for p in k["photos"]:
                shutil.copy(p, dest / photo_out_name(k, p))
        v = str(k.get("video") or "")
        if v.lower().endswith((".mp4", ".webm")) and (k["folder"] / v).exists():
            (OUT / "speaking" / k["slug"]).mkdir(parents=True, exist_ok=True)
            shutil.copy(k["folder"] / v, OUT / "speaking" / k["slug"] / v)
            if (k["folder"] / Path(v).with_suffix(".jpg").name).exists():
                shutil.copy(k["folder"] / Path(v).with_suffix(".jpg").name, OUT / "speaking" / k["slug"] / Path(v).with_suffix(".jpg").name)

    if (CONTENT / "gallery").exists():
        (OUT / "gallery").mkdir(parents=True, exist_ok=True)
        listed = {g["file"]: gallery_out_name(g) for g in GALLERY}
        for f in (CONTENT / "gallery").iterdir():
            if f.is_file():
                shutil.copy(f, OUT / "gallery" / listed.get(f.name, f.name))
    if (CONTENT / "blog" / "media").exists():
        shutil.copytree(CONTENT / "blog" / "media", OUT / "blog" / "media", dirs_exist_ok=True)
    if (CONTENT / "infographics").exists():
        shutil.copytree(CONTENT / "infographics", OUT / "blog" / "infographics" / "img", dirs_exist_ok=True)
    if INFOGRAPHICS:
        write_ig_thumbs()
    (OUT / "feed.xml").write_text(build_feed(), encoding="utf-8")
    public = [(pg.path, content) for pg, content in pages if pg.path not in ("404.html", "roles.html", "projects.html", "certifications.html", "letter-of-appreciation.html")]
    (OUT / "sitemap.xml").write_text(build_sitemap(public), encoding="utf-8")
    (OUT / "robots.txt").write_text(build_robots(), encoding="utf-8")
    (OUT / "llms.txt").write_text(build_llms_txt(), encoding="utf-8")
    if (ROOT / "CNAME").exists():
        shutil.copy(ROOT / "CNAME", OUT / "CNAME")
    # Browsers also ask for /favicon.ico on their own, so keep a copy at the root
    shutil.copy(ROOT / "assets" / "icons" / "favicon.ico", OUT / "favicon.ico")
    (OUT / ".nojekyll").write_text("")
    print(f"Built {len(pages)} pages into {OUT}: {len(KEYNOTES)} talks, {len(POSTS)} posts, {len(ARTICLES)} publications, "
          f"{sum(len(k['photos']) for k in KEYNOTES)} photos")


if __name__ == "__main__":
    main()
