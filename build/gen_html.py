# -*- coding: utf-8 -*-
"""gen_html.py — 全书 Markdown → 单文件 HTML（图内嵌 base64）
输出：build/output/企业级Harness工程实践-v1.html
用法：python3 build/gen_html.py
"""
import os, re, html, base64, glob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MS = os.path.join(ROOT, "manuscript")
FIG = os.path.join(ROOT, "figures")
OUT = os.path.join(ROOT, "build", "output", "企业级Harness工程实践-v1.html")

ORDER = [
    ("前言", [os.path.join(ROOT, "manuscript", "00-前言.md")]),
    ("第一篇　原理篇", sorted(glob.glob(os.path.join(MS, "p1-principles", "*.md")))),
    ("第二篇　生产篇", sorted(glob.glob(os.path.join(MS, "p2-production", "*.md")))),
    ("第三篇　业务落地篇", sorted(glob.glob(os.path.join(MS, "p3-business", "*.md")))),
    ("第四篇　生态与工具篇", sorted(glob.glob(os.path.join(MS, "p4-ecosystem", "*.md")))),
    ("第五篇　源码解剖篇", sorted(glob.glob(os.path.join(MS, "p5-anatomy", "*.md")))),
    ("第六篇　多模态篇", sorted(glob.glob(os.path.join(MS, "p6-multimodal", "*.md")))),
    ("附录", sorted(glob.glob(os.path.join(MS, "appendix", "*.md")))),
]

import markdown

SLUGS = {}
def slugify(value, separator):
    SLUGS["n"] = SLUGS.get("n", 0) + 1
    return "sec-%04d" % SLUGS["n"]

img_re = re.compile(r"!\[([^\]]*)\]\((?:\.\./)*figures/([\w\-]+\.svg)\)")
head_re = re.compile(r"^(#{1,3})\s+(.+?)\s*$")


def preprocess(text, records):
    """给标题注入 id；图片改为内嵌 data URI；跳过代码块内的行。"""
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
                SLUGS["n"] = SLUGS.get("n", 0) + 1
                sid = "sec-%04d" % SLUGS["n"]
                label = re.sub(r"[`*_]", "", m.group(2))
                records.append((len(m.group(1)), label, sid))
                out.append(line + " {#%s}" % sid)
                continue
            m2 = img_re.search(line)
            if m2:
                alt, name = html.escape(m2.group(1), quote=True), m2.group(2)
                path = os.path.join(FIG, name)
                if os.path.exists(path):
                    b64 = base64.b64encode(open(path, "rb").read()).decode("ascii")
                    repl = ('<figure class="fig"><img src="data:image/svg+xml;base64,%s" '
                            'alt="%s" loading="lazy"></figure>') % (b64, alt)
                    line = line[:m2.start()] + repl + line[m2.end():]
        out.append(line)
    return "\n".join(out)


def toc_html(parts):
    lines = []
    for pidx, (part, chapters) in enumerate(parts):
        lines.append('<div class="toc-part">')
        if pidx > 0:
            lines.append('<a class="toc-part-title" href="#part-%d">%s</a>' % (pidx, html.escape(part)))
        for records, title in chapters:
            # records[0] 是章标题 h1
            if not records:
                continue
            _, label, sid = records[0]
            lines.append('<ul class="toc-chapter"><li><a href="#%s">%s</a>' % (sid, html.escape(label)))
            subs = records[1:]
            if subs:
                lines.append("<ul>")
                i = 0
                while i < len(subs):
                    lvl, lab, sid2 = subs[i]
                    lines.append('<li><a href="#%s">%s</a>' % (sid2, html.escape(lab)))
                    # h3 收在相邻 h2 下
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
            lines.append("</li></ul>")
        lines.append("</div>")
    return "\n".join(lines)


CSS = r"""
:root{--ink:#1f2933;--muted:#64748b;--line:#e2e8f0;--bg:#ffffff;--panel:#f8fafc;
--accent:#1d4ed8;--accent-soft:#eff6ff;--warn:#b45309;--code:#f1f5f9;}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);
 font-family:"Songti SC","Noto Serif CJK SC","Source Han Serif SC",Georgia,serif;
 font-size:16px;line-height:1.85;-webkit-font-smoothing:antialiased}
#sidebar{position:fixed;left:0;top:0;bottom:0;width:300px;overflow-y:auto;
 background:var(--panel);border-right:1px solid var(--line);padding:18px 14px 60px;z-index:10}
#sidebar h2{font:600 15px/1.4 -apple-system,"PingFang SC",sans-serif;margin:0 0 10px;color:var(--ink)}
#search{width:100%;padding:8px 10px;border:1px solid var(--line);border-radius:6px;
 font:13px/1.4 -apple-system,"PingFang SC",sans-serif;background:#fff;color:var(--ink)}
.toc-part{margin-top:16px}
.toc-part-title{display:block;font:700 13px/1.5 -apple-system,"PingFang SC",sans-serif;
 color:var(--accent);text-decoration:none;padding:4px 6px;border-bottom:1px solid var(--line)}
#sidebar ul{list-style:none;margin:2px 0 4px;padding-left:10px}
#sidebar ul.toc-chapter{padding-left:0}
#sidebar li{margin:0}
#sidebar a{display:block;text-decoration:none;color:#334155;
 font:12.5px/1.55 -apple-system,"PingFang SC",sans-serif;padding:2px 6px;border-radius:4px}
#sidebar a:hover{background:#e8eefc;color:var(--accent)}
#sidebar a.active{background:var(--accent-soft);color:var(--accent);font-weight:600}
#sidebar ul ul a{color:var(--muted);font-size:11.8px}
#sidebar ul ul ul a{font-size:11px;color:#94a3b8}
main{margin-left:300px;padding:0 5vw 100px;max-width:1160px}
.cover{min-height:78vh;display:flex;flex-direction:column;justify-content:center;
 padding:60px 0 80px;border-bottom:2px solid var(--ink)}
.cover .kicker{font:600 13px/1.5 -apple-system,"PingFang SC",sans-serif;letter-spacing:.2em;color:var(--accent)}
.cover h1{font:700 46px/1.25 -apple-system,"PingFang SC",sans-serif;margin:20px 0 12px;letter-spacing:-.02em}
.cover .sub{font-size:19px;color:var(--muted);margin:0 0 34px}
.cover .stats{display:flex;gap:36px;flex-wrap:wrap;font:14px/1.6 -apple-system,"PingFang SC",sans-serif}
.cover .stats b{font-size:24px;color:var(--accent);display:block}
.cover .meta{margin-top:40px;color:var(--muted);font-size:13px}
.part-title{font:700 32px/1.4 -apple-system,"PingFang SC",sans-serif;
 margin:80px 0 36px;padding:14px 0;border-bottom:3px solid var(--ink);color:var(--ink)}
article{padding-bottom:26px}
article>h1:first-child{font:700 27px/1.45 -apple-system,"PingFang SC",sans-serif;
 margin:48px 0 24px;padding-bottom:10px;border-bottom:1px solid var(--line);color:var(--ink)}
h2{font:650 21px/1.5 -apple-system,"PingFang SC",sans-serif;margin:36px 0 14px;color:#0f172a}
h3{font:600 17px/1.5 -apple-system,"PingFang SC",sans-serif;margin:26px 0 10px;color:#1e293b}
h4{font:600 15px/1.5 -apple-system,"PingFang SC",sans-serif;margin:20px 0 8px}
p{margin:0 0 14px;text-align:justify}
strong{font-weight:700;color:#0f172a}
blockquote{margin:18px 0;padding:12px 18px;background:#f8fafc;
 border-left:4px solid #93c5fd;border-radius:0 6px 6px 0;color:#334155}
blockquote p{margin:0 0 6px}
blockquote p:last-child{margin-bottom:0}
table{border-collapse:collapse;width:100%;margin:16px 0;font:14px/1.65 -apple-system,"PingFang SC",sans-serif}
th,td{border:1px solid var(--line);padding:7px 10px;text-align:left;vertical-align:top}
th{background:#f1f5f9;font-weight:600;color:#0f172a}
tbody tr:nth-child(even){background:#fafcff}
pre{background:var(--code);border:1px solid var(--line);border-left:3px solid #94a3b8;
 border-radius:6px;padding:12px 14px;overflow-x:auto;font:12.5px/1.65 "SF Mono",Menlo,Consolas,monospace}
code{font:12.8px/1.5 "SF Mono",Menlo,Consolas,monospace;background:#f1f5f9;
 padding:1px 4px;border-radius:3px;color:#0f172a}
pre code{background:none;padding:0}
hr{border:0;border-top:1px solid var(--line);margin:36px 0}
ul,ol{padding-left:26px;margin:0 0 14px}
li{margin:3px 0}
a{color:var(--accent)}
figure.fig{margin:22px 0;text-align:center;break-inside:avoid}
figure.fig img{max-width:100%;height:auto;border:1px solid var(--line);border-radius:6px;background:#fff}
.cover-art{display:block;width:min(100%,680px);height:auto;margin:0 auto;
 border:1px solid var(--line);box-shadow:0 10px 34px rgba(15,23,42,.09);background:#fff}
.sr-only{position:absolute;width:1px;height:1px;padding:0;margin:-1px;overflow:hidden;
 clip:rect(0,0,0,0);white-space:nowrap;border:0}
.print-btn{position:fixed;right:22px;top:20px;z-index:20;padding:9px 14px;border:1px solid var(--line);
 border-radius:6px;background:#fff;color:var(--ink);font:13px -apple-system,"PingFang SC",sans-serif;
 cursor:pointer;box-shadow:0 2px 8px #00000010}
.print-btn:hover{border-color:var(--accent);color:var(--accent)}
#progress{position:fixed;left:0;top:0;height:3px;background:var(--accent);width:0;z-index:30}
@media (max-width:900px){#sidebar{display:none}main{margin-left:0;padding:0 18px 60px}}
@media print{
 @page{size:A4;margin:17mm 15mm}
 html,body{font-size:10.5pt;line-height:1.7}
 #sidebar,.print-btn,#progress{display:none!important}
 main{margin:0;max-width:none;padding:0}
 .cover{min-height:auto;page-break-after:always;padding:0;border-bottom:none;display:block}
 .cover-art{width:100%;border:none;box-shadow:none;margin:0}
 .cover h1{font-size:34pt}
 .part-title{page-break-before:always;margin:0 0 24px;font-size:22pt}
 article{page-break-before:always}
 article>p:first-of-type{page-break-before:avoid}
 h1,h2,h3{break-after:avoid;page-break-after:avoid}
 table,pre,blockquote,figure.fig{break-inside:avoid;page-break-inside:avoid}
 tr{break-inside:avoid}
 img{max-width:100%!important}
 a{color:inherit;text-decoration:none}
 *{-webkit-print-color-adjust:exact;print-color-adjust:exact}
}
"""

JS = r"""
(function(){
 const links=[...document.querySelectorAll('#sidebar a[href^="#sec-"]')];
 const targets=links.map(a=>document.getElementById(a.getAttribute('href').slice(1))).filter(Boolean);
 const io=new IntersectionObserver(es=>{
   es.forEach(e=>{if(e.isIntersecting){
     links.forEach(a=>a.classList.remove('active'));
     const a=links.find(x=>x.getAttribute('href')==='#'+e.target.id);
     if(a){a.classList.add('active');
       const sb=document.getElementById('sidebar');
       const top=a.offsetTop-sb.clientHeight/2;
       if(Math.abs(sb.scrollTop-top)>sb.clientHeight/2) sb.scrollTo({top,behavior:'smooth'});}
   }});
 },{rootMargin:'-12% 0px -80% 0px'});
 targets.forEach(t=>io.observe(t));
 const search=document.getElementById('search');
 search.addEventListener('input',()=>{
   const q=search.value.trim().toLowerCase();
   document.querySelectorAll('.toc-part').forEach(p=>{
     let any=false;
     p.querySelectorAll('li').forEach(li=>{
       const a=li.querySelector(':scope > a');
       if(!a)return;
       const hit=!q||a.textContent.toLowerCase().includes(q)||
         [...li.querySelectorAll('a')].some(x=>x.textContent.toLowerCase().includes(q));
       li.style.display=hit?'':'none';if(hit)any=true;
     });
     p.style.display=any?'':'none';
   });
 });
 document.getElementById('printBtn').addEventListener('click',()=>window.print());
 window.addEventListener('scroll',()=>{
   const h=document.documentElement;
   document.getElementById('progress').style.width=(100*h.scrollTop/(h.scrollHeight-h.clientHeight))+'%';
 },{passive:true});
})();
"""


def main():
    md = markdown.Markdown(extensions=["tables", "fenced_code", "attr_list", "sane_lists"])
    parts_built, toc_parts = [], []
    body = []
    for pidx, (part, files) in enumerate(ORDER):
        if pidx > 0:
            body.append('<h1 class="part-title" id="part-%d">%s</h1>' % (pidx, html.escape(part)))
        chapters = []
        for f in files:
            text = open(f, encoding="utf-8").read()
            recs = []
            processed = preprocess(text, recs)
            md.reset()
            rendered = md.convert(processed)
            body.append('<article id="%s">%s</article>' % (recs[0][2] if recs else "article", rendered))
            chapters.append((recs, os.path.basename(f)))
        toc_parts.append((part, chapters))
    cover_b64 = base64.b64encode(
        open(os.path.join(FIG, "fig-cover.svg"), "rb").read()).decode("ascii")
    doc = """<!DOCTYPE html><html lang="zh-CN"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="author" content="kimmking"><meta name="date" content="2026-12-17"><meta name="version" content="v1">
<title>企业级 Harness 工程实践</title><style>%s</style></head><body>
<div id="progress"></div><button class="print-btn" id="printBtn">打印 / 存为 PDF</button>
<nav id="sidebar"><h2>目录</h2><input id="search" placeholder="搜索章节…" autocomplete="off">
%s</nav><main>
<section class="cover"><img class="cover-art" alt="企业级 Harness 工程实践封面：作者 kimmking，2026-12-17，v1"
 src="data:image/svg+xml;base64,%s">
<h1 class="sr-only">企业级 Harness 工程实践</h1>
<p class="sr-only">作者 kimmking · 2026-12-17 · v1 · 39 章 · 273,564 汉字 · 59 张图</p></section>
%s
</main><script>%s</script></body></html>""" % (CSS, toc_html(toc_parts), cover_b64, "\n".join(body), JS)
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    open(OUT, "w", encoding="utf-8").write(doc)
    print("HTML →", OUT, "%.1f MB" % (os.path.getsize(OUT) / 1024 / 1024))


if __name__ == "__main__":
    main()
