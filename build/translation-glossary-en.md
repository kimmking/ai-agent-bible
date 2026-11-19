# EN Translation Glossary & Rules（英文版统一口径，翻译前必读）

## 固定译名（全书一致，不得混用）

| 中文 | English |
|---|---|
| Agent / 智能体 | Agent（不译） |
| harness / 执行挽具 | harness |
| 循环 / 循环工程 | loop / Loop Engineering |
| 上下文工程 | Context Engineering |
| 提示词工程 | Prompt Engineering |
| 工具工程 | Tool Engineering |
| 记忆工程 | Memory Engineering |
| 图工程 | Graph Engineering |
| 评测（绝不用 assessment） | evaluation / evals |
| 评测工程 | Evaluation Engineering |
| 规格驱动 | Spec-Driven (Development) |
| 文档工程 | Documentation Engineering |
| 多 Agent 系统 | Multi-Agent Systems |
| 检索增强生成 | Retrieval-Augmented Generation (RAG) |
| 可观测性 | Observability |
| 沙箱 / 回滚 / 检查点 | sandbox / rollback / checkpoint |
| 链路 / 跨度 | trace / span |
| 门禁 | (quality) gate |
| 护栏 | guardrail |
| 留痕 | audit trail / traceability |
| 人在回路 | Human-in-the-Loop (HITL) |
| 升级人工 | escalate to a human |
| 灰度 | staged rollout / canary |
| 影子模式 | shadow mode |
| 前缀缓存 | prefix caching |
| 语义缓存 | semantic cache |
| 上下文窗口 | context window |
| 上下文预算 | context budget |
| 五层坐标系 | Five-Layer Coordinate System |
| L1 持久执行底座 | L1 durable-execution base |
| L2 执行层 | L2 execution layer |
| L3 控制平面 | L3 control plane |
| L4 状态与记忆层 | L4 state & memory layer |
| L5 通用编排框架 | L5 general orchestration frameworks |
| 八个决策点 | eight decision points |
| 扩展点五档 | five tiers of extension points |
| 最小内核 | minimal kernel |
| 源码解剖 | source anatomy |
| 横切三刀 | three cross-cuts |
| 快照 | snapshot |
| 证据分级（A/B/C 级） | evidence grading (Grade A/B/C) |
| 教学口径 | teaching figures（注明 pedagogical calibration） |
| 数字带日期 | every number carries its snapshot date |
| FinBot | FinBot（不译） |
| 风控 | risk control |
| 误杀率 | false-positive (false-block) rate |
| 升级率 | escalation rate |
| 多模态 / 扩散模型 | multimodal / diffusion model |
| 采样 / 去噪 | sampling / denoising |
| 潜空间 | latent space |
| 提示词遵循 | prompt adherence |
| 抽卡率 | reroll rate |
| 可用率 | usable rate |
| 门禁回灌 | gate verdicts feeding back into the loop |
| 图即程序 | graph-as-program |
| 「判断句先行」 | declarative-first style（保留风格，不必直译这四个字） |

## 专有名词保持原样
LoopX、Superpowers、ruflo、gastown、ralph、deepagents、strands、mem0、beads、letta、temporal、inngest、restate、langgraph、crewAI、OpenHands、autogen、opencode、claude-code、codex、goose、crush、DeepSeek Harness（DSH）、Pi、OpenHarness、Muse Code、WorkBuddy、ComfyUI、ControlNet、IPAdapter、LoRA、FLUX、SDXL、Wan、HunyuanVideo、LTX、MCP、A2A、Function Calling、OpenTelemetry (OTel)、Langfuse、LangSmith、Phoenix、Opik、promptfoo、spec-kit、SKILL.md、CLAUDE.md、AGENTS.md

## 风格与格式铁律
1. **结构 1:1**：标题层级、表格、有序/无序列表、blockquote（`>`）、代码块、分隔线，全部与原文一一对应，不得增删小节。
2. **代码块**：代码本体不动；注释翻译成英文；字符串里的教学值（模型名、数字）不动；`yaml/json/text` 语言标注保留。
3. **图片路径**：所有 `![...](../figures/fig-X-Y.svg)` 改为 `![...](../../figures-en/fig-X-Y.svg)`；alt 文本翻译。
4. **交叉引用**：`第 X 章` → `Chapter X`；`第 X.Y 节` → `Section X.Y`；`附录 X` → `Appendix X`；`第 X 篇` → `Part X`（书内引用按章号）。
5. **快照标注**：`（2026-11-11 快照）` → `(snapshot 2026-11-11)`；`⚠ 待确认` → `⚠ to be confirmed`。
6. **金额/单位**：保留数字与单位格式（`70,400 star`、`0.06 美元` → `$0.06`）。
7. **引号**：中文「」改为英文引号或加粗，保持原文强调意图；`——` 用 em dash `—`。
8. **语气**：判断句先行、反模式、可执行做法三件套的节奏要保住——短句有力，不写成软绵绵的长句。
9. **不增不减**：不新增内容、不删例外说明、不改数字。遇到原文疑似笔误，照实翻译，不修复（修复是中文稿的事）。
10. 文件头一行 HTML 注释 `<!-- translated from manuscript/... on 2026-11-20 -->`。
