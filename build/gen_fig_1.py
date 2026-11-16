# -*- coding: utf-8 -*-
"""生成 fig-1-1（五层知识体系）与 fig-1-2（FinBot 六步）"""
import math, os

OUT = "/Users/kimmking/git/ai-agent-bible/figures"

HEAD = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 {H}" width="100%" '
        'font-family="\'PingFang SC\',\'Hiragino Sans GB\',\'Microsoft YaHei\',sans-serif">\n'
        '  <title>{T}</title>\n  <desc>{D}</desc>\n'
        '  <defs><marker id="ar" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#64748b"/></marker>'
        '<marker id="arv" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
        'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="#7c3aed"/></marker></defs>\n'
        '  <rect x="0" y="0" width="960" height="{H}" fill="#ffffff"/>\n')

# ---------------- fig 1-1 五层知识体系 ----------------
H = 540
s = HEAD.format(H=H, T="图 1-1 五层知识体系", D="底座、支柱、引擎、编排四层自下而上构成依赖，评测作为护栏纵向贯穿所有层。")
s += '<text x="60" y="42" font-size="20" font-weight="bold" fill="#0f172a">图 1-1　五层知识体系：底座 → 支柱 → 引擎 → 编排，评测纵向贯穿</text>\n'
s += '<text x="60" y="64" font-size="12" fill="#64748b">箭头向下表示依赖：上层要成立，下层必须先成立。右侧护栏不占层，它横跨全部四层。</text>\n'

bands = [
    # (y, w, title, sub, stroke, fill, chapters)
    (410, 640, "① 底座　规格 + 文档", "Spec-Driven Development · AGENTS.md / CLAUDE.md", "#2563eb", "#eff6ff", "第 2 章"),
    (330, 520, "② 支柱　上下文 / 工具 / 记忆 / 多体", "看什么 · 做什么 · 记住什么 · 和谁协作", "#0d9488", "#ecfdf5", "第 4–7 章"),
    (250, 400, "③ 引擎　循环 + 提示词", "感知 → 推理 → 动作 → 观察，加一份提示词契约", "#0d9488", "#ecfdf5", "第 3 章"),
    (170, 280, "④ 编排　图工程", "节点 + 边 + 状态，让流程可见可改可回放", "#7c3aed", "#f5f3ff", "第 8 章"),
]
for y, w, t, sub, st, fl, ch in bands:
    x = 480 - w / 2
    s += f'<rect x="{x}" y="{y}" width="{w}" height="66" rx="8" fill="{fl}" stroke="{st}" stroke-width="1.5"/>\n'
    s += f'<text x="{x+20}" y="{y+27}" font-size="15" font-weight="bold" fill="#0f172a">{t}</text>\n'
    s += f'<text x="{x+20}" y="{y+48}" font-size="11.5" fill="#475569">{sub}</text>\n'
    s += f'<text x="{x+w-16}" y="{y+27}" font-size="11.5" fill="{st}" text-anchor="end">{ch}</text>\n'

# 依赖箭头（向下）
for y in (410, 330, 250):
    s += f'<path d="M480,{y+66} L480,{y+78}" stroke="#94a3b8" stroke-width="1.5" marker-end="url(#ar)"/>\n'

# 评测护栏纵向带
s += '<rect x="806" y="170" width="94" height="306" rx="8" fill="#fffbeb" stroke="#d97706" stroke-width="1.5" stroke-dasharray="5 3"/>\n'
s += '<text x="853" y="200" font-size="14" font-weight="bold" fill="#78350f" text-anchor="middle">⑤ 护栏</text>\n'
s += '<text x="853" y="222" font-size="13" font-weight="bold" fill="#b45309" text-anchor="middle">Evals</text>\n'
s += '<text x="853" y="248" font-size="11" fill="#92400e" text-anchor="middle">评测不占层</text>\n'
s += '<text x="853" y="266" font-size="11" fill="#92400e" text-anchor="middle">它横跨</text>\n'
s += '<text x="853" y="284" font-size="11" fill="#92400e" text-anchor="middle">全部四层</text>\n'
s += '<text x="853" y="316" font-size="11" fill="#92400e" text-anchor="middle">构建前定义</text>\n'
s += '<text x="853" y="334" font-size="11" fill="#92400e" text-anchor="middle">运行中回归</text>\n'
s += '<text x="853" y="352" font-size="11" fill="#92400e" text-anchor="middle">结论回流</text>\n'
s += '<text x="853" y="440" font-size="11" fill="#b45309" text-anchor="middle">第 10 章</text>\n'
for y in (203, 283, 363, 443):
    s += f'<path d="M806,{y} L790,{y}" stroke="#7c3aed" stroke-width="1.3" marker-end="url(#arv)" opacity="0.75"/>\n'

# 左侧 RAG 横向能力
s += '<rect x="60" y="170" width="76" height="306" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5"/>\n'
s += '<text x="98" y="205" font-size="13" font-weight="bold" fill="#334155" text-anchor="middle">知识</text>\n'
s += '<text x="98" y="226" font-size="12" font-weight="bold" fill="#475569" text-anchor="middle">RAG</text>\n'
s += '<text x="98" y="252" font-size="11" fill="#64748b" text-anchor="middle">横向能力</text>\n'
s += '<text x="98" y="274" font-size="11" fill="#64748b" text-anchor="middle">既是支柱</text>\n'
s += '<text x="98" y="292" font-size="11" fill="#64748b" text-anchor="middle">也是基建</text>\n'
s += '<text x="98" y="440" font-size="11" fill="#64748b" text-anchor="middle">第 9 章</text>\n'
for y in (203, 283, 363, 443):
    s += f'<path d="M136,{y} L152,{y}" stroke="#94a3b8" stroke-width="1.3"/>\n'

s += '<text x="60" y="506" font-size="12" fill="#0f172a">排错顺序＝层的顺序：规格含糊 → 上下文喂错 → 循环逻辑 → 图编排 → 最后才怀疑模型。</text>\n'
s += '<text x="24" y="530" font-size="11" fill="#94a3b8">来源：本书第 1 篇 · 快照 2026-11</text>\n</svg>\n'
open(os.path.join(OUT, "fig-1-1.svg"), "w", encoding="utf-8").write(s)

# ---------------- fig 1-2 FinBot 六步 ----------------
H = 620
CX, CY, R = 470, 320, 205
nodes = [
    ("① 读文档", "AGENTS.md：格式、单位、禁语", "#2563eb", "#eff6ff"),
    ("② 读规格", "把「异常」译成可判定条件", "#2563eb", "#eff6ff"),
    ("③ 循环推理", "查账户 → 查流水 → 查规则", "#0d9488", "#ecfdf5"),
    ("④ 调工具 · 写草稿", "失败重试 + 标注；中间结论入 scratch", "#0d9488", "#ecfdf5"),
    ("⑤ 图编排分支", "分批查询 / 高危跳人工", "#7c3aed", "#f5f3ff"),
    ("⑥ 评测守护", "schema 校验 + 无据不答", "#d97706", "#fffbeb"),
]
pos = []
for i in range(6):
    a = math.radians(-90 + i * 60)
    pos.append((CX + R * math.cos(a), CY + R * math.sin(a)))

s = HEAD.format(H=H, T="图 1-2 FinBot 一次运转的六步", D="六步对应第一篇六章：文档、规格、循环、工具与记忆、图编排、评测。")
s += '<text x="60" y="42" font-size="20" font-weight="bold" fill="#0f172a">图 1-2　FinBot 一次运转的六步：每一步对应一章</text>\n'
s += '<text x="60" y="64" font-size="12" fill="#64748b">输入「查一下账户 A8821 最近 7 天有没有异常」→ 输出一份带证据 ID 的报告。</text>\n'

s += f'<circle cx="{CX}" cy="{CY}" r="128" fill="#f8fafc" stroke="#e2e8f0" stroke-width="1.5"/>\n'
s += f'<text x="{CX}" y="{CY-22}" font-size="15" font-weight="bold" fill="#0f172a" text-anchor="middle">FinBot</text>\n'
s += f'<text x="{CX}" y="{CY+2}" font-size="11.5" fill="#64748b" text-anchor="middle">金融风控助手</text>\n'
s += f'<text x="{CX}" y="{CY+26}" font-size="11.5" fill="#64748b" text-anchor="middle">3 个只读工具</text>\n'
s += f'<text x="{CX}" y="{CY+50}" font-size="11.5" fill="#64748b" text-anchor="middle">25 min → 6 min</text>\n'

W, Hh = 186, 58
for i, ((x, y), (t, sub, st, fl)) in enumerate(zip(pos, nodes)):
    s += f'<rect x="{x-W/2:.1f}" y="{y-Hh/2:.1f}" width="{W}" height="{Hh}" rx="8" fill="{fl}" stroke="{st}" stroke-width="1.5"/>\n'
    s += f'<text x="{x:.1f}" y="{y-6:.1f}" font-size="13.5" font-weight="bold" fill="#0f172a" text-anchor="middle">{t}</text>\n'
    s += f'<text x="{x:.1f}" y="{y+15:.1f}" font-size="10.5" fill="#475569" text-anchor="middle">{sub}</text>\n'

# 相邻节点间的箭头（沿圆周外侧的短弧）
for i in range(6):
    a1 = math.radians(-90 + i * 60 + 17)
    a2 = math.radians(-90 + (i + 1) * 60 - 17)
    rr = R + 2
    x1, y1 = CX + rr * math.cos(a1), CY + rr * math.sin(a1)
    x2, y2 = CX + rr * math.cos(a2), CY + rr * math.sin(a2)
    s += f'<path d="M{x1:.1f},{y1:.1f} A{rr},{rr} 0 0 1 {x2:.1f},{y2:.1f}" fill="none" stroke="#94a3b8" stroke-width="1.6" marker-end="url(#ar)"/>\n'

s += '<text x="60" y="560" font-size="12" fill="#0f172a">出口三条：任务达成（schema 通过）· 预算耗尽（12 拍）· 需人介入（高危或低置信）。</text>\n'
s += '<text x="60" y="582" font-size="11.5" fill="#64748b">第 3 章讲 ③ 的循环，第 8 章讲 ⑤ 的分支，第 10 章讲 ⑥ 的门禁。</text>\n'
s += '<text x="24" y="608" font-size="11" fill="#94a3b8">来源：本书第 1 篇 · 快照 2026-11 · 时长为教学口径</text>\n</svg>\n'
open(os.path.join(OUT, "fig-1-2.svg"), "w", encoding="utf-8").write(s)

import xml.etree.ElementTree as ET
for f in ("fig-1-1.svg", "fig-1-2.svg"):
    ET.parse(os.path.join(OUT, f))
print("OK 两张图已生成且良构")
