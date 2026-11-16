#!/usr/bin/env python3
# 生成 fig-24-1 五层工具坐标系全景大图
layers = [
    # (key, name, question lines, color stroke, fill, band_y, band_h, rows...)
    dict(key="L5", name="L5　通用编排框架", q=["解决「怎么把 agent 搭起来」", "图纸与脚手架"],
         stroke="#2563eb", fill="#eff6ff", y=108, h=96,
         chips=[("langchain", "145,612"), ("OpenHands", "86,132"), ("autogen", "60,795"), ("crewAI", "58,067"),
                ("langgraph", "41,023"), ("adk-python", "21,400")]),
    dict(key="L4", name="L4　状态与记忆层", q=["解决「跨 run 记住什么」", "笔记本"],
         stroke="#0d9488", fill="#ecfdf5", y=214, h=58,
         chips=[("mem0", "64,674"), ("beads", "26,865"), ("letta", "24,614")]),
    dict(key="L3", name="L3　控制平面 / 循环编排", q=["解决「下一步做什么、何时停」", "车间主任 · LoopX 在这一层"],
         stroke="#7c3aed", fill="#f5f3ff", y=282, h=134,
         chips=[("ruflo", "70,395 · 原 claude-flow"), ("deepagents", "28,933"), ("ralph", "21,702"), ("gastown", "17,923"),
                ("ralph-claude-code", "9,619"), ("strands", "7,149"), ("LoopX", "5,583 · 基准"), ("ralphy", "2,969"),
                ("continuous-claude", "1,380"), ("awesome-ralph", "918 · 索引"), ("ralph-loop-agent", "830")]),
    dict(key="L2", name="L2　执行层 harness", q=["解决「谁来干活」", "工人"],
         stroke="#d97706", fill="#fffbeb", y=426, h=112,
         chips=[("opencode", "203,642"), ("claude-code", "143,988"), ("codex", "121,363"), ("goose", "53,895"),
                ("crush", "27,890"), ("OpenHarness", "15,635")],
         note="另有 DSH / Pi / Muse Code 三台运行时内核，亦落此层（第 25 章概览，第 30 章深解剖）"),
    dict(key="L1", name="L1　持久执行底座", q=["解决「挂了怎么办」", "地基与保险"],
         stroke="#cbd5e1", fill="#f8fafc", y=548, h=58,
         chips=[("temporal", "22,816"), ("inngest", "5,805"), ("restate", "4,375")]),
]

W, H = 960, 692
BX, BW = 40, 880          # band x/width
LX = 44                    # left label x
CHIP_X0, CHIP_W, CHIP_H, GAPX, GAPY = 264, 156, 32, 8, 6
NCOL = 4

out = []
out.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 692" width="100%" font-family="\'PingFang SC\',\'Hiragino Sans GB\',\'Microsoft YaHei\',sans-serif">')
out.append('  <title>图 24-1 五层工具坐标系全景（star 为 2026-09-04 GitHub API 实测）</title>')
out.append('  <desc>五层坐标系：L5 通用编排框架 / L4 状态与记忆层 / L3 控制平面 / L2 执行层 harness / L1 持久执行底座，含代表性工具落位与 star 数据。</desc>')
out.append('  <rect x="0" y="0" width="960" height="692" fill="#ffffff"/>')
out.append('  <text x="40" y="38" font-size="20" font-weight="bold" fill="#0f172a">图 24-1　五层工具坐标系全景（43 仓库实测）</text>')
out.append('  <text x="40" y="62" font-size="12" fill="#64748b">越往上越偏「组织与治理」，越往下越偏「执行与耐久」。判据只有一句：两个工具回答的是同一个问题吗？跨层才叠加，同层请二选一。</text>')
out.append(f'  <text x="{LX}" y="96" font-size="12" font-weight="bold" fill="#334155">层 / 回答的问题</text>')
out.append(f'  <text x="{CHIP_X0}" y="96" font-size="12" font-weight="bold" fill="#334155">代表性工具与 star（2026-09-04 GitHub API 快照）</text>')

for L in layers:
    y, h = L["y"], L["h"]
    out.append(f'  <rect x="{BX}" y="{y}" width="{BW}" height="{h}" rx="8" fill="{L["fill"]}" stroke="{L["stroke"]}" stroke-width="1.5"/>')
    if h >= 96:
        ny, qy1, qy2 = y + 30, y + 48, y + 64
    else:
        ny, qy1, qy2 = y + 25, y + 43, None
    out.append(f'  <text x="{LX}" y="{ny}" font-size="13.5" font-weight="bold" fill="#0f172a">{L["name"]}</text>')
    out.append(f'  <text x="{LX}" y="{qy1}" font-size="11" fill="#64748b">{L["q"][0]}</text>')
    if qy2:
        out.append(f'  <text x="{LX}" y="{qy2}" font-size="11" fill="#94a3b8">{L["q"][1]}</text>')
    # chips
    top = y + 14
    for i, (name, star) in enumerate(L["chips"]):
        r, c = divmod(i, NCOL)
        cx = CHIP_X0 + c * (CHIP_W + GAPX)
        cy = top + r * (CHIP_H + GAPY)
        emph = ' stroke="#7c3aed" stroke-width="1.8" fill="#ffffff"' if name == "LoopX" else ' stroke="#cbd5e1" stroke-width="1.2" fill="#ffffff"'
        out.append(f'  <rect x="{cx}" y="{cy}" width="{CHIP_W}" height="{CHIP_H}" rx="6"{emph}/>')
        out.append(f'  <text x="{cx+10}" y="{cy+13}" font-size="11.5" font-weight="bold" fill="#0f172a">{name}</text>')
        out.append(f'  <text x="{cx+10}" y="{cy+26}" font-size="10" fill="#64748b">{star}</text>')
    if L.get("note"):
        out.append(f'  <text x="{CHIP_X0}" y="{y + h - 10}" font-size="10.5" fill="#92400e">{L["note"]}</text>')

out.append('  <text x="40" y="634" font-size="12" font-weight="bold" fill="#0f172a">同层并列的代价：争夺「下一步」的决定权 · 状态写两处对不上账 · 配额各算各的上限失效 · 出问题不知道问谁。</text>')
out.append('  <text x="40" y="656" font-size="11.5" fill="#64748b">star 是历史投票，更新时间才是现状投票；43 个仓库为「与 LoopX 相关」的抽样而非生态全集，引用前请复核实时数据。</text>')
out.append('  <text x="24" y="680" font-size="11" fill="#94a3b8">来源：本书第 4 篇 · 快照 2026-09</text>')
out.append('</svg>')

open('figures/fig-24-1.svg', 'w', encoding='utf-8').write('\n'.join(out))
print('written', sum(len(l['chips']) for l in layers), 'chips')
