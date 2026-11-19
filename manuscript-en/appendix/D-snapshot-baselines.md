<!-- translated from manuscript/appendix/D-快照基线.md on 2026-11-20 -->

# Appendix D References and Snapshot Baselines

> The measurement baselines for every number in the book that can go stale. Every snapshot date attached to a number in the body text corresponds to a row in this table.

## Data Baselines

| Baseline | Snapshot date | Coverage | Chapters using it |
|---|---|---|---|
| Stars and repo activity | 2026-09 | Star counts and maintenance status for all 28 tools / kernels in Part 3 | Chapters 24–28, Appendix B |
| Source and configuration forensics | 2026-11-11 | Kernel behavior, permission-check order, and configuration keys of the five harnesses | Chapters 29–34 |
| Model and hardware baseline | 2026-11-11 | Vision-model baseline table (SDXL / FLUX / Wan, etc.), VRAM figures for the 4090 / 5090 | Chapters 35–39 |
| Compliance calibration | 2026-11-11 | The 10 compliance rules for finance image generation (4 confirmed / 6 ⚠ to be confirmed) | Chapter 39 |
| Teaching figures | N/A | The before/after comparison numbers around FinBot (e.g., the 38k peak context window, the 41% token reduction, the 1,842 calls) are invented for teaching — plausible in parameters but not measured | The whole book |
| Tool freshness recheck | 2026-11-20 | See the "2026-11-20 recheck log" below | Chapters 16–17, 23, 27–28, 33–34, 35, 39, Appendix B |

## 2026-11-20 Recheck Log (verified online, snapshot)

| Item | Value in the manuscript baseline | Rechecked value (2026-11-20) | Evidence grade |
|---|---|---|---|
| MCP protocol spec | Chapter 17 cites the spec without a version | The current latest is the **2026-07-28 version** (the largest revision since release: a stateless, cacheable, routable web-scale architecture; enterprise-ready; TS/Python/Go/C# SDKs in sync), previous version 2025-06-18 | Grade A · official blog and spec site |
| A2A protocol | 17:23 cites no version | **v1.0 released**; donated to Linux Foundation stewardship in 2025-06 | Grade A |
| OpenCode | v2.2.7 (2026-11-12) · anomalyco | The latest is **v2.3.2 (2026-11-18)**, with prompt-caching improvements for GPT-6.2; the manuscript's v2.2.7 snapshot remains valid | Grade A · official changelog |
| goose | block/goose (old table in Appendix B) | The repo has moved to **aaif-goose/goose** (2026-04-07); the AAIF foundation was established 2025-12-09 (goose / MCP / AGENTS.md as founding projects); the latest is **v1.57.0 (2026-10-28)** | Grade A |
| DeepSeek Harness | Appendix B previously mislabeled it "closed-source hosted" | **Open source · MIT · v0.1 developer preview (2026-08-13)**, consistent with Chapters 29/30; Appendix B has been corrected | Grade A |
| AutoGen | 27:103 "development has stopped" (no grade) | **Archived (official wording)**: entered maintenance mode in 2025-10; officially points to Microsoft Agent Framework (GA 1.0 in 2026-04) and provides a migration guide | Grade A |
| Superpowers | v6.3.0 / 15 skills (2026-09-21) | The latest is **v7.0.2 (2026-11-03)**; already in the official Claude plugin marketplace (2026-01-15). ⚠ star count in doubt: manuscript 286,083 (measured 09-21) vs. a third-party 2026-11 figure of ~107,000 — **to be rechecked** | Grade A (version) + to be rechecked (stars) |
| LoopX | 5,583 (measured 2026-09-04) | On GitHub Trending 2026-11-07, **5.9k–6.7k stars (2026-11 figures)**; the latest tag is to be rechecked | Grade B · trending observation |
| ComfyUI | Chapter 36 source forensics 2026-11-11, no version number | **v0.44.1 (2026-11-06)**; partner nodes newly add Seedance 2.5 Flash and Meta Muse (Wonder / Spark 1.3 / Ember) — consistent with the Muse Spark 1.3 figures in Chapter 36 | Grade A |
| Claude Code | 143,988 stars (2026-09-03) | Still shipping at a high cadence: **v2.1.325 (2026-11-13)**; 66 releases in months 8–10; Opus 4.8 integrated | Grade A |
| Codex | 121,363 stars (2026-09-04) | Still iterating (v0.163+; SKILL supported since 2026-01; parallel task management and security scanning enhanced) | Grade A |
| Frontier model tiers | Chapter 16 uses teaching tier names | Real-world reference (2026-11): Claude Fable 5.2, GPT-6.1 Sol / GPT-6 Astra, Opus 5.5, Gemini 4 Carbon (2026-11-09), Kimi K3 (open weights) | Grade B · leaderboard figures |

## To-Recheck List (entry point for the next maintenance round)

1. The Superpowers star count (two conflicting figures: 286,083 vs. ~107,000);
2. The latest LoopX version tag;
3. ruflo stars (manuscript 70,395 / 2026-09 vs. a third-party ~82k / 2026-11 figure);
4. The number of assistants spec-kit supports (02:169 "more than 30");
5. The licenses of inngest / restate (manuscript: NOASSERTION);
6. LangGraph: 1.0 is LTS (supported through 2026-12), 1.2.x is the current line — when citing it in Chapter 27 of Part 4, carry this calibration.

## Forensics and Citation Discipline

1. **Grade A evidence**: source code, official configuration, protocol documents verbatim. When citing in the body, give the file path or the configuration key; do not paraphrase key semantics.
2. **Grade B evidence**: behavioral observation (directory trees, runtime behavior). The body text must carry the word "inferred".
3. **Grade C evidence**: second-hand analysis. Name the material in the body; do not quote its numbers.
4. **Closed-source products** (WorkBuddy, Muse Code, etc.): write only "what was observed"; never guess at the implementation.
5. **Quarterly recheck**: all baselines in Parts 5 and 6 should be re-forensicked every quarter; numbers in the body cite the baseline only — no ad-hoc updates.

## Primary Reference Materials

- The five-part agent-series course (Part 1–5, 92 lectures in total): the parent material of this book — see the mapping table in Appendix A
- Official repositories and docs of each tool: the MCP protocol spec, the official READMEs of temporal / langgraph / mem0 and others (the current version is authoritative)
- Official docs of Codex / Claude Agent SDK / OpenCode: Grade A sources on permission and extension mechanisms
- ComfyUI official documentation and the workflow JSON spec

> Note: this book does not provide a list of external links — links rot; a material name plus a snapshot date is enough to locate it. For concrete commands and configuration, defer to each product's current-version documentation.
