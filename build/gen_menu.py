# -*- coding: utf-8 -*-
"""gen_menu.py — 从全书 HTML 提炼独立目录（篇/章/节 + 真实 PDF 页码）
输出：build/menu.html（再打印为 build/menu.pdf）
用法：python3 build/gen_menu.py
"""
import os, re, html as H, subprocess

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(ROOT, "build")
SRC = os.path.join(BUILD, "output", "企业级Harness工程实践-v1.html")
PDF = os.path.join(BUILD, "output", "企业级Harness工程实践-v1.pdf")
OUT = os.path.join(BUILD, "output", "menu.html")
BOOK = "企业级Harness工程实践-v1.html"

# ---- 1. 从 HTML 解析篇 / 章 / 节 ----
raw = open(SRC, encoding="utf-8").read()
part_marks = list(re.finditer(r'<h1 class="part-title" id="(part-\d+)">(.*?)</h1>', raw))
art_marks = list(re.finditer(r'<article id="(sec-\d+)">', raw))


def clean(t):
    return re.sub(r"\s+", " ", H.unescape(re.sub(r"<[^>]+>", "", t))).strip()


parts = []
for i, m in enumerate(part_marks):
    end = part_marks[i + 1].start() if i + 1 < len(part_marks) else len(raw)
    if i > 0:
        end = art_marks[0].start() if end > len(raw) else end
    parts.append({"id": m.group(1), "title": clean(m.group(2)), "chapters": []})

# 前言位于第一个 part 标题之前，补一个顶层
if art_marks and (not part_marks or art_marks[0].start() < part_marks[0].start()):
    parts.insert(0, {"id": "", "title": "前言", "chapters": []})

chapter_ends = [m.start() for m in art_marks] + [len(raw)]
part_ends = [m.start() for m in part_marks] + [len(raw)]
for ci, m in enumerate(art_marks):
    seg = raw[m.end():chapter_ends[ci + 1]]
    hs = re.findall(r'<(h[1-3]) id="(sec-\d+)">(.*?)</\1>', seg, re.S)
    if not hs:
        continue
    ch = {"id": hs[0][1], "title": clean(hs[0][2]), "sections": []}
    for tag, sid, text in hs[1:]:
        ch["sections"].append((int(tag[1]), sid, clean(text)))
    # 归入所在篇
    target = parts[0]
    for pi, pm in enumerate(part_marks):
        if m.start() > pm.start():
            target = next((p for p in parts if p["id"] == pm.group(1)), parts[0])
    target["chapters"].append(ch)

# ---- 2. 用 pdftotext 取真实页码 ----
txt = subprocess.run(["pdftotext", "-layout", PDF, "-"], capture_output=True).stdout.decode("utf-8", "ignore")
pages = [re.sub(r"\s+", "", p) for p in txt.split("\f")]
NP = len(pages)


def page_of(title, lo, hi):
    key = re.sub(r"\s+", "", title)
    for i in range(max(0, lo), min(hi, NP)):
        if key and key in pages[i]:
            return i + 1
    if len(key) >= 10:
        k = key[:10]
        for i in range(max(0, lo), min(hi, NP)):
            if k in pages[i]:
                return i + 1
    return lo + 1


chapters = [c for p in parts for c in p["chapters"]]
for ci, ch in enumerate(chapters):
    nxt = page_of(chapters[ci + 1]["title"], 1, NP) if ci + 1 < len(chapters) else NP + 1
    ch["page"] = page_of(ch["title"], max(1, chapters[ci - 1]["page"] if ci else 1), NP)
    for lvl, sid, title in ch["sections"]:
        ch.setdefault("sec_pages", {})[sid] = page_of(title, ch["page"] - 1, nxt)
for p in parts:
    if not p["chapters"]:
        continue
    # 篇标题独占一页（前言除外），页码取该篇首章上一页，避免误匹配前言表格里的引用
    p["page"] = max(1, p["chapters"][0]["page"] - (1 if p["id"] else 0))

# ---- 3. 生成 HTML ----
CSS = r"""
:root{--ink:#0f172a;--muted:#64748b;--line:#e2e8f0;--accent:#1d4ed8;--panel:#f8fafc}
*{box-sizing:border-box}
body{margin:0;background:#fff;color:var(--ink);font-family:"PingFang SC","Songti SC",sans-serif;font-size:14px;line-height:1.6}
.masthead{padding:32px 40px 22px;border-bottom:2px solid var(--ink);background:linear-gradient(90deg,#eff6ff,#fff 70%)}
.masthead .bar{height:5px;width:110px;background:linear-gradient(90deg,#1d4ed8,#93c5fd);margin-bottom:18px}
.masthead h1{font-size:28px;margin:0 0 6px;font-family:-apple-system,"PingFang SC",sans-serif}
.masthead .meta{color:var(--muted);font-size:13px}
.masthead .meta b{color:var(--ink)}
.wrap{max-width:960px;margin:0 auto;padding:24px 32px 80px}
.tools{display:flex;gap:10px;align-items:center;margin-bottom:20px}
#q{flex:1;padding:8px 12px;border:1px solid var(--line);border-radius:6px;font-size:13px}
button{padding:8px 12px;border:1px solid var(--line);background:#fff;border-radius:6px;cursor:pointer;font-size:13px}
button:hover{border-color:var(--accent);color:var(--accent)}
.part{margin:28px 0 12px;border-top:2px solid var(--ink);padding-top:10px}
.part>.pt{font:700 19px/1.5 -apple-system,"PingFang SC",sans-serif;margin:0 0 10px}
.part>.pt a{color:var(--ink);text-decoration:none}
.chapter{margin:14px 0 6px}
.chapter>.ct{font:600 15px/1.5 -apple-system,"PingFang SC",sans-serif;margin:0}
.chapter>.ct a{color:var(--accent);text-decoration:none}
ul{list-style:none;margin:4px 0 10px;padding:0 0 0 18px}
li{display:flex;align-items:baseline;gap:6px;break-inside:avoid}
li a{flex:0 1 auto;color:#334155;text-decoration:none;min-width:0}
li a:hover{color:var(--accent);text-decoration:underline}
.dots{flex:1 1 auto;border-bottom:1px dotted #cbd5e1;min-width:12px;transform:translateY(-3px)}
.pg{flex:0 0 42px;text-align:right;color:var(--muted);font:12px/1.5 -apple-system,sans-serif}
li.sub{padding-left:18px;font-size:12.5px;color:var(--muted)}
li.sub a{color:#64748b}
.foot{margin-top:40px;padding-top:14px;border-top:1px solid var(--line);color:var(--muted);font-size:12px}
@media print{
 @page{size:A4;margin:15mm 14mm}
 body{font-size:9.5pt;line-height:1.5;-webkit-print-color-adjust:exact;print-color-adjust:exact}
 .masthead{padding:0 0 12px}
 .masthead h1{font-size:18pt}
 .wrap{max-width:none;margin:0;padding:10px 0 0}
 .tools,.foot{display:none}
 .part{break-inside:auto;margin-top:16px}
 .chapter{margin-top:9px}
 .part>.pt,.chapter>.ct{break-after:avoid}
 li{break-inside:avoid}
 a{color:inherit;text-decoration:none}
}
"""

JS = r"""
document.getElementById('q').addEventListener('input',function(){
 const q=this.value.trim().toLowerCase();
 document.querySelectorAll('.chapter').forEach(ch=>{
   let vis=!!ch.textContent.toLowerCase().includes(q);
   if(!q) vis=true;
   ch.querySelectorAll('li').forEach(li=>{
     li.style.display=(!q||li.textContent.toLowerCase().includes(q))?'':'none';
   });
   if(q){let any=false;ch.querySelectorAll('li').forEach(li=>{if(li.style.display!=='none')any=true});
     ch.style.display=any?'':'none';}else ch.style.display='';
 });
 document.querySelectorAll('.part').forEach(p=>{if(q){let any=false;p.querySelectorAll('.chapter').forEach(c=>{if(c.style.display!=='none')any=true});p.style.display=any?'':'none';}else p.style.display='';});
});
document.getElementById('printBtn').addEventListener('click',()=>window.print());
"""

rows = []
rows.append('<div class="masthead"><div class="bar"></div><h1>企业级 Harness 工程实践 · 目录</h1>'
            '<div class="meta">作者 <b>kimmking</b>　·　2026-12-17　·　<b>v1</b>　·　'
            '39 章 / 六篇 / 750 个小节　·　页码对应《企业级 Harness 工程实践》PDF（501 页）</div></div>')
rows.append('<div class="wrap"><div class="tools"><input id="q" placeholder="搜索章节或小节…"><button id="printBtn">打印 / 存为 PDF</button></div>')
n_ch = n_sec = 0
for p in parts:
    anchor = ' href="%s#%s"' % (BOOK, p["id"]) if p["id"] else ""
    rows.append('<section class="part"><h2 class="pt"><a%s>%s</a> <span class="pg">P%d</span></h2>' % (anchor, H.escape(p["title"]), p["page"]))
    for ch in p["chapters"]:
        n_ch += 1
        rows.append('<div class="chapter"><h3 class="ct"><a href="%s#%s">%s</a> <span class="pg">P%d</span></h3><ul>' % (BOOK, ch["id"], H.escape(ch["title"]), ch["page"]))
        for lvl, sid, title in ch["sections"]:
            n_sec += 1
            pg = ch.get("sec_pages", {}).get(sid, ch["page"])
            rows.append('<li class="%s"><a href="%s#%s">%s</a><span class="dots"></span><span class="pg">P%d</span></li>' % (
                "sub" if lvl == 3 else "", BOOK, sid, H.escape(title), pg))
        rows.append("</ul></div>")
    rows.append("</section>")
rows.append('<div class="foot">目录由 build/gen_menu.py 从全书 HTML 自动提炼，页码取自主 PDF 正文首现位置；点击条目可跳转到全书对应位置。</div></div>')

doc = ('<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">'
       '<meta name="viewport" content="width=device-width,initial-scale=1">'
       '<meta name="author" content="kimmking"><meta name="date" content="2026-12-17"><meta name="version" content="v1">'
       '<title>企业级 Harness 工程实践 · 目录</title><style>%s</style></head><body>%s<script>%s</script></body></html>'
       % (CSS, "\n".join(rows), JS))
open(OUT, "w", encoding="utf-8").write(doc)
print("目录 HTML →", OUT, "%.0f KB" % (os.path.getsize(OUT) / 1024), "篇", len(parts), "章", n_ch, "节", n_sec)

# 若 menu.pdf 已由 Chrome 打印生成，则补上篇级书签（可重复运行）
MPDF = os.path.join(BUILD, "output", "menu.pdf")
if os.path.exists(MPDF):
    from pypdf import PdfReader, PdfWriter
    marks = [(re.sub(r"<[^>]+>", "", t), int(p) - 1) for t, p in
             re.findall(r'<h2 class="pt"><a[^>]*>(.*?)</a> <span class="pg">P(\d+)</span>', doc)]
    if PdfReader(MPDF).outline:
        print("目录 PDF 已有书签，跳过")
    else:
      writer = PdfWriter(clone_from=MPDF)
      for title, pg in marks:
        writer.add_outline_item(title=title, page_number=pg)
      tmp = MPDF + ".tmp"
      with open(tmp, "wb") as f:
          writer.write(f)
      os.replace(tmp, MPDF)
      print("目录 PDF 书签 →", len(marks), "个篇级书签")
