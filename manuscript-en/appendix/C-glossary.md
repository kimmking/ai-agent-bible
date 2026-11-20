<!-- translated from manuscript/appendix/C-术语表.md on 2026-11-21 -->

# Appendix C Glossary

> Unified terms and one-line definitions for the whole book, grouped by topic. Consistent with §6 of the writing style guide.

## Basic Concepts

| 中文术语 | English | Definition |
|---|---|---|
| Agent | Agent | A system whose control flow is left to the model's output: model + loop + tool surface + state |
| 挽具 | Harness | The full set of execution and governance structures wrapped around a model: loop, tool surface, permissions, guardrails, audit trail |
| Agent 循环 | Agent Loop | A four-beat iteration — perceive → reason → act → observe — plus an explicit exit |
| ReAct | ReAct | The minimal loop shape of reasoning and alternating action |
| Plan-Execute | Plan-Execute | A loop shape that produces a plan first, then executes it step by step |
| Reflexion | Reflexion | A loop shape with self-reflection and correction |
| Tick | Tick | One unit of progress in the loop (the five-step tick in Chapter 23 is the minimal work beat) |

## Contracts and Specs

| 中文术语 | English | Definition |
|---|---|---|
| SDD | SDD (Spec-Driven Development) | Spec-Driven Development: write a testable spec first, then implement |
| 任务契约 | Task Contract | A decidable predicate for what counts as done |
| 能力契约 | Capability Contract | What can be called, and how: tool signatures + parameter schemas + error semantics |
| 行为契约 | Behavior Contract | What must not be done: permission policy + sandbox + approvals |
| 文档工程 | Documentation Engineering | The design and maintenance of Agent-facing project docs such as AGENTS.md / CLAUDE.md |
| Docs as Code | Docs as Code | The practice of keeping docs in version control, validating them in CI, and reviewing them with the code |

## Context and Memory

| 中文术语 | English | Definition |
|---|---|---|
| 上下文工程 | Context Engineering | The engineering of deciding which tokens the model can see at every step of the loop |
| 写时上下文 | Context Writing | Writing state into the scratchpad in structured form for later turns to read |
| 读时上下文 | Context Retrieval | Retrieving from external sources on demand and injecting it into the window |
| 压缩 | Compaction | Summarizing a long history or truncating it with a sliding window to hold the budget |
| Scratchpad | Scratchpad | The Agent's working draft area: structured storage for intermediate state |
| 上下文污染 | Context Pollution | A wrong, unverified observation enters the window and cascades, misleading later turns |
| 语义记忆 / 情景记忆 / 程序记忆 | Semantic / Episodic / Procedural Memory | The three kinds of long-term memory: facts / experiences / skills |

## Tools and Multi-Agent

| 中文术语 | English | Definition |
|---|---|---|
| 工具面 | Tool Surface | Every tool the Agent can call, plus their contracts — that is, the capability boundary |
| 动作分级 | Action Tiering | A three-tier permission classification: read-only / write / dangerous |
| HITL | Human-in-the-Loop (HITL) | Human-in-the-Loop: a governance mechanism built on three actions — escalate to a human, take over, hand off |
| 主管-工人 | Supervisor-Worker | A task-decomposition topology of one supervisor and many workers |
| 可验证交接 | Verifiable Handoff | A contract that accompanies a task handoff between agents, carrying decidable completion criteria |

## Productionization

| 中文术语 | English | Definition |
|---|---|---|
| Trace / Span | Trace / Span | Trace = trace; Span = span |
| 评测 | Evaluation (Eval) | The measurement discipline that turns "I think" into "the data shows": golden sets, scorers, gates (Chapter 10) |
| 沙箱 | Sandbox | An isolated execution environment that limits how far Agent actions can reach; the closer the boundary sits to the kernel, the more it actually blocks |
| 回滚 | Rollback | Falling back to the last stable version when a change or release misses the bar; the canary's automatic-rollback threshold is its automated form |
| 检查点 | Checkpoint | A persistence mechanism that flushes task state to disk at the end of every beat and resumes from the last completed step after an interruption (Chapters 13, 26) |
| 影子模式 | Shadow Mode | An evaluation method where the new version runs in parallel without affecting users |
| 灰度 | Canary | A release method: admit a small slice of traffic, with an automatic-rollback threshold |
| 语义缓存 | Semantic Cache | A cache that hits on historical answers by semantic similarity |
| Prompt Cache | Prompt Cache | Model-side KV-cache reuse for stable prefixes |
| 提示注入 | Prompt Injection | An attack that uses content to make the Agent execute data as instructions |
| PII 治理 | PII Governance | Minimizing the collection of personally identifiable information, masking it, and grading it |
| 路由 | Routing | A gate that splits requests to different models by intent / difficulty |
| 测试时计算 | Test-Time Compute | The mechanism by which reasoning models trade more inference steps for quality |

## Protocols and Retrieval

| 中文术语 | English | Definition |
|---|---|---|
| MCP | Model Context Protocol (MCP) | The standardized access protocol for the three primitives: tools / resources / prompts |
| A2A | A2A | The agent-to-agent collaboration protocol direction |
| Function Calling | Function Calling | The native mechanism by which the model emits structured tool calls |
| 混合检索 | Hybrid Retrieval | Vector retrieval combined with keyword (BM25) retrieval |
| 重排 | Rerank | Fine-ranking first-pass retrieval results to improve top-k quality |
| GraphRAG | GraphRAG | Retrieval augmentation that organizes knowledge in a graph structure first |
| 黄金集 | Golden Set | A fixed, labeled eval question set |
| LLM-as-Judge | LLM-as-Judge | An evaluation method that uses a model to score outputs |
| 回归门禁 | Regression Gate | The mechanism that blocks merge / release when evals miss the bar |

## Tool Ecosystem (Parts 4 and 5)

| 中文术语 | English | Definition |
|---|---|---|
| 控制平面 | Control Plane | The governance layer that decides "what to do next, when to stop, and how much to spend" |
| 五层坐标系 | Five-Layer Coordinate System | L1 durable-execution base / L2 execution layer / L3 control plane / L4 state & memory / L5 general orchestration frameworks |
| 持久执行 | Durable Execution | Execution-base semantics with state externalized and failures replayable |
| Capability 契约 | Capability Contract | A declared authorization boundary for a capability (in the LoopX context) |
| 租约 | Lease | The exclusive credential claimed when picking up a task; prevents multi-instance collisions |
| 八决策点 | Eight Decision Points | The eight dimensions for comparing harness defaults: tool surface / editing primitives / permission boundary / context strategy / state & recovery / extension mechanism / observability / distribution & trust (Chapter 29) |
| 三层防御 | Three-Layer Defense (Codex) | Three independent gates: approval → static rules → OS sandbox |
| Hook | Hook | The extension mechanism that attaches user code to harness lifecycle events |
| 拦得住 vs 留得下 | Blockable vs. Traceable | Two security semantics: kernel-level boundaries that block behavior vs. application-level auditing that leaves evidence |
| 侧效应 | Side Effect | The real-world impact an action produces outside the Agent process (DB writes, notifications, money payouts); on resume, mark it done instead of replaying it (Chapter 13) |
| 侧效应可撤销 | Revocable Side Effects | Extension-management semantics (DSH): revocable as soon as registered, rolled back on uninstall |
| 五档可编程性 | Five Tiers of Programmability | The extension ladder: configuration → skill → hook → plugin → fork |
| policies 反向优先级 | policies reverse priority | OpenCode's organizational hard constraint: the broader a config's scope in the chain, the later it is evaluated and the higher its priority — lower levels can never override higher ones (Chapter 34) |
| 口径税 | Terminology Tax | The hidden cost of reference material going stale under fast version iteration; you pay it by pinning versions, running a minimal verification, and recording the differences (Chapter 34) |

## Multimodal (Part 6)

| 中文术语 | English | Definition |
|---|---|---|
| 扩散模型 | Diffusion Model | A model paradigm that generates images by iteratively denoising from noise |
| CFG | Classifier-Free Guidance (CFG) | Guidance strength that amplifies the gap between conditional and unconditional predictions to strengthen prompt adherence |
| 求解器 / 调度器 | Solver / Scheduler | The numerical method for denoising / the noise-step schedule; the two are independent |
| DiT / MMDiT | DiT / MMDiT | The diffusion Transformer backbone and its multimodal variants |
| Flow Matching | Flow Matching | The next-generation generative paradigm trained by flow matching |
| ComfyUI | ComfyUI | The graph-as-program visual production tool: nodes are pure functions, edges are tensors |
| LoRA | LoRA | Low-rank adaptation fine-tuning: locking in a character / brand / style with a small sample |
| Inpaint / Outpaint | Inpaint / Outpaint | Redrawing a region in place / extending the image outward |
| 抽卡率 | Reroll Rate | The colloquial name for the usable share of generated results; it can be written into an SLO |
| 质量门禁 | Quality Gate | Reroll rate / Elo / OCR — miss the bar on any of the three metric tiers and the asset does not enter the library |

## Multimodal Production-Line Supplementary Terms (Part 6)

| 中文术语 | English | Definition |
|---|---|---|
| DDIM | DDIM | A deterministic sampler: no noise is re-added; the same seed gives reproducible, invertible output |
| DPM-Solver / UniPC | DPM-Solver / UniPC | High-order ODE solver / unified predictor-corrector: compresses the step count to 10–25 and stays stable at low step counts |
| 蒸馏采样 | Distilled Sampling (LCM / Turbo / Lightning) | Train a student on the teacher's multi-step trajectory to reach the endpoint in one or two steps: you buy time, and the price is a narrower quality ceiling |
| VAE 与潜空间 | VAE and Latent Space | The variational autoencoder compresses pixels into an 8× latent space: sampling runs entirely in latent space, with a single decode at the end |
| LDM | LDM (Latent Diffusion Model) | Latent diffusion model: diffusion not on pixels but on the latents after VAE compression |
| 3D VAE | 3D VAE | A VAE in video models that compresses space and time together; temporal downsampling brings the 4n+1 / 8n+1 frame-count constraint |
| LATENT | LATENT (ComfyUI data type) | ComfyUI's primary data type: pixels never materialize before VAE Decode — every edit happens in latent space |
| ModelPatcher | ModelPatcher | ComfyUI's non-destructive model-patching mechanism: multiple LoRAs take effect as stacked patches, without touching the weight files themselves |
| IS_CHANGED | IS_CHANGED | A node's declaration that "an external resource has changed", forcing itself and everything downstream dirty: it plugs the blind spot that input fingerprints cannot see |
| offload / blocks_to_swap | offload / blocks_to_swap | Swapping some weight blocks between VRAM and system memory: saves VRAM, at the cost of a swap on every step and multiplied wall time |
| Elo | Elo | Converts accumulated pairwise win rates into a score comparable across time; used for model / LoRA version A/B |
| FID | FID | The distance between generated and real distributions: a distribution check-up for swapping backbones, unrelated to any single image's usability |
| CLIP score | CLIP score | An image-text similarity score: a coarse screen for prompt adherence, fooled by "painting the prompt words into the image" |
| 修正流 | Rectified Flow | A few-step generation path usually mentioned alongside Flow Matching; negative prompts are not guaranteed to work on it |
| ControlNet | ControlNet | A hard constraint that nails composition with conditions like edges / depth: determinism up, expressiveness down; too much weight crushes the prompt |
| IPAdapter | IPAdapter | An adapter that injects style / identity from a reference image: fill in angles for the same subject, match colors against a color card — color drift needs human review |
| 五段式提示词 | Five-Segment Prompt | A structured way of writing prompts: split one sentence into a five-segment parameter table — review shifts from "I think" to line-by-line pass/fail |
| 触发词 | Trigger Word | The unique dedicated token string used to tag a LoRA, in charge of binding identity; a common word would hijack every prompt containing it |
| seed 复现 | Seed Reproducibility | Fixing the seed fixes the sampling start point: output is reproducible — the credential for eval comparisons and editing chains |
| denoise | denoise | The resampling strength for inpainting: low values only touch up details, high values nearly regenerate the region; usually start at 0.3–0.4 |
| 文本编码器 | Text Encoder | The fourth member of the four-piece set: it caps prompt adherence and is a standing line in the VRAM bill; swapping the encoder is swapping the model |
| MoE 双专家 | MoE Dual Experts | Two experts dividing work by noise level (high noise sets structure and motion / low noise sets detail and texture); total parameters and activated parameters are separated |
| 可用率 / 重试系数 | Usable Rate / Retry Factor | Usable rate = usable images ÷ total images, written into the SLO; retry factor = 1 ÷ usable rate, fed into the per-image cost formula |
| 题集 | Prompt Suite | A fixed, versioned set of evaluation prompts: changing the suite is changing the ruler — all historical data is void |
| 四类资产 | Four Asset Classes | The four classes of library assets — models / LoRAs, workflows, artifacts, prompt suites / eval records: entering the library means passing the bar |

## Case Study and Conventions

| 中文术语 | English | Definition |
|---|---|---|
| FinBot | FinBot | The running case study of the whole book: a finance risk-control assistant with 3 read-only tools |
| 证据分级 A / B / C | Evidence Grading (Grade A/B/C) | Direct evidence / behavioral observation (marked as inference) / second-hand analysis (with source) |
| 快照日期 | Snapshot Date | The measurement point for every number that can go stale; mandatory annotation in the body text |
| 教学口径 | Teaching Figures | Example data invented for teaching with plausible parameters; explicitly flagged in the body text |
