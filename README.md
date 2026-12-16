# 企业级 Harness 工程实践（ai-agent-bible）

把 agent-series 五个系列（Part 1–5，共 92 讲）重组成一本体系化的书。（主标题：企业级 Harness 工程实践；副标题：从原理、生产、工具到源码解剖与多模态产线）

## 状态

- [x] `design/00-全书结构设计.md` —— 整书结构设计（v1.0）
- [x] 正文生成（6 篇 39 章 + 前言 + 附录 A–D，约 27.4 万汉字 / 59 张正文 SVG，校验通过）
- [x] 2026-11-20 复审与修订：`design/03-复审报告与工具更新-2026-11-20.md`（旧评审 P0 存量核验 + 60+ 新发现清单 + 工具时效性联网核实与 13 个文件的修订：MCP 2026-07-28 规范、OpenCode v2.3.2 / anomalyco、goose→aaif-goose、DSH 开源 MIT、AutoGen 归档、SDXL 许可纠错、HunyuanVideo 地域限制、LTX-2.5 等）
- [x] 2026-11-21 修订轮执行（三轮路线图第 1+2 轮全部落地、第 3 轮核心项完成：36 章工具闭环 generate_risk_card + 六篇风险卡主线、18/19/21 FinBot 差异化、规范 v1.1、长段拆分；，详见 `design/03` 末尾「执行记录」）：57 处图路径修复（真实路径校验 0 坏点）、51 个代码块补语言标注、**附录 D FinBot 基线表（F1–F18，全书数字唯一真源）**、91 项内容修复（第 1 篇 29 / 第 2+3 篇 23 / 第 4 篇 16 / 第 5 篇 11 / 第 6 篇 12）、「抽卡率→可用率」术语统一、附录 A 反查表 / B 许可列 32 行 / C 术语补齐与八决策点修正；EN/JA 全量同步 + 附录重译
- 封面 v0.3：`figures/fig-cover.svg`（深空科技风 · 主标题「企业级 Harness 工程实践」· 作者 kimmking · 2026-12-17；旧版备份 `fig-cover-v0.1.svg.bak`）
- **中文版**：HTML `build/AI-Agent-原理与实践.html` · PDF `build/AI-Agent-原理与实践.pdf`（516 页 / 53 书签）· 目录 `build/menu.html` / `menu.pdf`（17 页 / 8 书签）· 合并版 + 统计 `build/BOOK-STATS.md`
- **英文版**：`manuscript-en/`（44 文件）+ `figures-en/`（60 SVG）→ `build/AI-Agent-Principles-and-Practice.en.html` · `.en.pdf`（648 页 / 8+51 书签）· 合并版 `-merged.en.md`（`python3 build/gen_book_multi.py --lang en [--pdf]` 可重建）
- **日文版**：`manuscript-ja/`（44 文件）+ `figures-ja/`（60 SVG）→ `build/AI-Agent-Principles-and-Practice.ja.html` · `.ja.pdf`（631 页 / 7+48 书签）· 合并版 `-merged.ja.md`（`python3 build/gen_book_multi.py --lang ja [--pdf]` 可重建）
- 翻译术语表：`build/translation-glossary-en.md` / `-ja.md`
- **全书内容结构图**：完整版 `build/map.html`（每章一张 h2/h3 结构图 + 全书总图 + 三条阅读路线）· 概括版 `build/map-brief.html`（一屏六篇 · 每章一句核心结论）· 生成器 `build/gen_map.py`（标题结构自动提取，重跑 `python3 build/gen_map.py`）

## 材料来源

`/Users/kimmking/git/kkai/agent-series/` —— Part1（11 讲·原理）/ Part2（16 讲·生产与部门）/ Part3（38 讲·工具巡礼）/ Part4（14 讲·源码解剖）/ Part5（13 讲·扩散与 ComfyUI）。

## 目录

见 `design/00-全书结构设计.md`（六篇 39 章 + 附录 A–D）。
