# -*- coding: utf-8 -*-
"""gen_book_multi.py — 多语言全书构建（EN / JA）
输出：
  build/output/Enterprise-Harness-Engineering-in-Practice-v1.html / エンタープライズHarnessエンジニアリング実践-v1.html   （单文件 HTML，图内嵌 base64）
  build/output/Enterprise-Harness-Engineering-in-Practice-v1.pdf  / エンタープライズHarnessエンジニアリング実践-v1.pdf    （Chrome 打印 + 书签）
  build/output/{en,ja} merged md                        （合并版 + 统计）
用法：
  python3 build/gen_book_multi.py --lang en [--pdf]
  python3 build/gen_book_multi.py --lang ja [--pdf]
"""
import os, re, html, base64, glob, argparse, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from gen_html import CSS, JS  # 复用中文版样式与交互脚本
import markdown

LANGS = {
    "en": {
        "ms": "manuscript-en", "fig": "figures-en",
        "title": "Enterprise Harness Engineering in Practice",
        "html_out": "build/output/Enterprise-Harness-Engineering-in-Practice-v1.html",
        "pdf_out": "build/output/Enterprise-Harness-Engineering-in-Practice-v1.pdf",
        "merged_out": "build/output/Enterprise-Harness-Engineering-in-Practice-v1-merged.en.md",
        "lang_attr": "en",
        "body_font": 'Georgia,"Times New Roman",serif',
        "ui_font": '-apple-system,"Helvetica Neue",Arial,sans-serif',
        "parts": [
            ("Preface", ["00-preface.md"]),
            ("Part I Principles", ["p1-principles"]),
            ("Part II Production", ["p2-production"]),
            ("Part III Business Adoption", ["p3-business"]),
            ("Part IV Ecosystem & Tools", ["p4-ecosystem"]),
            ("Part V Source Anatomy", ["p5-anatomy"]),
            ("Part VI Multimodal", ["p6-multimodal"]),
            ("Appendices", ["appendix"]),
        ],
        "bm_part_prefix": (),  # parts 用整名匹配
        "bm_chapter_re": r"^Chapter\s+\d+",
        "bm_appendix_re": r"^Appendix\s+[A-D]\b",
    },
    "ja": {
        "ms": "manuscript-ja", "fig": "figures-ja",
        "title": "エンタープライズ Harness エンジニアリング実践",
        "html_out": "build/output/エンタープライズHarnessエンジニアリング実践-v1.html",
        "pdf_out": "build/output/エンタープライズHarnessエンジニアリング実践-v1.pdf",
        "merged_out": "build/output/エンタープライズHarnessエンジニアリング実践-v1-merged.ja.md",
        "lang_attr": "ja",
        "body_font": '"Hiragino Mincho ProN","Yu Mincho","Noto Serif CJK JP",serif',
        "ui_font": '"Hiragino Sans","Yu Gothic","Hiragino Kaku Gothic ProN",sans-serif',
        "parts": [
            ("序文", ["00-preface.md"]),
            ("第1部 原理編", ["p1-principles"]),
            ("第2部 プロダクション編", ["p2-production"]),
            ("第3部 ビジネス応用編", ["p3-business"]),
            ("第4部 エコシステム・ツール編", ["p4-ecosystem"]),
            ("第5部 ソース解剖編", ["p5-anatomy"]),
            ("第6部 マルチモーダル編", ["p6-multimodal"]),
            ("付録", ["appendix"]),
        ],
        "bm_part_prefix": ("第1部", "第2部", "第3部", "第4部", "第5部", "第6部", "付録", "序文"),
        "bm_chapter_re": r"^第\s*\d+\s*章",
        "bm_appendix_re": r"^付録\s*[A-D]\b",
    },
}

img_re = re.compile(r"!\[([^\]]*)\]\((?:\.\./)*(?:figures(?:-en|-ja)?)/([\w\-]+\.svg)\)")
head_re = re.compile(r"^(#{1,3})\s+(.+?)\s*$")


def preprocess(text, records):
    out, fence = [], False
    for line in text.split("\n"):
        stripped = line.lstrip()
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fence = not fence
            out.append(line)
            continue
        if not fence:
            m = head_re.match(line)
            if m:
                records.append((len(m.group(1)), m.group(2)))
                out.append(line)
                continue
        out.append(line)
    return "\n".join(out)


def main_build(cfg):
    SLUG = {"n": 0}
    md = markdown.Markdown(extensions=["tables", "fenced_code", "attr_list", "sane_lists"])
    fig_dir = os.path.join(ROOT, cfg["fig"])
    ms_dir = os.path.join(ROOT, cfg["ms"])
    body, toc_parts, merged = [], [], ["# %s\n" % cfg["title"]]
    for pidx, (part, files) in enumerate(cfg["parts"]):
        # files: 单文件名（前言）或目录名
        paths = []
        for f in files:
            p = os.path.join(ms_dir, f)
            if os.path.isdir(p):
                paths = sorted(glob.glob(os.path.join(p, "*.md")))
            else:
                paths = [p]
        if pidx > 0:
            body.append('<h1 class="part-title" id="part-%d">%s</h1>' % (pidx, html.escape(part)))
            merged.append("\n\n---\n\n# %s\n" % part)
        chapters = []
        for f in paths:
            text = open(f, encoding="utf-8").read()
            recs = []
            # 图片：base64 内嵌（figures-en / figures-ja）
            def embed(mobj):
                alt, name = mobj.group(1), mobj.group(2)
                p = os.path.join(fig_dir, name)
                if os.path.exists(p):
                    b64 = base64.b64encode(open(p, "rb").read()).decode("ascii")
                    return ('<figure class="fig"><img src="data:image/svg+xml;base64,%s" alt="%s" loading="lazy"></figure>'
                            % (b64, html.escape(alt, quote=True)))
                return mobj.group(0)
            # 逐行预处理：标题注入 id、图片内嵌（跳过代码块）
            out_lines, fence, records = [], False, []
            for line in text.split("\n"):
                if line.lstrip().startswith("```"):
                    fence = not fence
                    out_lines.append(line)
                    continue
                if not fence:
                    m = head_re.match(line)
                    if m:
                        sid = "sec-%04d" % (SLUG["n"] + 1)
                        SLUG["n"] += 1
                        records.append((len(m.group(1)), re.sub(r"[`*_]", "", m.group(2)), sid))
                        out_lines.append(line + " {#%s}" % sid)
                        continue
                    m2 = img_re.search(line)
                    if m2:
                        out_lines.append(img_re.sub(embed, line))
                        continue
                out_lines.append(line)
            processed = "\n".join(out_lines)
            md.reset()
            rendered = md.convert(processed)
            body.append('<article id="%s">%s</article>' % (records[0][2] if records else "article", rendered))
            chapters.append((records, os.path.basename(f)))
            merged.append("\n\n---\n\n" + text.replace("](../../figures-en/", "](../figures-en/").replace("](../../figures-ja/", "](../figures-ja/"))
        toc_parts.append((part, chapters))

    # 目录
    def toc_html(parts_):
        lines = []
        for part, chapters_ in parts_:
            lines.append('<div class="toc-part"><a class="toc-part-title" href="#">%s</a><ul>' % html.escape(part))
            for recs, fname in chapters_:
                if not recs:
                    continue
                lines.append('<li><a href="#%s">%s</a>' % (recs[0][2], html.escape(recs[0][1])))
                subs = [r for r in recs if r[0] in (2, 3)]
                if subs:
                    lines.append("<ul>")
                    i = 0
                    while i < len(subs):
                        lvl, lab, sid2 = subs[i]
                        lines.append('<li><a href="#%s">%s</a>' % (sid2, html.escape(lab)))
                        if lvl == 2:
                            j = i + 1
                            kids = []
                            while j < len(subs) and subs[j][0] == 3:
                                kids.append(subs[j]); j += 1
                            if kids:
                                lines.append("<ul>")
                                for _, lab3, sid3 in kids:
                                    lines.append('<li><a href="#%s">%s</a></li>' % (sid3, html.escape(lab3)))
                                lines.append("</ul>")
                            i = j
                        else:
                            i += 1
                        lines.append("</li>")
                    lines.append("</ul>")
                lines.append("</li>")
            lines.append("</ul></div>")
        return "\n".join(lines)

    cover_path = os.path.join(fig_dir, "fig-cover.svg")
    cover_b64 = base64.b64encode(open(cover_path, "rb").read()).decode("ascii")
    css = CSS.replace('"Songti SC","Noto Serif CJK SC","Source Han Serif SC",Georgia,serif', cfg["body_font"])
    css = css.replace('-apple-system,"PingFang SC",sans-serif', cfg["ui_font"])
    doc = """<!DOCTYPE html><html lang="%(lang)s"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="author" content="kimmking"><meta name="date" content="2026-12-17"><meta name="version" content="v1">
<title>%(title)s</title><style>%(css)s</style></head><body>
<div id="progress"></div><button class="print-btn" id="printBtn">Print / Save as PDF</button>
<nav id="sidebar"><h2>TOC</h2><input id="search" placeholder="Filter chapters…" autocomplete="off">
%(toc)s</nav><main>
<section class="cover"><img class="cover-art" alt="%(title)s cover"
 src="data:image/svg+xml;base64,%(cover)s">
<h1 class="sr-only">%(title)s</h1>
<p class="sr-only">Author kimmking · 2026-12-17 · v1</p></section>
%(body)s
</main><script>%(js)s</script></body></html>""" % dict(
        lang=cfg["lang_attr"], title=html.escape(cfg["title"]), css=css, toc=toc_html(toc_parts),
        cover=cover_b64, body="\n".join(body), js=JS)
    out_html = os.path.join(ROOT, cfg["html_out"])
    open(out_html, "w", encoding="utf-8").write(doc)
    print("HTML →", out_html, "%.1f MB" % (os.path.getsize(out_html) / 1024 / 1024))

    merged_path = os.path.join(ROOT, cfg["merged_out"])
    open(merged_path, "w", encoding="utf-8").write("\n".join(merged) + "\n")
    print("merged →", merged_path)
    return out_html


def add_bookmarks(cfg, pdf_path):
    pdftotext = "pdftotext"
    import shutil as _shutil
    if not _shutil.which(pdftotext):
        for _cand in ("/opt/homebrew/bin/pdftotext", "/usr/local/bin/pdftotext"):
            if os.path.exists(_cand):
                pdftotext = _cand
                break
    text = subprocess.run([pdftotext, "-layout", pdf_path, "-"], capture_output=True).stdout.decode("utf-8", "ignore")
    pages = text.split("\f")
    from pypdf import PdfWriter
    part_names_ns = {re.sub(r"\s+", "", name).replace(" ", "") for name, _ in cfg["parts"]}
    entries, seen = [], set()
    for pno, page in enumerate(pages):
        lines = [l.strip() for l in page.splitlines() if l.strip()][:3]
        for line in lines:
            line = re.sub(r"\s+", " ", line)
            line_ns = line.replace(" ", "")
            if cfg["lang_attr"] == "en":
                is_part = line in part_names_ns
            else:
                is_part = line_ns in part_names_ns
            if cfg["lang_attr"] == "en":
                is_part = any(line == p for p in
                              ["Preface", "Part I Principles", "Part II Production", "Part III Business Adoption",
                               "Part IV Ecosystem & Tools", "Part V Source Anatomy", "Part VI Multimodal", "Appendices"])
            if is_part:
                level, title = 0, line
            elif re.match(cfg["bm_chapter_re"], line):
                level, title = 1, line
            elif re.match(cfg["bm_appendix_re"], line):
                level, title = 1, line
            else:
                continue
            if title not in seen:
                seen.add(title)
                entries.append((level, title, pno))
            break
    writer = PdfWriter(clone_from=pdf_path)
    parent = None
    for level, title, pno in entries:
        if level == 0:
            parent = writer.add_outline_item(title=title, page_number=pno)
        else:
            writer.add_outline_item(title=title, page_number=pno, parent=parent)
    tmp = pdf_path + ".tmp"
    with open(tmp, "wb") as f:
        writer.write(f)
    os.replace(tmp, pdf_path)
    print("bookmarks: top", sum(1 for e in entries if e[0] == 0), "/ sub", sum(1 for e in entries if e[0] == 1))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--lang", required=True, choices=["en", "ja"])
    ap.add_argument("--pdf", action="store_true")
    args = ap.parse_args()
    cfg = LANGS[args.lang]
    out_html = main_build(cfg)
    if args.pdf:
        pdf_path = os.path.join(ROOT, cfg["pdf_out"])
        subprocess.run(["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome", "--headless=new",
                        "--no-sandbox", "--disable-gpu", "--disable-dev-shm-usage",
                        "--no-pdf-header-footer",
                        "--print-to-pdf=" + pdf_path, "file://" + out_html], check=True, capture_output=True)
        print("PDF →", pdf_path)
        add_bookmarks(cfg, pdf_path)


if __name__ == "__main__":
    main()
