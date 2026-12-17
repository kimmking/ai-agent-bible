# -*- coding: utf-8 -*-
"""gen_map.py — 全书内容结构图生成器
从 manuscript/ 44 个文件的标题结构（h1/h2/h3）与「核心结论」自动提取，
生成：
  build/map.html        完整版：封面 + 全书结构总图 + 每章一张内容结构图（h2/h3 树）
  build/map-brief.html  概括版：一屏六篇，每章一枚节点 + 一句核心结论 + 三条阅读路线
用法：python3 build/gen_map.py
"""
import os, re, glob, html

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MS = os.path.join(ROOT, "manuscript")

PARTS = [
    ("前言", "Preface", [os.path.join(MS, "00-前言.md")], "从用模型到工程化地驾驭模型"),
    ("第一篇 原理篇", "Part 1 · Principles", sorted(glob.glob(os.path.join(MS, "p1-principles", "*.md"))), "Agent 的解剖学：底座→支柱→引擎→编排→护栏"),
    ("第二篇 生产篇", "Part 2 · Production", sorted(glob.glob(os.path.join(MS, "p2-production", "*.md"))), "敢上生产：可观测、成本、流式、评测、安全"),
    ("第三篇 业务落地篇", "Part 3 · Adoption", sorted(glob.glob(os.path.join(MS, "p3-business", "*.md"))), "一套底座 × 四个部门"),
    ("第四篇 生态与工具篇", "Part 4 · Ecosystem", sorted(glob.glob(os.path.join(MS, "p4-ecosystem", "*.md"))), "五层坐标系：市面上有什么、怎么选"),
    ("第五篇 源码解剖篇", "Part 5 · Anatomy", sorted(glob.glob(os.path.join(MS, "p5-anatomy", "*.md"))), "八决策点：它们为什么长这样、该抄哪段"),
    ("第六篇 多模态篇", "Part 6 · Multimodal", sorted(glob.glob(os.path.join(MS, "p6-multimodal", "*.md"))), "从噪声到产线：扩散模型的工程化"),
    ("附录", "Appendices", sorted(glob.glob(os.path.join(MS, "appendix", "*.md"))), "映射 · 速查 · 术语 · 基线"),
]
APP_BRIEF = {
    "A": "92 讲 → 39 章的正向映射 + 章→讲次反查",
    "B": "32 行工具速查（五层 + 许可列 + 方法层）",
    "C": "全书术语表（含多模态补充 25 条）",
    "D": "快照基线 + FinBot 基线表（F1–F18）",
}
ROUTE_DECISION = [1, 24, 29, 33, 39]
ROUTE_DEV = "Ch1–10 → Ch11–17 → Ch22–34"
ROUTE_BIZ = "Ch1 → Ch18–21（+Ch15/16 护栏）"


def chapter_no(fname):
    b = os.path.basename(fname)
    m = re.match(r"(\d+)-", b)
    if m:
        return str(int(m.group(1)))
    m = re.match(r"([A-D])-", b)
    return "附录 " + m.group(1) if m else b


def parse(fp):
    t = open(fp, encoding="utf-8").read()
    m1 = re.search(r"^# (.+)$", t, re.M)
    title = m1.group(1).strip() if m1 else os.path.basename(fp)
    cm = re.search(r"\*\*核心结论\*\*：\*\*(.+?)\*\*", t)
    core = cm.group(1).strip() if cm else ""
    if not core:  # 前言/附录兜底
        fm = re.search(r"^\*\*(.+?)\*\*。?$", t, re.M)
        core = fm.group(1).strip() if fm else ""
    figs = len(re.findall(r"!\[[^\]]*\]\(", t))
    # h2/h3 树
    tree, cur = [], None
    for line in t.split("\n"):
        m2 = re.match(r"^## (?!#)(.+?)\s*$", line)
        m3 = re.match(r"^### (.+?)\s*$", line)
        if m2:
            cur = {"t": m2.group(1).strip(), "subs": []}
            tree.append(cur)
        elif m3 and cur is not None:
            cur["subs"].append(m3.group(1).strip())
    special = [n for n in tree if n["t"] in ("本章小结", "FinBot 实战", "延伸阅读")]
    flow = [n for n in tree if n not in special]
    return {"title": title, "no": chapter_no(fp), "core": core, "figs": figs,
            "flow": flow, "special": special, "h2": len(tree), "h3": sum(len(n["subs"]) for n in tree)}


def chip(no, title, route=False, brief_core=None):
    ring = ' style="box-shadow:0 0 0 2px %s"' % ACCENT2 if route else ""
    core = ("<div class='c-core'>%s</div>" % html.escape(brief_core)) if brief_core else ""
    return "<div class='chip' %s><span class='no'>%s</span><span class='tt'>%s</span>%s</div>" % (
        ring, html.escape(no), html.escape(title), core)


def part_band(name, en, chaps, tagline, route_marks):
    chips = "".join(chip(c["no"], short_title(c["title"]), c["no"] in route_marks) for c in chaps)
    return ("<div class='band'><div class='band-l'><b>%s</b><i>%s</i><em>%s</em></div>"
            "<div class='band-r'>%s</div></div>") % (html.escape(name), html.escape(en),
                                                     html.escape(tagline), chips)


def short_title(t):
    t = re.sub(r"^第\s*[\d一二三四五六七八九]+\s*章\s*", "", t)
    t = re.sub(r"^附录\s*[A-D]\s*", "", t)
    return t[:34]


def chapter_card(c):
    nodes = []
    for n in c["flow"]:
        subs = "".join("<li>%s</li>" % html.escape(s) for s in n["subs"])
        sub_html = "<ul class='h3s'>%s</ul>" % subs if subs else ""
        nodes.append("<div class='n2'><span class='dot'></span>%s%s</div>" % (html.escape(n["t"]), sub_html))
    sp = "".join("<span class='sp'>%s</span>" % html.escape(n["t"]) for n in c["special"])
    core = "<p class='card-core'>%s</p>" % html.escape(c["core"]) if c["core"] else ""
    meta = "<div class='card-meta'><span>%d 节</span><span>%d 小节</span><span>图 %d 幅</span>%s</div>" % (
        c["h2"], c["h3"], c["figs"], ("<span class='fig0'>无图</span>" if c["figs"] == 0 else ""))
    return ("<details class='ccard' open><summary><span class='no'>%s</span><b>%s</b>%s</summary>"
            "<div class='cbody'>%s<div class='tree'>%s</div><div class='sps'>%s</div>%s</div></details>"
            ) % (html.escape(c["no"]), html.escape(short_title(c["title"])),
                 html.escape(c["title"][:0] or ""), core, "".join(nodes), sp, meta)


ACCENT, ACCENT2, INK, MUTED = "#22D3EE", "#818CF8", "#F1F5F9", "#94A3B8"

CSS = """
*{box-sizing:border-box}body{margin:0;background:linear-gradient(180deg,#04070F,#0A1226 45%,#0C1730 80%,#060B18);
 color:__INK__;font-family:-apple-system,'PingFang SC','Microsoft YaHei',sans-serif;line-height:1.6}
main{max-width:1240px;margin:0 auto;padding:0 24px 80px}
.hero{padding:64px 0 28px;text-align:center}
.hero .kick{letter-spacing:.5em;color:__AC__;font-size:14px}
.hero h1{font-size:44px;margin:14px 0 8px;letter-spacing:.04em;
 background:linear-gradient(180deg,#F8FAFC,#93C5FD);-webkit-background-clip:text;background-clip:text;color:transparent}
.hero .sub{color:#94A3B8;font-size:16px}
.hero .line{width:min(560px,80%%);height:1.5px;margin:22px auto;background:linear-gradient(90deg,transparent,#22D3EE,#818CF8,transparent)}
.hero .meta{display:flex;gap:14px;justify-content:center;flex-wrap:wrap}
.hero .meta span{border:1px solid #23406b;border-radius:16px;padding:6px 16px;font-size:13px;color:#BAE6FD;background:#0B1730}
.motto{margin:26px auto 0;text-align:center;font-size:19px;font-weight:700;color:#E0F2FE}
.motto b{color:__AC__}
h2.sec{margin:64px 0 6px;font-size:24px;color:#DBEAFE;border-left:4px solid __AC__;padding-left:14px}
p.secd{color:#7C8DB0;margin:0 0 18px;font-size:13.5px}
.overview .band{display:flex;gap:16px;background:rgba(11,23,48,.72);border:1px solid #1c2f52;
 border-radius:14px;padding:14px 16px;margin:10px 0}
.band-l{min-width:190px}.band-l b{display:block;font-size:16px;color:#DBEAFE}
.band-l i{display:block;font-style:normal;font-size:11px;color:__AC2__;letter-spacing:.08em}
.band-l em{display:block;font-style:normal;font-size:12px;color:#7C8DB0;margin-top:4px}
.band-r{display:flex;flex-wrap:wrap;gap:8px;align-content:center}
.chip{display:inline-flex;align-items:center;gap:7px;background:#0B1730;border:1px solid #24406b;
 border-radius:10px;padding:7px 12px;font-size:13px;color:#D6E6FF}
.chip .no{font-family:ui-monospace,Menlo,monospace;font-size:11px;color:__AC__;border:1px solid #1e4d63;
 border-radius:6px;padding:1px 6px;background:#08203a}
.ribbon{display:flex;align-items:center;gap:10px;flex-wrap:wrap;background:rgba(11,23,48,.72);
 border:1px dashed #2a4a7a;border-radius:12px;padding:12px 16px;margin:12px 0;font-size:13.5px;color:#C7D7F5}
.ribbon b{color:#E0F2FE}
.arr{color:__AC__;font-weight:700}
.layer{display:flex;gap:8px;flex-wrap:wrap;margin-top:8px}
.layer span{font-size:12px;border:1px solid #24406b;border-radius:8px;padding:4px 10px;color:#9FB6DF;background:#081428}
.part{margin-top:26px}
.pgrid{display:grid;grid-template-columns:repeat(auto-fill,minmax(340px,1fr));gap:14px}
.ccard{background:rgba(11,23,48,.72);border:1px solid #1c2f52;border-radius:14px;margin:0}
.ccard summary{cursor:pointer;list-style:none;display:flex;align-items:baseline;gap:10px;padding:14px 16px}
.ccard summary::-webkit-details-marker{display:none}
.ccard summary .no{font-family:ui-monospace,Menlo,monospace;font-size:12px;color:__AC__;
 border:1px solid #1e4d63;border-radius:6px;padding:1px 7px;background:#08203a;white-space:nowrap}
.ccard summary b{font-size:15.5px;color:#EAF2FF}
.ccard[open] summary{border-bottom:1px solid #16294c}
.card-core{margin:10px 16px 0;padding:8px 12px;border-left:3px solid __AC2__;background:#0A1428;
 border-radius:0 8px 8px 0;color:#C7D7F5;font-size:13px}
.tree{padding:10px 16px 4px}
.n2{position:relative;padding:5px 0 5px 22px;font-size:13.5px;color:#C9D9F6}
.n2::before{content:'';position:absolute;left:6px;top:14px;width:8px;height:8px;border-radius:50%%;
 background:__AC__;box-shadow:0 0 6px rgba(34,211,238,.7)}
.n2::after{content:'';position:absolute;left:9px;top:22px;bottom:-8px;width:1.5px;background:#1e4d63}
.tree .n2:last-child::after{display:none}
.h3s{list-style:none;margin:2px 0 0;padding:0 0 0 4px}
.h3s li{position:relative;font-size:12.3px;color:#8FA6CF;padding:2px 0 2px 16px}
.h3s li::before{content:'';position:absolute;left:2px;top:.85em;width:9px;height:1.2px;background:#2a4a7a}
.sps{padding:4px 16px 0;display:flex;gap:8px;flex-wrap:wrap}
.sp{font-size:11.5px;border:1px solid #1e4d63;border-radius:12px;padding:3px 10px;color:#7DD3FC;background:#08203a}
.card-meta{padding:8px 16px 14px;display:flex;gap:14px;font-size:11.5px;color:#64748B}
.card-meta .fig0{color:#F59E0B}
.brief main{max-width:1280px}
.bgrid{display:grid;grid-template-columns:repeat(6,1fr);gap:10px}
.bcol{background:rgba(11,23,48,.72);border:1px solid #1c2f52;border-radius:14px;padding:10px}
.bcol h3{margin:2px 4px 10px;font-size:13.5px;color:#DBEAFE}
.bcol h3 i{display:block;font-style:normal;font-size:10px;color:%(ac2)s;letter-spacing:.06em}
.bchip{background:#081428;border:1px solid #1c365e;border-radius:10px;padding:8px 9px;margin:7px 0}
.bchip .t{font-size:12.3px;color:#D6E6FF;display:flex;gap:6px;align-items:baseline}
.bchip .t .no{font-family:ui-monospace,Menlo,monospace;color:__AC__;font-size:10.5px}
.bchip .c{font-size:10.8px;color:#7C8DB0;margin-top:4px;line-height:1.45;display:-webkit-box;
 -webkit-line-clamp:3;-webkit-box-orient:vertical;overflow:hidden}
.bfoot{margin-top:14px;display:flex;gap:10px;flex-wrap:wrap;font-size:12.5px;color:#C7D7F5}
.bfoot span{border:1px dashed #2a4a7a;border-radius:10px;padding:6px 12px;background:#0B1730}
@media(max-width:960px){.bgrid{grid-template-columns:repeat(2,1fr)}.band{flex-direction:column}}
""".replace("__INK__", INK).replace("__AC__", ACCENT).replace("__AC2__", ACCENT2)


def build_html():
    data = []
    for name, en, files, tag in PARTS:
        chaps = [parse(f) for f in files]
        data.append((name, en, chaps, tag))
    total_ch = sum(len(c) for _, _, c, _ in data)
    total_fig = sum(c["figs"] for _, _, ch, _ in data for c in ch)
    total_h3 = sum(c["h3"] for _, _, ch, _ in data for c in ch)

    # —— 整体总图 bands ——
    bands = []
    for name, en, chaps, tag in data:
        bands.append(part_band(name, en, chaps, tag, set(map(str, ROUTE_DECISION))))

    routes = (
        "<div class='ribbon'><b>决策链（约 2 小时）</b>：" +
        "<span class='arr'>①</span> Ch1 是什么 <span class='arr'>→</span> <span class='arr'>②</span> Ch24 五层坐标系 "
        "<span class='arr'>→</span> <span class='arr'>③</span> Ch29 八决策点 <span class='arr'>→</span> "
        "<span class='arr'>④</span> Ch33 选型落地 <span class='arr'>→</span> <span class='arr'>⑤</span> Ch39 合规成本</div>"
        "<div class='ribbon'><b>产研骨干（通读）</b>：" + html.escape(ROUTE_DEV) +
        "　<b>部门岗</b>：" + html.escape(ROUTE_BIZ) + "</div>")

    finbot = ("<div class='ribbon'><b>贯穿案例 FinBot（金融风控助手）</b>：全书每章末「FinBot 实战」用同一系统演示本章方法"
              "　|　第六篇风险卡片全程：" 
              "<span class='arr'>生成 Ch36</span> → <span class='arr'>资产 Ch37</span> → "
              "<span class='arr'>门禁 Ch38</span> → <span class='arr'>归档会签 Ch39</span></div>")

    layers = ("<div class='layer'>"
              "<span>L5 通用编排框架</span><span>L4 状态与记忆</span><span>L3 控制平面</span>"
              "<span>L2 执行层 harness</span><span>L1 持久执行底座</span>"
              "<span style='border-color:__AC2__;color:__AC2__'>↑ 评测回流（Ch10）</span></div>")

    # —— 每章结构卡（按篇分组）——
    part_sections = []
    for pi, (name, en, chaps, tag) in enumerate(data):
        cards = "".join(chapter_card(c) for c in chaps)
        part_sections.append(
            "<div class='part'><h2 class='sec' id='p%d'>%s <small style='color:#64748B;font-size:13px;font-weight:400'>%s</small></h2>"
            "<p class='secd'>%s　·　共 %d 章 / %d 幅图</p><div class='pgrid'>%s</div></div>"
            % (pi, html.escape(name), html.escape(en), html.escape(tag), len(chaps),
               sum(c["figs"] for c in chaps), cards))

    nav = "　".join("<a href='#p%d' style='color:%s;text-decoration:none'>%s</a>" % (i, ACCENT, html.escape(n))
                    for i, (n, _, _, _) in enumerate(data))

    doc = ("<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'>"
           "<title>企业级 Harness 工程实践 · 全书内容结构图</title><style>%s</style></head><body><main>"
           "<div class='hero'><div class='kick'>HARNESS ENGINEERING · BOOK MAP</div>"
           "<h1>企业级 Harness 工程实践</h1><div class='sub'>全书内容结构图 —— 由 manuscript 标题结构自动生成（build/gen_map.py）</div>"
           "<div class='line'></div>"
           "<div class='meta'><span>六篇 · 39 章 + 前言 + 附录 A–D</span><span>约 27.9 万字</span>"
           "<span>59 幅图解</span><span>%d 个小节</span></div></div>"
           "<div class='motto'>模型是<b>不确定</b>的，<b>流程</b>必须是<b>确定</b>的 —— Agent = 套在模型外的循环 + 一份接口契约</div>"
           "<h2 class='sec'>全书结构总图</h2><p class='secd'>六篇依赖链 · 金框节点为「决策链」阅读路线站点</p>"
           "%s%s%s%s"
           "<div class='ribbon'><b>篇章导航</b>：%s</div>"
           "%s"
           "<p class='secd' style='margin-top:60px'>结构数据来源：manuscript/ 各章 H2/H3 标题与「核心结论」导读 · 生成于 build/gen_map.py · 中文版为准，EN/JA 版结构一致</p>"
           "</main></body></html>") % (
        CSS, total_h3, "".join(bands), finbot, routes, layers,
        nav, "".join(part_sections))
    out = os.path.join(ROOT, "build", "output", "map.html")
    open(out, "w", encoding="utf-8").write(doc)
    print("map →", out, "%.1f KB" % (os.path.getsize(out) / 1024))


def build_brief():
    cols = []
    for name, en, files, tag in PARTS:
        chaps = [parse(f) for f in files]
        items = []
        for c in chaps:
            key = c["no"]
            if key.startswith("附录"):
                core = APP_BRIEF.get(key[-1], "")
            elif not c["core"]:
                core = "为什么是「工程化地驾驭模型」：把 Agent 当系统来设计"
            else:
                core = c["core"]
            if len(core) > 66:
                core = core[:66] + "……"
            ring = "outline:1.5px solid %s;" % ACCENT2 if key in map(str, ROUTE_DECISION) else ""
            items.append("<div class='bchip' style='%s'><div class='t'><span class='no'>%s</span>%s</div>"
                         "<div class='c'>%s</div></div>" % (ring, html.escape(key),
                                                            html.escape(short_title(c["title"])), html.escape(core)))
        cols.append("<div class='bcol'><h3>%s<i>%s</i></h3>%s</div>" % (html.escape(name), html.escape(en), "".join(items)))

    doc = ("<!DOCTYPE html><html lang='zh-CN'><head><meta charset='utf-8'>"
           "<meta name='viewport' content='width=device-width,initial-scale=1'>"
           "<title>企业级 Harness 工程实践 · 概括版结构图</title><style>%s</style></head><body class='brief'><main>"
           "<div class='hero' style='padding:40px 0 12px'><div class='kick'>BOOK MAP · BRIEF</div>"
           "<h1 style='font-size:34px'>企业级 Harness 工程实践 —— 一屏概括</h1>"
           "<div class='sub'>六篇 39 章 · 每章一句核心结论 · 金框为决策链站点</div><div class='line'></div></div>"
           "<div class='motto' style='font-size:16px'>模型是<b>不确定</b>的，<b>流程</b>必须是<b>确定</b>的</div>"
           "<div style='height:18px'></div><div class='bgrid'>%s</div>"
           "<div class='bfoot'><span><b>决策链</b>：Ch1 → 24 → 29 → 33 → 39（约 2 小时）</span>"
           "<span><b>产研通读</b>：%s</span><span><b>部门岗</b>：%s</span>"
           "<span><b>FinBot 卡片全程</b>：36 生成 → 37 资产 → 38 门禁 → 39 归档</span></div>"
           "<p class='secd' style='margin-top:26px'>完整版（每章一张内容结构图）见 build/map.html · 生成于 build/gen_map.py</p>"
           "</main></body></html>") % (CSS, "".join(cols), ROUTE_DEV, ROUTE_BIZ)
    out = os.path.join(ROOT, "build", "output", "map-brief.html")
    open(out, "w", encoding="utf-8").write(doc)
    print("brief →", out, "%.1f KB" % (os.path.getsize(out) / 1024))


if __name__ == "__main__":
    build_html()
    build_brief()
