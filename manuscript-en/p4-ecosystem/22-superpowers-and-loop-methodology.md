<!-- translated from manuscript/p4-ecosystem/22-方法论Superpowers与Loop.md on 2026-11-20 -->
# Chapter 22 Methodology: Superpowers and Loop Engineering

> **How to read this chapter**: This chapter hands you no tool list; it hands you a ruler. When you finish, you should be able to judge which of the four problems an Agent tool actually solves for you — "rules that won't hold," "work that never finishes," "nobody kicks it off," or "it won't stop" — and which segment your own system is missing.
> **Original lectures**: Part 3-01 ~ 3-04 (Superpowers ① the discipline engine / ② the pipeline / Loop ① the loop engine / ② production guardrails)
> **Core takeaway**: **The value of methodology is not making the model smarter; it is making the process "unskippable." The four lectures map to brakes, an assembly line, an engine, and guardrails — missing any one of them is an incident.**

## 22.1 The Discipline Engine: Turning "Thinking It Through" into Mandatory Steps

First, the verdict: **nine out of ten rule failures are not caused by "not written clearly enough"; they are caused by nothing forcing the rules to be read before the action happens.**

Prompt Engineering solves "saying it clearly," Documentation Engineering solves "writing the rules down," and the discipline engine solves "following them." These three are often treated as one thing, and the usual result is that none gets done: the documentation runs three thousand words, and the model has already drifted off course by the third turn. The harness introduced in Part 1 (the full execution-and-governance structure wrapped around the model) lands here as a very concrete question — **which beat the enforcement point sits on**.

### 22.1.1 A Reproducible Failure Scene

The source material contains a teaching scenario whose structure is complete enough to serve as a template.

Line 3 of the FinBot repo's `CLAUDE.md` says "write the failing test first, then touch production code." One day a session got the assignment: "fix the rounding bug in redemption amounts." The next three steps were all wrong:

1. It edited `redeem.py` directly without writing a single test — **line 3 was skipped**;
2. It replied "Fixed, the logic is more rigorous now" — **with no verification output at all**;
3. After release, large redemptions showed errors at the cent digit, affecting transactions counted in the tens of thousands (illustrative numbers).

The post-mortem attribution easily goes astray: is it that the model cannot write tests? No. The same model writes tests perfectly well when explicitly asked. The real conclusion is — **it read the documentation; it never read the discipline**. Between reading and doing, an action slot is missing.

### 22.1.2 Three Root Causes

| Root cause | Manifestation | Why adding documentation doesn't help |
|---|---|---|
| Passive | Written in a file ≠ read before an action | If never triggered, it does not exist; more words only dilute the point |
| No-Check | The process lacks a "don't touch anything yet — check the rules first" step | The model has no concept of "before starting work"; it only has "the next token" |
| Rationalization | "It's just a small change." "I know what I'm doing." | The stronger the model, the better it gets at finding reasons why "this time is special" |

The third row is the new development of recent years. Early models failed because they "couldn't"; now the failure is more often "could, but chose the lazier path." So what you add should not be knowledge — it should be **friction**.

This yields the section's definition: **discipline engine = an unskippable checkpoint inserted before an action happens.** It does not raise capability; it removes the possibility of "forgetting."

The counterexample is clear: bold "please do not skip tests" three times and put it at the very front of the documentation — by week two it still gets skipped, because you changed text, not control flow.

### 22.1.3 Three-Layer Hijacking: Why It Can't Be Bypassed

Superpowers sets hooks at three points of the session lifecycle simultaneously — the source material calls it "three-layer hijacking":

| Layer | Name | Trigger | Effect |
|---|---|---|---|
| L1 | Hook | Session start, clear, context compaction | Injects the discipline text into context; no relying on a human to remember to paste it |
| L2 | Meta-skill (bootstrap) | First-message context | Injects `using-superpowers` and establishes the 1% iron rule |
| L3 | Skill | When a skill matches | Loads `SKILL.md` on demand; no match, no window spent |

One key clarification here, which many secondhand write-ups get wrong: **it is not injected via `CLAUDE.md`**; it goes through hooks plus the model's native Skill tool. Since v6.x, slash commands have been removed entirely; the `/superpowers`-style usage you see in older articles no longer exists on v6.x.

The 1% rule is the soul of this whole apparatus, and the original text is short:

> If you think there is even a 1% chance a skill might apply… YOU DO NOT HAVE A CHOICE.

The engineering meaning of that sentence: take the judgment "should the process be followed" out of the model's discretion. The cost is that it intercepts some cases that never needed intercepting — which is exactly the design intent. **The price of discipline is that it leaves no room for negotiation.**

### 22.1.4 Four Ways to Set Rules for AI

| Approach | What makes it work | How it fails | Best for |
|---|---|---|---|
| Prompt templates | A human pastes them manually | One missed paste, one failure | Single-turn, highly deterministic tasks |
| Project documentation (`CLAUDE.md`) | Resident context | Passive; not guaranteed to be recalled before an action | Project conventions, terminology, formatting |
| External orchestration frameworks | Hard constraints in code | Deterministic but heavy; adopting one means major rework | Extremely stable processes that must be audited |
| Native skills + hooks | The session launcher | Depends on the hook actually running | Discipline that must be "unskippable" |

The first three rows all require **a human to remember first**; the fourth row hands that job to the session launcher. To judge which one a team should use, ask one question: when these rules fail, who notices? If the answer is "someone happens to notice it during review," then what you need is not longer documentation.

### 22.1.5 Install and Verify: One Hook, One Interception

The configuration itself is short — short enough to be skipped, which is exactly the point of this section.

```json
// finbot/.claude/hooks/hooks.json (command per the official docs; run-hook is the cross-platform entry-point spelling — platform script extensions differ)
{
  "matcher": "startup|clear|compact",
  "hooks": [
    {
      "type": "command",
      "command": "${CLAUDE_PLUGIN_ROOT}/hooks/run-hook session-start",
      "async": false
    }
  ]
}
```

The `compact` entry in `matcher` deserves a sentence of its own: **context compaction is the moment discipline is most likely to be lost**. After compaction, rules written into the window early may be summarized away while the task keeps running. Treating compaction as another "session start" is the line most likely to be missed when copying this configuration.

There is exactly one way to verify: after `/clear`, you must see the `injected` marker from `using-superpowers` — only then is it installed. The anti-pattern is "installed the plugin, so it must be active" — the source material points out explicitly that many teams never verify the hook has actually run even once.

Once verification passes, try an interception with a real task. The three interception records in the source material are typical:

```text
claude › "This is just a simple question."
rule   › Questions are tasks. Check for skills.                    ✗
claude › "I need more context first."
rule   › Skill check comes BEFORE clarifying questions.            ✗
claude › "I know what that means."
rule   › Knowing the concept ≠ using the skill.                    ✗
```

Three attempts to skip TDD, three stops by the same table. Note items two and three: what they block is not "laziness" but **wrong ordering** — "clarify first, check skills later" instead of "check skills first, then answer." Most failures of process discipline happen in the ordering.

### 22.1.6 Five Constraints on Writing Skills

A badly written skill makes installation pointless. The source material gives five constraints; the first two are hard pitfalls:

**① The `description` states only "when to use it," not "what it does."** The frontmatter carries only `name` and `description`, 1024 characters in total at most.

```yaml
# ✗ A process summary → the model follows the description and never reads the body
description: "Reviews code, checks tests, then approves."

# ✓ Trigger conditions only → matched, loaded, and the body actually read
description: "Use when reviewing code before merge or after implementing a task…"
```

The pitfall record is specific: with "code review between tasks" in the description, the model ran only one review, while the process requires two phases (spec compliance + code quality). **The `description` is a routing key, not a summary.**

**② No `@` syntax in cross-references.** `@` means immediate forced loading; using it inside a skill burns the entire context budget in one shot:

```markdown
✗ See @../tdd/SKILL.md and @../plans/SKILL.md   → context: 203,114 / 200,000
✓ When you need TDD, read skills/test-driven-development/SKILL.md
```

This echoes the verdict of Chapter 4 exactly: context is a budget, not a repository. A reference should say "when to go read that document," not "paste that document in here."

**③ Process skills outrank implementation skills.** `brainstorming` and `writing-plans` come before TDD. Reversed, you get "efficiently doing the wrong thing." The v6.x precedence is: your explicit instructions > Superpowers skills > default system behavior — the framework deliberately demotes itself; it obeys whatever you say, and only falls back to skills when you say nothing.

**④ Anti-rationalization tables, copied from the template.** Two tables: `Red Flags` (stop and check) and `Common Rationalizations` (blocked one by one).

```markdown
Red Flags
- Edited production code directly
- Wrote the code first, tests after
- Claimed "done" with no freshly-run verification output

Common Rationalizations
"It's just a small change" → small changes can still miscount money
"I know what I'm doing"    → knowing ≠ evidence
"It looks right"           → no new evidence, no claiming done
```

The point is to first collect the excuses your team has **actually said**, then hard-code them one by one — don't invent them from thin air. This is also the most transferable part of the four lectures: even without installing the framework, you can copy these two tables into your own documentation.

**⑤ The skill itself must be testable.** Apply TDD to the skill: have a subagent run stress scenarios ("just change one line, don't write tests"), first observe how it bypasses the rules (RED), then write the minimal `SKILL.md` against that failure (GREEN), then add the excuses it newly found into the tables and test another round (REFACTOR). **Skills are not written; they are forced into existence by failure scenarios** — the same lineage as the Evaluation Engineering of Chapter 10.

### 22.1.7 Costs, Boundaries, and Counters

Discipline buys a **predictable floor**, not a higher ceiling. There are five benefits and one cost: **slower and more expensive** — the project itself admits it is slower and more token-hungry than going without it.

| Benefit | What it means in engineering terms |
|---|---|
| Predictable | The same task follows the same process, regardless of the model's state that day |
| Auditable | spec / plan / task reports all live on disk; every step can be traced back |
| Transferable | Discipline moves from human brains into the repo; new people don't depend on word of mouth |
| Reproducible | Swap models, swap people — the process still holds |
| Regression-testable | Skills can be re-verified repeatedly under stress tests |

Three known boundaries you must know when landing it:

- **The framework demotes itself**: one line of "don't write tests" in the project `CLAUDE.md` and the entire discipline silently fails. Audit your project documentation regularly; don't let a throwaway sentence switch the whole discipline off.
- **TDD dogmatism**: forcing TDD during exploration and prototyping is over-constraining. Declare explicitly "this is a spike" and follow the feasibility path.
- **Official capabilities encroaching**: Plan Mode, native Skills, and built-in subagents are covering parts of its differentiation. So back your critical disciplines with an extra layer in CI — **any automatically enforced rule needs a human fallback, including the rules themselves**.

How do you know it actually works? Ignore the stars; look at your own counters:

| Metric | Target | Provenance |
|---|---|---|
| Hook injection success rate | Should be a constant 100% | Self-measurable |
| Editing production code with skills skipped | 0 occurrences | Self-measurable |
| TDD trigger rate | Ablation: 8/10 with discipline; 5/10 without | Author's own test, extremely small sample |
| Speedup multiple | — | Official claim; not independently reproduced by this team |

## 22.2 The Pipeline: Turning One Delivery into a Regression-Testable Production Line

First, the verdict: **one context cannot hold one complete requirement. That is a physical limit, not a model defect.**

The previous section solved "not following the rules"; this section solves "following the rules and still failing to finish big work." The two failure modes are entirely different: the former is jumping, the latter is amnesia.

### 22.2.1 The Single-Session Ceiling

The teaching scenario in the source material traces a very common curve:

```text
dev-a › Add a recommendation to the DCA plan
claude › Asks and writes for 40 minutes; requirements drift 3 times
ctx    › 68% → compact triggered → early decisions lost
claude › While editing file 7, the conventions of file 2 are already forgotten
review › Author reviews own work; only the freshly written section is visible
✗ 2,100 lines committed · 3 tests · 41 review comments
```

Four symptoms map to three root causes: **context pollution** (requirements, implementation, and rework mixed together; early decisions diluted by later details), **serial-only** (no parallelism, and no independent acceptance points), and **grading your own homework** (unable to see your own just-made implicit assumptions).

Note the last one: it is not the same class of problem as the first three. The first three can be solved by "splitting"; the last one must be solved by "a different pair of eyes." This also explains why review in the pipeline must be an independent role, not a second round by the same subagent.

### 22.2.2 Skill Census: 14 → 15, Four Groups

Superpowers ships 14 skills measured on 2026-09-14, 15 from v6.3.0 (09-21); re-checked 2026-11: latest v7.0.2 (Appendix D) — not the 20 circulating online (that number confuses it with a Chinese fork). Four groups, four jobs:

| Group | Skills | Key constraint |
|---|---|---|
| Design | `brainstorming` / `writing-plans` | No code and no scaffolding until the design is approved |
| Implementation | TDD · `executing-plans` · parallel dispatch · git worktrees | One fresh subagent per task |
| Verification | Four-phase debugging · verify-before-done · requesting and receiving review | Each review returns a dual verdict |
| Wrap-up | `finishing-a-development-branch` · SDD | Re-review the whole branch before merge |

The pipeline order is fixed: `brainstorming → writing-plans → SDD → review → finishing`. The first stage carries a HARD-GATE; the second splits requirements into 2–5 minute micro-tasks; the third dispatches; the fourth issues the dual verdict; the fifth closes out the whole branch.

There is exactly one criterion for task granularity: **hand it to a person with zero context — can they finish it?** The official phrasing is harsher — written for "a junior engineer with no taste, no context, and an allergy to tests." That sentence is not an insult; it is an acceptance criterion: if the task fails it, it needs to be cut further.

### 22.2.3 The SDD Dispatch Loop and the Status Protocol

The controller only adjudicates; it writes no code. The loop in its hands has six steps:

1. **Dispatch**: launch a fresh subagent with an explicitly specified model tier;
2. **Implement**: the subagent implements per the brief; the brief contains none of the main session's history;
3. **Self-check**: inline self-review;
4. **Review**: an independent reviewer returns two verdicts in one pass — "spec compliance + code quality";
5. **Fix loop**: at most 5 rounds; rounds 1–3 resume the original implementer, rounds 4–5 switch to a new implementer on a stronger model;
6. **Archive**: write the task report into the ledger and update `progress.md`.

The tiering of step 5 is worth copying: the early rounds let the original implementer fix things (it knows its own intent); the later rounds swap in someone new (the original implementer is already stuck inside the problem). If round 5 still does not converge, a circuit breaker fires and hands the decision to the controller — **non-convergence is itself a signal, not a reason to keep retrying**.

Task reports use a four-value status protocol; all four are indispensable:

```text
DONE                 complete; may proceed to the next task
DONE_WITH_CONCERNS   complete with reservations (list attached)
NEEDS_CONTEXT        insufficient information; needs more context
BLOCKED              stuck; needs human adjudication
```

The `DONE_WITH_CONCERNS` intermediate state is the most practical invention in the whole protocol. In reality most tasks are "finished, but I'm unsure about two spots"; teams with binary-only protocols report them as DONE, and the problems detonate after merge.

### 22.2.4 Three Must-Set Parameters

The pipeline has three parameters; leave any unset and installing it was pointless:

**① Dispatch must explicitly specify the model.** The tiering in the source material: mechanical tasks (formatting, bulk renames, test scaffolds) on the cheap tier, integration and debugging on the standard tier, architecture and final review on the strongest tier.

```python
# ✗ Silently inherits the session default; the tiering design is breached; cost 1.0×
dispatch(implementer, task="task-3")

# ✓ Explicitly specified; cost 0.42× in the material's example (illustrative number; actuals per your bill)
dispatch(implementer, task="task-3", model=STANDARD)
```

This is the framework's **only cost-saving switch**, and omitting it raises no error at all — the most dangerous kind of default.

**② `progress.md` is the anti-amnesia ledger.**

```markdown
task-1  DONE                  round 1  model=std   38k tok
task-2  DONE_WITH_CONCERNS    round 3  missing i18n cases
task-3  IN_PROGRESS
task-4  PENDING
# Cumulative 142k tokens / budget 300k (illustrative numbers)
```

The ledger records four things: status, rounds, model, tokens. Read it before every dispatch. Without a ledger you get the most expensive failure mode — **re-dispatching already-completed tasks after a context compaction**. One more caution: `.superpowers/` is git-ignored, and `git clean -fdx` will destroy it along with everything else.

**③ Rulings, not stalls: stop only when stopping is warranted.**

Only four classes of thing should stop and ask a human: irreversible or destructive operations, security-sensitive actions, side effects outside the working tree (merge / push / publish), and a plan that is thoroughly broken. Everything else is self-adjudicated, with one record left behind:

```text
Ruling: adopt the platform-standard field naming — rationale: removes one mapping — cost: 3 renames
```

This rule comes from a real incident: a session was stuck for nearly 9 hours on a conflict it could have self-adjudicated (author's own account). Compare with the Human-in-the-Loop of Chapter 15: **not everything should be escalated to a human** — do first and log afterwards for the reversible; escalate to a human only the irreversible.

### 22.2.5 Three Tiers and "When Not to Turn It On"

| Tier | Scope | Upfront cost | Review | Best for |
|---|---|---|---|---|
| Manual | Single session, linear | 0 minutes | Self-reviewed | ≤2 files, exploration |
| Semi-auto | Single session + plan | About 10 minutes | Still self-review | Changes across 3–5 files |
| Pipeline | One subagent per task | 15–20 minutes | Independent dual verdict | Big changes, features that will be handed over |

The trigger for the pipeline tier is "one of three": changes touch ≥3 files / an architecture decision is needed / the work will be handed to someone else. If none of the three applies, running the pipeline is a net loss — a one-line copy change goes through the full brainstorming flow with 15 minutes of upfront cost for 30 seconds of actual change.

Four safety valves must also be installed at the same time: **a hard cap of 5 fix rounds**, **subagents forbidden from spawning subagents** (explicitly mandated in v6.x; otherwise every task gains a duplicate review), **one worktree per branch** (`.worktrees/` inside the project), and **a whole-branch review before merge** (each part correct, the combination not necessarily).

The biggest waste with this framework is not using it wrong; it is **using it where it isn't worth it**. The second biggest is **half-use** — paying the startup-check cost every time while the skills almost never get triggered.

## 22.3 The Loop Engine: Ticks, Termination, and State Advancement

First, the verdict: **until a human presses the first Enter, the entire pipeline sits still.**

The previous section turned one delivery into a production line, but the line only runs while a human watches. An MR filed Friday at 18:02 gets its first look Monday at 10:14 — 64 hours in between. The AI is asleep, the humans are asleep, and only the bugs are awake. The question this section answers: **who kicks off this batch of work every day.**

### 22.3.1 Three Things That Never Grew

| Gap | Manifestation | Consequence |
|---|---|---|
| No trigger | The only way to start is a human pressing Enter in a terminal | No human around, no system — just a pile of static files |
| No cross-run state | Every run starts from zero | Lessons from the last run never enter the next input; experience resets to zero forever |
| No graduation awareness | Either daring only to "make suggestions" or jumping in one step to "auto-merge" | That huge middle level gets skipped |

The fix is not waiting for a stronger model; it is adding scheduling, state, and graduated autonomy at the system level. The paradigm shift reads: **from "humans prompt the Agent" to "humans design the loop, and the loop prompts the Agent."** The three-stage evolution — Prompt Engineering → Context Engineering → Loop Engineering — moves one layer further out each step.

### 22.3.2 First, Know Which Level You Are At

Borrowing the SAE self-driving levels, the source material gives three:

| Level | Name | What humans do | Risk |
|---|---|---|---|
| L1 | Report-only | Make all decisions; the Agent only produces lists and candidates | Low; high value |
| L2 | Assisted fixes | Can edit code and open MRs, but must be paired with a verifier + human gate | Medium; the realistic target for most teams |
| L3 | Unattended | Runs to completion and merges on its own | High; auto-merge is the cardinal sin |

The vast majority of teams should stop at L2, and even within L2, "auto-merge" should be opened only for low-risk changes. Skipping levels is the most common deployment incident: day one, write access granted; day three, someone discovers it broke something; day four, the whole loop is switched off.

### 22.3.3 The Eight Segments of One Loop

The source material dissects a complete loop into eight segments; this decomposition is more useful than any architecture diagram:

| Segment | Action | Via | If missing |
|---|---|---|---|
| ① Scheduling | Trigger | automation / cron / webhook | Nobody kicks it off |
| ② Routing | Pick the skill | skill routing | Every run rethinks the how from scratch |
| ③ State | Read/write | `STATE.md` | Experience resets to zero |
| ④ Isolation | Open a worktree | git worktree | Experiments pollute the main branch |
| ⑤ Implementation | maker does the work | subagent | — |
| ⑥ Verification | checker reviews | tests / lint / scans | Self-reviewed work |
| ⑦ Integration | Land it | MCP / Git / tickets | Finished work can't be connected back |
| ⑧ Gate | Human adjudicates | human gate | Auto-merge incidents |

The maker / checker separation of segments ⑤⑥ is the core: **the one who writes and the one who reviews cannot be the same entity**. There is also a **circuit breaker** independent of the verification flow — cost or scope over the limit means stop and escalate to a human, not keep retrying. Verification governs "was it done right"; the circuit breaker governs "is it still worth doing at all."

### 22.3.4 Five Building Blocks and One Cross-Cutting Thread

| Block | Question answered | Concrete form |
|---|---|---|
| Scheduling | When does it run | cron / CI schedules / webhooks |
| Isolation (worktrees) | Where does it run | One independent worktree per experiment |
| Skills | How does it know to do it | The `SKILL.md` of the previous section |
| Connectors | What can it touch | MCP / Git / ticket systems |
| Sub-agents | Who builds, who reviews | maker / checker separation |

The sixth element is not a sixth primitive: **memory / state is the cross-cutting spine**, threading through the other five — the line that lets experience accumulate across runs.

The most important information in this table is row 3 — **Superpowers is one of the five building blocks, not a separate thing**. For a team that has already landed skills, the shortest path is "attach a scheduler + a gate to the already-validated pipeline." The converse also holds: **a loop without skills is just a bot that makes the same mistakes on schedule every day.**

### 22.3.5 Four Switches That Plug the Agent into Scripts

A loop can only land if the Agent has a scriptable command-line contract. Otherwise you will be sitting next to it in the terminal forever.

```bash
$ codex exec \
    --sandbox workspace-write \
    --json \
    --output-schema triage.schema.json \
    -o last.json \
    "List open issues added in the last 24h, group them by module, output JSON"

# ① --sandbox three tiers: read-only / workspace-write / danger-full-access
# ② --json: JSONL event stream, consumable by scripts
# ③ --output-schema: constrain the structure of the final reply with JSON Schema
# ④ execpolicy (.rules): write "which commands are allowed" as a rules file
```

The four switches map to four things: **permissions (what it can touch), observability (what the script can read), structure (whether output is parseable), and boundaries (the command whitelist)**. Missing any one of them, this loop can only run under human supervision.

### 22.3.6 Cross-Run State Must Have Exactly One Writer

This is where this section's incidents are most likely to happen. Multiple loops concurrently write the same `STATE.md`; the later write clobbers the earlier one, and experience silently disappears — no error is raised; you simply discover one day that it is making the mistake it made three months ago.

```yaml
# .github/workflows/daily-triage.yml
concurrency:
  group: state-writer        # single-writer lock
  cancel-in-progress: false  # queue up, don't discard
```

```bash
# safe_commit: on conflict, reset to the remote HEAD and replay the local results
$ cp state/*.json $TMPDIR/
$ git fetch && git reset --hard origin/main
$ cp $TMPDIR/*.json state/ && git commit -m "chore: state" && git push
```

The value of this pattern is zero infrastructure cost: **state is just files committed back to the main branch**, the workflow is the only writer, and everything external is read-only. The cost is file-level last-writer-wins, so state must be replayable.

### 22.3.7 Five Practices and Six Levers

**Idle runs must be nearly free.** A loop that runs every 5 minutes spends the vast majority of runs on "nothing to report." If an idle run costs more than zero, nobody dares run it at high frequency; run it at low frequency and it misses immediate problems. The approach: pass everything through non-LLM rules first, and exit immediately on a "no anomalies" hit. This is not stinginess — **idle cost determines how often a loop can run, and frequency determines whether it is useful at all.**

**Match the model to the task.** Triage and classification on the cheap tier (dozens of runs a day without wincing); fix implementation on the strong tier only for the few calls that actually change things; the strongest tier only for final review — and final review is a low-frequency action, so don't let it into high-frequency loops.

**Hooks are reflexes; schedules are heartbeats.** Event-driven has low latency but exists only when triggered; time-driven catches the things nobody triggers. Hang "daily security scan" on a webhook and it never scans unless someone pushes code; hang "MR review" on a 5-minute poll and you get high latency, many idle runs, and a burning bill. The criterion is one sentence: **is this thing's trigger signal an "event" or "time"?**

**Report for a week before granting fix capability.** L1 report-only → accumulate false-positive data → tune the rules against false positives → only then move up to L2. Teams that skip the second step switch this loop off in week three — not because it was useless, but because the false positives annoyed everyone to death. **The false-positive rate is the only metric worth watching in the L1 phase.**

The six levers double as an acceptance checklist: schedulable (the trigger lives in configuration, not in someone's to-do list), isolatable (tried in a worktree; rejected means discarded), verifiable (maker / checker separation), continuable (`STATE.md` across runs), auditable (run logs written to disk), and escalatable (over-limit is explicitly handed to one person, not a silent failure).

The readiness tool in the source material, `loop-audit` (illustrative tool), turns these items into a score: `Loop Ready: 58 / 100 · L1`. With "STATE present, verifier present, manual escalation path present" but "no deny-list, no cost cap, no run logs," it sits at this level without fix capability. The tool blocks CI directly with exit code 2, so it can serve as a gate (tool versions and dimensions will change; snapshot 2026-09).

### 22.3.8 Not Everything Should Be Looped

Four boundaries: one-shot work (writing the scheduler costs more time than it saves), no feedback signal (after the run you cannot tell right from wrong; it just generates noise on schedule), code changes without a gate (equivalent to letting it improvise on the main branch), and idle runs that aren't cheap (turn up the frequency and the bill starts talking). One more empirical observation: Agents perform noticeably better on smaller repositories; when the repo is too large, narrow the scope first.

## 22.4 Production Guardrails: Can Run ≠ Dare to Run

First, the verdict: **building a loop takes an afternoon; making it trustworthy takes a quarter.**

The previous section got the loop running. This section addresses the deadlier question: when it runs wrong, who is accountable.

### 22.4.1 Forty-Seven Retries at 3 A.M.

The log excerpt in the source material is a standard incident sample:

```text
03:14:02 › CI failed → dispatch a maker to fix
03:16:41 › Tests still red → dispatch another maker
03:21:08 › Tests still red → try a different angle
… (41 attempts in between, all the same root cause: the database connection string was never configured)
05:52:33 › Attempt 47, still failing
```

Overnight: zero effective fixes, 47 full runs, and a bill nobody anticipated. **It wasn't broken; it just didn't know it should "stop."**

Four gaps map to four incidents:

| Gap | Incident shape | Engineering fix |
|---|---|---|
| No deny-list | Casually refactored the showcase layer and the scoring logic | `gate.yaml` mechanical gate |
| No circuit breaker | "One more try" until dawn | Hard cap on the dollar budget |
| No kill switch | Stopping requires a code change or a release | A flag or a label |
| No run logs | After the incident, only guesses about "what it probably did that day" | Run logs written to disk |

None of these four is an AI capability problem; they are all engineering infrastructure — and precisely the part most often skipped when teams land this in practice.

### 22.4.2 The Cardinal Sin and Four Safety Valves

The cardinal sin of unattended automation is **letting it merge by itself**.

The alternative the source material offers is called the **triage inbox**: don't aim for "it merges itself in"; aim for "it organizes the candidates and lays them out in front of you." One-line version: **the Agent only delivers; the human decides.**

Four safety valves wrap the loop layer by layer, from outside in: kill switch (one-click fuse) → deny-list gate (key files off-limits) → worktree isolation (rejected means discarded) → the core maker → checker → integration. The circuit breaker is not one of these four layers; it cross-cuts alongside: **cost or scope over limit → stop immediately → escalate to a human, not retry.**

The nesting is worth memorizing: the further out a layer sits, the simpler it should be — simple to the point of being unable to fail. The kill switch is a flag, not a process — it only means something if, in an emergency, you can find it and change it.

### 22.4.3 Seven Production Patterns You Can Clone Directly

| Pattern | Level | Frequency | Key point |
|---|---|---|---|
| Daily Triage | L1 | Daily | Triage; record false positives via critique after each run |
| Issue Triage | L1 | Daily | Triage noisy issues; Daily's companion |
| Changelog Drafter | L1 | Each release | Draft release notes; publish only after human approval |
| PR Babysitter | L2 | 5–15 minutes | Watch PR status; mark mergeable only when policy is satisfied |
| CI Sweeper | L2 | 5–15 minutes | Clean up and repair CI; must be wired to a circuit breaker |
| Dependency Sweeper | L2 | Daily | Patch and low-severity CVEs only; majors go to humans |
| Post-Merge Cleanup | L2 | Daily / every 6 hours | Post-merge cleanup |

Two sentences of design principle: report-only patterns are low-risk and high-value, do them first; fix-capable patterns require verifier + circuit breaker + human gate. Frequency also comes in two forms: scheduled work uses cron or schedule-type pipelines; PR-class work goes through event hooks.

### 22.4.4 Set Circuit-Breaker Thresholds in Money, Not in Rounds

This is the most easily overlooked practice in this section, and the one with the most universal value.

"At most 5 retries" sounds like a guardrail, but 5 failed full runs can cost far more than 1 — because every run is burning context. The correct formulation is **dual dollar caps**: a per-run cap plus a daily cumulative cap; over the limit, stop and escalate to a human.

The two deployment modes measure differently:

| Mode | Unit | What is measured |
|---|---|---|
| Cloud API | Dollars | The token bill; a model price hike makes the bill heavier immediately |
| Self-hosted | GPU·hour + queue depth | The cost doesn't disappear; it becomes compute saturation and queueing |

**Don't assume self-hosting saves money**: it merely swaps the "money" constraint for the "compute saturation" constraint.

### 22.4.5 Deny-Lists Must Be Mechanically Enforced, Not Pleaded

```yaml
# gate.yaml (illustrative config)
deny:
  - "src/showcase/**"      # the public showcase layer; breaking it directly hurts appearances
  - "docs/primitives/**"   # core primitives documentation; team consensus
  - "tools/audit/**"       # the scoring logic itself; no self-review, no self-modification
  - "**/*.lock"
on_violation: reject       # not a warning — an outright rejection
```

The contrast with the counterexample is stark: putting the deny-list into a prompt — "please don't modify the showcase layer" — obligates the model to nothing. The mechanical gate's virtue is that **it does not negotiate**: on a hit it rejects — no explaining, no bargaining, no context considered.

One companion principle: **stack loops, don't pile up agents.**

| Layer | Loop | What it automates |
|---|---|---|
| L1 | Agent loop | How a single task gets done |
| L2 | Verification loop | Independent verification; failures get sent back |
| L3 | Event-driven loop | External events trigger it; real signals get connected |
| L4 | Hill-climbing loop | Uses production traces to rewrite the harness itself |

The first three layers automate work; the fourth automates improvement. Some teams feed human corrections back into the next round of runs as ground truth — in the source material's words: **without that feedback arrow, what you have is a script, not a loop.**

### 22.4.6 Just Three Files

Landing governance requires no platform; it requires three files checked into Git:

| File | Contents | If missing |
|---|---|---|
| `gate.yaml` | Deny-list; a hit means reject | It casually modifies exactly the place you least wanted touched |
| `loop-budget.md` | Per-run + daily dollar caps | The bill has no ceiling |
| `STATE.md` | Cross-run state + kill switch flag | Experience resets to zero, and it can't be stopped |

Three disciplines: all three files go into Git (governance rules deserve review and history just like application code); the kill switch flag must be findable and modifiable by non-technical colleagues (in an emergency, anything else equals having none); and **missing even one, don't go to L2** — fix capability without a gate and a budget is an incident, not efficiency.

As for whether all this is worth it, first look at the four numbers, then at where they came from: a production alert-investigation agent handles 11,000 full alerts per month; non-LLM rules pre-filter and block over 85% before the model is called; a single investigation dropped from over 10 minutes to about 2 minutes; per-investigation cost dropped to $0.28. **These are the vendor's own engineering-blog claims, and they cover the investigation stage only, not end-to-end MTTR** — when citing, you must not write them as "MTTR dropped from hours to 2 minutes."

Another number is Grade C evidence: one blogger reports running 32 MRs through a full AI-review closed loop — 59% (19) passed clean, 25% (8) had suggestions but nothing blocking, 16% (5) surfaced real problems needing fixes, 4–8 minutes per iteration. The direction of the conclusion is credible; reproduce it yourself once before copying the numbers.

### 22.4.7 Four Trust Tiers

| Tier | What the Agent does | What humans do | Gate |
|---|---|---|---|
| Assist | Completions and suggestions | Lead throughout | Not needed |
| Draft | Produce candidates | Decide item by item | Human approval |
| Auto-merge | Edit code and open MRs | Review exceptions only | verifier + gate |
| Autonomous | Run end to end on its own | Set goals only | Every guardrail in place |

The vast majority of teams should stop at the third tier, and even within the third tier, "auto-merge" should be opened only for low-risk changes. The fourth tier suits only a very few mature scenarios.

One final reminder about selection criteria: **star count is not maturity**. The ~10k-star loop tooling tier (ralph-claude-code, strands and peers) has real methodology and real CLI documentation, but its unified entry point is still an early version and some sub-packages cannot be installed from package managers; the command-line agent at the 120,000-star level has a stable contract, sandbox tiers, and complete official CI integration — the best teaching vehicle; the 237k-star DeepSeek Harness has beautiful ideas, but its release is still a preview. Write a big-star tool into your production dependencies on sight, and the tutorial will expire before it does. Three selection questions: Is the command-line contract stable? Can it run non-interactively? Is there official CI integration? Only when all three pass does it enter production (star counts and versions are snapshot 2026-09; re-verify before citing).

## 22.5 The Four Lectures as a Ruler

First, the verdict: **these four lectures are not four products; they are a set of criteria. Every tool in the twenty-nine lectures that follow can be measured against them.**

![Figure 22-1 The four methodology stages: discipline → plan → execute → gate](../../figures-en/fig-22-1.svg)

The division of labor across the four lectures compresses into one table:

| Lecture | What it solves | One-line criterion | Symptom of installing it wrong |
|---|---|---|---|
| Superpowers Ⅰ | Rules won't hold | Is there an enforcement point on the rules | Documentation keeps growing; incidents stay the same |
| Superpowers Ⅱ | One task never finishes | Does every task get clean context | After a big change, nobody dares take over |
| Loop Ⅰ | Nobody kicks it off | Is the trigger written in configuration or in a to-do list | It only runs while you sit at the terminal |
| Loop Ⅱ | It won't stop | What is the worst case when it runs away | 47 retries overnight, a presentable bill |

Measuring a tool with it takes three moves.

**Move one: ask which question it answers.** If a tool wants to govern both discipline and scheduling, be wary — it will likely do both layers poorly. Chapter 24 provides a Five-Layer Coordinate System that maps the problem domains of these four lectures onto layers: discipline and pipeline belong to the execution side (L2); loops and guardrails belong to the control side (L3). **Stack across layers; within the same layer, pick one.**

**Move two: ask what its defaults are.** The most valuable things in these four lectures are not features but defaults: `auto-merge` off by default, fix rounds capped at 5 by default, the circuit breaker defaulting to stop on money, and `async: false` making the hook run synchronously. Features can be configured; defaults determine what it does when nobody is watching.

**Move three: ask where its own failure boundary is written.** Each of the four lectures has a "boundaries" section that candidly states "not everything should be looped" and "don't treat it as the default tier." Whether a tool dares to write down its own failure scenarios is a direct signal of its maturity.

One anti-pattern to close with: **installing the two frameworks covered by these four lectures at the same time, assuming they complement each other.** They are not same-layer things — Superpowers governs knowledge (what the Agent knows), Loop governs orchestration (how the Agent gets scheduled). If you truly want both, the right posture is the three-piece set "skills + scheduler + gate," not installing two frameworks and letting them fight over the authority to decide "what to do next."

## Chapter Summary

- The discipline engine does not raise capability; it removes the possibility of "forgetting": three layers — hook injection + meta-skill + on-demand skill loading — take "should the process be followed" out of the model's discretion.
- The pipeline trades "one clean subagent per task, controller only adjudicates" for deliverability, at the cost of doubled tokens; the criterion is "could a person with no context finish it?"
- Loop Engineering solves "nobody kicks it off"; guardrails solve "it won't stop." Can run does not equal dare to run — between them sit a deny-list, a circuit breaker, a kill switch, and a log.
- **One line to remember**: don't make the Agent smarter; make the process unskippable — install brakes, assembly line, engine, and guardrails, in that order.

## FinBot in Practice

FinBot's daily triage was upgraded from "a human eyeballing issues" to a governed loop in two afternoons, in four steps. Step one installed discipline only: the three excuses the team had actually said went into the `Red Flags` table, and the `matcher` in `hooks.json` was extended to `startup|clear|compact` — the compaction segment was added deliberately, because FinBot sessions often trigger compaction mid-investigation.

Step two attached the heartbeat, still report-only:

```bash
# Every day at 09:00, read-only sandbox, structured JSON output
$ codex exec --sandbox read-only --json \
    --output-schema triage.schema.json -o state/$(date +%F).json \
    "List open issues added in the last 24h, group by module, flag whether money calculations are involved"
```

Step three added the three files. `gate.yaml` carries only four deny entries (showcase layer, rules-library documentation, scoring logic, `*.lock`); `loop-budget.md` sets per-run and daily dollar caps; `STATE.md` holds cross-run state and a `kill_switch: false` flag — the flag sits on the file's first line, so ops can halt everything by changing one character.

Only step four granted L2 fix capability, opened only for low-risk changes of the "dependency patch upgrade" kind, with `auto-merge` staying off by default.

The before/after comparison best shows which layer the gains live in. Before the change, the problem was not "the Agent isn't smart enough" — FinBot's triage quality had always been adequate. The problems were three things: nobody kicked it off daily (Monday's MR got its first look on Friday), false positives had no outlet (the alert became email number 47 in the inbox), and a runaway had no stop point (nobody knew which file it had touched). After the change, those three things are handled by the heartbeat, the false-positive metric, and `gate.yaml`, respectively.

One pitfall from experience is worth recording: version one put the deny-list into the system prompt, on the reasoning that "this way the model understands the intent." In the very first week, showcase-layer files were "casually refactored" — it understood the intent, then chose the lazier path. After switching to mechanical interception via `gate.yaml`, such changes are rejected outright and never reach the review stage.

## Further Reading

- The loop itself (ReAct's four beats, the three exits of termination conditions): Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- The theory side of subagents and handoff contracts: Chapter 7, "Pillar Four: Multi-Agent Systems"
- Human-in-the-Loop adjudication and escalation protocols: Chapter 15, "Safety, Compliance, and Human-in-the-Loop"
- The Five-Layer Coordinate System and where these four lectures sit across layers: Chapter 24, "The Five-Layer Tool Coordinate System"
- The concrete form of guardrails and quotas built into a kernel: Chapter 23, "Control Plane Kernel: LoopX"
