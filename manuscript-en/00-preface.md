<!-- translated from manuscript/00-前言.md on 2026-11-20 -->

# Preface

## Why "Harnessing Models Through Engineering"

This book started from a very specific frustration.

You write a prompt, and it works beautifully. The next day you rephrase the question, and it falls apart. You ask an Agent to read a repository, and by its third tool call it has forgotten what it was doing. You write a detailed spec document, and three months later it no longer matches the code—yet the Agent is still working from it. You expand the context window from 32k to 128k, the bill triples, and accuracy does not move.

The common thread in these problems: **none of them is a model capability problem. They are all system design problems.**

Over the past three years, model capability has leaped forward quarter by quarter, but the actual delivery quality of frontline teams has not kept pace. The reason is simple: models are probabilistic, they will lie, and they will forget—while the environment you run them in is often improvised, verbal, and guardrail-free. Put an uncertain component into an uncertain process and you get double uncertainty.

So the thesis of this book is one sentence: **design the Agent as a system; do not wield the model as a tool.**

That sentence expands into three actionable judgments:

1. **The model is the engine; the Agent is the whole car.** Engine power sets the ceiling, but the brakes, the transmission, and the fuel lines decide whether you can actually drive. Most projects fail on the latter.
2. **Anything that can be written as a spec, a config, or a test should never stay in a prompt.** Things left in prompts drift; things committed to version control get reviewed and regression-tested.
3. **The model is the uncertain part; the process must be the certain part.** This line returns in Part 6—it is the only judgment in the book that runs through all six parts.

## From Five Courses to One Book

This book is not newly written. It is the result of restructuring a course that ran 92 lectures.

That course evolved along a clear logic: first solve "how to build," then "dare to ship to production," then answer "what to install," then push on "why are they built this way," and finally fill in "the other half beyond text"—the multimodal production line.

| Original series | Lectures | Question answered | Part in this book |
|---|---|---|---|
| Part 1 Principles | 11 | What components make up an Agent | Part 1 Principles (Chapters 1–10) |
| Part 2 Production + Departments | 16 | How to make it safe for production and useful to departments | Part 2 Production (11–17) + Part 3 Deployment (18–21) |
| Part 3 Tool Survey | 38 | What is on the market and how to choose by layer | Part 4 Ecosystem & Tools (22–28) |
| Part 4 Source Anatomy | 14 | Why they are built this way and which part to borrow | Part 5 Source Anatomy (29–34) |
| Part 5 Diffusion & Pipelines | 13 | How models generate images and how to run them as a pipeline | Part 6 Multimodal (35–39) |

Going from slides to a book meant four things, not typesetting:

- **Short assertions expanded into arguments.** On a slide, "context is not a warehouse, it is a workbench" is a quotable line; the book must answer: why not a warehouse, what pieces the workbench is assembled from, how it is assembled each turn, and what happens when it is assembled wrong.
- **Lectures merged into chapters.** The 92 lectures carry a lot of same-layer content (the three lectures on security, compliance, and HITL are really three faces of one thing); merging them into one chapter is what gives readers structure.
- **Tools compressed into cards.** One lecture per tool is a reasonable course rhythm for 25 tools, but the book gives each tool 600–900 words in a uniform template so they can be compared side by side.
- **Evidence discipline preserved.** The most valuable thing in the course was not the conclusions but "how the conclusions were reached": source-code forensics, evidence grading, numbers with snapshot dates. That discipline carried into the book unchanged.

## How to Read This Book

Three ways to read it, by role:

**Product and engineering builders (recommended: read straight through).** Chapters 1–10 build the conceptual skeleton, Chapters 11–17 add production capabilities, Chapters 22–34 solve "what to choose, which part to borrow, how to build your own." Part 3 can be read later; Part 6 as needed.

**Engineering managers / architects.** Chapter 1 → Chapter 24 (the Five-Layer Coordinate System) → Chapter 29 (the eight decision points) → Chapter 33 (the selection matrix and rollout path) → Chapter 39 (compliance and cost). These five chapters form one decision chain, about two hours to read.

**Marketing / operations / risk control / data analysis.** Chapter 1 as the foundation, then go straight to the four chapters of Part 3 (each chapter ships one workflow design template), and refer back to Part 2's guardrail chapters when needed (Chapter 15 security and compliance, Chapter 16 routing).

One case runs through the whole book: **FinBot**, a financial risk-control assistant. Its requirements are modest—three tools (check balance, check transactions, search the rules library), multi-turn conversation, and a mandatory audit trail. Almost every chapter ends with a "FinBot in Practice" section that uses the same system to show, for that chapter's method, the concrete configuration after it lands and the before/after comparison. The purpose is not storytelling. It is that you can always answer one question: **which line of configuration does this chapter's method correspond to in my own system?**

## Three Conventions

**Evidence grading.** The whole book follows the discipline of Part 5: Grade A is source code and official documentation verbatim; Grade B is behavioral observation (marked "inferred"); Grade C is secondhand analysis (source named, numbers inside it not quoted). For closed-source products, we write only what was observed and never guess at the implementation.

**Numbers carry dates.** Every number that goes stale—star counts, parameter counts, latencies, VRAM usage—must carry a snapshot date. When you see `70,400 star (snapshot 2026-09)` in this book, it does not mean "now"; it means "then." This convention keeps the book usable half a year later: conclusions can be re-verified, numbers can be updated.

**Scope boundaries.** Where financial business is involved (Part 3, Chapter 39), we distinguish "explicit regulatory requirements" from "judgments pending confirmation." The latter are marked ⚠ and never pose as conclusions. Compliance is not a call this book can make for you, but it can help you ask the right questions.

---

While writing this book I kept returning to one judgment: **we are not using models; we are harnessing models through engineering.**

The former is calling. The latter is design. Calling can run on inspiration; design must rest on structure. The next 39 chapters are that structure.

![Figure 0-1 The knowledge map of the book](../../figures-en/fig-0-1.svg)
