# -*- coding: utf-8 -*-
"""add_bookmarks.py — 给 Chrome 打印出的 PDF 加篇/章书签（就地更新）
用法：python3 build/add_bookmarks.py
"""
import os, re, subprocess
from pypdf import PdfReader, PdfWriter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PDF = os.path.join(ROOT, "build", "output", "企业级Harness工程实践-v1.pdf")
TMP = PDF + ".tmp"

text = subprocess.run(["pdftotext", "-layout", PDF, "-"], capture_output=True).stdout.decode("utf-8", "ignore")
pages = text.split("\f")
PARTS = {"第一篇 原理篇", "第二篇 生产篇", "第三篇 业务落地篇",
         "第四篇 生态与工具篇", "第五篇 源码解剖篇", "第六篇 多模态篇", "附录"}
entries, seen = [], set()
for pno, page in enumerate(pages):
    lines = [l.strip() for l in page.splitlines() if l.strip()][:3]
    for line in lines:
        if line in PARTS:
            level, title = 0, line
        elif re.match(r"^第\s*\d+\s*章\s", line):
            level, title = 1, re.sub(r"\s+", " ", line)
        elif re.match(r"^附录\s*[A-D]\b", line):
            level, title = 1, re.sub(r"\s+", " ", line)
        elif line == "前言":
            level, title = 0, "前言"
        elif line == "附录":
            level, title = 0, "附录"
        else:
            continue
        if title not in seen:
            seen.add(title)
            entries.append((level, title, pno))
        break

writer = PdfWriter(clone_from=PDF)
parent = None
for level, title, pno in entries:
    if level == 0:
        parent = writer.add_outline_item(title=title, page_number=pno)
    else:
        writer.add_outline_item(title=title, page_number=pno, parent=parent)
with open(TMP, "wb") as f:
    writer.write(f)
os.replace(TMP, PDF)
print("书签写入：顶层", sum(1 for e in entries if e[0] == 0),
      "/ 子项", sum(1 for e in entries if e[0] == 1))
for level, title, pno in entries[:6]:
    print(" ", "  " * level + f"{title} → P{pno+1}")
