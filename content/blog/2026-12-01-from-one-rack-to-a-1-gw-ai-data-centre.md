---
title: "How do you get from one rack to a 1 GW AI data centre?"
date: 2026-12-01
image: infographics/img/how-a-1-gw-ai-data-centre-is-built.gif
image_alt: "How a 1 GW AI data centre is built: one NVL72 rack, repeated about 5,700 times, from rack to data hall to grid"
summary: "One NVL72 rack draws about 135 kW. Repeat it about 5,700 times across 19 halls and the site draws about 1 GW from the grid: more than 410,000 GPUs."
series: dc
strand: factory
tags: [Data centres, AI infrastructure, AI factories]
infographic:
  type: steps
  title: From one rack to the grid
  stat: {value: "~1 GW", label: "drawn from the grid by a site of about 5,700 NVL72 racks: more than 410,000 GPUs"}
  items:
    - {label: "1 rack", text: "About 135 kW: 72 GPUs working as one, about as much power as 100 homes"}
    - {label: "1 data hall", text: "About 300 racks and 40 MW"}
    - {label: "19 halls", text: "About 5,700 racks and 770 MW of computing"}
    - {label: "The whole site", text: "Add cooling, power delivery and the rest of the facility: about 1 GW at a PUE of about 1.3"}
  foot: "Racks are still getting denser, with designs pointing toward 600 kW and eventually 1 MW per rack."
---

In my last post, I looked at a single AI rack going from a few kW to over 120 kW, on the same patch of floor. **This time, let's zoom out.**

An 8-GPU server is one way to build an AI cluster. But at gigawatt scale, **rack-scale systems** make more sense. They combine many servers, high-speed links, power and liquid cooling into one factory-built unit.

The infographic uses **NVIDIA's NVL72** as the example: 72 GPUs working as one, in a rack that draws about as much power as 100 homes. **AMD's Helios** follows the same idea.

**Now scale it up:**

- **1 rack** ≈ 135 kW
- **300 racks** ≈ 40 MW in one hall
- **19 halls** ≈ 5,700 racks and 770 MW of computing

Add cooling, power delivery and the rest of the facility, and the site draws **about 1 GW from the grid**. That's more than **410,000 GPUs**.

**That overhead is shrinking.** Today's sites run at a PUE of about 1.3. New liquid-cooled sites aim for 1.1 to 1.2, so more of every gigawatt goes to compute.

And racks are still getting denser, with designs pointing toward **600 kW and eventually 1 MW per rack**.

At gigawatt scale, what becomes the biggest constraint: power, cooling or networking?
