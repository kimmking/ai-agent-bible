# AI Agent 原理与实践（ai-agent-bible）

把 agent-series 五个系列（Part 1–5，共 92 讲）重组成一本体系化的书。

## 状态

- [x] `design/00-全书结构设计.md` —— 整书结构设计（v1.0）
- [x] 正文生成（6 篇 39 章 + 前言 + 附录 A–D，约 27.4 万汉字 / 59 张正文 SVG，校验通过）
- [x] 2026-11-20 复审与修订：`design/03-复审报告与工具更新-2026-11-20.md`（旧评审 P0 存量核验 + 60+ 新发现清单 + 工具时效性联网核实与 13 个文件的修订：MCP 2026-07-28 规范、OpenCode v2.3.2 / anomalyco、goose→aaif-goose、DSH 开源 MIT、AutoGen 归档、SDXL 许可纠错、HunyuanVideo 地域限制、LTX-2.5 等）
- 封面 v0.2：`figures/fig-cover.svg`（深空科技风 · 作者 kimmking · 2026-11-20；旧版备份 `fig-cover-v0.1.svg.bak`）
- **中文版**：HTML `build/AI-Agent-原理与实践.html` · PDF `build/AI-Agent-原理与实践.pdf`（503 页 / 51 书签）· 目录 `build/menu.html` / `menu.pdf`（17 页 / 8 书签）· 合并版 + 统计 `build/BOOK-STATS.md`
- **英文版**：`manuscript-en/`（44 文件）+ `figures-en/`（60 SVG）→ `build/AI-Agent-Principles-and-Practice.en.html` · `.en.pdf`（629 页 / 57 书签）· 合并版 `-merged.en.md`（`python3 build/gen_book_multi.py --lang en [--pdf]` 可重建）
- **日文版**：`manuscript-ja/`（44 文件）+ `figures-ja/`（60 SVG）→ `build/AI-Agent-Principles-and-Practice.ja.html` · `.ja.pdf`（`python3 build/gen_book_multi.py --lang ja [--pdf]` 可重建）
- 翻译术语表：`build/translation-glossary-en.md` / `-ja.md`

## 材料来源

`/Users/kimmking/git/kkai/agent-series/` —— Part1（11 讲·原理）/ Part2（16 讲·生产与部门）/ Part3（38 讲·工具巡礼）/ Part4（14 讲·源码解剖）/ Part5（13 讲·扩散与 ComfyUI）。

## 目录

见 `design/00-全书结构设计.md`（六篇 39 章 + 附录 A–D）。
