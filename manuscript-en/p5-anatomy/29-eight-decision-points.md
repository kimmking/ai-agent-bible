<!-- translated from manuscript/p5-anatomy/29-八个决策点坐标系.md on 2026-11-20 -->
# Chapter 29 The Eight Decision Points Coordinate System

> **How to read this chapter**: After this chapter you should be able to take any harness (the rig strapped around the model — the whole execution and governance structure) and split it into eight fill-in-the-blank rows, stating for each row which layer its default sits in and which columns a change would drag along. This is the coordinate system of Part 5; the next five chapters all fill cells on this table.
> **Original lectures**: Part 4-01 (the coordinate system: five harnesses, eight decision points)
> **Core takeaway**: **Feature lists are for the audience; defaults are for the engineering team. The right unit for comparing harnesses is what each of the eight decision points has filled in.**

## 29.1 From Feature Lists to Defaults

The judgment first: **put the tool lists of the five harnesses side by side and you get five nearly identical tables; the real fork is not here.**

Codex, Claude Code, WorkBuddy, Pi, DeepSeek Harness — all five can read files, modify files, and run commands. Listing features yields exactly that result: all support multiple turns, all can call tools, all can read repos. This kind of comparison carries no information, because a feature list measures "whether it exists," while the engineering team cares about "what it does when no one is watching."

The latter is the default.

The same "rejecting an `rm -rf`" can happen at five entirely different positions across the five vendors:

```text
① Kernel level     Codex       deny file writes in the sandbox profile; void outside the sandbox
② Callback level   Claude      PreToolUse hook returns deny; bypass by changing host code
③ Plugin level     DSH         the ctx.sandbox backend plugin rejects; swap the plugin, swap the boundary
④ Product policy   WorkBuddy   settings.sandbox + tool-level approval; depends on the implementation
⑤ None             Pi          executes directly; isolation is left to containers and the deployment environment
```

Five sentences describing the same thing, but their **bypassability, auditability, and reusability** differ completely. Section 29.3 stretches this difference into an axis.

**Why defaults matter more than features.** Features are invoked explicitly; defaults take effect silently. When a team adopts a harness, it carefully evaluates "what it supports," yet few ask "what does it do without asking me a single question." Incidents almost all happen in the latter: not the model calling an unsupported feature, but it doing an allowed wrong thing on the default path no one guards.

A reproducible counterexample. One team scored three candidate harnesses with a feature matrix, and the top scorer defaulted to full automation, no sandbox, and tool-level approval switched off. In the first week after launch, during a "clean up build artifacts" task, the model expanded `dist` into a list of paths, one of which pointed at the shared configuration directory, which got deleted. In the retrospective, three things were true at once: on the feature table it did "support a sandbox" (configurable), while its default had it off; it did "support approval" (configurable), while its default had it off; it did "have logs" (configurable), while its default recorded only sessions, not file changes.

**Three places it "supported," three places it did not take effect.** That is the systemic flaw of feature-list comparison: it treats "configurable" as "already in place."

| Comparison method | Question it answers | Typical output | Where it fails |
|---|---|---|---|
| Feature matrix | Does it have this capability | Five nearly identical tables | Capability off by default equals absent |
| Default comparison | What does it do when unconfigured | Eight fill-in rows, each with a reason | Requires reading code or behavioral forensics |
| Constraint comparison | Can it fit my constraints | A selection verdict with red lines | Requires writing your constraints down first |

The third comparison is the final goal, but it must be built on the second. The second is the coordinate system this chapter establishes.

### 29.1.1 Defaults Have Three Layers

"Default" is not a single number; it is three layers of override. Confuse these three layers and your evaluation will reach the opposite conclusion.

| Layer | Set by | Example | Override relation |
|---|---|---|---|
| Product default | The vendor | Permission mode `default`, sandbox off | Bottom layer; effective on install |
| Organizational default | The platform team | Enterprise policy files, managed configuration | Overrides product defaults; individuals cannot change it |
| Session default | The user | Switching this session to full-auto | Top layer, but constrained by organizational policy |

Claude Code writes "hooks come first" into its judgment order, essentially raising the organizational layer's priority above the session layer — however an individual sets the session, it cannot override an organizational hook's denial. This is not an implementation detail; it is a governance decision.

Look at it the other way: a product that has only product defaults and session defaults, with no organizational-default layer, leaves the enterprise to govern through process memos like "please do not enable full-auto." **A process memo is not a boundary.**

### 29.1.2 The One-Sentence Criterion

To judge whether a harness evaluation is sound, you only need to check whether it answers one question:

**"Who set this default, why did they set it, and what do I want to change it to?"**

Miss any of the three questions and the evaluation is empty. Most evaluations get only through the first — copy down the defaults, then accept or reject them on gut feeling.

## 29.2 The Eight Decision Points

The eight rows are the table skeleton of the whole Part. Chapter 30 goes deep on "this column" vendor by vendor; Chapter 31 cross-cuts "different answers to the same column."

| # | Decision point | What it must answer | Knock-on effects of a change |
|---|---|---|---|
| 1 | Tool surface | How many tools, and where the boundary is | Tool descriptions themselves consume context budget |
| 2 | Edit primitive | Whole file / unique-string replacement / structured patch / delegated to shell | **The root decision**: affects tokens, failure rate, rollback |
| 3 | Permission boundary | Kernel sandbox / callback / plugin / product policy / none | Decides whether it blocks or only leaves evidence |
| 4 | Context strategy | Auto-compaction / session tree / append-only ledger / on-demand loading | Decides whether long tasks survive |
| 5 | State and recovery | In-memory / JSONL / event stream / database | Decides whether a crash can resume |
| 6 | Extension mechanism | Config / skill / hook / plugin / fork | Decides organizational cost and upgrade compatibility |
| 7 | Observability | Logs / event stream / OTel / trajectory | Decides whether an incident can be reconstructed |
| 8 | Distribution and trust | Single binary / npx / marketplace package / subscription | Decides whether the enterprise can install it on an intranet |

**How to read the table: look at rows 2, 3, and 4 first.** These three rows decide whether this harness can enter your production environment; the other five rows decide whether it works well once inside.

### 29.2.1 Row 1: The Tool Surface

The tool surface is the action space; Chapter 5 already covered its tiered model. What this section adds is its **cost face**.

Every tool must be spelled out in the system prompt: name, parameter schema, return conventions. As the tool count grows from 4 to 20, the first thing consumed is not compute; it is the attention budget. Pi compresses tools down to 4, at the cost of the model assembling shell commands itself for complex retrieval; Codex and Claude Code build retrieval tools in, at the cost of tool descriptions resident in every prompt.

This is not "who is more complete"; it is two orientations of auditability. The criterion can be written as one sentence: **build in every read operation that needs to enter the audit chain; delegate one-off exploration to the shell.** Section 31.1 expands this into the full three-school comparison.

### 29.2.2 Row 2: The Edit Primitive Is the Root Decision

The eight decision points are not equal in weight. **The edit primitive is the root: change it, and seven columns move with it.**

Changing "editing" from whole-file rewrite to structured patch triggers this chain:

| Primitive | Representative | Failure semantics | Knock-on effects |
|---|---|---|---|
| Structured patch | Codex `apply_patch` | Fails determinably when context does not match | Longer tool descriptions; consumes context |
| Unique-string replacement | Claude Code `Edit` | Errors on ambiguity, forcing the model to read first | More file reads |
| Whole-file rewrite | Pi `write` | Almost never fails; errors hide in content | Most expensive in tokens; coarsest rollback |
| Delegated to shell | Pi `bash` | Relies on exit codes; weak semantics | Rollback needs external snapshots |

The three schools' difference on the same piece of code, visible at a glance:

```text
① Structured patch (with context anchoring)
   *** Update File: src/api.ts
   @@ function fetchUser() {
   -  return call('/user')
   +  return call('/v2/user')

② Unique-string replacement (old must be unique in the file)
   old: "return call('/user')"
   new: "return call('/v2/user')"

③ Whole-file rewrite (resend the full text)
   <entire contents of src/api.ts>
```

When the first fails, you know "which line of context did not match," and can retry automatically or narrow the range; the second turns "read" into a precondition of "write," trading failure rate for correctness; the third has no failure signal — the model may quietly break something elsewhere, and rollback can only restore the whole file.

**The transferable conclusion: fix the edit primitive first, then define the tool surface.** Get the order backwards and every tool you add afterwards forces you to recompute token and rollback costs.

### 29.2.3 Rows 3 and 4: Why They Are Not Treated as One

Permission boundary and context strategy are often conflated, because both manifest as "blocking." But they block different things: permissions block **whether an action can happen**, context strategy blocks **whether information can enter the window**.

When the former fails, the consequences are privilege escalation and data exfiltration; when the latter fails, long tasks crash midway and the basis of decisions is lost. Chapter 15's security discussion gave the attack-surface view (how external content becomes instructions); here we give the implementation view (which layer the same line of defense can sit at). Read the two together and you know whether your boundary is actually hard.

### 29.2.4 Rows 5 Through 8: The Four Columns That Decide "Can It Go to Production"

The last four rows do not decide boundary hardness; they decide whether this thing can survive in your organization.

**Row 5, state and recovery.** In-memory state is the lightest and vanishes when the process exits; JSONL session files are the most common compromise — Claude Code supports resume and fork with JSONL under `~/.claude/projects/`; event streams and databases fit multi-replica and audit requirements. This row is strongly coupled with row 4: **only when state is fully written to disk does the context strategy dare to compress.**

**Row 6, extension mechanism.** The five tiers of programmability (config → skill → hook → plugin → fork) differ enormously in cost and compatibility; Chapter 32 analyzes them tier by tier. Here you only need one criterion: **is the extension point "adding capability" or "changing behavior"?** Add capability with config and skill; change behavior with hook and plugin; fork only to change the kernel. Pick a tier too high and upgrades will drag you down.

**Row 7, observability.** Logs and event streams are two different species. Logs are text for humans to read; event streams are structured records for programs to consume. To hook into an audit system or automate alerting, you need the latter. WorkBuddy's `audit-log/*.jsonl` is the canonical implementation of this row: one file per day, append-only — appending makes silent tampering hard (engineering judgment; holds only with read-only directory permissions) — and easy to archive (Grade B evidence, from local directory observation).

**Row 8, distribution and trust.** This row is the most easily ignored, yet it is often a one-vote veto: a single binary passes intranet approval; an npx pull does not; a marketplace package must pass supply-chain review; a subscription model is outright disqualified where data cannot leave the domain. Ask it in the first round of evaluation and you can save two weeks of technical validation later.

### 29.2.5 One Anti-Pattern: Fixing the Tool List First

The most common wrong order is: first draft a list of "the tools I want," then configure permissions and context.

The order is wrong because every item on the tool list charges the context budget, and the edit primitive sets the unit price of that bill. Fix the list first and here is what happens: the list sets 18 tools, then you discover the edit primitive is whole-file rewrite, a single change eats a third of the window, so you can only add auto-compaction — and compaction is lossy, so the audit chain breaks at the summary from then on.

**The correct order: edit primitive → tool surface → permission boundary → context strategy → the remaining four columns.**

## 29.3 The Boundary-Strength Spectrum

Arrange the five vendors on one axis by "where the rejection happens":

![Figure 29-1 The eight decision points coordinate system: placement of five harnesses and the boundary-strength spectrum](../../figures-en/fig-29-1.svg)

| Harness | Openness | Programmability | Governance strength and one line |
|---|---|---|---|
| Codex | Open source · Apache-2.0 | Medium (config + rules + MCP) | Strongest · OS sandbox: pushes permissions down into the kernel |
| Claude Code | SDK open source · kernel closed | High (hook / skill / subagent) | Medium · inside the host process: kernel closed, lifecycle wide open |
| WorkBuddy | Closed source · behaviorally observable | High (skill / plugin / connector) | Medium-high · product policy + audit: everyone's loop is similar; the gap is in the governance surface |
| DeepSeek Harness | Open source · MIT | Highest (plugins are everything) | Medium · pluginized sandbox: the kernel only mounts / unmounts / depends |
| Pi | Open source · MIT | Medium (same-process TS extensions) | Weakest · unguarded: makes "not doing it" the policy |

Evidence grading: this table is a composite of Grade A direct evidence and Grade B behavioral observation, re-checked against the 2026-11-11 repo snapshots at writing time.

**This axis is not a ranking.** It measures one specific property: how far the enforcement point of the boundary is from the application layer. Closer to the kernel, the more it "blocks"; closer to the application, the more it "records." Security and compliance divide labor along this axis rather than compete for the top — that is the main thread of Section 31.2.

The ordering of the two vendors in the middle depends on the judging dimension: on mechanism strength, DSH's sandbox backend is a plugin, replaceable and also mis-replaceable; on the governance surface, WorkBuddy's approval and audit are more complete. This chapter's table order and Chapter 30's presentation order agree on the first three vendors and reverse the last two (Chapter 30 covers Pi first, then DSH); the ordering does not imply strength or weakness.

### 29.3.1 Both Extremes Are Self-Consistent

Pi and Codex stand at the two ends of the axis, but neither "failed to think it through."

Pi's choice is to write "not doing it" into the README: no MCP, no subagents, no plan mode, no sandbox. Four tools plus a system prompt of under 1,000 tokens; the kernel is small enough to read in full. It outsources isolation to the deployment layer — one container per run, rebuildable artifacts, network allowlists. These defaults are self-consistent in a one-container-per-run setting; copied into a long-lived environment, they are an incident.

Codex's choice is the opposite: push the sandbox down into the operating system. Seatbelt on macOS, Landlock plus seccomp on Linux, restricted tokens on Windows, with consistent semantics: the application process cannot change the boundary. The cost is platform-adaptation work; the benefit is that "blocking" does not depend on the application's good behavior.

**Between the two extremes there is no right or wrong, only whether the premise holds.** The evaluation question is not "is it strict enough" but "does my deployment environment satisfy the premise it assumes."

### 29.3.2 How to Use the Spectrum

This axis has one direct use in a selection meeting: first decide whether you need to "block" or to "record."

- CI unattended, production running real commands → you need to "block"; the position must be kernel-level.
- Organization-level governance, needing to trace afterwards who approved what → you need to "record"; the position is callback-level or product-policy-level, with audit logs to match.
- Both → stack the layers; do not expect one layer to do it all.

This criterion complements Chapter 15's attack-surface view: Chapter 15 tells you what to defend against; this tells you where the defense can sit.

### 29.3.3 Three Common Misplacements

The spectrum's most common misuse is "misplaced position" — taking one layer's boundary for another's. Three misplacements deserve their own listing.

**Misplacement one: treating plugin-level as kernel-level.** DSH's sandbox is a plugin; replaceability is its virtue. But if the platform team mis-installs an empty-implementation backend during a staged rollout, the boundary quietly disappears while every configuration still looks intact. The criterion: **a plugin-level boundary must come with an admission check on "plugin provenance and version," or it is merely configurable, not dependable.**

**Misplacement two: treating product policy as a compliance closed loop.** An approval dialog plus a log does not equal compliance. Compliance requires "being able to prove afterwards who approved what at the time," which needs three conditions to hold simultaneously: approval events are recorded, records cannot be tampered with, and records can be searched. Solutions satisfying only the first are common, and the sense of security they give is out of proportion to the evidence they actually provide.

**Misplacement three: treating "none" as a vulnerability.** Pi's unguarded stance is an explicit policy, written in the README, premised on the deployment layer supplying isolation. Criticizing it as a vulnerability is like demanding a scalpel come with a safe. The real question is: **do you have the ability to honor the premise it assumes.** One container per run, rebuildable artifacts, network allowlists — miss any one of the three and the policy does not hold.

The common thread of the three misplacements: they all ask "is it strict enough," while the right questions are "where is its enforcement point, does my premise hold, and can I prove what happened."

## 29.4 The Anatomy Method

**The purpose of reading source code is not to judge better or worse; it is to obtain the verbatim text of the defaults.** The method is fixed at five steps:

1. **Clone and pin the version.** Record the commit and date into the forensics directory. All citations use that commit; never use phrasings like "the latest version" that expire. This manuscript itself did not log per-conclusion commits — a discipline item for the book to improve (see Appendix D).
2. **Read policy statements.** "We do not do X," as written in READMEs and design docs, is the class of evidence least likely to expire, because it expresses intent rather than implementation.
3. **Find config keys.** The names of configuration options are themselves design statements: the existence of keys like `writable_roots`, `allowed_sandbox_modes`, `approval_policy` proves that a boundary was explicitly designed.
4. **Run behaviors.** For closed-source products this is the primary method: record three reproducible behaviors (rejection, failure message, escalation path), then enumerate the on-disk directories.
5. **Mark evidence grades.** Every conclusion must carry its source grade, otherwise the reader cannot judge how far to trust it.

| Grade | Meaning | Typical source | Obligation when writing |
|---|---|---|---|
| A direct evidence | Source code, official configuration, protocol documentation verbatim | Repo files, official docs | Give the path or document name |
| B behavioral observation | Observed runs, directory-tree inference | Local on-disk artifacts, reproducible behavior | Must be marked "inferred" |
| C secondhand analysis | Others' articles, community discussion | Blogs, issue discussions | Give a traceable source name; never cite its numbers |

Three disciplines, enforced together:

- **For closed source, write only "what was observed"; never guess the implementation.** "`~/.workbuddy/audit-log/` uses one file per day, append-only" is observation; "it uses a WAL internally" is a guess.
- **Every expiring number carries its snapshot date.** This chapter and the next two adopt the 2026-11-11 baseline snapshot: star counts, directory structures, and config keys were all re-checked on that date.
- **No benchmarks, no claims of who is stronger.** This is not modesty; it is a methodological requirement: benchmarks depend on eval sets and hardware and cannot be re-verified six months later; defaults are written in code and can still be re-checked six months later.

### 29.4.1 Anti-Pattern: Reading Blogs Instead of Code

Grade C evidence is most easily misused as Grade A. A brilliantly written analysis says "a certain harness's permission judgment happens after tool execution"; without opening the source to verify, it is still only Grade C. After three retellings, the claim becomes "common knowledge."

**The minimum standard of forensics: every assertion about a default must point to a line of code, a config key, or a reproducible behavior.** If it cannot, downgrade the conclusion and mark it as inference.

### 29.4.2 What Evidence to Seek for Each Column

The eight fill-in rows must land on concrete forensic actions, or the table stays empty.

| Decision point | Where to look | What counts as Grade A |
|---|---|---|
| Tool surface | Tool definition files, system prompt | Tool list and parameter schema verbatim |
| Edit primitive | Implementation or docs of the patch / edit tool | The failure-return judgment conditions |
| Permission boundary | Sandbox configuration, policy files, approval callbacks | Config key names and default values |
| Context strategy | Session storage format, compaction trigger | Compaction thresholds and on-disk format |
| State and recovery | Session directories, event protocol definitions | The implementation entry points of resume / fork |
| Extension mechanism | Extension manifests, registration interfaces | Whether registration and deregistration are symmetric |
| Observability | Log directories, event name definitions | The event name list and fields |
| Distribution and trust | LICENSE, installation method | License text and installation entry point |

Closed-source products yield almost no Grade A beyond the second column; at that point downgrade the whole column to B and write "inferred" into the conclusion. **Downgrading is not failure; disguising it as Grade A is.**

## Chapter Summary

- The right unit for comparing harnesses is the defaults at the eight decision points, not the feature list; configurable does not mean effective by default.
- The edit primitive is the root decision: it decides tokens, failure rate, and rollback difficulty; fix it first, then define the tool surface.
- The boundary-strength spectrum measures "which layer the rejection lands on": closer to the kernel, the more it blocks; closer to the application, the more it records — division of labor, not ranking.
- **One line to remember**: the default is the design; everything else is an option.

## FinBot in Practice

FinBot's second version needed to evaluate whether three external harnesses could take over the investigation assistant's coding and query tasks. The team did not score them this time; it filled in an eight-row table, writing for each row "default + changeable or not + cost of changing."

```yaml
# finbot/harness-review.yaml —— excerpt of the review sheet (snapshot 2026-11-11)
decision_points:
  tool_surface:      { default: 12, acceptable: "<=6 read-only + 1 restricted write", note: "tool descriptions consume budget" }
  edit_primitive:    { default: "unique-string", accepted: true, note: "determinable failures allow automated retries" }
  permission:        { default: "ask-on-write", accepted: false, note: "needs kernel-level read-only mount; callback-level is not enough" }
  context:           { default: "auto-compact", accepted: false, note: "compaction is irreversible; the audit chain breaks" }
  state:             { default: "jsonl", accepted: true }
  extension:         { default: "hooks", accepted: true }
  observability:     { default: "session-log", accepted: false, note: "missing file-change events" }
  distribution:      { default: "npx", accepted: true, note: "an intranet mirror can solve it" }
```

The result: two of the three failed, and the reasons were never "not enough features" but three defaults: permission at callback level, context compacting without keeping the original, observability missing file-change events.

One detail from filling the table is worth recording: the team initially wrote "supports sandbox, pass" in the permission row. After the rewrite it became "defaults to ask-on-write, at best reaches in-application callback, offers no kernel-level read-only mount, fail." Same product, same row, from "pass" to "fail" — the only change was replacing "supports" with "default + highest tier." **How that row is written is itself the difference in evaluation quality.**

After swapping out those two harnesses, FinBot's investigation assistant moved to the combination of "kernel-level read-only mount + append-only ledger," and for the first time achieved "when it cannot find something, it says clearly it cannot find it" — because unauthorized reads were blocked at the kernel, the model never received data it should not have, and so stopped fabricating.

**Before-and-after comparison**: the evaluation cycle compressed from "three weeks of feature trials" to "two days of eight-row fill-ins," and the conclusions are re-verifiable: re-walk the defaults six months later and you know whether the vendor quietly changed some boundary.

## Further Reading

- The full attack-surface view of security: Chapter 15, "Security, Compliance, and Human-in-the-Loop"
- The prototype of tool tiering and the action space: Chapter 5, "Pillar Two: Tool Engineering"
- Vendor-by-vendor depth on the five harnesses: Chapter 30, "Deep Anatomy of Five Harnesses"
- Cross-cutting comparisons on the same column and transferable conclusions: Chapter 31, "Three Cross-Cuts"
- Tool layering and composition rules: Chapter 24, "The Five-Layer Tool Coordinate System"
