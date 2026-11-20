<!-- translated from manuscript/p4-ecosystem/24-五层工具坐标系.md on 2026-11-20 -->
# Chapter 24 The Five-Layer Tool Coordinate System

> **How to read this chapter**: This is the book's master map for tool selection. By the end you should be able to do two things: place any Agent tool into one of the five layers, and judge whether two tools can be used together. The judgment rests on a single maxim — stack only across layers; within a layer, pick one.
> **Original lectures**: Part 3-07 (panorama of same-type tools and combined use)
> **Core takeaway**: **Without layering, every comparison is wrong; stars are a historical vote and last-updated is the present-day vote — fix the layer first, then choose the tool.**

## 24.1 Why Fix the Layer Before Choosing the Tool

First, the verdict: **the root of selection anxiety is not too many tools; it is the lack of a coordinate system.**

The selection scene in the source material has played out on almost every team:

```text
engineer › "LoopX only has 5,583 stars — isn't that too niche?"
engineer › "opencode is at 200k already — should we switch?"
engineer › "claude-flow doesn't turn up in search... is it gone?"
```

Three questions, three mistakes. The first compares stars across layers (control plane against execution layer); the second treats an execution layer as a control plane (expecting opencode to keep a three-day job in check); the third is stale information (`claude-flow` has been renamed `ruflo`, so the old name returns nothing).

None of the three is a judgment problem; all three are **a missing ruler**. This chapter hands you that ruler.

### 24.1.1 "Similar" Means at Least Three Different Things

| Mistake | What it looks like | Consequence |
|---|---|---|
| MIX-1 Cross-layer head-to-head | Putting a 203,642-star execution layer and a 5,583-star control plane on one leaderboard | An order-of-magnitude gap by nature; the conclusion is inevitably "the small one should be dropped" |
| MIX-2 Role mismatch | Treating an execution layer that "does the work for you" as the control plane that "keeps it from going rogue" | After install you discover it keeps no state and enforces no quota |
| MIX-3 Stale information | Names and stars in secondhand articles may both be outdated | After three days of research, two of three candidates have been renamed and one has stopped updating |

The second is the most expensive, because it is not picking the wrong tool — it is picking the wrong **expectation**: you pay for a tool that is great at doing the work, then complain that it cannot keep books.

A concrete counterexample: a team used an execution layer for "daily automated inspections," and after two weeks the script began producing duplicate submissions. The post-mortem found the execution layer itself was fine; the problem was that nothing recorded "where we got to yesterday" — which was the control plane's job. They later bolted on a control plane as well, and the two systems fought over the right to decide "what to do next," which made things messier. **A missing layer cannot be patched by stacking more of the same layer.**

### 24.1.2 The Five-Layer Coordinate System

| Layer | Name | Question it answers | Intuition |
|---|---|---|---|
| L5 | General orchestration frameworks | How to assemble an agent | Blueprints and scaffolding |
| L4 | State & memory layer | What to remember across runs | A notebook |
| L3 | Control plane / loop-orchestration layer | What to do next, when to stop | The shop-floor supervisor |
| L2 | Agent harness execution layer | Who does the work | The worker |
| L1 | Durable-execution base | What if it crashes | Foundation and insurance |

The further up, the more "organization and governance"; the further down, the more "execution and durability." This sense of direction matters more than memorizing every tool name — it decides which way to look when you are missing something.

The five layers are not five parallel buckets; they are a dependency chain: an L5 framework ultimately has to run on some L2 harness; the L3 control plane reads and writes L4 state; the L1 durable base underneath catches L2's failures. **So cross-layer composition is natural, and same-layer composition is a disaster.**

### 24.1.3 The Only Criterion: Do the Two Tools Answer the Same Question?

This is the most time-saving judgment in the whole book:

> **Stack only across layers; within a layer, pick one.**

The criterion is not "do the features overlap" (almost all tools overlap partially) but **whether they answer the same question**. LoopX and ruflo both "orchestrate agents," but one answers "when to stop, who approves" and the other answers "how to parallelize greenfield work" — different questions, stackable in theory; yet both insist on deciding "what to do next" themselves, so they collide at runtime. That is what "same layer" really means: **not identical features, but contending for the same decision right.**

Run them side by side and four things happen, each harder to debug than the last:

- Two control planes fight over the right to decide "what next"; which path is taken depends on who writes first;
- State is written in two places, the accounts never reconcile, and neither side knows the other exists;
- Quotas are counted separately, so caps fail (the daily cap you set constrains only half the consumption);
- When something breaks you don't know whom to ask — both logs look normal.

### 24.1.4 Where the Data Comes From, and Its Scope

Every star count in this chapter is a snapshot of 43 repositories **measured through the GitHub API on 2026-09-04** (the supplementary snapshots for DSH and Pi in Chapter 25 were taken on 2026-09-27; cite according to each table's annotation; the 2026-11-20 recheck deltas are in Appendix D). Three scope notes must be stated up front:

**First, this is a sample, not the full population.** The 43 repositories are a sample of "LoopX-related" projects, not the whole ecosystem. **Second, only static comparison and placement analysis was done** — no per-tool install-and-load testing. To actually adopt one, defer to the official README and run a minimal closed loop in your own repository. **Third, stars change.** Re-verify live data before citing.

The measurement also surfaced three kinds of "roster distortion," which are worth more than the star numbers: **3 repositories have been renamed** (`claude-flow` → `ruflo`, `steveyegge/beads` → `gastownhall/beads`, `block/goose` → `aaif-goose/goose`), **2 now return 404** (not named here to avoid sending traffic to dead repos; see the sampling table in this chapter), and the `ghuntley/ralph` repository does not exist (its original form is a gist), while `microsoft/autogen` has entered maintenance mode, last updated 2026-04. **The old roster cannot be trusted — that is the first finding of the measurement.**

### 24.1.5 The Three-Step Layering Method

Given a new tool, three steps place it in a layer, in under ten minutes total:

**Step one, look at what it reads and writes.** Reads and writes files and commands, executes tasks: L2. Reads and writes "goals / todos / quotas": L3. Reads and writes "facts / preferences / history": L4. Reads and writes "workflow history / event logs": L1. Only provides abstractions and never touches ground itself: L5. **Data shape is more honest than feature claims** — the README will call itself "all-capable," but its state files tell the truth.

**Step two, ask it "if the process restarts, what did it lose?"** Loses nothing: most likely L1 or L3. Loses its current position but keeps the knowledge: L4 plus L2. Loses everything: pure L2. This question beats any architecture diagram, because it forces you to find the persistence boundary.

**Step three, look at its failure mode.** L2 fails by "doing the work wrong"; L3 fails by "not knowing the next step"; L4 fails by "remembering wrong"; L1 fails by "replaying side effects"; L5 fails by "abstractions too weak to change." **Whichever failure you fear most in production, reinforce that layer first.**

After the three steps, go look at stars and you will find most of the agonizing disappears on its own: if two candidates sit in the same layer, comparison is meaningful; if they sit in different layers, the comparison itself is wrong.

## 24.2 L5 General Orchestration Frameworks: How to Assemble an Agent

First, the verdict: **this layer solves "assembling," not "governing"; the higher the abstraction it gives you, the less room you have to change things later.**

| Tool | Stars (2026-09-04) | Positioning |
|---|---|---|
| langchain | 145,612 | The widest abstraction layer, the most complete ecosystem |
| OpenHands | 86,132 | Full-stack agent platform form |
| autogen | 60,795 | Multi-agent conversation framework, now in maintenance mode |
| crewAI | 58,067 | Role-based multi-agent, quick to start |
| langgraph | 41,023 | Graph-as-code, isomorphic to Chapter 8 |
| adk-python | 21,400 | The official agent development kit |

This layer's biggest temptation is "one-stop." But it is not a replacement for LoopX: **they solve "how to assemble"; LoopX solves "how to govern after it has run for days."** A team can perfectly well build the main flow in langgraph and then put a control plane over its multi-day runs — the combination Chapter 27 expands on.

Three lessons for selection:

- **The higher the abstraction, the harder to govern.** The more decisions the framework makes for you, the more holes you must patch at L3. Running a multi-agent demo in three lines of crewAI is easy, but its defaults contain no quota, no lease, no evidence chain.
- **Look at where it keeps "state."** A framework that keeps state in memory must bolt on L4 or L3 to persist across runs; a framework whose state lives in the graph definition (langgraph) is naturally better at replay.
- **Don't pay the abstraction tax for "might need it later."** Chapter 33 gives a harder criterion: if 200 lines of loop can solve it, don't reach for a framework.

This layer has one more distinctive trap: **between the framework's "demo" and your "production" sits an entire set of guardrails.** The official demo runs "write me a Snake game" — it needs no quota, no audit, no recovery. You run "triage FinBot's issues every day" — all three are needed. So when evaluating L5, the thing to inspect is its **extension points** — whether external gates and observability can be attached without forking — not how pretty its API is.

autogen is this layer's best teaching case: 60,795 stars, last updated 2026-04. It proves the other half of this chapter's maxim — **stars are a historical vote; last-updated is the present-day vote.** The biggest risk of a high-star unmaintained project is not that it stops working; it is that it will not evolve with models and protocols.

## 24.3 L4 State & Memory Layer: What to Remember Across Runs

First, the verdict: **choosing a memory layer is not about how much it remembers; it is about forgetting the right things.**

| Tool | Stars (2026-09-04) | Positioning |
|---|---|---|
| mem0 | 64,674 | Memory middleware, lowest integration cost |
| beads | 26,865 | Memory for coding agents, bound to the workflow |
| letta | 24,614 | Stateful Agent platform, memory is part of the platform |

Three philosophies, three ways to use them:

- **mem0 is the plugin form**: your existing system stays untouched; you add a memory read/write layer. For existing systems that only need cross-session memory.
- **beads is the workflow form**: memory is bound to coding tasks; outside the task context it is much less useful. For development pipelines.
- **letta is the platform form**: memory, state, and agent lifecycle delivered together. For teams building from zero and willing to accept platform constraints.

A typical counterexample: a team installed both mem0 and letta, on the rationale that "one stores semantic memory, one stores session state." The result: the same conversation was written to two places, retrieval returned half from each, and the model received two mutually contradictory sets of "facts." This is not a precision problem; it is **a split source of truth** — the same discipline as the "single source of truth" in Chapter 23.

Draw this layer's boundary clearly: **the memory layer remembers "knowledge"; the control plane keeps the "ledger."** "Which calibration the user prefers" is memory; "task-7 verified and passed" is the ledger. The former is fuzzy, decays, and can be merged; the latter is exact, append-only, and must be replayable. Stuff the ledger into the memory layer and you will pay for it at audit time.

## 24.4 L3 Control Plane / Loop-Orchestration Layer: What to Do Next, When to Stop

First, the verdict: **this is the only layer where "small stars, high value" holds, and the layer most easily misled by stars during selection.**

Eleven control-plane entries, all measured:

| Rank | Tool | Stars | Core idea |
|---|---|---|---|
| 1 | ruflo (formerly claude-flow) | 70,395 | Multi-agent swarm orchestration |
| 2 | deepagents | 28,933 | The official batteries-included agent harness |
| 3 | ralph | 21,702 | PRD-driven, stops when done |
| 4 | gastown | 17,923 | Multi-agent workspace manager |
| 5 | ralph-claude-code | 9,619 | Dual-gate exit + circuit breaker + rate limiting |
| 6 | strands harness-sdk | 7,149 | Conceptually the closest to LoopX |
| 7 | LoopX | 5,583 | Governance / quota / handoff / recovery |
| 8 | ralphy | 2,969 | 8 engines + worktree parallelism |
| 9 | continuous-claude | 1,380 | PR-driven loop + CI gating |
| 10 | awesome-ralph | 918 | A resource index (not a tool) |
| 11 | ralph-loop-agent | 830 | Continuous autonomy on the AI SDK |

LoopX ranks **7/11** in its own layer — upper-middle, not obscure. The point of this ranking is not "it is good enough" but **that this layer's overall magnitude is a few thousand to seventy thousand stars**. Compare it against a 203,642-star execution layer and you are comparing audience size, not quality: everyone who writes uses an editor and a terminal, but only people running long jobs need a control plane.

**Why is this layer naturally niche?** Because its users are teams that "already have a loop running and have been burned by it." That population is inevitably two orders of magnitude smaller than "wants to try agents." So in this layer, **stars correlate weakest with maturity, and governance completeness correlates strongest**.

The cross-review of the leaders comes down to four short phrases:

| Tool | Choose it when you want |
|---|---|
| ralph | Speed — get it running first; accept no cost cap, no audit |
| ruflo | Volume — bulk greenfield sweeps; accept parallelism-as-multiplier and weak audit |
| LoopX | Stability / thrift — Gate gating, Quota quotas, Evidence audit trail |
| ralph-claude-code | Thrift — dual gate + circuit breaker + hourly call cap |

One reminder: `awesome-ralph` is a resource index, not a tool, but its presence on the list is itself a portrait of this layer — **this layer has not even reached consensus on "what exists."** That is not a defect; it is a stage. Accept it during selection and you will not expect to find a de facto standard.

## 24.5 L2 Execution-Layer Harnesses: Who Does the Work

First, the verdict: **the execution layer is where stars concentrate most, and the layer where stars should least drive the decision — because its user base is huge while your needs are specific.**

| Tool | Stars (2026-09-04) | One line |
|---|---|---|
| opencode | 203,642 | Open source, client/server, governable |
| claude-code | 143,988 | Full hook lifecycle exposed, highly programmable |
| codex | 121,363 | Stable CLI contract, fits CI |
| goose | 53,895 | Organization has migrated (`aaif-goose/goose`) |
| crush | 27,890 | Terminal interaction form |
| OpenHarness | 15,635 | Teaching and self-build reference |

Three runtime kernels — DeepSeek Harness, Pi, and Muse Code — also land in this layer (Chapter 25 overviews their execution-layer positioning; the deep anatomy is left to Chapter 30).

Selection here cannot rely on leaderboards; it relies on four questions:

1. **Is the CLI contract stable?** Non-interactive execution, structured output, exit-code semantics — if unstable, it cannot enter automation.
2. **What is the permission model?** Tiered sandbox, approval caching, allowlists — they decide what it can touch (Chapter 31 lays out the five boundary models).
3. **Is the context strategy adjustable?** Compaction, on-demand loading, session trees — this decides whether long tasks can survive.
4. **Can a control plane take it over?** Are there hooks, is there a headless mode, can it be invoked from scripts?

The answers to the four questions are far more useful than star counts. opencode's 203,642 stars say it has many users, not that it fits your compliance scenario; codex's 121,363 stars say the ecosystem is mature — what actually picks it is "stable CLI contract + tiered sandbox + official CI integration."

**One anti-pattern: using an execution layer as a control plane.** The symptom is writing one giant custom script around the execution layer, trying to make scheduling, state, and gating happen inside it. The path can be made to work, but you will get a system only its author can maintain — and it has no layer boundary, so any single change may affect everything.

One more criterion here is easy to overlook: **are the defaults suitable for unattended runs?** Interactive tools' defaults usually assume "someone is watching" — a confirmation prompt on error, an "are you sure?" on dangerous operations. With a human watching, those defaults are guardrails; inside a loop, they are blockers. Before picking an execution layer for automation, confirm that these interaction points can be explicitly turned off — not tricked via pipe redirection.

## 24.6 L1 Durable-Execution Base: What If It Crashes

First, the verdict: **this layer looks the least "AI" of the five, but it decides whether you dare let a job run for three days.**

| Tool | Stars (2026-09-04) | Positioning |
|---|---|---|
| temporal | 22,816 | The industry standard, workflow-as-code |
| inngest | 5,805 | Serverless, event-driven |
| restate | 4,375 | Fault-tolerance-first, lightweight |

This layer's key concept is **Durable Execution**: landing each step of a long process as replayable events, resuming from the last step after a crash, and controlling side effects with idempotency and compensation. Chapter 26 gives its state-machine diagram.

The division of labor with L3 must be made clear, or you will easily conclude that "LoopX and temporal are the same thing":

| | Control plane (L3) | Durable base (L1) |
|---|---|---|
| The question it cares about | Should this step be done, who approves, does it count as complete | What if the process dies halfway through this step |
| State form | Goals / todos / gates / evidence / quotas | Workflow history, event logs, compensation records |
| Failure handling | Escalate to a human, switch slices | Replay, retry, compensate |
| Time scale | Days, across sessions | Milliseconds to months |

In one line: **L3 governs "whether to do it"; L1 governs "whether it got done."** The two can be stacked (the source material's combo is LoopX + temporal), and only stacked are they complete — a job that runs for three days needs both "what to do next" and "a crash loses no progress."

A counterexample: a team using only L3 without L1 finds, after the first machine reboot, a todo stuck at running inside `.loopx/`; once the lease expires someone else re-claims it, and the same slice gets done twice — without an idempotent design, the second pass may place a duplicate order. **This is why L1 and L3 are complementary, not substitutes.**

The boundary cuts the other way too: **jobs shorter than ten minutes, where failure just means a re-run, do not need L1.** A durable base is not cheap to adopt — business logic must be written into workflows, every side effect needs an idempotency key, version compatibility must be handled. Paying that cost for a job whose failure is fine to re-run turns a simple problem into a complicated one. The criterion: **when this job fails once, is the cost "run it again" or "unrecoverable"?** The former needs no L1; the latter demands it.

## 24.7 The 43-Repository Measurement and Combination Recipes

First, the verdict: **composition is not installing everything good; it is fixing a single control plane first, then letting every other layer do only its own job.**

![Figure 24-1 The five-layer tool coordinate system](../../figures-en/fig-24-1.svg)

### 24.7.1 The Combination Matrix

| Combination | Holds? | Why |
|---|---|---|
| opencode + LoopX | ✓ cross-layer | Execution × control, each owns one thing |
| LoopX + mem0 / beads | ✓ cross-layer | Ledger × knowledge, no clash of truth sources |
| LoopX + temporal | ✓ cross-layer | Decision × durability, failure handling cleanly divided |
| ralph + beads | ✓ cross-layer | Loop × coding memory |
| langgraph + guardrails | ✓ cross-layer | Graph orchestration × governance |
| LoopX ∥ ruflo | ✗ same layer | Two control planes fight over "what next" |
| LoopX ∥ deepagents | ✗ same layer | Both position themselves as the harness layer |
| mem0 ∥ letta | ✗ same layer | Plugin vs platform, pick one |
| temporal ∥ inngest | ✗ same layer | Same-layer base, pick one |
| ralph ∥ ralph-claude-code | ✗ same layer | Same-lineage variants; pick the variant, not both |

Note the last row: `ralph` and `ralph-claude-code` are same-lineage variants, highly overlapping in features but with different exit and rate-limiting policies. **Running same-lineage variants side by side is the stealthiest kind of waste** — both run, both write logs, the bill doubles, the benefit is zero.

### 24.7.2 Three Recipes

| Recipe | Combination | What it solves first | Cost |
|---|---|---|---|
| The low-effort school | ralph + beads | Fastest way to see "go to sleep and wake up to finished code" | No cost cap |
| The frugal school | ralph-claude-code + guardrails | Dual-gate exit + circuit breaker + hourly cap | Fewer features, narrower capability |
| The compliance school | LoopX + execution layer + mem0 | Governance / audit / handoff all present | Highest integration cost |

Recipes are not rankings. **First confirm which single word is your primary constraint**: "fast," "cheap," or "auditable." Teams that want all three usually end up with none — because in engineering the three pull against each other: fast means fewer gates, cheap means fewer retries, auditable means more audit trail.

### 24.7.3 Five Intake Gates and One Scorecard

Before adopting any new tool, all five gates must pass before production:

| Gate | Question | If it fails |
|---|---|---|
| 1 License | Is commercial use allowed? `NOASSERTION` / `CC-BY-4.0` requires legal confirmation | Do not enter production |
| 2 Freshness | Was it updated within the last three months? | Unmaintained projects do not enter new pipelines |
| 3 Layer | Which layer does it land in? Will it fight an existing tool side by side? | Resolve the overlap first |
| 4 Cost | Is there a hard cap? If not, add one yourself | Add `loop-budget` |
| 5 Exit | Can it be removed at any time? What is the rollback cost? | Use only in experimental environments |

Alongside them, a 5×20-point scorecard: problem fit, governance completeness, maintenance activity, composition friendliness, exit cost. The scoring criteria are pinned down in writing — **a different reviewer reaches a similar conclusion**, and that is the scorecard's real value. The same calibration is used in Chapter 33's six-scenario selection matrix.

### 24.7.4 Adoption Order: Add One at a Time

The source material gives a four-step order, and the order itself is knowledge:

1. **Inventory and place**: put every existing tool into a layer and flag same-layer pairings — those are the ones to cut;
2. **Add only the loop**: get one loop running first; install nothing else;
3. **Add exit and memory**: confirm it knows when to stop, then add beads / mem0;
4. **Add governance**: quotas, gates, and audit come last — by then you already know where the bottleneck is.

Governance before the loop is the common inversion: you configure a pile of gates for imagined problems, then discover the real problem lies elsewhere. **Install everything at once and the usual outcome is "something broke and you don't know which layer"** — worth treating as discipline.

### 24.7.5 Six Principles

| Principle | The opposite | In one line |
|---|---|---|
| Fix the layer first > compare specs | Without layers, every comparison is wrong | Layers are the coordinate system; specs are the scale |
| Last-updated > stars | autogen, 60k stars, already unmaintained | Stars are a historical vote |
| Stack across layers > install everything | Same-layer pairings fight for decision rights | One control plane |
| Guardrails > tools | Tools get swapped; guardrails and evals are what compound | The portable assets live in the guardrails |
| Add one at a time > all at once | Something breaks and you don't know which layer | Order is diagnostic power |
| Exitable > feature-complete | A wrong choice you cannot remove is worse than not installing | Think about uninstalling first |

The last principle deserves one expansion: **being cleanly removable matters more than having many features.** Your technical judgment will sometimes be wrong, and a wrong selection you cannot remove becomes a three-year liability. When assessing "exit cost," ask three questions: Can the data be exported? Are the contracts standard? Is there a second vendor that could take over?

### 24.7.6 Interfaces to the Rest of the Book

This coordinate system does not stand alone; it has three interfaces:

- **Backward to Chapter 22**: the four methodology lectures supply the criteria (enforcement points, clean context, triggers, guardrails); the coordinate system supplies the location. Multiply the two and you get "which segment of my work this tool solves."
- **Forward to Chapters 25–27**: the three tool-tour chapters are grouped by this figure's layers; each chapter covers the concrete tool cards within one layer.
- **Sideways to Chapter 33**: this figure answers "which layer is it in"; Chapter 33 answers "which layers should your scenario pick"; together they form the complete decision chain. In between sits Chapter 29 (the eight decision points), which switches the dimension — it does not ask "which layer," it asks "what are the defaults."

Of the three references, the easiest to miss is the link to Chapter 7: **choosing a multi-agent topology is, at bottom, choosing a scheduling shape within L3.** Supervisor–worker maps to "one control plane + N executors"; group chat maps to "no control plane"; debate maps to "three lanes plus a judge." So the question "should we go multi-agent" should be rewritten, in coordinate-system terms, as "can your L3 keep N executors in check" — if it cannot, multi-agent is an amplifier.

## Chapter Summary

- The five-layer coordinate system has exactly one use: preventing cross-layer comparison. L5 assembles, L4 remembers, L3 governs, L2 works, L1 catches falls — the further down, the more execution and durability.
- The criterion is one sentence: "Do the two tools answer the same question?" — if yes, same layer, pick one; if no, only then can you stack.
- The most counterintuitive fact about this layer: L3 is naturally niche (LoopX's 5,583 ranks 7/11 within its layer, already upper-middle), and stars correlate weakest with maturity here.
- **One line to remember**: fix the layer first, then choose; stack only across layers; within a layer, pick one.

## FinBot in Practice

FinBot's tool list was not chosen in one pass; it was "cut" into shape. The first version had seven items: one execution layer, two control planes, two memories, two bases. One pass with the coordinate system cut three:

- Two control planes (LoopX and a swarm orchestrator) — same-layer pairing; kept LoopX, cut the other;
- Two memories (mem0 and letta) — plugin vs platform, pick one; kept mem0 (self-hostable, satisfying compliance requirements);
- One base (of inngest and temporal, only one kept as a to-evaluate item) — same layer; temporal listed for evaluation, not adopted yet.

The final selection record is only four lines:

```text
Constraints  › Finance scenario · every step auditable · cost is capped · the engine cannot be swapped
L3 pick      › LoopX (governance / quota / handoff / recovery; highest same-layer strength-to-fit match)
L2 pick      › Keep the existing harnesses (Claude Code / Codex both in use; no migration for selection's sake)
L4 pick      › mem0 (cross-session memory, self-hosted to satisfy compliance)
L1 candidate › temporal pending evaluation (crash recovery for long flows; not on the critical path yet)
```

Order is the key: **fix L3 first, then pick L2, and only last fill in L4 and L1.** Reversing it means repeated teardowns — pick the execution layer first and you will find the control plane's gates cannot attach; add memory first and you will find the ledger it stores is recognized by no one.

Two before/after comparisons are worth recording:

**The cost of swapping the execution layer dropped from two weeks to two days.** Because gates, quotas, and audit all live in L3, the execution layer only does the work. This is the cash-flow version of "guardrails > tools": tools are replaceable parts, guardrails are assets.

**The false-positive rate became attributable for the first time.** Feedback like "the triage results are inaccurate" used to be addressed only by tweaking the execution layer's prompts; now it can be localized by layer — insufficient L4 retrieval recall, L3 slices too large, or L2 context compacted away. Chapter 11's triage method is "model wrong / tool wrong / prompt wrong / retrieval wrong"; here it becomes "which layer is wrong" — the same approach from a different angle.

One pitfall we hit: we once wanted to hook up `temporal` immediately, reasoning that "durable execution is a hard requirement." But by the adoption order, step two should have been "add only the loop," and step three "add exit and memory." Hooking up the base first meant L1's compensation logic interfered with L3's replay logic, and one slice got executed twice. **Layering is not just a selection tool; it is also a sequencing tool.**

## Further Reading

- The four methodology lectures (this chapter's upstream criteria): Chapter 22, "Methodology: Superpowers and Loop Engineering"
- How the control-plane layer's leading player operates: Chapter 23, "Control Plane Kernel: LoopX"
- Per-tool cards (this figure expanded): Chapter 25, "Execution and Control Plane Tool Tour"; Chapter 26, "State & Memory Layers and Durable Bases"; Chapter 27, "General Orchestration Frameworks"
- Multi-agent topology and "can N executors be kept in check": Chapter 7, "Pillar Four: Multi-Agent Systems"
- Defaults from another dimension: Chapter 29, "The Eight Decision Points Coordinate System"
- The six-scenario selection matrix and adoption roadmap (this figure's close-out): Chapter 33, "Selection Matrix and Team Adoption"
