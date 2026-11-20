<!-- translated from manuscript/p5-anatomy/32-扩展点与自建内核.md on 2026-11-20 -->
# Chapter 32 Extension Points and the Self-Built Kernel

> **How to read this chapter**: after this chapter you can answer two questions for your team: which of the five tiers of programmability a given requirement should stop at, and — once you decide to build your own — which eight defaults in that two-hundred-line loop must be nailed down before work starts. The former decides how much upgrade debt you take on; the latter decides whether this kernel will still be changeable a year from now.
> **Original lectures**: Part 4-10 (choosing extension points: the five tiers of programmability), Part 4-11 (the self-built harness: the minimal kernel and the eight defaults)
> **Core takeaway**: **five tiers of extension points — every tier you climb adds another piece of upgrade debt; the two-hundred-line loop is half a day's work, the eight defaults are a quarter's worth.**

## 32.1 The Five Tiers of Programmability

Judgment first: **the question about extension mechanisms is not "can it be changed" but "after the change, who carries the upgrade cost."**

The most common front-line conversation goes like this: "the host doesn't provide this capability" / "just add a hook." Whoever says it usually adds it in two minutes, and it does solve the day's problem; six months later the host has shipped two major versions, the event name that hook depends on has changed its parameter structure, and only then does the team discover it is bound to someone else's lifecycle contract.

The problem is in how people tier. Most people think in two tiers: change config, or change source. The real ladder has five tiers, and the difference between tiers is not "can it be expressed" but **whether, once expressed, it can be taken back**.

Two-tier thinking produces two concrete consequences. One is **underestimating the middle tiers**: the team believes config is the only low-cost path, so a requirement config cannot express jumps straight to writing a plugin or patching source, turning three hours of work into three weeks. The other is **overestimating the high tiers**: believing that patching the kernel equals total control, while ignoring that upstream keeps moving and that after the fork you must keep up alone.

One more criterion is often confused: when deciding whether to climb a tier, do you look at change frequency or blast radius? The answer is both, because they measure two different ledgers — **frequency sets the maintenance cost** (the more often it changes, the more often code hanging on host events gets broken by upgrades), **blast radius sets the rollback cost** (whether you touch permissions or prompts decides whether you can back out with one click when things break). Requirements that change often and reach far should either go back down to the config layer as data, or justify building your own kernel; the one place they do not belong is a hook.

![Figure 32-1 The five-tier programmability ladder](../../figures-en/fig-32-1.svg)

### 32.1.1 What Debt Each of the Five Tiers Owes

| Tier | Form | Cost | Rollback | Upgrade compatibility | Typical uses |
|---|---|---|---|---|---|
| ① Config | Edit JSON / TOML | Zero | Change it back and you have rolled back | Safest | Permissions, models, whitelists |
| ② Skill | Prompt + script + reference material | Low | Delete the files and you have rolled back | High (SKILL.md is the interface) | Team standards, checklists |
| ③ Hook | Lifecycle callbacks | Medium | Requires editing host config | Medium (depends on the event contract) | Audit, redaction, interception |
| ④ Plugin | Register new capabilities / swap backends | High | Uninstall and it is gone (if reversible) | Low (the contract must stay stable) | Sandbox backends, new tools |
| ⑤ Fork | Patch the kernel source | Highest | Merge conflicts | Upgrades are on you | In-house products |

This table's evidence mixes Grade A and Grade B: the fields of ①, the `SKILL.md` convention of ②, and the event names of ③ are directly checkable against official docs and source (Grade A); the cost judgments for ④ and ⑤ come from observing the directory trees and release cadence of multiple open-source repositories (Grade B, inferred).

Tier by tier, what the debt looks like:

**① Config is a hard constraint — and the cheapest hard constraint there is.** It lives in a judgment branch inside the host's code, and no amount of model persuasion moves it. The line `deny_paths: ["prod/*.yaml"]` does not block the model's intent; it blocks the model's call. The price is limited expressiveness — config can only fill the holes the host reserved.

**② Skill is the most overrated tier.** It is essentially "an operations manual written for humans and for the model at once"; the interface is the `SKILL.md` filename convention, so compatibility is excellent and deleting the file rolls back cleanly. But it is **soft**: a skill can suggest, it cannot stop. Any constraint carrying a compliance requirement, left at tier ②, is as good as not done.

**③ Hook is where lifecycle coupling begins.** From this tier up, your code hangs on the host's events; the event names, parameter structures, and trigger timing are all defined by the host. When a host upgrade changes the contract, your hook either errors out or silently stops working — the latter is more dangerous.

**④ Plugin swaps the capability itself.** It registers new tools and replaces backends, and makes the highest demands on contract stability. There is one often-missed exception here: if the host's kernel makes "register" and "unregister" symmetric operations, the plugin tier can have excellent rollback too. The DeepSeek Harness dissected in Chapter 30 is exactly this shape — it sits at tier ④, yet because mount / unmount are symmetric it has the best rollback of the five (Grade A: the kernel only handles mounting and dependency management).

**⑤ Fork's cost is not in that one change.** Patching the kernel feels great that day; the problem is that from then on, every upstream change is yours to merge. The team thinks it bought freedom; what it actually bought is an open-ended bill.

A typical fork evolution path runs like this: to make tool calls support an intranet signing gateway, a team forks the host kernel, patching at tool dispatch. The first month everything works. The third month, upstream refactors tool dispatch, the team's patch gets overwritten wholesale, and it must be redone. The sixth month, upstream swaps the plugin API, and the team is maintaining two paths at once. By this point, "keeping up with upstream" costs more than "writing your own kernel" — which also explains why Chapter 33 lists "build your own minimal kernel" as a legitimate route, not a failure option.

Look at it the other way: of the five tiers, only two are genuinely stable — ① config (the host maintains it for you) and ⑤ fork (you maintain it yourself). The middle tiers ②③④ all sit in the gray zone of "someone else maintains the interface, you maintain the implementation," and the gray zone's cost depends on how often the other side changes the interface.

### 32.1.2 The Same Requirement, Run Through Five Tiers

Run one real requirement through all five tiers and a clear curve appears: the higher you go, the more you can express — and the harder it is to take back.

The requirement is "the model must not modify `prod/*.yaml`". Illustrative code for the five approaches:

```text
① Config
   deny_paths: ["prod/*.yaml"]              # enforced by host code; the model cannot bypass it

② Skill
   SKILL.md: "stop and explain before touching anything under prod/"   # a suggestion only; the model may ignore it

③ Hook
   PreToolUse → deny if path match          # depends on event names and parameter structure

④ Plugin
   ctx.fs.mount(readOnlyGuard('prod/'))     # registers a read-only filesystem view

⑤ Fork
   patch the kernel's tool dispatch branch, intercept before dispatch  # from now on you merge upstream yourself
```

(Syntax is illustrative, not the real format of any product.)

Three conclusions:

1. **The difference between ① and ② is "hard" versus "soft".** With compliance requirements you cannot stop at ②, because it cannot prove "it definitely blocked". This matches the judgment in the permission cross-cut (see Chapter 31).
2. **From ③ on, lifecycle coupling begins.** What you deliver is no longer a self-contained artifact but something that must stay aligned with the host's version.
3. **⑤'s cost is ongoing, not one-off.** When evaluating a fork, the question is not "how hard is this change" but "how many upstream changes over the next twelve months will I have to merge".

### 32.1.3 Three Judgment Lines for Allowing a Tier Climb

Climbing a tier is not forbidden; it has to be earned. Only when all three lines below hold may you move up one tier:

- **The tier below genuinely cannot express it.** Say a skill can only "suggest" while the requirement is "must block" — then go straight up to ① config or ③ hook; do not waste effort on ②.
- **Change frequency is low and blast radius is clear.** Put high-frequency-change logic into a hook or plugin and every host upgrade breaks it again; maintenance cost accumulates per occurrence.
- **Someone owns the contract.** By tier ④, someone must maintain the plugin contract and regression tests; otherwise it is a stealth fork: nominally following upstream, while in fact no one has verified it still runs.

The red line to write into team standards is one sentence: **if a skill can solve it, never write a hook; if config can express it, never write a plugin.** This is not a technical preference; it is an organizational-cost conversion — the higher the tier, the less you need more development and the more you need governance: versioning, regression, an owner.

Use the three lines as "check each one; miss one and send it back", not as scoring. Because the risk of climbing is asymmetric: the correct cost of staying a tier lower is, at worst, this requirement not finished; the wrong cost of jumping a tier up is a year of upgrades dragging you along. When risk is asymmetric, default to the conservative side.

### 32.1.4 Five Harnesses, plus OpenCode: Where Each Lands

Put the five from Chapter 29, plus OpenCode, back on this ladder and each vendor's trade-offs become visible (Grade B: pedagogical calibration, not official positions):

| Extension mechanism | Main tiers | Contract stability | Rollback |
|---|---|---|---|
| Codex | ① config + rules / ③ MCP | High (rules are data) | Good |
| Claude Code | ② skill / ③ hook / subagent | Medium (hooks event contract) | Medium |
| WorkBuddy | ①②③④, packaged distribution | Medium-high (package versions pinned) | Good (can start/stop) |
| DeepSeek Harness | ④ plugin-led | Depends on the kernel contract | Best (unmount) |
| Pi | ⑤ same-process extension | No contract (edit code directly) | Relies on version management |
| OpenCode | ②–⑤ all open (config / Skill / MCP / four-stage plugins) | Medium (v1→v2 break) | Good (policies can be switched off) |

The most informative row in this table is DSH. It proves "higher tier = worse rollback" is not an iron law: as long as the kernel makes registration and revocation symmetric, a high tier can still be low-risk. Conversely, OpenCode gives tiers 2 through 5 all explicit on-disk homes, at the price of owning the v1→v2 incompatible migration itself (see Chapter 34).

Pi's row is the other extreme: it makes the kernel small enough to read directly, so "extension" degenerates into "editing code". On a minimal kernel that is reasonable — editing ten lines beats writing a plugin — and the price is that any community extension exists only as a fork, with upgrades handled by version management. So Pi's tier placement cannot be copied: it actively chose ⑤, because its kernel is a single file to begin with.

**Anti-pattern: reaching for a plugin first.** The common trigger is someone in requirement review saying "a plugin is the cleanest way to do this". At that point, press on four things and write the answers into the review template:

| Review field | What to fill in |
|---|---|
| Proposed tier | Which of ①②③④⑤ |
| Why the tier below is not enough | Be specific: "config has no hole for this", "a skill cannot block" |
| Who owns the contract | At ④ a name is required; "the team" does not count |
| How to roll back | A one-line operation; if you cannot write it, do not climb |

If the four fields cannot be filled, drop back a tier. This table's value is not rigor; it is that it turns "just add a hook" — a verbal decision — into a decision that requires a signature.

## 32.2 The Two-Hundred-Line Minimal Kernel

Judgment first: **the value of the minimal kernel is not "it can run"; it is that it exposes the eight decision points as eight explicit slots.**

Any team can get a tool-call loop running in half a day. It is easy because the loop itself really is only a dozen-odd lines; the hard part is that behind every function in those lines hides a default, and defaults cannot be changed after the fact.

"Two hundred lines" does not refer to the loop body alone but to the loop plus three necessary functions (tool definitions, permission judgment, context trimming) and one stretch of event writing. This size has one benefit: one person can read it in an afternoon and afterward answer "how does it actually run". Any implementation still billed as a "minimal kernel" well past this size has usually stuffed in extension mechanisms, multi-model adapters, and UI as well, leaving its readers no choice but to trust the documentation.

![Figure 32-2 Component diagram of the minimal kernel](../../figures-en/fig-32-2.svg)

### 32.2.1 The Skeleton: Eight Slots

The course's in-house skeleton (pseudocode, not a runnable implementation):

```python
# minimal_harness.py — skeleton
for turns in range(max_turns):
    msg = model(messages, tools)
    messages.append(msg)                            # ⑤ state
    if not msg.tool_calls:
        return msg.text
    for call in msg.tool_calls:
        if permission(call) == "deny":              # ③ permissions
            continue
        result = execute(call)                      # ①② tools / editing primitive
        messages.append(tool_result(call, result))  # feed the tool result back
        log.append(event(call, result))             # ⑤⑦ state / observability
    messages = fit(messages)                        # ④ context
```

Three conclusions:

1. **The eight decision points are not bolt-on modules; they are eight slots in these twelve lines.** Behind each of `tools`, `execute`, `permission`, `tool_result`, `fit`, `log`, `event`, `max_turns` hides a default that must be filled.
2. **Design hides in the ordering.** `permission` before `execute`; `log` before `fit`. Swap the order and the semantics of audit and context change: put `log` after `fit` and you record the trimmed result, unable to reconstruct what the model actually saw when something breaks.
3. **Write the event stream first, tools second.** Fix `log`'s structure before the tools and every tool added later carries observability automatically; do it the other way around and you end up hand-instrumenting each tool one by one.

The two functions in the skeleton most often reduced to "a one-line call" are in fact the two longest chapters of this book:

- **`execute` is not just an execute.** It must contain at least four things: timeout, result truncation, error classification (retryable / non-retryable / needs human judgment), and recording of side effects. Miss any one and it fails on real tools — the process still alive after the command timed out, or a 100,000-character result fed back in one shot blowing up the window.
- **`fit` is not one trim.** It maps to Context Engineering's four concerns: what to select, where to order it, how to compress, how much to cut (see Chapter 4). Teams that write `fit` as `messages[-N:]` usually hit "the model forgot the original task" in week three and misdiagnose it as a model-capability problem.

That is what the skeleton is for: it makes you aware, while writing the first function, that a default must be filled here — instead of waiting to be woken up in production.

### 32.2.2 Stop Conditions Do Not Belong to the Model

The only uncontested default in the skeleton is `max_turns`; behind it sits a decision that is routinely given away: who judges "it's done".

The model saying "I'm done" is a soft signal: two runs of the same task may produce different judgments, and it cannot be reproduced. Make it the only stop condition and two failures are guaranteed — premature wrap-up (a half-finished artifact treated as done) and spinning in place (forever feeling one step short).

| Owner | Benefit | Problem |
|---|---|---|
| The model itself | Cheap to implement, handles open-ended tasks | Untestable, unreproducible; usable only as an auxiliary signal |
| The caller | `max_turns` / timeout / budget; testable and reproducible | Not fully aligned with business goals |
| The policy layer | Gate / eval failure stops the run; can hook into evals | Needs extra evaluation infrastructure |

The correct production posture is all three stacked: the model's self-judgment only triggers "early wrap-up", the hard cap is always held by the caller, and long tasks add a policy gate on top. This is the same matter as the three exits in Chapter 3; the only difference is that here it lands as parameters.

### 32.2.3 From Skeleton to Evaluable

Getting it running is only the first step. Four steps take the loop to a product:

1. **Event stream first**: fix the structure of `log` (timestamp, turn, tool name, arguments, result summary, gate verdict) before writing the first tool.
2. **Build in the tool surface by frequency**: pick the top four to six by actual call frequency; the rest go through external extension (extension approaches in Section 32.1).
3. **Permissions deny by default**: whitelist + sandbox, rules into a config file, so permissions can enter CI review instead of living in someone's memory.
4. **Wire up evaluation**: turn the five items below into the minimal metric set.

```yaml
# evals.yaml — minimal metric set
task_success_rate    # gate: below the bar, do not ship
avg_turns            # cost proxy metric
retry_rate           # the mirror of editing-primitive quality
deny_rate            # whether permissions are too strict
context_overflow     # whether the compaction strategy works
```

These five plug into the two facilities of observability and evaluation (see Chapter 11 and Chapter 10). Of them, `retry_rate` most deserves its own watch: it is nearly a direct reading of editing-primitive design — a structured patch fails diagnosably, so the retry rate stays stable; a full-file rewrite fails non-diagnosably, so the retry rate climbs with file size (compare the three schools of editing primitives in Chapter 31).

**Being evaluable is the mark of a finished self-build.** Treat that sentence as the last line of the acceptance sheet: a self-built kernel that can only demo "it runs" is still at the coursework stage.

One counterexample prices out "adding logs later". One team's kernel shipped six tools first, each `print`-ing whatever fields it cared about; two weeks in, they had to debug "why did a transaction query return empty" and found the log held only "tool returned 0 rows" — nothing that could answer three things: what the arguments were, which data source was hit, what basis the model used for its next step. Backfilling those three meant changing six tools plus a historical data rerun, roughly the work of a rewrite. Had the event structure been fixed as a wide table on day one (turn, tool name, argument summary, result summary, duration, gate verdict), those six tools would only have needed to call one shared write-event function at their exits.

That is also why Section 32.3 ranks "observability" seventh yet labels it "event stream first": it ranks late because it depends on the shapes of the previous six items; its practice must come early because once the structure goes wrong there is no way back.

## 32.3 The Eight Defaults That Must Be Fixed First

Judgment first: **of the eight defaults, only three drag everything along when changed — the editing primitive, the permission boundary, and state and recovery; the other five can be backfilled, these three cannot.**

The eight decision points from Chapter 29 are a coordinate system for "comparing differences"; in the hands of a team about to start work, the same system must become a fillable sheet. The eight rows follow:

One thing to understand first: the "change cost" column of this table measures not developer hours but **dependency count** — how many other places must change along with it. Developer hours can be scheduled; dependency count cannot, because it is scattered through other people's code. All eight cost judgments below use this caliber.

| # | Decision point | Suggested default | Why this one | Change cost |
|---|---|---|---|---|
| 1 | Tool surface | 4–6, build in only high-frequency ones | Tool descriptions are resident and eat budget | High |
| 2 | Editing primitive | Structured patch / unique-string replacement | Only diagnosable failures allow automatic retry | Highest |
| 3 | Permission boundary | Deny by default + whitelist + sandbox | Configurable, can enter CI review | Medium |
| 4 | Context | Compaction manages the window + ledger manages audit | Keep them separate; never let one substitute the other | Medium |
| 5 | State and recovery | append-only JSONL + session ID | Resumes after crashes, audit trail by construction | High |
| 6 | Extension mechanism | ① config / ② skill first | Avoids lifecycle coupling | Low |
| 7 | Observability | Event stream first, tools after | One structure, instrumentation comes free | Medium |
| 8 | Distribution and trust | Pinned versions + offline installable | Deployable on intranets, reproducible | Low |

Row by row, why this default:

**① Tool surface: four to six.** Tool descriptions sit resident in every round of context; the more tools, the less budget left for the task. This default is the hardest to change, because tools are capabilities — cutting tools is cutting requirements.

**② Editing primitive: structured patch or unique-string replacement.** This is the highest change-cost item in the book. Not because implementation is hard, but because it decides "can failures be automatically adjudicated" — if not, only human eyes remain, and automatic retry, rollback, and audit all lose their foundation. Full-file rewriting feels comfortable on small files; once files pass a thousand lines, the cost of a bad write is a full resend.

**③ Permission boundary: deny by default + whitelist + sandbox.** In a system whose default is "allow", every later incident is patched tighter, and a patch always misses one; in a system whose default is "deny", the one that slips through is "some operation temporarily unavailable" — recoverable.

**④ Context: compaction manages the window, the ledger manages audit.** These two are often merged into one module, and the result is wrong at both ends: compaction drops information to save tokens, while audit needs exactly the original information. Separate them and compaction can be aggressive while the ledger stays complete.

**⑤ State and recovery: append-only JSONL + session ID.** The append-only file format has two benefits: it can resume after a crash (read to where it got), and it is an audit trail by construction (tamper-resistant). This is the minimal version of DSH's "ledger first" judgment in Chapter 30.

**⑥ Extension mechanism: ① and ② first.** The reason is Section 32.1's conclusion — do not take on lifecycle-coupling debt first.

**⑦ Observability: event stream first.** It interlocks with ② and ⑤: fix the event structure before the tools and every tool added later carries instrumentation automatically — no backfilling afterward.

**⑧ Distribution and trust: pinned versions + offline installable.** In intranet environments, "can it be installed offline" becomes the veto item earlier than "how complete is the feature set".

The three that must be locked in at the start are **② editing primitive, ③ permission boundary, ⑤ state and recovery**; the reason is that changing any of them drags all the others: swap the editing primitive and you rewrite every write-class tool plus the retry logic; swap the permission model and every tool must re-declare its capabilities; swap the state format and all historical run records become invalid.

How the change propagates can be traced around this table: switch the editing primitive from unique-string replacement to structured patch, and every write-class tool in the tool surface must change its parameter format, the retry logic must change its adjudication conditions, the event stream must record one more field (patch hit count), and the `retry_rate` baseline in evals must be recalibrated — one change, four cells moving with it. By comparison, cutting the tool surface from five tools to four touches only the tool registry and prompt length, fixable in two hours.

That is the precise meaning of "fix first": not that these three must be chosen right in one shot, but that they must be chosen before the first tool is written, because they decide the interface shape of the tools. A wrong choice can still be saved; a wrong order cannot.

**Anti-pattern list.** This section has three high-frequency anti-patterns, each identifiable with one sentence in review:

- **Tool list first, editing primitive later.** Symptom: the review doc's first page is full of tool names, and "how do we write files" appears on the last page. The correct order is the reverse: the editing primitive decides the shape of the tools.
- **Allow by default.** Symptom: the permission table has only deny entries and no allow entries — which means everything is open by default.
- **Logs backfilled.** Symptom: the tools are all written before anyone asks "how do we debug". By then every tool's log format is different, and aligning across tools costs more than rewriting.

Pin this table to the review wall and use it: for any self-built or purchased harness, fill in each row with "default + reason + change cost". The rows you cannot fill are where the rework will happen.

## Chapter Summary

- Extension points come in five tiers; the criterion is not whether it can be changed but who carries the upgrade cost afterward. If a skill can solve it, do not write a hook; if config can express it, do not write a plugin.
- The minimal kernel is only twelve lines, and the eight decision points are the eight slots in those lines; the ordering is itself design — permissions before execution, logs before trimming.
- Of the eight defaults, only three must be fixed first: the editing primitive, the permission boundary, and state and recovery; the other five can be backfilled.
- **One sentence to remember**: every tier climbed on extension points adds a piece of upgrade debt; every default missed adds a round of rework.

## FinBot in Practice

FinBot's second version decided to build its own kernel, for a concrete reason: the host product's approval flow could not connect to the bank's unified sign-off system, and in risk control the sign-off step is not replaceable. The team filled in Section 32.3's table row by row; three rows diverge from the suggested defaults:

```yaml
# finbot/kernel-defaults.yaml — the eight-row fill-in for the self-built kernel (excerpt)
tool_surface: 3              # account lookup / transaction lookup / rule lookup, all read-only
edit_primitive: none         # no write tools: reports go only to the results directory
permission: deny-by-default  # three tools authorized by role; cross-institution data always denied
context:
  compress: windowed-summary
  ledger: append-only        # raw tool results go only to the ledger, never the window
state:
  format: jsonl-append
  resume: session_id
extension: skill-only        # rule wording lives in a SKILL.md, no hooks
observability: event-stream
distribution: pinned-version
```

Two trade-offs deserve explanation. First, **`edit_primitive: none`**: FinBot does not write to business systems, it only produces reports, so the editing-primitive item was removed entirely — which is exactly the value of "fix the editing primitive first": at project start it eliminated a whole class of risk along with the batch of tools that would have carried it. Second, **`extension: skill-only`**: the rule wording changes monthly; the team initially wanted a hook to enforce validation but ultimately fell back to a skill. The reason: high change frequency (monthly), while a hook's event contract shifts with host upgrades and maintenance cost accumulates per occurrence.

Before and after: version one used the host's default configuration, with rule wording scattered across prompts and documents — one wording change averaged 3.2 places to edit; version two consolidated the wording into one `SKILL.md`, so the same change touches 1 place, and the change record goes into version control where review can find it. Meanwhile, because `deny_rate` was tracked as a metric (7.4% in the first month), the team found one third of the denials came from overly strict path rules; after tightening the rules' scope it dropped to 2.1%, with zero unauthorized calls.

## Further Reading

- Where the five harnesses' extension-mechanism differences come from: Chapter 30, "In-Depth Anatomy of Five Harnesses"
- The full definition of the eight decision points coordinate system: Chapter 29, "The Eight Decision Points Coordinate System"
- Why the editing primitive decides retry and rollback: Chapter 31, "Three Cross-Cuts: Tool Surface, Permissions, Context"
- Selection and adoption routes: Chapter 33, "The Selection Matrix and Team Adoption"
- The five boundary models and sandbox tiers: Chapter 15, "Security, Compliance, and Human-in-the-Loop"
