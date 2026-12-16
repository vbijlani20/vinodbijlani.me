---
title: "What if you could grow AI usage without letting the bill grow with it?"
date: 2026-12-04
image: infographics/img/ai-usage-grew-52x-costs-fell-90-percent.gif
image_alt: "AI usage grew 52x. Costs fell 90%. What changed? Six AI economics signals from Revolut, Prosus, Sword Health, Atlassian, Parity and IBM with Red Hat"
summary: "Six company experiments, one shared lesson: don't send every task to your most expensive model. Match the model, infrastructure and payment model to the work."
series: dc
strand: economics
linkedin: https://www.linkedin.com/posts/vinodbijlani_what-if-you-could-grow-ai-usage-without-letting-share-7534583823330684928-87LC/
tags: [AI economics, Token factory, Open models, Inference]
infographic:
  type: stats
  title: Six AI economics signals
  items:
    - {value: "~1/10", label: "Revolut: bill versus its previous Anthropic and OpenAI spend, after moving coding to GLM 5.3 on 56 B200 GPUs"}
    - {value: ">60%", label: "Atlassian: lower LLM infrastructure costs with its own Inference Engine"}
    - {value: "5–10×", label: "IBM + Red Hat: lower cost per token than equivalent API pricing, serving GLM 5.2 with llm-d"}
    - {value: "90%", label: "Prosus: cost cut as usage reached 8.2 trillion tokens a month"}
    - {value: "12.9B", label: "Parity: tokens used by 25 engineers in one month on self-hosted DeepSeek V4 Flash"}
    - {value: "94%", label: "Sword Health: lower costs against standard API rates"}
  foot: "Don't send every task to your most expensive model."
---

**What if you could grow AI usage without letting the bill grow with it?** That's the question behind six very different company experiments.

The answer wasn't one magic model. It was changing **which model did the work, where it ran, and how requests were paid for.**

**Revolut | Coding for about 2,000 engineers.** Before: Gemini, Claude Code and other frontier APIs. Now: GLM 5.3 on 56 B200 GPUs, with frontier models kept for exceptions. Revolut says its bill fell to about one-tenth of its previous Anthropic and OpenAI spend.

**Atlassian | AI in search, moderation and cloud products.** Before: third-party hosted inference. Now: its own Inference Engine, running production models on Atlassian infrastructure. Reported result: more than 60% lower LLM infrastructure costs.

**IBM + Red Hat | Coding agents.** Before: commercial model APIs. Now: GLM 5.2 served on H100 GPUs using llm-d. Their benchmark found the cost per token could be 5–10× lower than equivalent API pricing.

**Prosus | Agents working across its businesses.** Before: too much work going to expensive general-purpose models, often carrying long contexts. Now: route by task, trim context, and use specialist models for repeatable work. Prosus says it cut costs 90% as usage reached 8.2 trillion tokens a month.

**Parity | AI for software engineers.** Before: developer tools tied to external model providers. Now: DeepSeek V4 Flash behind a shared interface, served with vLLM. In one month, 25 engineers used it for nearly 12.9 billion tokens.

**Sword Health | AI coding tools.** Before: metered API calls across separate providers. Now: one gateway routes routine work to cheaper or self-hosted GLM and Kimi models, while subscriptions cover frontier use. Sword reports 94% lower costs against standard API rates.

Different workloads. Different trade-offs. **One shared lesson: don't send every task to your most expensive model.**

The real optimisation is matching the model, infrastructure and payment model to the work. **That's what a Token Factory makes possible.**

Which lever has the biggest impact in your experience: choosing a smaller model, self-hosting, or routing each task to the right model?

**Sources:** [Revolut at AI Engineer NYC](https://ai.engineer/nyc/2026/talks/revolut) · [Atlassian Inference Engine](https://www.atlassian.com/blog/atlassian-engineering/inference-engine) · [IBM Research on llm-d](https://research.ibm.com/blog/running-open-models-on-h100-gpus-with-llmd) · [Prosus](https://www.prosus.com/news-insights/2026/we-grew-ai-usage-52x-then-cut-our-costs-90-percent-heres-how) · [Parity](https://www.parity.io/blog/self-hosted-ai-software-engineering) · [Sword Health](https://sword.com/research/reduce-enterprise-ai-costs)
