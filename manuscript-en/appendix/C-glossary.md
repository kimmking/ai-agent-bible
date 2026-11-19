<!-- translated from manuscript/appendix/C-术语表.md on 2026-11-20 -->

# Appendix C Glossary

> Unified terms and one-line definitions used throughout the book, grouped by topic. Consistent with §6 of the writing style guide.

## Basic Concepts

| 中文术语 | English | Definition |
|---|---|---|
| Agent | Agent | A system whose control flow is decided by the model's own output: model + loop + tool surface + state |
| 挽具 | Harness | The full set of execution and governance structures wrapped around a model: loop, tool surface, permissions, guardrails, audit trail |
| Agent 循环 | Agent Loop | A four-beat iteration — perceive → reason → act → observe — plus an explicit exit |
| ReAct | ReAct | The minimal loop shape of alternating reasoning and action |
| Plan-Execute | Plan-Execute | A loop shape that produces a plan first, then executes it step by step |
| Reflexion | Reflexion | A loop shape with self-reflection and correction |
| Tick | Tick | One unit of progress in the loop (the five-step tick in Chapter 23 is the minimal work beat) |

## Contracts and Specs

| 中文术语 | English | Definition |
|---|---|---|
| SDD | SDD (Spec-Driven Development) | Spec-Driven Development: write a testable spec first, then implement |
| 任务契约 | Task Contract | A decidable predicate for what counts as done |
| 能力契约 | Capability Contract | What can be called and how: tool signatures + parameter schemas + error semantics |
| 行为契约 | Behavior Contract | What must not be done: permission policy + sandbox + approvals |
| 文档工程 | Documentation Engineering | The design and maintenance of agent-facing project docs such as AGENTS.md / CLAUDE.md |
| Docs as Code | Docs as Code | The practice of keeping docs in version control, validating them in CI, and reviewing them with the code |

## Context and Memory

| 中文术语 | English | Definition |
|---|---|---|
| 上下文工程 | Context Engineering | The engineering of deciding which tokens the model can see at each step of the loop |
| 写时上下文 | Context Writing | Writing state into the scratchpad in structured form for later turns to read |
| 读时上下文 | Context Retrieval | Retrieving from external sources on demand and injecting it into the window |
| 压缩 | Compaction | Summarizing a long history or truncating it with a sliding window to hold the budget |
| Scratchpad | Scratchpad | The agent's working draft area: structured storage for intermediate state |
| 上下文污染 | Context Pollution | An unverified, wrong observation enters the window and cascades to mislead later turns |
| 语义记忆 / 情景记忆 / 程序记忆 | Semantic / Episodic / Procedural Memory | The three kinds of long-term memory: facts / experiences / skills |

## Tools and Multi-Agent

| 中文术语 | English | Definition |
|---|---|---|
| 工具面 | Tool Surface | Every tool the agent can call, plus their contracts — that is, the capability boundary |
| 动作分级 | Action Tiering | A three-tier permission classification: read-only / write / dangerous |
| HITL | Human-in-the-Loop (HITL) | Human-in-the-Loop: the governance mechanism built on three actions — escalate, take over, hand off |
| 主管-工人 | Supervisor-Worker | A task-decomposition topology of one supervisor and many workers |
| 可验证交接 | Verifiable Handoff | A contract that accompanies a task handoff between agents, carrying decidable completion criteria |

## Productionization

| 中文术语 | English | Definition |
|---|---|---|
| Trace / Span | Trace / Span | End-to-end tracing and its hierarchical units |
| 影子模式 | Shadow Mode | An evaluation method in which the new version runs in parallel without affecting users |
| 灰度 | Canary | A release method: admit a small slice of traffic, with an automatic-rollback threshold |
| 语义缓存 | Semantic Cache | A cache that hits on historical answers by semantic similarity |
| Prompt Cache | Prompt Cache | Model-side reuse of the KV cache for stable prefixes |
| 提示注入 | Prompt Injection | An attack that uses content to make the agent execute data as instructions |
| PII 治理 | PII Governance | Minimizing collection, masking, and grading of personally identifiable information |
| 路由 | Routing | Gating that routes requests to different models by intent / difficulty |
| 测试时计算 | Test-Time Compute | The mechanism by which reasoning models trade more inference steps for quality |

## Protocols and Retrieval

| 中文术语 | English | Definition |
|---|---|---|
| MCP | Model Context Protocol (MCP) | The standardized access protocol for three primitives: tools / resources / prompts |
| A2A | A2A | The agent-to-agent collaboration protocol direction |
| Function Calling | Function Calling | The native mechanism by which the model emits structured tool calls |
| 混合检索 | Hybrid Retrieval | Vector retrieval combined with keyword (BM25) retrieval |
| 重排 | Rerank | Re-ranking first-pass retrieval results to improve top-k quality |
| GraphRAG | GraphRAG | Retrieval augmentation that organizes knowledge in graph structure first |
| 黄金集 | Golden Set | A fixed, labeled evaluation question set |
| LLM-as-Judge | LLM-as-Judge | An evaluation method that uses a model to score outputs |
| 回归门禁 | Regression Gate | The mechanism that blocks merge / release when evals miss the bar |

## Tool Ecosystem (Parts 4 and 5)

| 中文术语 | English | Definition |
|---|---|---|
| 控制平面 | Control Plane | The governance layer that decides "what to do next, when to stop, and how much to spend" |
| 五层坐标系 | Five-Layer Coordinate System | L1 durable-execution base / L2 execution layer / L3 control plane / L4 state & memory / L5 general frameworks |
| 持久执行 | Durable Execution | Execution-base semantics with state externalized and failures replayable |
| Capability 契约 | Capability Contract | A declared authorization boundary for a capability (in the LoopX context) |
| 租约 | Lease | The exclusive credential claimed when taking a task; prevents multi-instance collisions |
| 八决策点 | Eight Decision Points | Kernel openness / permissions / sandbox / context / extensibility / persistence / multi-agent / governance surface |
| 三层防御 | Three-Layer Defense (Codex) | Three independent gates: approval → static rules → OS sandbox |
| Hook | Hook | The extension mechanism that attaches user code to harness lifecycle events |
| 拦得住 vs 留得下 | Blockable vs. Traceable | Two security semantics: kernel-level boundaries that block behavior, vs. application-level auditing that leaves evidence |
| 侧效应可撤销 | Revocable Side Effects | Extension-management semantics (DSH): revocable as soon as registered, rolled back on uninstall |
| 五档可编程性 | Five Tiers of Programmability | The extension ladder: configuration → skill → hook → plugin → fork |

## Multimodal (Part 6)

| 中文术语 | English | Definition |
|---|---|---|
| 扩散模型 | Diffusion Model | A model paradigm that generates images by iteratively denoising from noise |
| CFG | Classifier-Free Guidance (CFG) | Guidance that amplifies the gap between conditional and unconditional predictions to strengthen prompt adherence |
| 求解器 / 调度器 | Solver / Scheduler | The numerical method for denoising / the noise-step schedule; the two are independent |
| DiT / MMDiT | DiT / MMDiT | The diffusion Transformer backbone and its multimodal variants |
| Flow Matching | Flow Matching | The next-generation generative paradigm trained by flow matching |
| ComfyUI | ComfyUI | The graph-as-program visual production tool: nodes are pure functions, edges are tensors |
| LoRA | LoRA | Low-rank adaptation fine-tuning: locking in a character / brand / style with a small sample |
| Inpaint / Outpaint | Inpaint / Outpaint | Redrawing a region in place / extending the image outward |
| 抽卡率 | Reroll Rate | The colloquial name for the usable rate of generated results; it can be written into an SLO |
| 质量门禁 | Quality Gate | Reroll rate / Elo / OCR — miss the bar on any of the three tiers and the asset does not enter the library |

## Case Study and Conventions

| 中文术语 | English | Definition |
|---|---|---|
| FinBot | FinBot | The running case study of the whole book: a finance risk-control assistant with 3 read-only tools |
| 证据分级 A / B / C | Evidence Grading (Grade A/B/C) | Direct evidence / behavioral observation (marked as inference) / second-hand analysis (with source) |
| 快照日期 | Snapshot Date | The measurement point for every number that can go stale; mandatory annotation in the body text |
| 教学口径 | Teaching Figures | Example data invented for teaching with plausible parameters; explicitly flagged in the body text |
