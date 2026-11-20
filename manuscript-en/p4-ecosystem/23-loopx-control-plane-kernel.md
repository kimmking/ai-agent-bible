<!-- translated from manuscript/p4-ecosystem/23-控制平面内核LoopX.md on 2026-11-20 -->
# Chapter 23 Control Plane Kernel: LoopX

> **How to read this chapter**: The previous chapter covered principles — loops need scheduling, state, graduated autonomy, and guardrails. This chapter turns them into software you can actually install. When you finish, you should be able to explain why a control plane must split into four layers, what incident each of the five tick steps prevents, and why "taking judgment back from the model" is its only stance.
> **Original lectures**: Part 3-05 ~ 3-06 (LoopX ① the state kernel / ② governance landed in practice)
> **Core takeaway**: **LoopX is the control plane for long-horizon Agents — it does not do the work for you; it governs "what to do next, who approves, and whether completion counts." State must be files; judgment must be deterministic code.**

## 23.1 The Four-Layer Architecture: Moving State Out of the Chat Log

First, the verdict: **the first crash point of a long-horizon Agent is not capability; it is amnesia.**

A reproducible teaching scenario: on day one, the Agent decides to refactor the risk-control gateway with option A, on the grounds that A carries lower risk; on day two the session breaks, a different model picks up the work, re-"understands" the goal, and wanders off to optimize database indexes; by day three, the rationale for choosing A over B has vanished into line 200 of the chat log. Goal drift, decision amnesia, black-box handoffs — three symptoms appearing at once.

The root cause has nothing to do with model strength: **no layer persists "goals / decisions / evidence" outside the context.** The chat log is memory, not state. Memory, once lost, is lost; state can be recovered and replayed.

Hence LoopX's positioning: it is a **control plane** running on top of your existing Agent, not yet another framework. It does not replace Codex, Claude Code, or Cursor; it sits beside the driver's seat — reading the map, reminding you to turn, and handing the wheel back to you when necessary. This positioning determines all of its subsequent design trade-offs.

### 23.1.1 Separation of Responsibilities Across Four Layers

| Layer | Responsibility | What it holds | Without it |
|---|---|---|---|
| Kernel | The persistent source of truth | Goal / Todo / Gate / Evidence / Quota / Recovery / Scheduling | Recovery by recollection; handoff by hearsay |
| Capability | Stable, vendor-neutral contracts | Produce "one" bounded, verifiable call result from state | Every Agent invents its own way of working |
| Provider | Call external systems / local implementations | Return observations, effects, and readbacks within bounds | State and the external world fail to reconcile |
| Extension | Package optional Providers | `install` / `ready` / `enable` / `upgrade` / `rollback` lifecycle | Once installed, it can never be removed |

These four layers are divided not by "module size" but by **rate of change**: things in the Kernel stay unchanged for years (the concepts of goals, todos, quotas); Capability changes every few months (which capabilities exist); Provider changes every few days (which systems are connected); Extension is installed and uninstalled at will. Things that change at different rates do not belong in the same layer — this is the common trait of every sustainable architecture.

![Figure 23-1 LoopX four-layer architecture](../../figures-en/fig-23-1.svg)

One concrete judgment: **many people mistake "memory" for the Kernel.** It is not. Memory (the mem0 / letta category, see Chapter 26) solves "what to remember across runs"; the Kernel solves "how far the current goal has progressed." The former is knowledge; the latter is a ledger. Mixing them means: to answer "has this slice been verified?", you have to dig through a pile of semantic memories.

### 23.1.2 Two Paths: Execution and Control

This is the one diagram in the whole chapter that must be remembered.

```text
Execution path: Agent ──▶ Capability ──▶ Provider
Control path: Provider readback ──▶ Capability transition ──▶ Kernel
```

The execution path is model-driven: it decides which capability to call and with what parameters. The control path is driven by **deterministic code**: the Provider reads the observations back up, the Capability translates them into a state transition, and the Kernel writes it to disk.

The meaning of separating the two paths: **"what am I doing" can be handed to the model; "what counts as done" cannot be handed to the model.** If the control path is also left to model improvisation, it will keep burning quota when there is no progress, and in the next session it will sincerely believe it has already finished.

Compare with the loop of Chapter 3: ReAct is the inner loop, controlling "which tool to call on this beat"; LoopX controls the outer loop, governing "whether this round should start at all and whether this segment counts as complete." The dividing line between the two is **the authority to write state**.

### 23.1.3 Six Dimensions, All Files

LoopX upgrades six dimensions from "chat memory" to "persistent state":

| Dimension | Question answered | Typical symptom when it fails |
|---|---|---|
| Goal | What are we doing, within what scope, with what current permissions | Every recovery re-infers the goal, and each inference comes out different |
| Gate | Who must approve, and approve what | "Waiting on the owner" hangs for three days, claimed by no one |
| Todo | What is next, who owns it, until when does the lease run | Two Agents fight over the same card |
| Evidence | What was done, was it verified | "Done" was claimed, with not a single verification output |
| Quota | How much more can it run | Idle spinning with no progress; discovered only when the bill comes due |
| Handoff | What does the next runner need to know | Handoff via the chat log; the person taking over faces a total black box |

These six live in a local `.loopx/` directory — local-first, never uploaded to the cloud. This choice carries three meanings: for compliance, data never leaves the machine; for engineering, the process crashes, the machine shuts down, the shift changes — the state survives all of it; for collaboration, it is diffable, committable, and revertible — **when state is files, the entire discipline of Git can be applied to it**.

### 23.1.4 Three Steps to Plug It In

```bash
# ① Install (Python 3.11+, no runtime dependencies beyond the standard library)
$ python3 -m pip install --upgrade loopx
$ loopx workflow-skills --install   # install domain skills
$ loopx doctor                      # self-check the environment

# ② Connect to a project
$ cd ~/finbot && loopx connect

# ③ Define a goal via guided setup
$ loopx start-goal --guided
```

Three details deserve attention. **First, no runtime dependencies beyond the standard library** — this restraint lets it run on any harness, and keeps "installing a control plane" from turning into "adopting a tech stack." **Second, `loopx doctor` is a mandatory step**, not optional decoration: control-plane failures tend to be silent (state not written, lease not released), and the self-check is the only cheap way to detect them. **Third, `loopx connect` performs no retrofit** — it adds a layer inside the project and leaves your existing runtime untouched.

Tech-stack facts (snapshot 2026-09): Python 3.11+ with no runtime dependencies, plus a TS control plane and a Tauri desktop shell; license Apache-2.0 (since v0.4.8), currently v0.5.4 — marked "in preparation" early in the writing, released by the time of the hands-on test in Chapter 28. 5,583 stars (measured snapshot 2026-09-04); re-checked on 2026-11-20: GitHub Trending puts it at 5.9k–6.7k (2026-11); the earlier circulating range of 1.7k–5.3k is outdated. **One tool carrying three coexisting figures is the norm; when citing, always pair "date + value" — see Appendix D.**

### 23.1.5 One Anti-Pattern: Using the Control Plane as a Framework

The most common misuse is expecting LoopX to "build the agent" for you.

It does not do that. It has no orchestration DSL, no abstraction of nodes and edges, and it provides no prompt templates. If you do not yet have a working Agent in hand, installing LoopX gets you an empty goal definition and a pile of unclaimed todos.

The reverse misuse is subtler: **treating an existing orchestration framework as the control plane.** Graph orchestration can express "how steps connect," but it cannot express "has this slice been verified," "how much quota remains today," or "who needs to approve." These two classes of problem have different shapes — the former is a directed graph; the latter is a state machine plus a ledger. Simulate a ledger with a graph, and you end up with a diagram that keeps gaining nodes and gets harder and harder to read.

Memorize the dividing line this way: **the framework decides "which paths are possible"; the control plane decides "whether to walk now and whether the walk counts."** The first is a design-time question; the second is a runtime question. Design-time things can be torn down and rebuilt; runtime things must be recoverable — that is why the latter must land as files.

## 23.2 The Five-Question Framework and the Five-Step Tick

First, the verdict: **all the work of a control plane can be compressed into five questions; those five questions must be answered by deterministic code, not by the model.**

### 23.2.1 The Five-Question Framework

| Question | Contents | Promise made | Principle from the previous chapter |
|---|---|---|---|
| Q1 Objective | Active goal + explicit scope + current permissions → long-horizon state | Long-horizon state | Loop Ⅰ's state |
| Q2 Next | Ordered todos, ownership, claim, lease → semantic decisions | Semantic decisions | Loop Ⅰ's scheduling |
| Q3 Human | Concrete user gates, not a vague "waiting on the owner" | Human-machine collaboration | Loop Ⅱ's human gate |
| Q4 Evidence | Compact run history, verification, blockers, accepted write-backs | Recovery | Loop Ⅰ's state + Loop Ⅱ's verification |
| Q5 Continue | Quota, capability, safe fallback, scheduling hints, stop conditions | Governance | Loop Ⅱ's circuit breaker |

The "one question, one promise" design is deliberate: each question corresponds to a promise that can be violated, so each question can be checked. This is why a control plane can be built as software — what it governs is not "is the Agent smart" but five decidable predicates.

Viewed in reverse: in a team without a control plane, who answers these five questions? Q1 is answered verbally by a product manager, Q2 is improvised by the model, Q3 by "whoever is online handles it," Q4 by the chat log, Q5 by the bill. Five answers scattered across four places, and not one of them replayable.

### 23.2.2 The Five-Step Tick

One tick is five commands:

```bash
$ loopx quota should-run    # ① Should it act now? How much quota remains?
$ loopx todo claim          # ② Who owns this slice? (with a lease, no collisions)
$ loopx todo update         # ③ What changed? (evidence + handoff + next step)
$ loopx refresh-state       # ④ What should the next round see?
$ loopx quota spend-slot    # ⑤ Book the verified slice
```

The order of these five steps is not workflow orchestration; it is **dependency**: don't ask whether to run first, and a claimed task may be done for nothing; don't claim first, and the report has no addressee; don't book the spend, and quota never decreases, making the next `should-run` meaningless.

Each step prevents one incident:

| Step | Command | Incident prevented |
|---|---|---|
| ① | `quota should-run` | Idle spinning with no progress; grinding on over budget |
| ② | `todo claim` | Two runners claim the same card and duplicate the work |
| ③ | `todo update` | Work done but no audit trail; the next runner has to guess all over again |
| ④ | `refresh-state` | The next round sees a stale view and decides based on old state |
| ⑤ | `quota spend-slot` | Idle spinning counted as output; quota decoupled from real progress |

The parenthetical "with a lease" in step ② is the least conspicuous and most critical piece of the whole mechanism. A lease means claiming a task is not "marking it as claimed" but "holding it exclusively for a period of time." If the lease expires without renewal, someone else can claim it — **it solves a distributed-systems problem with a time upper bound: after a process crash, the lock does not stay stuck forever.** In an implementation without leases, a single crash leaves a permanently in-progress task that nobody dares touch.

![Figure 23-2 Timing of the five-step tick](../../figures-en/fig-23-2.svg)

### 23.2.3 Why Five Commands Instead of One API

This is the most worth-borrowing design decision in the chapter.

The intuitive approach is "give the control plane a REST API: `POST /tick`." LoopX chose five CLI commands, and the reason is **scriptability**: any custom runner — including a shell script you wrote yourself — becomes governable as long as it can call these five commands. No SDK needed, no language binding, no need to understand the internal state format.

In the source material's words, this is the scriptable contract of "humans design the loop." Compare with the four `codex exec` switches discussed in Chapter 22: that contract makes the Agent callable by scripts; this contract makes governance callable by scripts. Only with both contracts together does a loop become truly automatable.

The choice has one more side effect worth pointing out: **the five commands are themselves the best documentation.** Anyone who reads these five lines knows the semantic skeleton of this loop: "judge → claim → report → refresh → book." By contrast, a `POST /tick` API hides the semantics inside the implementation — you have to read the source to know what one tick actually does. Over long-term maintenance, interface readability is worth more than interface brevity.

The cost must also be stated plainly: five commands mean five process startups and five state reads/writes, and a failure at any step in between leaves a half-finished tick. So practice requires one discipline: **the tick must be re-entrant**. `should-run` and `claim` are naturally safe (repeated calls just return the same verdict); `update` and `spend-slot` must be idempotent (use the slice ID as the deduplication key); `refresh-state` is pure read-then-write and can be rerun at any time. Without these four semantics clearly separated, retries turn into double bookkeeping.

### 23.2.4 The Complete Shape of One Tick

Assembling the pieces above, one tick looks like this:

```text
[deterministic] should-run ──▶ deny ──▶ exit quietly (no money burned, no log spam)
                    └─ allow ─▶ claim (writes lease: owner + ttl)
                                  └─▶ [model] execute a bounded slice (Agent → Capability → Provider)
                                        └─▶ [deterministic] update (evidence + handoff + next-todo)
                                              └─▶ refresh-state (recompute the next round's view)
                                                    └─▶ spend-slot (book the verified slice)
```

Note that the middle segment is the only place the model participates; both ends are deterministic. That ratio is the quantitative expression of "taking judgment back from the model": **the model supplies the intelligence inside one slice; everything else is the code's responsibility.**

One counterexample: if `should-run` is handed to the model with "do you think we should continue?", you get a scheduler that always says "yes" — because the model's training objective is to keep generating the next token. In the source material's words: it will keep burning quota when there is no progress.

## 23.3 Three States of Human-Machine Collaboration

First, the verdict: **"keeping the human in the loop" is not an attitude; it is three implementable states.**

### 23.3.1 The Three-State Closed Loop

| State | Trigger condition | What the system does | What the human does |
|---|---|---|---|
| Concrete Gate | A human call is needed | Pose one concrete question, then stop and wait | Answer that question |
| Safe Fallback | No human needed | Run one bounded slice; write back evidence + next todo | Nothing |
| Human Adjudication | The machine judged "pass" | Hand over the decision package | Make the call on "dare we merge" |

The key to the three states is not the taxonomy; it is that **the transition conditions must be decided by code**. When to escalate and when to proceed alone is written as configuration, not felt as intuition.

The third state is the chapter's stance sentence: **the machine rules on "pass"; the human rules on "dare we merge."** These two sentences cannot be merged — the former's criterion is rules and tests; the latter's is accountability. A system that lets the machine do both at once is not automating; it is transferring responsibility.

### 23.3.2 When You Stop, Ask One Concrete Question

This is the part of the three states most often done badly, and the one with the highest return on investment.

```text
✗ BAD  Status: waiting for the person in charge
        → nobody knows how to handle it; it becomes a dead block

✓ GOOD  Gate: is moving the risk-control threshold to 1.8 compliant? Please decide
        → the recipient can answer directly, or forward it straight to someone who can
```

The difference is not politeness of wording; it is **answerability**. A vague "waiting on the owner" throws the question to a person who does not exist; a concrete question goes to a concrete person. The former's fate is a task hanging for three days and then being manually closed; only the latter has a chance of being resolved within the hour.

Engineering-wise, you can add one self-check to every gate: **after reading this question, can a new hire answer directly with "yes / no / I don't know"?** All three answers qualify, because "I don't know" can at least be forwarded. If the answer is "we need a meeting to discuss first," the gate's granularity is too coarse and should be split.

### 23.3.3 auto-merge Is Off by Default

The source material includes a runaway teaching scenario: at 23:14 the loop modifies the risk-control threshold on the production branch on its own initiative; at 23:15 it pushes straight to main with no approval; at 23:16 downstream services pick up the new threshold and an alert storm erupts in the small hours; at 07:02 humans finally discover that last night's "improvement" has been live for 8 hours.

So LoopX wrote this into its default configuration: **`auto-merge` is off by default.**

This design deserves its own spotlight, because it demonstrates "defaults are stances." On the feature list, whether auto-merge is possible is a checkbox; in the defaults, it is "off." For a control plane, the choice of defaults matters far more than the number of features — because the vast majority of teams never read the full configuration documentation; they only use the defaults.

## 23.4 The Capability Contract and Verifiable Handoffs

First, the verdict: **the main cause of Multi-Agent failure is not insufficient capability; it is handoffs that don't hold.**

Chapter 7 covered the theory side of handoff contracts: a handoff must be verifiable, or the downstream side cannot tell whether the upstream delivered a half-finished piece or a finished one. This section gives that theory its code form.

### 23.4.1 Three Elements of the Contract

| Element | Contents | If missing |
|---|---|---|
| Bounded | One call does one slice, with an explicit scope | One all-in bet; after failure, nowhere to localize |
| Verifiable | Explicit pass criteria | "Complete" is reported, but nobody can confirm it |
| Vendor-neutral | Swap Providers without changing the contract | Switching one external system means rewriting all the logic |

The easiest element to miss is the first. A Capability phrased "refactor the risk-control gateway for me" is not a capability; it is a wish — it has no boundary, and is therefore neither verifiable nor recoverable. The correct phrasing is "extract the threshold computation in `gateway/limit.py` into a pure function, and keep the existing 12 test cases passing."

This also explains the division of labor between Capability and Provider: the Capability defines "which results count"; the Provider handles "how to obtain them." The former is stable; the latter is replaceable. The memory layers and durable bases discussed in Chapter 26 plug into it at this layer.

### 23.4.2 Leases: The Concrete Mechanism Against Collisions

The first class of incident in Multi-Agent parallelism is fighting over the same card. Two executors claim the same todo, each makes its own edits, and the later write clobbers the earlier one — **no error is raised; you simply discover one day that one person's work has vanished into thin air.**

The lease's four fields:

```yaml
# The lease shape of one todo in .loopx/ (fields illustrative)
id: task-007
owner: executor-2
lease:
  acquired_at: 2026-11-16T09:12:03Z
  ttl_minutes: 15
  renew_count: 2
status: running
```

Four disciplines:

1. **`claim` succeeds only when the task is unowned or the lease has expired**; in all other cases it returns failure instead of queueing — queueing blocks the runner; failure lets it exit quietly;
2. **Renew the lease during execution**; a failed renewal means the state has been taken over by someone else — stop immediately at that point, rather than keep editing;
3. **`update` is bound to the lease**; a write-back without a valid lease is rejected;
4. **The lease TTL must be shorter than your patience.** 15 minutes is not an industry standard; it is an estimate of "how long one slice should take to finish." A TTL too long slows recovery after a crash; too short interrupts normal execution.

The value of these four is that they are all **testable**. In a test, you can simulate a runner crash and then assert that 15 minutes later another runner can claim that card — tests of this kind are the only way a control plane can prove itself.

### 23.4.3 Lanes and Roles: Handoff Without Chat

The second class of Multi-Agent incident is stepping on each other. LoopX's approach gives each agent its own lane, with the role division proposer → executor → evaluator:

```text
proposer  proposes hypotheses      ──▶ writes back evidence + handoff notes
executor  runs a bounded slice     ──▶ writes back evidence + the next todo
evaluator verifies + promotes      ──▶ advances automatically unless a user gate is required
```

The rule: **each role touches only its own lane; crossing lanes requires evidence.**

The effect of this rule is not efficiency; it is **explainability**. When a long task goes wrong at hour 200, you can answer from the lanes "who made this decision, when, on what evidence" — instead of "some session probably changed something around day three." For a non-technical PM, this difference is the difference between "being able to read the progress" and "only being able to listen to reports."

Mapped against Chapter 7's four topology types: the lane mechanism corresponds to a variant of the supervisor–worker topology, emphasizing not control hierarchy but **write isolation**. The debate topology takes its lane form as three lanes each writing evidence, converged by the evaluator — which also explains why debate needs a referee; otherwise the three lanes never converge.

### 23.4.4 The Write-Back Trio

A meaningful write-back contains three things, all indispensable:

```bash
$ loopx todo update --kind fix \
    --evidence "risk-control threshold unit tests pass, baseline 1.8" \
    --handoff  "next runner: verify with concurrent load testing" \
    --next-todo "run load-test on gateway"

# The trio: evidence + handoff + next-todo
# Missing any one, state does not advance; the next round sees only these three
```

Each of the three guards against one failure: **evidence without handoff**, and the next runner doesn't know why the change was made this way, so it re-reasons the whole thing and may reach the opposite conclusion; **handoff without evidence**, and the person taking over cannot verify whether the previous runner did it right; **no next-todo**, and the task stops here, waiting for someone to remember it.

The source material adds one engineering detail: evidence can be protected by SHA-256 checksums for file consistency — what changed, the hash decides. This is for audit, not for performance. In strongly regulated domains like finance, "being able to prove this evidence was not altered" and "having this evidence" are two different things.

One more formulation worth quoting: **a handoff is not "saying a few words"; it is freezing context into state**, so that a new session or a new model can pick it up. That sentence redefines "handoff" from a communication problem into a data-structure problem — and once it becomes a data structure, it can be tested, replayed, and audited.

### 23.4.5 One Line of connect, 9+ Runtimes

```bash
$ cd ~/finbot && loopx connect

# Native / facade support (excerpt):
#   Claude Code          native /loop
#   ZCode                skill facade $loopx
#   Antigravity          skill facade agy
#   dsh                  headless segment (requires loopx[deepseek-harness])
#   OpenCode / Cursor / shell / custom runners   general adapters
```

Anti-lock-in is the core selling point of this design: **not one of the Agent runtimes you already use needs to change; just add one layer of governance.** This is especially practical for an organization like ours with "five or six teams already using different harnesses" — unified governance does not equal unified tooling; the former is achievable, the latter usually is not.

That very neutrality is also what lets it complement rather than replace companion projects for memory, durability, and the like. Chapter 28 will analyze its overlapping boundary with Superpowers specifically; the criterion is given here in advance: **it governs "when to stop, who approves, whether it counts"; it does not govern "how to say it, how to do it."**

## 23.5 Quota Governance

First, the verdict: **quota is not a bill; it is a precondition check on whether the loop may continue.**

### 23.5.1 Three Metering Modes

| Mode | What it meters | Best for | Pitfall |
|---|---|---|---|
| Slice count (slot) | Slices completed and verified | Tasks with a relatively even work rhythm | Slice sizes vary; big jobs get underestimated |
| Compute | Model calls / tokens | Cloud API deployments | Ignores the real cost of human wait time |
| Money | Actual spend | Financial reconciliation | Thresholds distort after unit prices move |

The source material's practice is to mix them: `quota should-run` decides "should it run"; `quota spend-slot` counts only "completed, verified" slices; `quota set --compute-budget 1440` sets the daily slot cap. Each mode governs one stretch; none substitutes for the others.

### 23.5.2 Count Only Verified Slices

This is the most counterintuitive and most important rule in quota design.

If quota is metered by "run count," a constantly failing loop burns through its budget quickly — which looks like a good thing (saving money) but is actually bad: **it treats "failure" and "progress" as equivalent.** The signal the team sees is "budget exhausted," not "it has been failing all along," so the first reaction is to raise the budget.

Metered by "verified slices," failed runs draw no quota but also produce nothing — so the combination "plenty of quota left, yet nothing completed after a whole day" points straight at the problem itself.

### 23.5.3 Three Pressure Levels and the Scheduling Hint

```bash
$ loopx quota should-run
# allow | deny + scheduler_hint: when the next round wakes up

$ loopx quota set --compute-budget 1440   # daily slots (illustrative value)
```

Three levels of behavior:

| Level | Condition | Behavior | Analogy |
|---|---|---|---|
| Normal | Quota plentiful | Wake on schedule per `scheduler_hint` | Heartbeat |
| Soft pause | Quota tight | Drop to low frequency; run only high-value slices | Slowing down |
| Hard pause | `quota_compute=0` | Stop immediately | Pulling the handbrake |

The `quota_compute=0` formulation is practical: it makes "shutdown" a number rather than a boolean switch, so it can share one configuration surface with other quotas. When ops needs a full stop at midnight, changing one number suffices — no need to understand internal state.

`scheduler_hint` is the second practical design: `should-run` answers not just "can it run" but also "when to come ask again." This frees the runner from embedding its own polling strategy — **scheduling policy stays in the control plane; the runner is just an obedient executor**. The same runner can therefore serve goals with different rhythms.

### 23.5.4 Audit Trails and Real Trajectories

Quota, evidence, and gates together are what constitute "auditable." Two moves from the source material are worth copying:

- `review-packet`: hand the owner a "decisions + evidence" package that even non-technical readers can understand;
- Run history, verification, blockers, and accepted write-backs all land in the evidence log; after an incident, everything can be replayed in full from the state.

Real-trajectory facts (publicly disclosed, snapshot 2026-09): two public task trajectories ran to 220.7 hours and 272.9 hours, going through multiple rounds of execution, waiting, human judgment, model switching, and task recovery, and both ended in "current goal recovered, evidence in hand, next step clear" — and **never once auto-merging**. The value of these two numbers is not "how long it can run"; it is the proof that state remains recoverable across multiple days and multiple interruptions.

### 23.5.5 When to Adopt, When to Wait

Four boundaries must be stated up front:

- **Early-stage project**: v0.4.x / v0.5.x marked in preparation; API and architecture may still change; evaluate carefully for production environments;
- **Core-developer dependence**: a single maintainer accounts for a very high share of contributions; exit risk must be part of the calculus;
- **One-shot scripts**: run once and never again; introducing a control plane is pure burden;
- **Not on the critical path yet**: prove stability on non-core paths first, then push onto core paths.

The adoption criteria can be written as three questions: Are you already running multi-day tasks on some harness? Do you worry about AI quietly changing production? Are you willing to spend 15 minutes on scaffolding? Two "yes" answers out of three — worth trying; otherwise, hold off for now.

One sentence for LoopX's stance: **it is not making AI smarter; it is making AI behave like a reliable remote employee — with goals, boundaries, logs, an end-of-day, and a process for getting the boss's signature.**

## Chapter Summary

- The control plane splits into four layers (Kernel / Capability / Provider / Extension), divided by rate of change; the execution path is left to the model, and the control path must be deterministic code.
- The five questions (objective / next / human / evidence / continue) and the five-step tick are two views of the same thing: five decidable predicates, plus a scriptable command contract.
- A handoff holds only when it is "bounded + verifiable + evidence-carrying"; the lease solves post-crash deadlock with a time upper bound; only counting verified slices exposes "it has been failing all along."
- **One line to remember**: keep the loop running, keep judgment with humans — state is files, judgment is code, adjudication is human.

## FinBot in Practice

Before LoopX, FinBot's daily triage was a cron job plus a `STATE.md`. It ran, but three questions went unanswered: why was issue 3 skipped yesterday? Who verified the triage quality? If we need to stop it, which file do we change?

The onboarding order is deliberate; the four steps cannot be swapped:

```bash
# ① Define the goal: scope hard-coded, permissions hard-coded
$ loopx start-goal --guided \
    --goal-text "Daily triage of FinBot's new issues; group by module; flag whether money calculations are involved"

# ② Week one report-only: each round's gate only asks "escalate to a human?"; no code touched
$ loopx todo update --kind report

# ③ Once the false-positive rate stabilizes, open up fixes; set the daily slot cap at the same time
$ loopx quota set --compute-budget 1440

# ④ Real merges still go through the human gate — auto-merge stays off by default
```

Step ② is the easiest to skip and the one to hold onto hardest. FinBot's first version went straight to fix capability, and in the first week it twice "casually" edited examples in the rules-library documentation — not malice; it believed the examples had drifted from the code. Only after the rules-library documentation went into the deny list, and the `--kind` of `todo update` was restricted to `report` and `fix`, did the problem converge.

Three changes after onboarding are worth recording:

- **Recovery became a default capability.** Before, when a session broke, the specialist had to re-describe the context from scratch; now `refresh-state` produces "goal + evidence in hand + next step," and work simply resumes.
- **Gates became concrete.** The old escalation message was "human confirmation needed"; now it is one concrete question: "Moving rule R-107's threshold from 1.5 to 1.8 will affect 47 verdicts from the last 30 days — approve?" — the human cost of the two versions differs by an order of magnitude.
- **Quota exposed the real problem.** Slots still had headroom, yet one week's completed-slice count dropped noticeably. The evidence log showed the upstream account API timing out, leaving large numbers of slices stuck at the verification stage — a problem completely invisible under the old "run count" metering.

One lesson to write down: **do not tune the TTL in the first week.** We initially set the lease very long (afraid of interrupting normal execution), and a runner crash left a task unclaimed for 40 minutes. After moving to 15 minutes, recovery time normalized and "normal execution interrupted" never materialized — because a single slice's execution time was always meant to be short.

## Further Reading

- The theory side of loops and termination conditions: Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- Multi-Agent topologies and handoff contracts: Chapter 7, "Pillar Four: Multi-Agent Systems"
- The four methodology lectures (discipline / pipeline / loop / guardrails): Chapter 22, "Methodology: Superpowers and Loop Engineering"
- Its position in the Five-Layer Coordinate System and same-layer rivals: Chapter 24, "The Five-Layer Tool Coordinate System"
- Concrete combinations with memory layers and durable bases: Chapter 26, "State & Memory Layers and Durable Bases"
- Analysis of the overlapping boundary with Superpowers: Chapter 28, "Overlap, Composition, and Runtime Kernels"
