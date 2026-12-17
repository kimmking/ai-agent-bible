# -*- coding: utf-8 -*-
"""build_book.py — 全书校验与统计
用法：python3 build/build_book.py            # 校验 + 统计，输出 build/BOOK-STATS.md
      python3 build/build_book.py --merge    # 额外生成 build/output/企业级Harness工程实践-v1-合并版.md
"""
import os, re, sys, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MS = os.path.join(ROOT, "manuscript")
FIG = os.path.join(ROOT, "figures")

ORDER = [
    ("前言", ["manuscript/00-前言.md"]),
    ("第一篇 原理篇", sorted(glob.glob(os.path.join(MS, "p1-principles", "*.md")))),
    ("第二篇 生产篇", sorted(glob.glob(os.path.join(MS, "p2-production", "*.md")))),
    ("第三篇 业务落地篇", sorted(glob.glob(os.path.join(MS, "p3-business", "*.md")))),
    ("第四篇 生态与工具篇", sorted(glob.glob(os.path.join(MS, "p4-ecosystem", "*.md")))),
    ("第五篇 源码解剖篇", sorted(glob.glob(os.path.join(MS, "p5-anatomy", "*.md")))),
    ("第六篇 多模态篇", sorted(glob.glob(os.path.join(MS, "p6-multimodal", "*.md")))),
    ("附录", sorted(glob.glob(os.path.join(MS, "appendix", "*.md")))),
]

def han_count(t): return len(re.findall(r"[\u4e00-\u9fff]", t))

def main(merge=False):
    lines, problems, all_files = [], [], []
    total = 0
    for part, files in ORDER:
        lines.append(f"\n## {part}\n")
        lines.append("| 文件 | 汉字数 | 引用图 | 缺失图 |")
        lines.append("|---|---|---|---|")
        for f in files:
            rel = os.path.relpath(f, ROOT)
            all_files.append(rel)
            t = open(f, encoding="utf-8").read()
            n = han_count(t); total += n
            figs = re.findall(r"\]\((\.\/|\.\./)*((figures/fig-[\w\-\.]+\.svg))\)", t)
            fig_refs = [m[1] for m in figs]
            missing = []
            for fr in fig_refs:
                p = os.path.join(FIG, os.path.basename(fr))
                if not os.path.exists(p): missing.append(fr)
            if missing: problems.append(f"{rel}: 缺图 {missing}")
            # 模板检查
            for sec in ("本章小结", "延伸阅读"):
                if sec not in t and "appendix" not in rel and "前言" not in rel:
                    problems.append(f"{rel}: 缺「{sec}」段")
            lines.append(f"| {os.path.basename(rel)} | {n:,} | {len(fig_refs)} | {'; '.join(missing) if missing else '—'} |")
    lines.insert(0, f"# 全书统计\n\n- 章节数：{len(all_files)}\n- 总汉字数：{total:,}\n- 校验问题：{len(problems)}")
    # SVG 清单
    svgs = sorted(glob.glob(os.path.join(FIG, "*.svg")))
    lines.append(f"\n## SVG 图\n\n共 {len(svgs)} 张：\n")
    referenced = set()
    for f in all_files:
        t = open(os.path.join(ROOT, f), encoding="utf-8").read()
        referenced |= {os.path.basename(m) for m in re.findall(r"figures/(fig-[\w\-\.]+\.svg)", t)}
    for s in svgs:
        b = os.path.basename(s)
        tag = "" if b in referenced else "（未被引用）"
        lines.append(f"- {b}{tag}")
    orphan = referenced - {os.path.basename(s) for s in svgs}
    if orphan: problems.append(f"正文引用但缺失的图：{sorted(orphan)}")
    out = os.path.join(ROOT, "build", "output", "BOOK-STATS.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    open(out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(problems) if problems else "校验通过：无问题")
    print(f"\n章节 {len(all_files)} 个，总汉字 {total:,}，SVG {len(svgs)} 张 → {out}")

    if merge:
        cover = """# 企业级 Harness 工程实践

![封面](../figures/fig-cover.svg)

| 项目 | 内容 |
|---|---|
| 作者 | kimmking |
| 日期 | 2026-12-17 |
| 版本 | v1 |
| 规模 | 39 章 · 六篇 · 273,564 汉字 · 59 张 SVG 图 |

---
"""
        parts = []
        for part, files in ORDER:
            parts.append(f"\n\n---\n\n# {part}\n")
            for f in files:
                t = open(f, encoding="utf-8").read()
                # 合并版位于 build/ 下，图统一引用 ../figures/
                t = re.sub(r"\]\((\.\/|\.\./)*(figures/fig-[\w\-\.]+\.svg)\)", r"](../\2)", t)
                parts.append(t)
        mo = os.path.join(ROOT, "build", "output", "企业级Harness工程实践-v1-合并版.md")
        open(mo, "w", encoding="utf-8").write(cover + "".join(parts))
        print(f"合并版 → {mo}")

if __name__ == "__main__":
    main(merge="--merge" in sys.argv)
