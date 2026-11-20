<!-- translated from manuscript/appendix/B-工具速查卡.md on 2026-11-21 -->

# Appendix B Tool Cheat Sheet

> 30 tools / kernels + 2 method-layer entries (LoopX, Superpowers — not part of the five layers) + 2 framework additions (langchain / adk-python): a one-page master table of 32 rows in total. All star counts are the **2026-09 snapshot**: they reflect popularity at the time only, not quality or maintenance status (autogen, at roughly 60,000 stars with development stopped, is the most direct counterexample). Layer numbers correspond to the Five-Layer Coordinate System in Chapter 24; LoopX and Superpowers cross-cut L2 / L3 and belong to none of the five layers — see the "Method layer / control plane additions" section.
>
> **2026-11-20 recheck**: three repo homes changed (opencode → the anomalyco org; goose → the aaif-goose org, under the Linux Foundation's AAIF; DSH confirmed open source under MIT — this table previously mislabeled it closed-source), corrected in place; star counts still keep the 2026-09 figures, and the new snapshot is in Appendix D. The license column was backfilled per the forensics of Part 5 (Chapters 25–27); for `NOASSERTION` / `CC-BY-4.0` / unlabeled / undeclared entries, legal confirmation is mandatory before commercial use (gate 1 of the five adoption gates in Chapter 24).

## L2 execution-layer harnesses — solving "who does the work"

| Tool | Repo | License | Stars (2026-09) | One-line takeaway |
|---|---|---|---|---|
| opencode | anomalyco/opencode (formerly sst/opencode) | MIT | 203,642 | It does the work; the layer above it is what keeps it in check |
| claude-code | anthropics/claude-code | unlabeled | 143,988 | The strongest execution layer — and it still needs the layer above |
| codex | openai/codex | Apache-2.0 | 121,363 | The price of being lightweight is its capability boundary |
| goose | aaif-goose/goose (formerly block/goose; donated to the Linux Foundation's AAIF in 2026-04) | Apache-2.0 | 53,895 | Strong on extensibility; governance has to be bolted on |
| crush | charmbracelet/crush | NOASSERTION | 27,890 | A good experience does not equal governability |
| OpenHarness | research prototype | MIT | 15,635 | A research prototype and a production system are two different things |
| DeepSeek Harness | deepseek-ai/deepseek-harness (v0.1 developer preview, 2026-08-13) | MIT | 237,497 | The model is the soul, and the harness keeps it working; DSH even breaks the harness itself into plugins |
| Pi | earendil-works/pi | MIT | 109,720 | A kernel small enough to read in full, with enough seams to make modifying it cheap; no sandbox — you draw the boundary yourself |
| Muse Code | closed-source hosted | closed-source | — | The model and the harness are trained together; event logs make it safe to stop; the price of cheap is your data |

## L3 control plane / loop-orchestration layer — solving "what to do next, and when to stop"

| Tool | License | Stars (2026-09) | One-line takeaway |
|---|---|---|---|
| ruflo | MIT | 70,395 | More hands get the work done — and make it harder to manage |
| deepagents | MIT | 28,933 | The official default answer; what it saves is the cost of getting started |
| ralph | MIT | 21,702 | The loop in its minimal form: PRD + while |
| gastown | MIT | 17,923 | Divide the turf first; talk collaboration after |
| ralph-claude-code | MIT | 9,619 | Exit detection is harder than the loop itself |
| strands harness-sdk | Apache-2.0 | 7,149 | One hands you the parts; the other hands you the engine |
| ralphy | undeclared | 2,969 | The engine is swappable; the loop is the substance |
| continuous-claude | MIT | 1,380 | Let CI be the first gate |
| ralph-loop-agent | Apache-2.0 | 830 | Ecosystem binding decides how far it fits |

## L4 state & memory layer — solving "what to remember across runs"

| Tool | License | Stars (2026-09) | One-line takeaway |
|---|---|---|---|
| mem0 | Apache-2.0 | 64,674 | Adding memory does not mean swapping out the control plane |
| beads | MIT | 26,865 | Memory is a plugin, not the foundation |
| letta | Apache-2.0 | 24,614 | Being stateful is a capability — and an operations burden |

## L1 durable-execution base — solving "what happens when it goes down"

| Tool | License | Stars (2026-09) | One-line takeaway |
|---|---|---|---|
| temporal | MIT | 22,816 | For "never lose anything", use temporal; for "controllability", use LoopX |
| inngest | NOASSERTION (to be rechecked) | 5,805 | Durable execution does not have to be built in-house |
| restate | NOASSERTION (to be rechecked) | 4,375 | Fault tolerance is a base-layer capability, not a governance capability |

## L5 general orchestration frameworks — solving "how to assemble the agent"

| Tool | License | Stars (2026-09) | One-line takeaway |
|---|---|---|---|
| langgraph | MIT | 41,023 | Graphs solve structure; the control plane solves time |
| crewAI | MIT | 58,067 | Roles are an organizational metaphor, not a control mechanism |
| OpenHands | MIT | 86,132 | The platform solves "what it can do"; the control plane solves "whether you dare run it" |
| autogen | CC-BY-4.0 | 60,795 | A high star count does not mean still alive — check the last update date |
| langchain | to be rechecked | 145,612 | The widest abstraction layer, with the fullest ecosystem |
| adk-python | to be rechecked | 21,400 | The official agent development kit |

## Method layer / control plane additions — cross-cutting L2 / L3, not part of the five layers

> LoopX and Superpowers cross-cut L2 / L3 and belong to none of the five layers, so they are listed separately here; LoopX is the protagonist of Part 4 — see Chapter 23 for the full story.

| Tool | Repo | License | Stars (2026-09) | One-line takeaway |
|---|---|---|---|---|
| LoopX | huangruiteng/loopx | Apache-2.0 (from v0.4.8 on) | 5,583 | Governance / quotas / handoffs / recovery |
| Superpowers | obra/superpowers | MIT | 286,083 | The workflow every code-writing Agent needs (a mass-market commodity) |

## Rules of Use

1. **Pick the layer first, then the tool**: this table is grouped by layer precisely so that you first answer "which layer does my problem live in?"
2. **Stack across layers; within one layer, pick just one**: installing two L2 execution layers makes them fight; L2 + L3 is the standard combination.
3. **Stars are an entry point, not a conclusion**: check the last commit time, issue responsiveness, and the license — then look at the stars.
4. For the deep anatomy, see Part 5 (Chapters 29–34); for the composition matrix, see Chapter 28; for scenario-based selection, see Chapter 33.
