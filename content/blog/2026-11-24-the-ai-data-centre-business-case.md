---
title: "The AI data centre business case comes down to three questions"
date: 2026-11-24
image: media/economics-of-ai-factory.gif
image_alt: "The economics of an AI factory: from installed capacity to useful AI output"
summary: "What it costs to build, what it costs to own and operate, and how much useful output it can sell. Most of the answer sits below the waterline."
series: dc
strand: economics
tags: [AI economics, AI factories, Data centres]
linkedin: https://www.linkedin.com/posts/vinodbijlani_%F0%9D%90%8C%F0%9D%90%AE%F0%9D%90%9C%F0%9D%90%A1-%F0%9D%90%A8%F0%9D%90%9F-%F0%9D%90%A6%F0%9D%90%B2-%F0%9D%90%B0%F0%9D%90%A8%F0%9D%90%AB%F0%9D%90%A4-%F0%9D%90%A8%F0%9D%90%A7-%F0%9D%90%80%F0%9D%90%88-%F0%9D%90%9F%F0%9D%90%9A%F0%9D%90%9C%F0%9D%90%AD%F0%9D%90%A8%F0%9D%90%AB%F0%9D%90%A2%F0%9D%90%9E%F0%9D%90%AC-share-7530957479858475009-9m1-/
infographic:
  type: stats
  title: Where the business case is won
  lead: "Three questions: what does it cost to build, what does it cost to own and operate, and how much useful output can it sell?"
  items:
    - {value: "~$42M a year", label: "from a $0.04/kWh power price difference at a constant 120 MW draw"}
    - {value: "2×", label: "the cost of useful compute at 40% versus 80% utilisation, for the same fixed cost"}
    - {value: "~$40M", label: "to carry $1B of capital for six months before output, at 8% a year"}
  foot: "The business case that matters connects the facility's full lifecycle cost to the useful AI output it can deliver."
---

**Much of my work on AI factories has focused on the technical side:** compute, power, cooling and network design. Recently I've had the opportunity to work on the **business case** too.

It made me look at the full lifecycle: what it takes to build and run an AI data centre, and how much useful output it can deliver. I find the business case comes down to **three questions**.

**1. What does it cost to build?** Land, power connection, facility, racks, GPUs and network. This is the upfront investment and the part everyone can see. It sits above the waterline.

**2. What does it cost to own and operate?** Energy, cooling, maintenance, financing and depreciation. These costs accumulate over the life of the facility.

**3. How much useful output can it sell?** Revenue depends on demand, utilisation, performance and how quickly workloads are ready to run. Demand and ramp-up assumptions can be optimistic.

Much of the answer to questions two and three sits below the waterline:

- **Power costs:** a $0.04/kWh difference at a constant 120 MW draw is about $42M a year.
- **Productive utilisation:** at the same fixed cost, 40% versus 80% utilisation doubles the cost of useful compute.
- **Cooling and network performance:** throttling and bottlenecks quietly reduce output.
- **Data and workload readiness:** GPUs waiting on data still cost money.
- **Time to useful output:** $1B of capital committed six months before output, at an 8% annual carrying cost, is about $40M.
- **Upgrade flexibility:** GPU generations turn over faster than power and cooling infrastructure.
- **Sovereignty constraints:** dedicated tenancy can limit pooling and utilisation.

The business case I care about connects the facility's full lifecycle cost to the useful AI output it can deliver.

For the costs that compound over an AI factory's life, see my earlier post on [AI factory economics below the waterline](../ai-factory-economics-below-the-waterline/index.html).

**Which assumption is most often underestimated:** utilisation, time to output or upgrade costs?
