# 附录 B　工具速查卡

> 30 个工具 / 内核 + 方法层 2 条（LoopX、Superpowers，不入五层）+ langchain / adk-python 两条框架补充，共 32 行的一页总表。star 数均为 **2026-09 快照**，只反映当时热度，不反映质量与维护状态（autogen 约 6 万 star 已停更是最直接的反例）。层号对应第 24 章五层坐标系；LoopX 与 Superpowers 横切 L2 / L3，不入五层，见「方法层 / 控制平面补充」一节。
>
> **2026-11-20 复核**：三处仓库归属有变（opencode → anomalyco 组织；goose → aaif-goose 组织，Linux 基金会 AAIF 旗下；DSH 确为开源 MIT，此表此前误标闭源），已就地修正；star 数仍保留 2026-09 口径，新快照见附录 D。许可列按第五篇取证口径回填（第 25–27 章）；`NOASSERTION` / `CC-BY-4.0` / 未标注 / 未声明的，商用前必须经法务确认（第 24 章五道引入闸第一闸）。

## L2 执行层 harness —— 解决「谁来干活」

| 工具 | 仓库 | 许可 | star（2026-09） | 一句话记住 |
|---|---|---|---|---|
| opencode | anomalyco/opencode（原 sst/opencode） | MIT | 203,642 | 它干活，它之上的那层才管住它 |
| claude-code | anthropics/claude-code | 未标注 | 143,988 | 最强的执行层，仍需上面那层 |
| codex | openai/codex | Apache-2.0 | 121,363 | 轻量的代价，是能力边界 |
| goose | aaif-goose/goose（原 block/goose，2026-04 捐入 Linux 基金会 AAIF） | Apache-2.0 | 53,895 | 扩展性强，治理需外挂 |
| crush | charmbracelet/crush | NOASSERTION | 27,890 | 体验好，不等于可治理 |
| OpenHarness | 研究原型 | MIT | 15,635 | 研究原型与生产系统是两种东西 |
| DeepSeek Harness | deepseek-ai/deepseek-harness（v0.1 开发者预览，2026-08-13） | MIT | 237,497 | 模型是灵魂，harness 让它持续工作；DSH 把 harness 也拆成了插件 |
| Pi | earendil-works/pi | MIT | 109,720 | 内核小到你读得完，缝隙多到你改得起；没有沙箱，边界要自己画 |
| Muse Code | 闭源托管 | 闭源 | — | 模型与 harness 一起训，事件日志让它断得起，便宜的代价是数据 |

## L3 控制平面 / 循环编排层 —— 解决「下一步做什么、何时停」

| 工具 | 许可 | star（2026-09） | 一句话记住 |
|---|---|---|---|
| ruflo | MIT | 70,395 | 人多好干活，但也更难管 |
| deepagents | MIT | 28,933 | 官方默认答案，省的是起步成本 |
| ralph | MIT | 21,702 | 循环的最小形态：PRD + while |
| gastown | MIT | 17,923 | 先分地盘，再谈协作 |
| ralph-claude-code | MIT | 9,619 | 退出检测，比循环本身更难 |
| strands harness-sdk | Apache-2.0 | 7,149 | 一个给你零件，一个给你发动机 |
| ralphy | 未声明 | 2,969 | 引擎可以换，循环才是本体 |
| continuous-claude | MIT | 1,380 | 让 CI 当第一道门 |
| ralph-loop-agent | Apache-2.0 | 830 | 生态绑定，决定适用面 |

## L4 状态与记忆层 —— 解决「跨 run 记住什么」

| 工具 | 许可 | star（2026-09） | 一句话记住 |
|---|---|---|---|
| mem0 | Apache-2.0 | 64,674 | 补记忆不必换控制平面 |
| beads | MIT | 26,865 | 记忆是插件，不是地基 |
| letta | Apache-2.0 | 24,614 | 有状态是能力，也是运维负担 |

## L1 持久执行底座 —— 解决「挂了怎么办」

| 工具 | 许可 | star（2026-09） | 一句话记住 |
|---|---|---|---|
| temporal | MIT | 22,816 | 要「不丢」用 temporal，要「可控」用 LoopX |
| inngest | NOASSERTION（待复核） | 5,805 | 持久执行不必自建 |
| restate | NOASSERTION（待复核） | 4,375 | 容错是底座能力，不是治理能力 |

## L5 通用编排框架 —— 解决「怎么把 agent 搭起来」

| 工具 | 许可 | star（2026-09） | 一句话记住 |
|---|---|---|---|
| langgraph | MIT | 41,023 | 图解决结构，控制平面解决时间 |
| crewAI | MIT | 58,067 | 角色是组织隐喻，不是控制机制 |
| OpenHands | MIT | 86,132 | 平台解决「能做什么」，控制平面解决「敢不敢跑」 |
| autogen | CC-BY-4.0 | 60,795 | star 高不代表还活着——看最后更新时间 |
| langchain | MIT | 145,612 | 最宽的抽象层，生态最全 |
| adk-python | Apache-2.0 | 21,400 | 官方 agent 开发套件 |

## 方法层 / 控制平面补充 —— 横切 L2 / L3，不入五层

> LoopX 与 Superpowers 横切 L2 / L3，不属五层任一层，单列于此；LoopX 是第四篇主角、详见第 23 章。

| 工具 | 仓库 | 许可 | star（2026-09） | 一句话记住 |
|---|---|---|---|---|
| LoopX | huangruiteng/loopx | Apache-2.0（v0.4.8 起） | 5,583 | 治理 / 配额 / 交接 / 恢复 |
| Superpowers | obra/superpowers | MIT | 286,083 | 每个写代码的 Agent 都需要的工作流（大众消费品） |

## 使用守则

1. **先定层，再选型**：这张表按层分组，就是为了让你先回答「我的问题在哪一层」。
2. **跨层才叠加，同层请二选一**：装两个 L2 执行层会打架；L2 + L3 是标准组合。
3. **star 只入口，不结论**：看最后提交时间、issue 响应、许可证，再看 star。
4. 深度解剖见第五篇（第 29–34 章）；组合矩阵见第 28 章；场景选型见第 33 章。
