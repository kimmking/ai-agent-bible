<!-- translated from manuscript/p4-ecosystem/25-执行层与控制平面工具巡礼.md on 2026-11-20 -->
# Chapter 25 Execution and Control Plane Tool Tour

> **How to read this chapter**: When you finish this chapter, you will hold comparison cards for 18 tools, one cell per question: which layer it sits in, what it fills in, and what it will fight with. The three things that most often stall a selection — "are these the same kind," "can the high-star one work," "if I install two, who decides" — all get actionable answers here.
> **Original lectures**: Part 3-08 ~ 3-16 (nine control-plane lectures), Part 3-20 ~ 3-25 (six execution-layer lectures), Part 3-34/36/38 (runtime kernel overview)
> **Core takeaway**: **The execution layer decides "can it be done"; the control plane decides "dare we run it." Selection is not picking the strongest — it is picking the ones that do not fight.**

First, the verdict: **of the 18 tools in this chapter, not one is "better" — each is only "better fitted."**

The previous chapter gave the coordinate system; this one takes apart the tools of the L3 and L2 layers one by one. They share a chapter because the relationship between these two layers is the easiest to get wrong: some treat opencode as "another LoopX," some treat ralph as "a lightweight Claude Code," and then conclude "close enough, pick either." In fact they answer entirely different questions — one is "who does the work," the other is "what to do next, when to stop." Different questions mean different scoring dimensions; a comparison that mixes them is necessarily wrong.

Every tool gets the same eight-cell card (a few fields may vary by layer): Positioning, Minimal closed loop, Key features, Relationship to the control plane, Fit and non-fit, Pairings, Pitfalls and guardrails, One line to remember. Filling all eight cells is not for tidiness; it is so that **only content in the same cell is comparable** — read just the "Pitfalls and guardrails" row and you can sweep the risk surface of all 18 horizontally; read just the "Relationship to the control plane" row and you can decide whether it needs an L3 alongside.

A reading-order suggestion: first read the form keywords in **Positioning** to judge whether it is your kind of tool; then jump to **Relationship to the control plane** to see whether it would fight your existing L3 for the steering wheel; finally read **Pitfalls and guardrails**, which usually contains exactly the step you will trip on. The middle three cells (Minimal closed loop, Key features, Fit and non-fit) can wait until you have decided to trial it.

One scope note up front: stars and last-updated are a GitHub API measurement snapshot from 2026-09; this chapter gives no benchmarks and no "who is stronger" ranking. Tools labeled NOASSERTION, CC-BY-4.0, or unlabeled require legal confirmation before commercial use — this is the first of Chapter 24's five intake gates and is not re-argued here.

## 25.1 Control Plane / Loop-Orchestration Layer (9)

**This layer shares exactly one question: what to do next, and when to stop.** The nine tools' answers span enormously — from "one while loop" to "swarm scheduling of a crowd of Agents," from "advance to the next round only when CI goes green" to "give each Agent its own turf." Such widely different answers still count as one layer because they all decide the **pace of progress**, not edit files.

The converse holds too: any mechanism that "decides the pace" can exist only once. With two active at once they do not back each other up; they interrupt each other — one says continue, one says stop, and the Agent receives two instructions that are both valid. That is what Chapter 24's "same layer, pick one" means at runtime.

One more easily missed observation: every tool in this layer quietly defines "done." ralph says done is all stories green; continuous-claude says done is CI green; ralph-claude-code says done is tests passing with no consecutive idle spinning. Three different definitions, so they cannot be active at the same time — not technically impossible, semantically impossible. Choosing an L3 is, in essence, choosing a definition of "done."

![Figure 25-1 Selection decision tree for the six execution-layer and nine control-plane tools](../../figures-en/fig-25-1.svg)

| Tool | Form keywords | Stars (snapshot 2026-09) | License | Last updated |
|---|---|---|---|---|
| ruflo | Multi-agent swarm orchestration | 70,395 | MIT | 2026-09-03 |
| deepagents | Official preset defaults | 28,933 | MIT | 2026-09-04 |
| ralph | PRD + minimal while loop | 21,702 | MIT | 2026-02-02 |
| gastown | Multi-agent workspace management | 17,923 | MIT | 2026-09-03 |
| ralph-claude-code | Dual-gate exit + circuit breaker + rate limiting | 9,619 | MIT | 2026-07-18 |
| strands harness-sdk | End-to-end controllable SDK | 7,149 | Apache-2.0 | 2026-09-03 |
| ralphy | Engine-agnostic loop shell | 2,969 | Undeclared | 2026-02-05 |
| continuous-claude | PR + CI gating | 1,380 | MIT | 2026-08-24 |
| ralph-loop-agent | AI SDK outer loop | 830 | Apache-2.0 | 2026-01-08 |

### 25.1.1 ruflo: From "One Agent Running the Loop" to "a Crowd of Agents Dividing the Work"

**Positioning**. ruvnet/ruflo (formerly claude-flow), 70,395 stars (snapshot 2026-09), MIT, last updated 2026-09-03. The official description is blunt: upgrade "one Agent running the loop" into "a crowd of Agents running it with a division of labor." It does not write code itself; it splits tasks across a crowd of Agents pushing forward in parallel. It is the highest-starred project in the L3 layer.

**Minimal closed loop**. Three steps: install the CLI and initialize the project config; define the swarm topology (how many workers, each one's responsibility); first run one small task with 1 worker, confirm the output is mergeable, then raise parallelism to 2. The criterion: start parallelism at 2, don't jump straight to 8. To judge whether it is worth trying, one question suffices: is your task "12 modules changed simultaneously" or "1 module changed 12 times"? Only the former needs a swarm; for the latter, a single Agent plus a loop is cheaper.

**Key features**. Four terms form one closed loop: swarm over singleton (multiple Agents each take a chunk of tasks, coordinated by the orchestration layer), shared memory (the Agents need one source of facts, or each talks past the others), parallel workflows (multiple streams advancing at once), hooks extension points (insert custom logic at key nodes). Remove any one link and parallelism degenerates into a pile of private guesses — with no shared facts, four workers produce four mutually contradictory conclusions, and merging costs more than running serially.

**Relationship to the control plane**. Same-layer competitor, standing at the "strong scheduling, weak governance" end. It is strong at scheduling, parallel throughput, and bulk-refactor speed; LoopX is strong at quotas and gates, decision audit trails, and human-machine tiering. Install both and you get a dual control plane: no one can say who decides "what next," and quotas are counted separately. There is an even stealthier gap — **after parallelization, "who merges first" has no answer**, and in parallel scenarios that is precisely where things break most easily.

**Fit and non-fit**. Fit: one-off bulk code refactors, parallel multi-module greenfield work, scenarios with no strong audit-trail requirements yet. Non-fit: quota budgets and hard cost caps are needed, finance scenarios requiring traceable audits, core paths where a wrong change is extremely costly.

**Pairings**. ruflo + beads: give each worker long-term memory. ruflo + a set of guardrails (Chapter 22): fill in the cost cap it lacks. ruflo + LoopX installed together is not advised — their responsibilities overlap. If both must coexist, demote ruflo to "parallel executor": let it take tasks, but never let it decide whether to continue.

**Pitfalls and guardrails**. Three pitfalls. First, the rename: claude-flow became ruflo; old links redirect, but searching the old name finds nothing. Second, cost: parallelism is the burn multiplier — double the workers and tokens and conflicts both double. Third, calibration: a substantial part of 70,395 is historical stars accumulated during the claude-flow era — stars are a stock metric, not current activity.

**One line to remember**: more hands make the work faster but also harder to manage — the bigger the horsepower, the more you need brakes.

### 25.1.2 deepagents: The Official Team Thought the Defaults Through

**Positioning**. langchain-ai/deepagents, 28,933 stars (snapshot 2026-09), MIT, last updated 2026-09-04. Official description: "The batteries-included agent harness" — pre-installing what "an agent harness should have": planning, a file system, subagents. Its value is not a novel idea; it is not having to assemble it yourself.

**Minimal closed loop**. Install the official package and start an agent with default config; connect your model and tools; run a 2-hour-scale task. The key observation is not "how well does it work" but "when it gets stuck, is there an exit mechanism." While it runs, jot down three things: at which step it starts repeating, whether it self-checks when repeating, and what finally stops it. These three say more than any capability description.

**Key features**. Batteries included (common capabilities preset, low startup cost), officially maintained (LangChain team, steady iteration cadence), subagents supporting task dispatch and parallelism, designed for long-horizon tasks. Its three preset capabilities actually mirror the conclusions of this book's first three parts: plan-then-act maps to Chapter 2's Spec-Driven Development, the unified file-system abstraction maps to Chapter 4's context governance, subagent dispatch maps to Chapter 7's multi-agent systems. In other words, **it turned other people's hard-won experience into default configuration**.

**Relationship to the control plane**. Same-layer competitor, of the "official default answer" school. It thinks through "how to assemble" for you, but does not handle governance, quotas, or human-machine gating — that half you fill in yourself. The price of defaults lives here too: the defaults may not fit you, and the thick abstraction makes them hard to change.

**Fit and non-fit**. Fit: just starting with Agents and not wanting to assemble your own; already inside the LangChain stack; running a PoC first to validate feasibility. Non-fit: you already have a self-built harness and only want to add governance; vendor neutrality is required; strong compliance-audit scenarios.

**Pairings**. + beads or mem0 for external memory, the most common combo; + a set of guardrails to add quotas and exit detection yourself; running it side by side with LoopX is not advised — both are at the harness layer; pick one as the base.

**Pitfalls and guardrails**. Ecosystem coupling (high stack-switching cost); thick abstraction — debugging means punching through multiple layers; no quotas or gates, so cost caps for long-running tasks must be self-built.

**One line to remember**: the official default answer saves startup cost; "how to govern" still needs filling in yourself.

### 25.1.3 ralph: One while Loop plus One PRD

**Positioning**. snarktank/ralph, 21,702 stars (snapshot 2026-09), MIT, last updated 2026-02-02. It is this field's intellectual origin: split the PRD into stories, complete one per round, until all are green. Minimal, effective, and entirely ungoverned.

**Minimal closed loop**. Write a PRD.md, split into small stories each independently completable; prepare the loop script + your coding Agent; first run 3 stories and inspect each round's output by hand. Story granularity is the key: too big and it cannot finish; too small and it loses meaning.

**Key features**. PRD-driven (the progress sheet is the spec document itself), context cleared every round (naturally resists context pollution and goal drift), minimal and copyable (the core is one loop script), stop-when-done (explicit termination condition: all stories green).

Its anti-drift mechanism deserves a separate note because it is counterintuitive: **it relies not on memory but on forgetting**. Every round opens a fresh session; context starts from zero, reading only the PRD and the code's current state. This keeps the model from being led astray by the previous round's failed approach, and from treating mid-run conclusions like "I tried X and it didn't work" as facts. The price is repeated reading — every round re-understands the codebase, and tokens are spent there. The whole loop skeleton compresses into six lines of pseudocode:

```text
story = the first incomplete item in the PRD
while story exists:
    open a fresh session (reading only the PRD and the current code)
    implement → run tests → commit
    mark the story done, or return it unchanged
```

**Relationship to the control plane**. Same-layer competitor, the minimal viable form. It is strong at simplicity, drift resistance, and transparent progress; LoopX is strong at quotas, recovery, and handoff. The lectures list "Ralph + LoopX" as the most natural stack, but strictly by layering both sit in L3 — the practical move is to demote Ralph to a **loop shell** (a script), keeping only its PRD idea and handing quotas and gating to LoopX.

**Fit and non-fit**. Fit: a first attempt at long-horizon Agents, tasks whose PRD can be split cleanly, validating "go to sleep and wake up to finished code." Non-fit: hard cost caps are needed, exploratory tasks whose PRD cannot be written clearly, finance-grade audit and traceability.

**Pairings**. + beads to shore up the cross-round memory gap; + guardrails to add exit detection yourself (the cheapest option when you don't want a new tool); embedded in LoopX as a loop shell.

**Pitfalls and guardrails**. No cost cap — an infinite loop burns money until the tokens run out; no stuck detection — an unfinishable story spins in place; last updated 2026-02, six months without an update — evaluate maintenance activity before adopting.

**One line to remember**: the loop's minimal form is PRD + while; the hard part has always been making it know when to stop.

### 25.1.4 gastown: Divide the Turf First, Then Talk Collaboration

**Positioning**. gastownhall/gastown, 17,923 stars (snapshot 2026-09), MIT, last updated 2026-09-03. The official description is one line: "multi-agent workspace manager". It solves concurrency's physical problem: several Agents changing code at once without stepping on each other. It manages "turf," not "process."

**Minimal closed loop**. Draw workspace boundaries by module; let each Agent change things only within its own turf; agree on merge order and the conflict handler. The clearer the boundaries, the higher the parallel payoff. Boundaries should be drawn not by directory structure but by "who will edit this file at the same time" — the two often disagree, and only the latter is useful.

**Key features**. One plot per person (each Agent gets an independent workspace), concurrency isolation (physical isolation is far cheaper than post-hoc merge conflicts), a manager's view (looking down at who sits on which plot), lightweight adoption (does not change how you use your existing Agents).

The cost equation behind it is worth memorizing: **merge conflicts are after-the-fact costs; drawing turf is an up-front cost**. Two Agents editing the same file means a human reads both diffs afterward and decides which lines survive; agreeing on directories in advance is one five-minute conversation. As scale grows, the latter is far cheaper — which is why it earns its own slot in the layer lineup.

**Relationship to the control plane**. Strictly speaking it is an **adjacent layer**: it manages turf, not process. That is exactly what makes it the cleanest pairing with LoopX — turf is turf, process is process, no overlapping duties. It appears in the L3 list, but its position is more like a block between L2 and L3: once the turf is divided, who goes first, who exceeds budget, who should stop — still no one answers.

**Fit and non-fit**. Fit: multiple Agents editing the same repo at once, large refactors with clear module boundaries, teams already sick of merge conflicts. Non-fit: single-Agent scenarios (a sledgehammer for a fly), code with fuzzy module boundaries and heavy coupling, cases needing governance but not parallelism.

**Pairings**. + Ralph: divide the turf, then each runs its own loop; + LoopX: non-overlapping duties; + beads: one long-term memory per workspace (both belong to the gastownhall organization, so they pair most smoothly).

**Pitfalls and guardrails**. Rename: steveyegge → gastownhall; searching the old name finds nothing. Unclear boundaries equal no isolation, and heavily coupled repos see limited benefit. The biggest misconception is "isolation ≠ governance" — not clashing does not mean it is done right.

**One line to remember**: divide the turf first, then talk collaboration; whether it is done right and whether to stop belong to another layer.

### 25.1.5 ralph-claude-code: Exit Detection Is the Hard Part

**Positioning**. frankbria/ralph-claude-code, 9,619 stars (snapshot 2026-09), MIT, last updated 2026-07-18. Official description: Ralph's loop + dual-gate exit detection + circuit breaker + rate limiting. If Ralph proved the loop is feasible, this one proves "exit detection is the hard part."

**Minimal closed loop**. Prepare the PRD and the Claude Code environment; set the hourly call cap and the failure threshold; deliberately create an unfinishable story and verify whether it stops. The order cannot be reversed: verify exit first, then let it run long with confidence. Do not set the failure threshold tighter than the longest story, or a normally slow task gets misjudged as stuck and the circuit breaker becomes the main failure source.

**Key features**. Dual gate: a done signal (all stories green + tests passing) and a stuck signal (N consecutive rounds without effective progress), watching both dimensions; circuit breaker: break and report once consecutive failures hit the threshold; rate limiting: hourly call count capped.

Why "dual" and not "single"? Because the two misjudgments are asymmetric: the done signal can false-positive (tests pass, but the requirement was misunderstood), and the stuck signal can false-negative (each round makes a tiny sliver of progress, so it looks alive). Watching either side alone misses cases, so the two stand in an "and" relation — any anomaly stops it, preferring one stop too many.

**Relationship to the control plane**. Same-layer competitor, the most solidly engineered of the nine. Strong: the most reliable exit detection, a hard cost cap, config that takes effect immediately. Weak: **caps without an audit trail** — you know how much was spent, not why. Audit and cross-person handoff remain blank.

**Fit and non-fit**. Fit: worried about infinite loops burning money, already using Claude Code, wanting a guardrail loop that works immediately. Non-fit: not using Claude Code (it supports only this one engine), needing audit and cross-person handoff, wanting cross-engine unified governance.

**Pairings**. + beads: exit detection is in place, now add long-term memory; + the guardrail checklist (same intellectual lineage, mutually corroborating); pick one versus LoopX — both govern, but this one is bound to Claude Code.

**Pitfalls and guardrails**. Bound to a single engine — switch engines and you switch tools; caps without an audit trail; last updated 2026-07, two months without an update — watch its maintenance status.

**One line to remember**: running is the entry bar; knowing when to stop is what earns production.

### 25.1.6 strands harness-sdk: One Hands You Parts, the Other Hands You an Engine

**Positioning**. strands-agents/harness-sdk, 7,149 stars (snapshot 2026-09), Apache-2.0, last updated 2026-09-03. Official description: "Build an agent harness and control it end-to-end. Any model, any cloud." — which is almost LoopX's definition. The difference is form: strands gives you an SDK (parts), LoopX gives you a kernel (an engine); one you assemble yourself, the other runs once installed.

**Minimal closed loop**. Pick your language (Python / TypeScript) and model; assemble your own harness per the SDK; fill in state persistence and exit conditions. Estimate the engineering effort before step two: the SDK's freedom has a price.

**Key features**. End-to-end control (every layer from model calls to state management is yours to touch), dual-language support, model-agnostic (any model, any cloud), production-oriented.

The word "SDK" needs unpacking: it hands you a set of building blocks, and the assembly work is on your side. So cost is estimated in **person-months**, not "days to integrate." A runnable demo takes two days; a production-grade harness usually takes months — the gap is state persistence, exit conditions, error handling, and decision audit trails, four things that happen to be outside the SDK's scope. One self-check signal: if you are writing the "read state → decide the next step → write state" glue for the third time, what you actually want is not an SDK; it is a control plane.

**Relationship to the control plane**. The competitor conceptually closest to LoopX. Their strengths are nearly mirror images: strands offers freedom and neutrality; LoopX offers out-of-the-box and governance. To decide which to pick, one question suffices: **do you lack freedom, or lack hands to write it?**

**Fit and non-fit**. Fit: you want end-to-end control and are willing to write it yourself, you have a dedicated engineering team to maintain the harness, your stack is Python / TypeScript. Non-fit: you want out-of-the-box, you lack the staff to maintain a self-built harness, you want governance without rebuilding.

**Pairings**. + mem0: pair the self-built harness with an external memory layer; + temporal: use a durable-execution engine as the state base; weigh against LoopX — freedom picks strands, ease picks LoopX.

**Pitfalls and guardrails**. An SDK is not a finished product — "end-to-end control" means writing end-to-end yourself; governance must be implemented from zero, quotas and gates all self-built; a self-built harness is long-term debt — do not underestimate the maintenance cost.

**One line to remember**: choosing strands is choosing freedom, choosing LoopX is choosing ease — first be clear about which one you lack.

### 25.1.7 ralphy: The Engine Is Swappable; the Loop Is the Thing

**Positioning**. michaelshimeles/ralphy, 2,969 stars (snapshot 2026-09), license undeclared, last updated 2026-02-05. A pragmatic variant of the Ralph idea: abstract away the engine — Claude Code, Codex, OpenCode, Cursor, Qwen, Droid all run — with git worktree parallelism besides. It answers the reality that "everyone on the team uses a different coding Agent."

**Minimal closed loop**. Confirm your engine is on the supported list; prepare the PRD and the worktree strategy; trial-run in small batches and verify the parallelism does not collide. A personal project — do a compliance check before production use.

**Key features**. Multi-engine adaptation (one thin adapter layer; swapping the engine underneath does not touch the top), worktree parallel isolation (one worktree per story), PRD-driven, core logic simple to read and modify.

That "thin adapter" layer is worth studying: the top is fixed at four steps — "pick story → open session → verify → mark" — and the bottom is a replaceable engine call. Supporting a seventh engine means adding one more adapter; not one line of loop logic changes. This is the classic separation of "change points" from "stable points" — **the loop is the stable point, the engine is the change point**. The same thinking shows up in gastown's worktrees, evidence that "one workspace per story" is becoming standard equipment for long-running loops.

**Relationship to the control plane**. Same-layer competitor, the engine-agnostic variant. Strong: portability and simplicity. Weak: no governance at all, undeclared license, unclear maintenance status. It proves one valuable thing: loop and engine can decouple. It does not prove governance can decouple too — that part it simply gave up on.

**Fit and non-fit**. Fit: teams whose engines are not unified, adding a loop without changing engines, wanting to read the loop source and modify it yourself. Non-fit: production environments (license undeclared), needing governance and audit, requiring active maintenance.

**Pairings**. + beads to fill the cross-round memory gap; + guardrails to add exit and rate limiting yourself; going straight to production is not advised — assess license and maintenance status first.

**Pitfalls and guardrails**. License undeclared — confirm authorization before commercial use; no updates since 2026-02, maintenance activity in doubt; no governance at all — cost and exit both must be self-added.

**One line to remember**: the engine can be swapped; the loop is the thing — but abstracting governance away too is another matter entirely.

### 25.1.8 continuous-claude: Let CI Be the First Gate

**Positioning**. AnandChowdhary/continuous-claude, 1,380 stars (snapshot 2026-09), MIT, last updated 2026-08-24. Official description: "Ralph loop with PRs: creating PRs, waiting for checks, and merging". Its smartest move is handing gating to CI: each round produces a PR, CI must pass before merging, green before the next round.

**Minimal closed loop**. Confirm the repo's CI is reliable and fast enough; configure branch protection — auto-merge must not bypass review; set three-dimensional cost caps (time / rounds / call volume), then trial-run in small batches. If CI is slow, this loop's experience will be bad.

**Key features**. PR as the unit of delivery (each round's output is a reviewable PR), CI as the gate (merge only when green, stop when red), auto-merge, three-dimensional cost control.

Handing gating to CI carries three implicit preconditions; miss one and it degenerates into ritual: judgments must be reliable (the tests actually cover the change's risk surface), fast (waiting two hours per round kills the loop), and branch protection must be unbypassable (or "merge only when green" becomes "green gets manually shoved in anyway"). All three are organizational problems, not tool problems — that is this school's real bar.

**Relationship to the control plane**. Same-layer competitor, the "CI as gate" school. Its philosophy is worth stealing: **the best gate is the one that already exists and is already trusted**. But its weakness sits in the same place — gating without an audit trail: you know it passed, not why it passed. The difference from ralph-claude-code fits in one line: one judges externally (CI), one judges internally (gates). External judgment is more objective but slower; internal judgment is faster but depends on the honesty of self-checks.

**Fit and non-fit**. Fit: a mature and fast CI system, wanting every round's output to be reviewable, wanting gating via existing machinery. Non-fit: slow or unstable CI, no branch-protection regime, needing audit-grade traceability.

**Pairings**. + LoopX: CI gating and governance gating can be joined (CI judges "can it enter main," LoopX judges "should we keep running"); + the guardrail checklist (fully aligned in philosophy, directly applicable); + beads for cross-round memory.

**Pitfalls and guardrails**. Auto-merge carries the highest risk — branch protection and review rules are mandatory; strongly dependent on CI quality — unreliable CI makes the gate decorative; gating without an audit trail.

**One line to remember**: hand the "can it enter main" judgment to CI, not to the Agent itself.

### 25.1.9 ralph-loop-agent: Ecosystem Binding Decides the Use Cases

**Positioning**. vercel-labs/ralph-loop-agent, 830 stars (snapshot 2026-09), Apache-2.0, last updated 2026-01-08. The same Ralph idea transplanted into the Vercel AI SDK ecosystem: an outer loop + completion checks. Its value is proving the pattern is independent of language and framework; the price is ecosystem binding.

**Minimal closed loop**. Confirm your project is already inside the Vercel AI SDK ecosystem; read its source once as a reference implementation; if production use is intended, assess maintenance activity first. The better-recommended path: read its idea and implement the loop yourself.

**Key features**. AI SDK native, outer loop (does not invade the agent's internal logic), evaluates the distance to the goal every round, lean code suited as a study sample.

The "outer loop" design choice is worth a note: the loop wraps around the agent call without touching the internal implementation. The benefit: swapping agent implementations leaves the loop untouched. The cost: it cannot see the agent's internal intermediate state, so completion must be judged from external signals only — which is why its definition of "done" must stay coarse, usually "did this round produce a decidable change."

**Relationship to the control plane**. Same-layer competitor, ecosystem-bound type. Its strengths: seamless ecosystem fit and lightness. LoopX's side: maturity, governance capability, and neutrality across multiple harnesses.

**Fit and non-fit**. Fit: already in the Vercel AI SDK ecosystem, wanting to read a lean loop implementation, JS/TS-stack PoCs. Non-fit: non-JS stacks, long production runs, needing governance capability. What 830 stars indicates is interesting: the pattern's portability has been validated, but its ecosystem niche never grew — projects like this are better as teaching material than as dependencies.

**Pairings**. Reading the source as a study sample is worth more than using it directly; + guardrails to add exit and rate limiting yourself; production use is not advised.

**Pitfalls and guardrails**. No updates since 2026-01, nearly 9 months of silence; 830 stars means a small community with few people to ask; bound to the Vercel AI SDK, cross-stack reuse is costly.

**One line to remember**: first look at where your ecosystem is; then look at how hot it is.

### 25.1.10 How to Remember the Nine: Four Groups, Not Nine Names

**Memorizing the nine tools as four groups beats memorizing nine names.**

- **The minimal-loop school**: ralph / ralphy / ralph-loop-agent. One idea in three hosts (bare script, multi-engine shell, AI SDK), all repeating the same message: "the loop was never complicated."
- **The guardrail school**: ralph-claude-code / continuous-claude. The former builds exit detection into dual gates, the latter hands gating to CI; both answer "how to stop."
- **The parallelism school**: ruflo / gastown. One manages task allocation, one manages turf division; both amplify throughput, and both amplify the radius of losing control.
- **The defaults school**: deepagents / strands. One hands you installed defaults; one hands you the parts for installing defaults.

Behind the four groups runs one common rule: **the higher the governance completeness, the lower the stars.** Not a coincidence — governance is a narrow need, bustle is a broad need, and stars measure bustle. So Chapter 24's "last-updated > stars" must be enforced especially hard in this layer: three of the nine stopped updating in the first half of 2026.

One more cross-cutting observation: of the nine, not a single one treats "audit trail" as a design goal. The guardrail school's two deliver **caps** (how much spent, how long running), not **justification** (why this was decided). That is not poor engineering — audit trails presuppose one thing: the control plane must know what the global goal is; a single-machine loop shell knows only this round's story. Only the stateful kind of L3 has that prerequisite, which explains why "governance" and "looping" ultimately split into two separate engineering concerns.

### 25.1.11 The Nine, Cross-Cut on Five Governance Capabilities

Putting the nine into one governance table reveals gaps faster than reading nine descriptions. The table's values distinguish only "built-in / self-build / none," with no good-or-bad judgment — each tool's design goal differs to begin with.

| Tool | Cost cap | Exit detection | Decision audit trail | Human handoff | Parallel throughput |
|---|---|---|---|---|---|
| ruflo | none | config-dependent | none | none | strong |
| deepagents | none | self-build | none | none | subagents |
| ralph | none | stop-when-done | none | none | none |
| gastown | none | not its job | none | none | strong (isolation) |
| ralph-claude-code | built-in | dual gate | none | none | none |
| strands | self-build | self-build | self-build | self-build | self-build |
| ralphy | none | stop-when-done | none | none | worktree |
| continuous-claude | built-in (three-dimensional) | CI verdict | none | none | PR queue |
| ralph-loop-agent | none | completion check | none | none | none |

The table yields exactly two conclusions. First, **cost caps and exit detection can be obtained from a tool; audit trails and handoff cannot** — the latter two depend on global state, and a single-machine loop shell has no global state. Second, the strands row is all "self-build" — not a defect report but a form report: the SDK hands you the choice, including the choice to "do nothing."

So the one thing you always have to fill in yourself, across all nine, is the same: **why was this decided, and does it leave a trace.** This also explains why the next chapter pulls the memory layer and the durable base out for separate treatment — an audit trail is at bottom a memory problem, except that what it records is not "user preferences" but "decision rationale."

## 25.2 The Execution Layer's Six

**This layer answers exactly one question: who does the work.** The six differ not in "can they change code" — all can; they differ at the boundaries: whose license is clean, who is bound to a model vendor, whose ecosystem can extend, whose capability ceiling is higher.

| Tool | Positioning keywords | Stars (snapshot 2026-09) | License | Last updated |
|---|---|---|---|---|
| opencode | Open source, model-agnostic | 203,642 | MIT | 2026-09-04 |
| claude-code | Official, deep code understanding | 143,988 | Unlabeled | 2026-09-03 |
| codex | Official, lightweight terminal | 121,363 | Apache-2.0 | 2026-09-04 |
| goose | Extensible, any LLM | 53,895 | Apache-2.0 | 2026-09-03 |
| crush | TUI experience-first | 27,890 | NOASSERTION | 2026-09-04 |
| OpenHarness | Research-oriented, open harness | 15,635 | MIT | 2026-06-04 |

### 25.2.1 opencode: The Execution Layer Is the Star Magnet

**Positioning**. anomalyco/opencode, 203,642 stars (snapshot 2026-09), MIT, last updated 2026-09-04. Official description: "The open source coding agent". The 200k stars say one thing: **the execution layer is the star magnet of the entire ecosystem**. But it solves "how to work," not "how to keep it in check."

**Minimal closed loop**. Complete installation per the official docs; configure model and repository permissions; do single-turn tasks first, then consider attaching a loop. One ordering point must come early: before attaching the loop, be clear about the exit conditions.

**Key features**. Open source MIT, free to use and modify; model-agnostic, not locked to one model vendor; active ecosystem, currently the highest stars in this layer; terminal experience designed for developers' daily use.

Where the 200k stars come from is worth unpacking: it is among the few that deliver all three of "model-agnostic + open source + terminal experience" at once. But that also means it takes no stance — **it does not pick your model for you, and it does not draw your boundaries for you**. Selection freedom and selection burden are the same coin; that is its most underrated trait.

**Relationship to the control plane**. Not the same kind; LoopX runs on top of it. It manages execution (read/write/edit/run), tools, and single-turn sessions; LoopX manages cross-session goals, gates, and quotas. One easily missed corollary: **the stronger the execution layer, the more visible the control plane's necessity** — because the radius of a single bad drift is larger. The difference from claude-code is not capability but "who sets the defaults": one is set by the community, one by the vendor. Defaults decide the first hour's experience, and whether an answer arrives when something breaks.

**Fit and non-fit**. Fit: you need an open source coding Agent, model-agnosticism is required, ecosystem activity comes first. Non-fit: expecting it to carry long-run governance built in, needing audit-grade traceability, wanting continuous cross-session goal management.

**Pairings**. LoopX + opencode is the textbook pairing: execution to execution, governance to governance; + beads gives the open source execution layer coding memory; in ralphy's multi-engine loop, it is one of the selectable engines.

**Pitfalls and guardrails**. High stars ≠ right for you — 200k does not mean it runs three days without incident; model-agnostic means the selection burden lands on you; no long-run state — cross-session goals and quotas must be bolted on.

**One line to remember**: it does the work; the layer above it is what keeps it in check.

### 25.2.2 claude-code: The Strongest Execution Layer Still Needs the Layer Above

**Positioning**. anthropics/claude-code, 143,988 stars (snapshot 2026-09), license unlabeled, last updated 2026-09-03. Official description: "An agentic coding tool that lives in your terminal, understands your codebase". Officially built, deep codebase understanding, mature ecosystem — one of the harnesses explicitly supported in LoopX's documentation.

**Minimal closed loop**. Install and authorize per the official docs; configure permissions and allowed commands in the project; single turn first, then `/loop`, finally the control plane. Between `/loop` and "dare to let it run overnight" sits exactly governance.

**Key features**. Officially maintained (Anthropic itself, fast iteration), deep code understanding (a clear edge on large codebases), mature ecosystem (plugins, hooks, and subagent systems complete), native loop capability.

Its programmability grows mainly out of hooks: six lifecycle events let you insert your own logic before/after tool calls and at session start/end (Chapter 30 expands the evaluation order). But hooks can only intervene in the flow; they cannot change the kernel's judgment — the other side of the "kernel closed, lifecycle wide open" design trade-off. For a team, this decides what you can add and what you cannot: you can add audit and interception; you cannot add new decision mechanisms.

**Relationship to the control plane**. Not the same kind; explicitly supported by LoopX. The native `/loop` can run simple loops, but quota caps, decision audit trails, and human handoff are all absent — precisely the reason a control plane exists.

**Fit and non-fit**. Fit: complex codebases needing deep understanding; already in the Anthropic ecosystem; wanting the steadiest execution quality. Non-fit: vendor neutrality is required, audit-grade traceability is needed, cross-engine unified governance is wanted.

**Pairings**. LoopX + Claude Code (officially supported combo, named in the docs); ralph-claude-code (a dedicated guardrail loop); continuous-claude (a PR-gate loop). The latter two can run only on this one — which is also their limitation.

**Pitfalls and guardrails**. Vendor lock-in — switching models means switching tools; the native `/loop` has no caps — long runs need external quotas and exit; decision rationale leaves no trace — audit scenarios need a self-built evidence chain. One practical tip: first run a half-hour task with `/loop`, record its behavior, then decide whether to bolt on governance. Teams that skip this step and go straight to governance often end up treating a problem that does not exist.

**One line to remember**: after "can it be done" is pushed to the limit, "dare we run it" is the next question.

### 25.2.3 codex: Lightness's Price Is a Capability Boundary

**Positioning**. openai/codex, 121,363 stars (snapshot 2026-09), Apache-2.0, last updated 2026-09-04. Official description: "Lightweight coding agent that runs in your terminal". It takes the lightweight route: runs in the terminal, starts fast, license clear — also a harness explicitly supported by LoopX. Choosing it means accepting a narrower capability boundary.

**Minimal closed loop**. Install and configure credentials per the official docs; probe the capability boundary with a medium-complexity task; only after confirming, attach the loop and control plane. When choosing between it and Claude Code, mind the switching cost; the coexistence criterion can be crude — does the change span more than three files? If yes, take the deep-reading one; if no, take the lightweight one. The cruder the criterion, the more likely the team actually follows it.

**Key features**. Lightweight (fast startup, few dependencies), terminal-first (CLI-workflow friendly), clear Apache-2.0 license, officially maintained by OpenAI.

Where its capability boundary falls is fairly concrete: very long context and cross-module refactors are weaknesses, while "read it once and change it" tasks are strengths — on those tasks, startup speed is a real payoff, not a marketing word. So the correct usage is routing by task type, not wholesale replacement.

**Relationship to the control plane**. Not the same kind. It handles lightweight code changes and startup responsiveness; governance still belongs to the control plane, and the control plane can use it to unify across harnesses.

**Fit and non-fit**. Fit: medium task complexity, already in the OpenAI ecosystem, valuing startup speed. Non-fit: deep refactors of very large codebases, audit trails needed, cross-engine unified governance wanted.

**Pairings**. LoopX + Codex (one of the officially supported combos); selectable in ralphy's multi-engine loop; when coexisting with Claude Code, route by task complexity rather than global replacement.

**Pitfalls and guardrails**. Lightness's price is a capability boundary — assess the ceiling before complex refactors; dual-tool coexistence shows its cost as inconsistent team standards; no long-run governance — quotas and exit must be bolted on.

**One line to remember**: execution-layer selection reads task complexity, not star rankings.

### 25.2.4 goose: Strong Extensibility, Governance Bolted On

**Positioning**. aaif-goose/goose (formerly block/goose), 53,895 stars (snapshot 2026-09), Apache-2.0, last updated 2026-09-03. Official description: "An open source, extensible AI agent: install, execute, edit, and test with any LLM". Built by Block, positioned as extensible: more than giving advice — it can install, run, edit, and test.

**Minimal closed loop**. Install via the official channel (note the new organization address); configure the model and extensions; verify on small tasks before widening the scope. The more extensions, the more a control plane is needed to constrain what it can do.

**Key features**. Extensible (tools and capabilities keep extending), any LLM (not bound to one model), full pipeline (install → execute → edit → test in one chain), clear Apache-2.0 license.

"Full pipeline" is relative to pure-coding tools: installing dependencies, running tests, changing configs are all inside its action space. A big action space is an advantage (fewer round-trips between terminals for you) and a risk surface (one authorization opens more side effects). Chapter 5's three-tier classification needs a fresh pass here: it naturally reaches into the "write" and "dangerous" tiers. Extension sources and admission rules follow the official docs; for a team, what matters more than "how many extensions can be installed" is "who approved what got installed."

**Relationship to the control plane**. Not the same kind; governance bolted on. One easily misremembered equation: **strong extensibility ≠ strong governance**; the more it can do, the more someone must specify what it may not do.

**Fit and non-fit**. Fit: needing the Agent to do things beyond coding, models must be swappable, extensibility is valued. Non-fit: built-in governance is needed, audit-grade traceability is needed, only pure-coding tasks are done (more focused options exist).

**Pairings**. + external governance (strong extensibility, governance bolted on); + the guardrail checklist to constrain its action surface; + mem0 for cross-session memory.

**Pitfalls and guardrails**. Rename: block → aaif-goose; searching the old name finds nothing; extensibility brings a larger risk surface; not coding-specialized by positioning — pure-coding scenarios have more focused choices.

**One line to remember**: the wider the capability boundary, the earlier the control boundary must be drawn.

### 25.2.5 crush: Good Experience Is Not Governability

**Positioning**. charmbracelet/crush, 27,890 stars (snapshot 2026-09), license NOASSERTION, last updated 2026-09-04. Official description: "Glamourous agentic coding for all". From charmbracelet, it makes terminal interaction genuinely delightful; but it is also this chapter's only execution-layer tool whose "license needs a legal glance first."

**Minimal closed loop**. Step one is not installation; it is confirming the license allows your use case; then install per the official docs; trial it in experience-first scenarios, and evaluate further for production. For finance teams, the license review cannot be skipped. A product with an excellent feel most easily drives "individuals start using it first," and team adoption dies exactly at the step after "individuals start using it first" — license and audit trail do not grow on their own.

**Key features**. TUI experience (polished terminal interaction), consistency with the charm ecosystem, agentic autonomous code changes, active maintenance (updated 2026-09-04).

NOASSERTION's actual meaning needs stating: it is GitHub's label for "no standard license file could be identified" — not "no license," and not "commercial use forbidden." For a team, though, it is equivalent to one action — **go ask legal; do not infer it yourself**. This is also the most commonly skipped of Chapter 24's five gates, because "the code runs" and "the code is usable" are two different things.

**Relationship to the control plane**. Not the same kind; the experience school. It manages interaction and execution; governance, compliance, and audit trail stay in the control plane. This division matters especially here — because it explicitly does not solve governance itself.

**Fit and non-fit**. Fit: terminal interaction experience is valued, personal or internal-tool scenarios, already in the charm ecosystem. Non-fit: commercial scenarios where the license review has not passed, built-in governance is needed, audit-grade traceability is needed.

**Pairings**. + guardrails (experience is experience; governance is added separately); + beads for coding memory; entering the core production path directly is not advised — resolve the license first.

**Pitfalls and guardrails**. NOASSERTION — legal confirmation required before commercial use; experience first, governance is not its design goal; do not use it as a governance tool.

**One line to remember**: in a finance team, license and audit trail always rank ahead of experience.

### 25.2.6 OpenHarness: Research Prototypes and Production Systems Are Two Different Things

**Positioning**. HKUDS/OpenHarness, 15,635 stars (snapshot 2026-09), MIT, last updated 2026-06-04. An open Agent Harness from a university team (HKUDS), with a built-in personal Agent, Ohmo; official description: "Open Agent Harness with a Built-in Personal Agent". It partially overlaps LoopX on "harness design," but research prototypes and production systems are two different things.

**Minimal closed loop**. First read the docs and design notes to understand its trade-offs; get the minimal example running in an experimental environment; distill the design points worth borrowing. Do not take it straight to production — its own positioning decides that. A suggested reading order: first look at how it defines "a session," then how it defines "a handoff." These two definitions decide what it treats as state, and the state definition is the hardest part of harness design to change.

**Key features**. Open harness (the structure itself is the research object), built-in personal Agent (Ohmo), clear MIT license, academic-perspective design trade-offs that inspire.

Research-oriented projects' value often lies in "making the trade-offs engineering dare not make": laying the harness's structure wide open as a research object, instead of considering backward compatibility, ops cost, and SLA first. Such projects are best read as a **design reference** — reading its layering rationale is more useful than reading its code. Conversely, demanding production standards of it is a category error.

**Relationship to the control plane**. Partially overlapping, research-oriented. Its strengths: openness and ideas. LoopX's strengths: production readiness, governance, and maintenance cadence. Running the two side by side is not advised: one is research-oriented, one production-oriented.

**Fit and non-fit**. Fit: studying harness design patterns, experimental projects, hunting design inspiration. Non-fit: production core paths, SLA and ops guarantees needed, mature governance wanted.

**Pairings**. As a design reference — read its structure and feed it back into your own harness; guardrails still required when trial-running in experimental environments; running it side by side with LoopX is not advised.

**Pitfalls and guardrails**. Research prototype ≠ production system — engineering maturity and SLA need assessing; last updated 2026-06, over three months without an update; do not hold it to production standards — its goal is exploration, not delivery.

**One line to remember**: the correct use of an academic project is learning its ideas, not shipping it.

### 25.2.7 One Anti-Pattern: Using the Execution Layer as the Control Plane

**The most common misuse of the six execution-layer tools is not picking the wrong tool; it is asking for the wrong thing.**

The symptoms are uniform: install opencode or claude-code, run a long task, and two hours later start asking "why is it still running," "how much has it spent," "where exactly has it gotten to" — then blame the tool for the disappointment. This is not the tool's problem; these three questions were never the execution layer's to answer.

| Symptom | The layer actually missing | What to add |
|---|---|---|
| Ran two hours, no idea which step it is on | L3 control plane | Goal state and progress projection |
| No idea how much has been spent | L3 + L2 observability | Quotas and token metering (Chapter 12) |
| No exit when stuck | L3 loop guardrails | Dual-gate exit and circuit breaker |
| After an incident, cannot explain why it changed what it changed | L3 + audit | Decision audit trail (Chapter 11) |
| Two tools fighting over the same task | Routing | Route by complexity; one task, one control chain |

Of the table's five rows, not one is solved by "swap in a stronger execution layer." This is the grounded form of this chapter's opening line: **the execution layer decides whether it can be done; the control plane decides whether you dare run it.** Making the execution layer carry governance is making the driver double as dispatcher — he neither drives well nor schedules well.

### 25.2.8 The Six Tools' Three Forks

**Selecting among the six execution-layer tools really comes down to three forks; walk them in order and the decision is made.**

Fork one: **can the license pass.** This step ignores capability and looks only at law. Of the six: MIT two (opencode, OpenHarness); claude-code's license is unlabeled and needs separate confirmation; Apache-2.0 two (codex, goose); NOASSERTION one (crush). In finance, healthcare, and government-enterprise scenarios, step one is striking out whatever cannot pass legal — no amount of capability helps.

Fork two: **can the model be swapped.** Teams planning to mix domestic and foreign models should check this column first. opencode, goose, and OpenHarness are explicitly model-agnostic; claude-code binds to the Anthropic ecosystem, codex to the OpenAI ecosystem — not a defect, but one of the reasons they can read codebases deeply, and you pay a migration cost for it.

Fork three: **is the capability ceiling high enough.** Once the first two forks are cleared, what remains is "does it change code accurately." For cross-module refactors in very large codebases, the ceiling is a hard constraint; for single-file changes with clear logic, startup speed matters more than the ceiling.

The forks' value lies in **order**. Most people's actual selection order is inverted: compare capability first, discover the license fails, then be forced to pick from the remainder. Reversing the order saves a round of rework — a replay, inside the execution layer, of Chapter 24's "fix the layer first, then choose."

### 25.2.9 The One-Hour Comparison Experiment: How to Trial an Execution-Layer Tool

**Reading ten reviews teaches less than one hour in a real repository.** And the hour must run the same four items, or all you have compared is "whose demo looks nicer."

| Step | Do | Record |
|---|---|---|
| 1 (10 min) | Install, configure permissions, run one single-file change | How long until it could run, where it got stuck |
| 2 (20 min) | Have it change logic spanning two files | Did it read context first, or dive straight in |
| 3 (20 min) | Give it a task it cannot do and watch how it wraps up | Does it stop, and what does it say when it stops |
| 4 (10 min) | Inspect what it left behind | Where sessions live, can they be exported, can they be replayed |

Of the four steps, the third is the most critical and the most skipped. **A tool's maturity is eighty percent visible in "what it does when it can't"**: some will hard-craft a plausible-looking answer, some will clearly report "I'm stuck," some will keep retrying until the budget runs out. These three behaviors are completely invisible on the happy path, but in production they decide whether you get woken up at midnight.

The fourth step decides the long-term cost. Whether sessions can be exported and event streams can be consumed by your own systems directly decides whether Chapter 11's observability kit can attach — a tool it cannot attach to becomes a black box within three months.

## 25.3 The Three Runtime Kernels (Overview)

This section only places them; it does not dissect. DeepSeek Harness, Pi, and Muse Code all land in the L2 execution layer, but their forms differ from opencode-style "finished CLI" products: one is a pluginized runtime kernel, one a minimal self-extensible skeleton, one a package in which model and harness are trained together. The deep anatomy is left to Part 5 (Chapter 30); this section answers one question only: **which seat they occupy in your composition.**

The three-tool comparison compresses into one line: **a finished CLI gives you a capability set; DSH gives you an assembly container; Pi gives you a skeleton; Muse Code gives you a trained whole.** The forms map to organizational states: no one to maintain — pick the finished product; someone to draw boundaries — pick the kernel; want to grow your own system — pick the skeleton; want only results — pick the whole package.

One thing to clarify in advance: all three sit in L2, so their relationship to the six in Section 25.2 is **pick one of the six plus two backups**, not a stack. Any idea of "install two execution layers and let them take turns working" exposes problems at the first handoff — two session formats, two tool definitions, two permission models; aligning them alone requires an adapter layer, and that adapter layer is harder to maintain than a control plane.

### 25.3.1 DeepSeek Harness: All Nine Capability Faces Are Plugins

**Positioning**. deepseek-ai/deepseek-harness, 237,497 stars (measured 2026-09-27), MIT, open-sourced 2026-08-13, developer preview. The official one-liner: "Everything is a Plugin". It is not a coding CLI; it is a runtime kernel: model, tools, skills, sessions, sandbox, storage, loop, scheduling, and UI — nine capability faces all composed of plugins, replaceable and recombinable. The base is Cordis, providing four things: service discovery, event decoupling, lifecycle, hot-swapping.

**Execution-layer positioning**. It shares a layer with opencode and claude-code — L2's other answer: the finished CLI gives you a capability set, DSH gives you an assembly container. Same layer, pick one; do not run both. Its sharpest edge is making "loop" and "scheduling" plugins too — meaning Chapter 3's loop and Chapter 22's guardrails are, here, replaceable modules rather than hard-coded lines.

**Minimal closed loop**. `npx @deepseek-ai/dsh web` starts the Web UI (default `http://127.0.0.1:3080`); or from source, `pnpm install` / `pnpm run build` / `pnpm dsh web`. Before running, read the official SAFETY.md — the preview ships safety notes. The first run's goal is not "get work done with it" but "see how many plugins it loaded and what each one touched" — at the preview stage, that observation is worth more than output.

**Key features**. All nine capability faces replaceable; hot-swapping lets plugins be installed and removed without restarts; Web UI primary, with TUI and desktop filled in by community plugins; built-in token stats and cache hit rate.

**Relationship to LoopX**. Cross-layer stack: LoopX manages goals and todos, quotas and gates; DSH manages capability assembly and how to get things done within a single session. LoopX officially lists DSH as one of its supported host surfaces.

**Fit and non-fit**. Fit: long-term evolution, needing a custom runtime, willing to draw your own boundaries. Non-fit: wanting out-of-the-box (that is the finished CLI's turf), entering core production paths (preview), no one to maintain the plugin list.

**Pitfalls and guardrails**. Three. First, preview: the official docs explicitly state there will be compatibility-breaking changes, so lock both kernel and plugin versions, upgrade via staged rollout, and make every plugin individually uninstallable. Second, assembly responsibility: with capability freedom comes duty — the four **boundary plugins**, sandbox, storage, scheduling, and sessions, must go through review; the criterion is simple: the kind that, if installed wrong, leaks or over-authorizes. Third, observability is thin: it can answer "how much was spent" but not "why it was spent that way."

**One line to remember**: nine fully replaceable capability faces are its sharp edge — and its way of handing boundary responsibility back to you.

### 25.3.2 Pi: A Kernel Small Enough to Read to the End

**Positioning**. earendil-works/pi, 109,720 stars (measured 2026-09-27), MIT, last updated 2026-09-26. The official self-positioning is `self extensible coding agent`; the repo description reads "AI agent toolkit: unified LLM API, agent loop, TUI, coding agent CLI" — four things, not one more. Seven npm packages divide the work: pi-ai (unifying 30 providers), pi-agent-core (the runtime), pi-coding-agent (the CLI), pi-durable (persistence), plus chord, pi-telemetry, and pi-tui, three bases usable independently.

**Execution-layer positioning**. Same layer as DSH, opposite route: DSH turns everything into plugin interfaces; Pi keeps the kernel small enough to read and the extension points wide open. Three contrasts worth memorizing first: sessions are trees, not lines (`/tree` `/fork` `/clone` `/compact`, each JSONL record points at its parent); no built-in permission system; extensions hold the same rights as the process.

**Minimal closed loop**. `npm install -g --ignore-scripts @earendil-works/pi-coding-agent` (requires Node.js 22.19 or above, or use the website's install script; install per official docs); `pi /login` to pick a provider, `/model` to switch models; run a task, and next time `pi --continue` picks up directly. Sessions default to `~/.pi/agent/sessions/`, grouped by working directory. On first use, start with `pi --name` to name the session, then `pi --fork` to open a branch — only after actually branching do you understand what the "sessions are trees" design solves.

**Key features**. One unified entry to 30 providers with automatic metering; session trees traceable and auditable; five interfaces (interactive / print / JSON / RPC / TypeScript SDK) sharing one set of agent and session semantics; extensions run local TS directly via jiti, no pre-compiling.

The session tree deserves one more line: it turns "trial and error" into a parallelizable action. For the same question, open two branches (`/fork`) from the same message, run two strategies, compare the results, drop the losing one — the nodes on the tree all remain, traceable. A linear session cannot do this: one branch means starting over, with all history lost.

**Relationship to LoopX**. Cross-layer stack: Pi runs single tasks and manages the session tree; LoopX orchestrates multiple rounds and multiple tasks, enforces thresholds, and keeps the audit. Interfaces connect via JSON or RPC.

**Fit and non-fit**. Fit: adding internal capabilities on the kernel, mixing domestic and foreign models, embedding the Agent into your own system. Non-fit: out-of-the-box governance is needed, a built-in sandbox is required (it provides none), self-built boundaries are not acceptable.

**Pitfalls and guardrails**. The biggest pit fits in one line: **an extension is not a plugin sandbox; it is that process**. Same-process means it holds the permissions of whoever launched it, and can read prompts, tool calls, files, credentials, and session history. So "installing an extension" is, in compliance terms, equivalent to "executing third-party code in the production process" — approvals must follow that calibration. Second: no built-in permission system, so boundaries rely on containers or sandboxes (four tiers: Plain Docker, Docker Sandboxes, OpenShell, Gondolin). Third: `/export` and `/share` artifacts may contain prompts, tool arguments, command output, file contents, even credentials — review before exporting.

**One line to remember**: a kernel small enough to read to the end, seams plentiful enough to afford changing; no sandbox, so the boundaries are yours to draw.

### 25.3.3 Muse Code: The Model and Harness Trained Together

**Positioning**. Meta Superintelligence Labs, released 2026-08-05, beta, closed-source weights + hosted inference, the model is Muse Spark 1.3, context window 1M. The official phrasing is "the model and harness are trained together." Three keywords: a resident background Agent (present throughout the session, taking the next step itself, deciding itself when to report back to the main Agent); a local event log (every model call, tool run, approval, and edit appended, becoming the single source of truth — officially called replay-exact · restart-safe); co-training (rejection-sampled harness trajectories + recipe optimization for goals / compaction / sub-Agents).

**Execution-layer positioning**. L2's third pole: DSH is open, Pi is modifiable, Muse Code ships whole. It gives you no seam for changing the kernel; it gives you a trained whole. This route rests on one judgment: **the gains from co-training model and harness outweigh the cost of sacrificing replaceability.** Whether it holds depends on how you price "replaceability."

**Minimal closed loop**. Install with the official script (macOS / Linux use `install.sh`, Windows uses `install.ps1`); first run `/plan` → `/grill` on a small repo, looking only at the plan, changing no code; then unleash `/goal` for one full change and verify it in CI. The three built-in skills are its process skeleton: `/plan` is the approval gate, `/grill` stress-tests the plan until it holds up, `/goal` drives toward "successfully completed." The `/grill` step has no counterpart in most coding tools — it is "attack your own plan before executing"; in high-risk changes, this step is worth more than the tokens it saves.

**Key features**. The resident background Agent cuts repeated fetching and re-steering; the event log recovers from crashes at an exact position; 1M context; aimed at long-horizon tasks (whole-repo generation, end-to-end large projects).

The event log is its most substantive difference from other L2 tools. It is not "remember how far we got" (that is L3's goal state) but "leave every call and approval that happened as a replayable record" — so crash recovery lands precisely at the interruption point, not at re-running a stretch from the last checkpoint.

**Relationship to LoopX**. Cross-layer stack, not same-kind competition. It does the work and manages sessions and crash recovery; LoopX decides when to stop and how much to spend, interfacing via the event log or CI evidence.

**Fit and non-fit**. Fit: cross-file refactors in large repositories, long tasks that fear interruption, compressing per-task token cost, already using the Meta Model API. Non-fit: self-hosting and source control required, open license and auditable implementation required, swapping in your own or third-party models wanted, data residency (data must not leave the country) is a hard requirement.

**Pitfalls and guardrails**. Four. Install source: trust only the official script — the npm package circulating online measured 404 on the registry (measured 2026-09). Data terms: the contributor tier trades "over 10x cheaper" for data authorization; zero data retention requires a separate application. Observability: 1.3 exposes no reasoning traces, so failures are harder to diagnose — you must keep your own event log and CI evidence. Boundary: beta + closed source; the official evals ran on their own harness; third-party models are not necessarily tuned the same way.

**One line to remember**: model and harness trained together, the event log makes it safe to break, and cheapness's price is your data.

### 25.3.4 Three Kernels, Three Organizational States

Placed together, the three tools look like three answers to the same question; but the more useful reading is: **each corresponds to an organizational state.**

| Organizational state | Traits | Matching choice | Cost |
|---|---|---|---|
| No one draws boundaries | Wants to see results, no governance staff yet | Finished CLI (the six in Section 25.2) | Governance entirely bolted on |
| Someone draws boundaries | Has an architecture group willing to review plugins | DeepSeek Harness | Version drift and assembly responsibility |
| Growing your own system | Treats the Agent as a product line, wants long-term evolution | Pi | No built-in sandbox; boundaries self-built |
| Results only | Not planning to touch the kernel, capacity is all that matters | Muse Code | Closed source, data terms, no replaceability |

The table explains a common puzzle: why "two teams in the same company chose completely different tools, and both were right." Because their organizational states differ — one team has an architecture group that can sustain a plugin list; the other has no one to maintain even CI. Tools fit organizational capability, not technical ideals.

One more criterion deserves a slot in the selection template: **first ask "who will maintain it," then ask "how strong is it."** DSH's plugin allowlist, Pi's extension approvals, Muse's vendor assessment — all three need a named person; without that person, none of the three should enter production.

## Chapter Summary

- Read the 18 tools as three layers: the nine of L3 answer "what to do next, when to stop"; the six of L2 answer "who does the work"; the three runtime kernels are L2 in another form.
- Governance completeness anti-correlates with stars: the more a tool governs, the more obscure; the more it works, the more popular. So read last-updated and license, not rankings.
- The iron rule remains "stack across layers, pick one within a layer"; the real cost of same-layer pairing is that "who decides the next step" becomes unanswerable, and there is no single source of truth when something breaks.
- **One line to remember**: the execution layer decides whether it can be done; the control plane decides whether you dare run it.

## FinBot in Practice

When the FinBot team ran its first tool inventory, they listed 11 candidates, installed 5, and within two weeks suffered three incidents of "no one knows who is deciding the next step." The retrospective re-sorted everything with this chapter's tables, and the conclusion became a four-line decision record:

| Layer | Candidates | Decision | Main reason |
|---|---|---|---|
| L3 | ruflo / ralph-claude-code / LoopX | Keep only LoopX | Quotas and audit trail were needed; ralph-claude-code binds Claude Code, conflicting with "no engine swap" |
| L2 | Claude Code + Codex | Both, routed by complexity | "No same-layer pairing" means not fighting over the same task, not a ban on coexistence |
| L2 kernel | DSH / Pi | Experimental environments only | DSH is a preview and has not cleared all five gates; Pi has no built-in permission system |
| L4 | mem0 / beads | mem0, self-hosted | General memory was needed, with data staying inside the intranet |

The second row's handling deserves expansion. The rule says "same layer, pick one," but reality needs both engines — so what? The move is to separate "coexistence" from "pairing": **coexistence means the two serve different tasks; pairing means the two fight for control of the same task.** FinBot routes once at the routing layer by task complexity — single-file changes with clear logic go to Codex; cross-module refactors needing deep codebase reading go to Claude Code — each task enters exactly one, and at any moment exactly one control chain is active. The trick is actually borrowed from ralphy's "engine-agnostic" idea: the loop shell does not care who is underneath, only whether the handoff contract is consistent.

The before/after is direct: before, 3 of the 5 tools fought each other across L2/L3, and one drift took three layers of logs to localize; after the re-sort, L3 is unique and L2 is routed, average localization time fell from half a day to under an hour, and the cost cap took effect for the first time — because the quota is computed in exactly one place.

The retrospective also left two conclusions written into team norms. First: **before introducing any tool, write down which layer it lands in and what it pairs with.** If you cannot write it, do not install it — the moment you cannot write it, you have not figured out what it solves. Second: **the second tool in a layer may exist only as an "optional branch," never as a "parallel circuit."** A branch means only one path is taken at any moment; a parallel circuit means both run at once — the latter is the common cause of all three incidents.

FinBot later turned the two into a template: every technical selection fills a five-row table (layer, candidates, decision, reason, who maintains), and an empty maintainer column forbids launch. That column looks like a management action but is actually an engineering one — the distinctions among Section 25.3.4's four organizational states all live in that column.

## Further Reading

- Use the methodology as the ruler for these tools: Chapter 22, "Methodology: Superpowers and Loop Engineering"
- The five-layer coordinate system's full derivation and combination recipes: Chapter 24, "The Five-Layer Tool Coordinate System"
- What to remember across runs, what to do on crash: Chapter 26, "State & Memory Layers and Durable Bases"
- Eight decision points across five harnesses: Chapter 29, "The Eight Decision Points Coordinate System"
- How five vendors handle the same decision point: Chapter 30, "Deep Anatomy of Five Harnesses"
- From tool list to team selection matrix: Chapter 33, "Selection Matrix and Team Adoption"
