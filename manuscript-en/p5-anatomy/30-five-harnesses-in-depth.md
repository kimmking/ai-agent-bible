<!-- translated from manuscript/p5-anatomy/30-五台harness纵深解剖.md on 2026-11-20 -->
# Chapter 30 Five Harnesses in Depth

> **How to read this chapter**: After reading this chapter you should be able to state, for each of Codex, Claude Code, WorkBuddy, Pi, and DeepSeek Harness, one "boundary most worth copying" and one "practice you should not copy blindly," and point at a specific config key or directory while saying which evidence grade it comes from. This is the most technically dense chapter in the book.
> **Original lectures**: Part 4-02 ~ 4-06 (Codex three-layer defense / Claude Code hooks / WorkBuddy governance surface / Pi frozen kernel / DeepSeek Harness revocability)
> **Core takeaway**: **The five harnesses are five kernel contracts — can change behavior, can roll back, can be governed, can be read as a whole, can block — each pushing its defaults to self-consistency. Before you copy, decide which one you want.**

Baseline snapshot for the whole chapter: snapshot 2026-11-11 (source forensics; per-conclusion commits are not logged in this manuscript — re-verify against each repo's official releases/tags and the file paths / config keys given in the text). The five are ordered from strictest to loosest by boundary strength; each section ends with two conclusions: "worth copying / do not copy blindly."

## 30.1 Codex: Permissions as Three-Layer Defense

The judgment first: **Codex is the only one of the five that sinks the sandbox down into the OS kernel and writes policy as static rules.** The problem it solves: between the moment a dangerous command leaves the model and the moment it actually executes, there should be more than a single layer of "ask a human whether to allow it."

### 30.1.1 The Phenomenon: Three Gates for One Command

When the same model wants to run an `rm`, Codex's execution path is:

```text
① model emits      tool_call: shell "rm ..."
② gate one         approval policy — whether to ask a human
③ gate two         static command analysis (execpolicy) — does the command look dangerous
④ gate three       OS sandbox (Seatbelt / Landlock) — what it can touch even if it runs
⑤ actual execution constrained by writable_roots
```

Grade A evidence (source code and official docs, snapshot 2026-11-11). The key point: **the three gates are not three confirmations of the same thing but three different mechanisms**. The policy layer governs "who has authority to decide"; the static layer governs "whether the command's shape is dangerous"; the kernel layer governs "what an execution can touch." If any gate blocks, the command does not run; conversely, upgrading any single layer does not affect the other two.

Walk the three gates with one concrete command. The model wants to run `rm -rf /tmp/build`: gate one checks the approval policy — currently full-auto, no human asked, pass to the next gate; gate two does static analysis — the prefix `rm` matches the prompt rule, judged as "not a known-safe command," so it does not run directly and is demoted into the sandbox; gate three is taken over by the OS — the sandbox profile only allows writes to paths under writable_roots, `/tmp/build` is inside, execution succeeds; but if the command wrote a path outside the workspace, the kernel returns rejection outright. Swap the command for `rm -rf $HOME/library` and the outcome at gate three does not change: no matter what the approval says, the kernel does not allow touching that path.

This walkthrough reveals a fact that is often overlooked: **the three gates judge along dimensions that do not overlap**. The approval dimension is "human intent"; the static dimension is "the command's shape"; the kernel dimension is "the actual reachable range of files and network." Merging them into one layer is like testing three subjects with a single question — a slip in any subject leaks straight through to execution.

### 30.1.2 Layer One: The Approval Policy

The approval policy does not judge command content; it only decides "who has authority to decide." It turns Human-in-the-Loop (HITL) into a configurable item rather than hard-coding it into the loop.

| Tier | Behavior | Typical scenario |
|---|---|---|
| suggest | Read-only and restricted writes by default; actions with side effects are proposed first and wait for human confirmation | daily development |
| auto-edit | File edits allowed; running commands still passes the next layer | bulk code changes |
| full-auto | No human asked, but the two layers behind it still apply | controlled environments |

One conclusion deserves separate emphasis: **"full-auto" must not equal "no sandbox"**. What full-auto skips is the asking, not the sandbox. Many homegrown harnesses merge the two into a single switch — precisely where incidents begin: the user thinks they turned off a "popup," but actually turned off the whole defense line.

The design intent across the three tiers is also worth reading. suggest treats "writing" as an action that requires a human decision — suited to unfamiliar codebases. auto-edit separates "editing files" from "running commands" — file edits have the version control system as a backstop, command execution does not, so the former is automated while the latter still passes the gate. full-auto targets unattended operation, where the value of human confirmation approaches zero and defense responsibility falls entirely on the two layers behind it. **The criterion for the three tiers is not "how much you trust the model" but "the reversibility of each class of action after it goes wrong"**: reversible actions pass; irreversible ones are blocked or isolated. This is the same criterion as Chapter 5's three tool tiers (read-only / write / dangerous), projected onto the permission layer.

Anti-pattern: treating the approval policy as the security policy. Approval answers "ask a human or not"; it does not answer "should this command run at all." A deployment configured only with the suggest tier and no sandbox has zero defense capability — it works only while someone is watching the terminal.

### 30.1.3 Layer Two: Static Command Analysis

Layer two does not look at runtime behavior; it statically analyzes the command string: write `prefix_rule` in Starlark and grade risk by command prefix and argument shape.

```python
# codex/crates/codex-execpolicy · illustrative rules (syntax per the repo)
prefix_rule(
    pattern  = ["git", "status"],
    decision = "allow",          # known safe: run directly
)
prefix_rule(
    pattern  = ["rm"],
    decision = "prompt",         # unknown risk: execute in the sandbox
)
# no rule matched → falls into the sandbox, not an outright rejection
```

Three conclusions (Grade A evidence):

- **Allowlist, not blocklist.** Rules describe "what may run directly"; anything unmatched is demoted into the sandbox. Why does a blocklist always leak? Composition, pipes, variable expansion, and aliases all bypass it — `rm $TARGET`, `xargs rm`, `echo rm | sh` are three different commands to a blocklist but share one destination in the allowlist-plus-sandbox model: the sandbox.
- **Static, not runtime.** The verdict happens before execution — auditable, reproducible, and can go into CI as a regression check.
- **Rules are data, not code.** Policy changes need no kernel recompile; a team can ship its own rule set.

The third one matters most for organizational collaboration. Once the rule set is data, the security team manages it like firewall policy: repo, review, diff, staged rollout — the whole existing pipeline is reused as-is. Fixing a broken rule becomes "change one line of data, run one review," not "change the kernel, ship a release" — the release cycles differ by an order of magnitude. Conversely, in a harness with policy hard-coded, every permission adjustment is a code change; the cadence of permission adjustments gets hostage to the release rhythm, and it usually degrades into "forget it, just open it up for now."

### 30.1.4 Layer Three: The OS Sandbox

Approval and static analysis both run inside the application process — modifying application code bypasses them; only the OS sandbox is a hard boundary outside the process. Codex swaps backends per platform while keeping semantics consistent.

| Platform | Mechanism | What it restricts | Why it cannot be bypassed |
|---|---|---|---|
| macOS | Seatbelt / sandbox-exec | file write paths, network, process spawning | enforced by the kernel; the application cannot alter the profile |
| Linux | Landlock + seccomp | filesystem access, syscall set | LSM and seccomp filters live in kernel space |
| Windows | Job Object / restricted token | process tree, handles, resources | enforced by the object manager |

Relevant config keys (Grade A evidence, from official docs and config examples): `sandbox_workspace_write.writable_roots` explicitly lists writable roots; `experimental_network.allowed_domains` governs the outbound network allowlist; `allowed_sandbox_modes` restricts usable modes. **The config keys themselves are design documentation**: that a system has a key named `writable_roots` proves the "writable range" is an explicitly designed boundary, not implicit behavior.

Why is the sandbox the only "unbypassable" one of the three gates? Because its enforcement point is in kernel space. Approval can be manipulated by the model (trick the human into confirming); static rules can be bypassed by mutation (rephrase to dodge prefix matching). But the OS sandbox cares neither what the command looks like nor whether a human approved — it only sees which files the executing process actually opened and which network packets it sent. Every trick at the application layer does not exist in front of a syscall.

The cost must also be stated plainly: the OS sandbox is the most platform-expensive of the three gates. Three platforms, three mechanisms, three profile syntaxes; semantic alignment is paid for with continuous maintenance. That is why, on Chapter 29's spectrum, it stands alone at the strictest end — **sinking the boundary into the kernel buys unbypassability and pays in platform adaptation**.

### 30.1.5 How the Three Gates Cooperate: Fast Path and Slow Path

The value of the three layers is not "blocking more"; it is driving down the cost of safe commands:

| Path | Condition | Result | Characteristics |
|---|---|---|---|
| Fast path | rule hits allow and the approval policy permits | skips sandbox overhead, executes directly | smooth experience, low latency |
| Slow path | rule misses or judges prompt | executes in the sandbox, constrained by writable_roots | auditable, replayable |
| Rejected | rule hits forbid | never enters execution, returns an explicit failure | no silent degradation |

There is also an easily overlooked component: ApprovalStore, the session-level approval cache. It turns "ask every time" into "ask once," solving an experience problem; but a poorly designed cache key amplifies one approval into a permanent pass for an entire class of commands. **The cache key must include the command's shape, not just the session ID** — Section 31.2 expands this pitfall into a full key-design table.

The fast/slow division of labor also carries an economics lesson. The sandbox has overhead: process isolation, syscall filtering, and filesystem views all cost latency. If every command enters the sandbox, the experience collapses; if every command runs directly, security drops to zero. The three-layer structure routes "known-safe commands" onto the fast path and spends sandbox overhead only on unknown ones — **this is using static analysis to do traffic shaping for the sandbox**. Chapter 15's "defense in depth" gets its first cost model here: every layer of defense has a price, and good design makes the most expensive layer handle only the traffic most worth handling.

The rejected path's "no silent degradation" is equally worth remembering. When a rule hits forbid, Codex returns an explicit failure to the model instead of quietly rewriting the command or skipping execution. The explicit failure gives the model a chance to change approach and adds an "attempt rejected" record to the audit chain — silent degradation erases both at once.

![Figure 30-1 Codex three-layer defense gates](../../figures-en/fig-30-1.svg)

### 30.1.6 Forensics Checklist and Migration Conclusions

Files worth opening (Grade A evidence pack): `crates/codex-execpolicy` (Starlark prefix_rule), `crates/codex-linux-sandbox` (Landlock + seccomp), the seatbelt profile (macOS sandbox-exec), `crates/codex-core` (sessions, tools, approval flow), `crates/codex-protocol` (Submission / Event protocol), `crates/codex-apply-patch` (structured diff edits); the official security article, OpenAI's "Running Codex safely"; the config files config.toml, requirements.toml, default.rules.

Among these, `crates/codex-protocol` deserves a separate look: Submission / Event is an explicit event protocol — "submission" and "event" are modeled separately, and tool calls, approval requests, and execution results all flow as structured events instead of being scattered across function calls. Two direct benefits: every verdict by approval and rules naturally produces an auditable record (echoing Chapter 15's decision audit trail); external systems (IDE, CI, monitoring) can subscribe to the same event stream without invading the kernel. **Whether the observability decision point is done well is usually decided at the protocol layer** — whether events are part of the protocol or an appendage of logs, the gap between the two designs only widens over time.

- **Worth copying: the three-layer separation.** Split "ask a human or not," "does it look dangerous," and "what can it touch" into three independent verdicts; upgrading any one layer alone does not affect the other two.
- **Do not copy blindly: a homegrown rule engine.** The value of the Starlark rule set lies in its ecosystem and maintenance investment. A small team should start with the two-tier "allowlist + always sandbox" scheme — sufficient and leak-free.

The minimal implementation of the two-tier scheme comes free with it: maintain a command-prefix allowlist (`git status`, `npm test`, `python check.py`) — matched commands run directly; anything unmatched goes into a container or OS sandbox; inside the sandbox the only writable root is the workspace. This configuration is a few dozen lines of YAML yet covers most of the security value of three-layer defense — **the only thing missing is fast-path latency optimization, and latency optimization is precisely the least urgent part**. When the team grows to the point of needing per-project rules, it is not too late to evaluate a rule engine then.

**One sentence to remember: approval governs whether to ask a human, rules govern whether it looks dangerous, the sandbox governs what it can touch.** Merging the three into a single if is the most common source of incidents in homegrown harnesses.

## 30.2 Claude Code: Programmability Grows on Hooks

The judgment first: **Claude Code's design principle is "change behavior without changing the kernel" — the product is a closed-source binary, the SDKs are open-source thin shells, and extension relies on lifecycle events rather than inheritance.**

### 30.2.1 The Phenomenon: A Contradictory Combination

Why can a closed-source product still be deeply customized? The answer: slice the process's lifecycle into events and let external code mount callbacks on those events.

Three facts (Grade A + B evidence): the product is closed-source and distributed as a binary — no kernel source available, no way to change the main loop; the SDKs are open-source — the Python and TypeScript SDKs do only three things: spawn a subprocess, exchange JSON, expose types; the conclusion — **the harness is a process, not a library**. The SDK wraps "talking to a process," not "importing a module."

The "process not library" choice has three layers of consequences. First, **crash boundaries**: if the kernel crashes, the host process survives and can recover and retry; conversely, the host killing the subprocess shuts down the whole harness, clean and immediate. Second, **upgrade independence**: product upgrades require no host recompile — the only contract between SDK and kernel is the JSON stream. Third, and most important, **extension points are confined to the boundary** — you can inject content at session start and intercept before a tool call, but you cannot slip into the middle of the loop and alter one beat of state. To change the inside of the loop, fork is the only road left. Together these three consequences explain why Claude Code's entire extension surface looks like hooks: **the seams exist only at the boundary, because the kernel exists only inside the process.**

That one sentence explains why its extension mechanism is hooks rather than a plugin interface or inheritance: a process has no internal structure for you to mount into; only the events at the boundary can be subscribed to.

### 30.2.2 Mechanism One: Six Hook Events

Hooks are not "plugins"; they are lifecycle callbacks: at specific moments, run a piece of external logic synchronously and allow it to alter the subsequent path.

| Event | Trigger | What it can do | Typical use |
|---|---|---|---|
| SessionStart | session established | inject environment, load context | inject repo conventions / branch info |
| UserPromptSubmit | user submits a prompt | rewrite / intercept the prompt | sensitive-word blocking, template completion |
| PreToolUse | before a tool call | allow / deny / rewrite arguments | path allowlist, command audit |
| PermissionRequest | authorization needed | custom authorization UI and logic | hook into enterprise approval flows |
| PostToolUse | after the tool returns | validate results, append context | result sanitization, retry on failure |
| Stop | the main loop is about to end | block the ending, append work | force-run tests / checklists |

**The six points cover "enter → before → permit → after → exit"** — finer than a single before/after, and therefore able to express policies like "block the ending": the Stop event lets external code say "not yet — run the tests first" when the main loop wants to wrap up. A single before/after hook cannot do this.

The six points' division of labor is not uniform; by purpose they fall into three classes. **Injection class** (SessionStart, UserPromptSubmit) fires before context takes shape and governs "what the model can see": repo conventions, branch info, and sensitive-word blocking all happen here, because they modify input rather than output. **Gate class** (PreToolUse, PermissionRequest) fires before actions occur and at authorization time, governing "whether the action can happen": path allowlists, command audits, and enterprise approval flows hang on these two points. **Closing class** (PostToolUse, Stop) fires when results return and the loop ends, governing "whether results are clean and whether the task counts as done": sanitization, retry on failure, forced checklists.

A notable detail: PreToolUse can **rewrite arguments**, not just allow or deny. This means an organizational policy can rewrite `bash rm ...` into `bash echo "blocked: rm"`, so the model receives the rewritten observation. The stronger the capability, the larger the abuse surface — a miswritten argument-rewriting hook causes behavioral drift that is harder to diagnose than an outright denial. Engineering discipline: rewriting hooks must leave before/after audit records.

### 30.2.3 Mechanism Two: Permission Verdict Order Is Semantics

With the same set of rules, a different verdict order yields a different outcome. The SDK hard-codes the order (Grade A evidence, types.py and the query implementation in `anthropics/claude-agent-sdk-python`):

```text
# permission verdict order (fixed, not swappable)
1 hooks             → can deny / allow / rewrite arguments
2 deny rules        → explicit denials take precedence
3 permission mode   → default / plan / acceptEdits ...
4 allow rules       → explicit allows
5 canUseTool        → final callback, handed to a human or policy

# any layer's deny terminates; allow does not skip later layers
```

Three conclusions:

- **deny precedes allow.** Explicit denial takes precedence, avoiding "some allow rule accidentally lets something through."
- **hooks come first.** Organization-level policy can override personal configuration — the landing point of enterprise takeover capability, echoing the three-tier defaults in Section 29.1.1.
- **canUseTool comes last.** The backstop hands the decision to a human or external policy, guaranteeing every call has someone deciding — nothing "defaults to pass because nobody is watching."

Writing the order into documentation instead of leaving it to the implementation is the precondition of "reason-ability." When building your own, this step is often skipped, and the result is the same rule set behaving differently across versions.

Why does swapping the order change the semantics? One example: a tool call hits both a deny rule and an allow rule. If deny is judged first, the result is denial — explicit denial takes precedence, matching the intuition that "denial needs a clear reason." If allow is judged first, the result is a pass and the deny rule is dead letter. Both orders "have rules," but only the first can be reasoned about: **the reader can predict the outcome of any rule**. A permission system's maintainability does not depend on the number of rules; it depends on whether a predictable outcome function exists.

Placing canUseTool last carries another meaning: it is the backstop entry of Human-in-the-Loop. The four layers before it are all code; only this layer by default hands the decision to something external — a human or an enterprise policy system. Chapter 15's "the human is not a spare tire but a gate" lands, in this architecture, on canUseTool: it is not a remedy after something goes wrong; it is the standing terminus of the verdict chain.

![Figure 30-2 Claude Code hook lifecycle and permission verdict order](../../figures-en/fig-30-2.svg)

### 30.2.4 Mechanism Three: Five Permission Modes

A mode is a "gear," not a "permission boundary."

| mode | Read | Write | Run commands | Typical scenario |
|---|---|---|---|---|
| default | allowed | confirmation needed | confirmation needed | daily development |
| acceptEdits | allowed | automatic | confirmation needed | bulk code changes |
| plan | allowed | forbidden | forbidden | plan first, act later |
| dontAsk | allowed | automatic | automatic | controlled CI environments |
| bypassPermissions | allowed | automatic | automatic | isolated environments only |

Note: what dontAsk and bypassPermissions skip is **the asking**, not all constraints — they are behavior defaults; the security boundary is still decided by the host and the deployment environment. This is the same pitfall as Codex's full-auto, same face.

This table also has a row that is easily misread: the plan tier forbids both "write" and "run commands," but it is not a security tier — plan's semantics are "plan first, act later," a workflow constraint. Use it as a "read-only safe mode" in an untrusted environment and it will be exposed the first time a command executes: the constraint comes from the mode, the mode comes from session configuration, and session configuration can be changed. **All five tiers are behavioral gears of "ask or not, act or not"; the boundary that truly blocks still depends on what the host and the deployment environment provide.**

### 30.2.5 Mechanism Four: Subagents and Skills Are Context Devices

Two things are often misread as "parallel acceleration" and "a prompt library"; both are actually context devices:

- **subagent:** starts with a fresh context and returns only one final message; the intermediate process never enters the main window. Saving tokens is the surface effect; keeping the main context clean is the purpose — it is a context isolation device, not a parallelism device.
- **skills:** two-stage loading — descriptions stay resident in context while bodies are read on demand and discarded after use. It is attention budget management. Progressive skill loading is not RAG retrieval: the former is "hand over the table of contents first, fetch the body on demand"; the latter is "recall fragments by similarity" — both trigger mechanism and controllability differ (side-by-side comparison in Section 31.3).
- **sessions:** JSONL on disk (`~/.claude/projects/`), resume / continue / fork — swapping branches instead of deleting history, turning state restoration into file operations.

Why does a subagent "return only one message"? Imagine letting it feed the entire intermediate process back: thirty exploration steps produce three hundred observations, the main window fills up instantly, and ninety percent of it is irrelevant to the final conclusion. The value of isolation is not saving those tokens; it is **keeping the main loop's state composed of "conclusions" and not of "process"** — only a light main loop makes decisions hard to skew with noise. The cost is equally clear: the subagent's exploration cannot be interrogated afterward; the main loop can only trust that one final message. In scenarios demanding high confidence in the conclusion, either verify inside the subagent first, or bring key evidence back together with the final message.

Using files for state restoration in sessions has a hidden benefit: the restoration strategy is tool-agnostic. resume is reading JSONL back; fork is copying then branching; deleting history is deleting files — none of the three operations needs an API from the harness, so they can be orchestrated by external scripts. This is the typical advantage of the "JSONL" tier at the "state & recovery" decision point (row 5 of Chapter 29).

### 30.2.6 Forensics Checklist and Migration Conclusions

Files worth opening: in `anthropics/claude-agent-sdk-python` (MIT), `_internal/query.py`, `_internal/transport/subprocess_cli.py`, `types.py` (PermissionResult / HookMatcher); the TypeScript SDK's hooks and modes definitions. License terms need attention: licensing and distribution terms of the two SDKs must be checked separately (this lecture forensics only the Python SDK).

One focus suggestion for reading these sources: first read the two types PermissionResult and HookMatcher in types.py, then read the call sequence of permission verdicts in query.py. Two types plus one call sequence pin down "what a hook receives, what it returns, and who goes first" — far more efficient than reading the entire implementation. **Dissecting an open-source repo does not require exhaustiveness; finding the "source text of each decision point" counts as done**: the permission decision point's source text is in the verdict order, the extension decision point's is in the hooks table — gather evidence point by point.

- **Worth copying: the lifecycle event table.** Slice the main loop into six mountable points and hard-code the verdict order — this table alone can be the first design document of a homegrown harness.
- **Stay clear-eyed: hooks intercept inside the host.** Unlike Codex's OS sandbox, hooks are bypassed by modifying host code. They can "leave evidence behind" but do not guarantee "can block" — Section 31.2 compares the two models side by side.

**One sentence to remember: the kernel stays closed, but the lifecycle is fully open.** The seams that change behavior matter more than the source code you can read.

Anti-pattern: treating hooks as the security boundary. Hooks run inside the host process; changing host configuration or code disables them — deleting a hook entry meets no resistance at any kernel layer. The correct positioning of hooks is therefore "an organizational policy layer that leaves evidence," not "a security layer that blocks." Treating PreToolUse's path allowlist as the defense against database deletion is this section's most dangerous misunderstanding; preventing database deletion requires a Codex-style kernel boundary, or at least container isolation.

## 30.3 WorkBuddy: The Governance Surface of a Product-Grade Harness

The judgment first: the loops are all roughly alike; the gap is in the governance surface — whether the five surfaces of skill distribution, permissions, audit, memory, and scheduling are persisted to disk as first-class citizens. WorkBuddy is closed-source and its source is unobtainable, but it can be "dissected on the spot."

### 30.3.1 Method: How to Gather Evidence from a Closed-Source System

All evidence in this section is Grade B behavioral observation (on-disk artifacts and reproducible behavior on this machine, snapshot 2026-11-11), and every conclusion is an inference of design intent. Three disciplines: write only "what was observed," never guess the implementation; directory names can indicate design intent, but a user manual is not source code; mark every conclusion "inferred."

Three things can be examined: the directory tree (skills, plugins, sessions, audit, and memory all land in enumerable directories), the configuration surface (settings.json's sandbox / enabledPlugins, mcp.json's connection surface), and reproducible behavior (sandbox denial → explicit failure message → escalation path, rather than silent degradation).

Walk this method through once; it generalizes to all closed-source systems. Step one, enumerate the on-disk directories: expand with `ls` level by level and note the name of every directory and file — the names themselves are the design vocabulary; names like `audit-log`, `mcp-approvals`, and `project-resources` are declaring "what kinds of state live here." Step two, read the configuration surface: the value ranges and defaults of every key in settings.json are more honest than any marketing document. Step three, record behavior: run the same action (say, asking the assistant to delete a file outside the workspace) under different configurations and compare the returns — observe "does a denial give a reason" and "does a failure leave a record." After three steps, a design summary that never guesses the implementation takes shape, each item marked "inferred."

**Forensic results can never reach Grade A, and that does not affect their usability.** It affects the wording: a Grade B conclusion may say "JSONL files split by day were observed" but may not say "the audit system archives by day." The former is fact; the latter is an implementation inference.

### 30.3.2 The Five Governance Surfaces

In Part 2 these five surfaces were abstractions of "engineering surfaces"; here they become directories, configuration files, and reproducible behavior:

| Governance surface | On-disk location | What it solves | Chapter |
|---|---|---|---|
| Skill distribution | skills/ · plugins/cache/ | capabilities distributed as packages, not built into the main loop | Chapter 17 |
| Permissions | settings.json · mcp-approvals.json | sandbox switch and tool-level approval | Chapter 15 |
| Audit | audit-log/*.jsonl | append-only operation trail split by day | Chapter 11 |
| Memory | memory/ (three tiers) | cloud / user / workspace tiered boundaries | Chapter 6 |
| Scheduling | automation (one-shot / recurring) | shares the same tool surface as the main loop | Chapter 19 |

Local directory tree (Grade B evidence, sanitized, structural summary only):

```text
~/.workbuddy/
├── skills/                 # user-level skills, SKILL.md progressive loading
├── plugins/cache/          # marketplace packages: builtin / connector / experts
├── project-resources/      # project-level sandbox (p_xxx directories)
├── sessions/  traces/      # sessions and traces
├── audit-log/*.jsonl       # append-only audit, split by day
├── memory/                 # workspace memory
├── mcp.json                # MCP connection surface
├── mcp-approvals.json      # tool-level approvals
├── settings.json           # sandbox / enabledPlugins
└── security/               # threat library and static encryption state (inferred)
```

A suggested order for reading this tree: first look at the top-level partition (the five groups of capabilities, sessions, audit, memory, configuration), then the file names group by group. The top-level partition answers "what does this product treat as independent state categories"; the file names answer "what is the smallest controllable unit within each category." After these two steps, the product's governance model basically takes shape — **a directory structure is a product design document written to disk, provided you read it as a "taxonomy" rather than as "where files are stored"**.

Three inferences:

- **"Append-only, split by day" is first-class design.** audit-log appends JSONL per day — append-only makes silent tampering hard (engineering judgment; holds only with read-only directory permissions), easy to archive, easy to hook into audit systems. This is the plainest audit-trail form in Chapter 11's observability.
- **Capabilities exist as "packages," not features.** Only when the four tiers of skills / plugins / connectors / experts can be independently enabled and disabled does governance become possible — a capability that cannot be disabled cannot be audited.

The division of labor among the four package tiers reads out of the directory names: skills are documentation that "teaches the model how to do a class of things" (progressive loading); plugins are functional extensions entering the cache (enable/disable); connectors are the connection surface to external systems (declared via mcp.json, approved via mcp-approvals); experts are role-flavored capability packages (domain-specific professional behavior). **The key commonality across the four tiers is the "package" form itself**: each package has a boundary, an on/off switch, and an enumerable manifest. Enumerability is the precondition of governance — you cannot govern a system that cannot say what it has installed. Even building only two tiers yourself (skill + connector), as long as each tier is enumerable and toggleable, the governance surface has a skeleton.
- **Project-level sandboxes get their own directory.** project-resources isolates "this project's resources" from "global configuration" — the minimal form of multi-tenancy.

Two files on the permission surface deserve a separate look. sandbox and enabledPlugins in settings.json are two switch surfaces: the former decides "what can be touched once running," the latter decides "which extensions may be installed" — putting both in the same file shows the product layer admits that extension installation is itself an action requiring governance. mcp-approvals.json is the on-disk form of tool-level approval: each external tool's call permission is recorded as an enumerable entry rather than a single global "allow tools" boolean. **Approval granularity down to the tool level, plus enumerable approval records** — only these two together are the minimal form of the compliance requirement "prove afterward who approved what."

### 30.3.3 Why Memory Splits into Three Tiers

Different scopes mean different write policies and lifecycles. Knead them into one file and you get unauthorized writes and cross-project contamination.

| Tier | Scope | Write policy | Lifecycle | On disk |
|---|---|---|---|---|
| Cloud profile | across projects and sessions | generated server-side, read-only locally (inferred) | long-term preferences and habits | no local file |
| User tier | across projects, same account | only explicit memories are written | global conventions and technical preferences | MEMORY.md |
| Workspace tier | current project only | logs appended by day | project conventions / decisions / delivery records | .workbuddy/memory/ |

Inference: the three tiers are divided by "scope + write permission + lifecycle," not by "importance." This division maps exactly onto Chapter 6's memory abstraction — semantic memory leans toward the cloud profile, episodic memory toward workspace logs, procedural conventions toward the user-level MEMORY.md.

One counterexample shows what "kneading into one file" breaks. Suppose all memories go into a single MEMORY.md: "this team likes table-format reports," learned by the assistant in project A, gets carried into project B as a global preference; intermediate conclusions generated within one session crowd out long-term preferences; when deleting an expired memory, you cannot tell which project it belonged to. The essence of the three tiers is separating three variables — "who may write, how long a written item lives, how wide its scope reaches." The governance problem of memory and the governance problem of permissions are the same class of problem: both start by drawing scope boundaries.

### 30.3.4 The Behavioral Surface: Three Things Demonstrable on the Spot

The advantage of closed-source forensics is reproducibility — no code reading required; run it once and the behavior is visible:

1. **Two-stage skill loading.** Descriptions enter context first, bodies are read on demand — isomorphic to Section 30.2's skills mechanism, evidence of cross-product convergence.
2. **Sandbox denial → explicit failure message → escalation path.** The key is "no silent degradation": failures must be visible, or the audit chain breaks.
3. **automation shares the tool surface with the main loop.** Scheduled tasks are not a separate engine, merely a different trigger — this guarantees scheduled tasks and interactive tasks are bound by the same permissions and audit.

The third deserves expansion. Scheduled tasks are the disaster zone of the governance surface: many products build a separate "unattended execution chain" for scheduled tasks — wider permissions and thinner logs than the interactive path — because it is "just internal scheduling." WorkBuddy hangs automation on the same tool surface and audit, meaning a task auto-run at 3 a.m. and a task clicked by hand leave the same kind of record and pass through the same approvals. **Unattended is not a reason to relax governance; it is precisely the scenario that most needs governance** — when no one is watching, the cost of failure is highest.

**Transferable conclusion: making failure visible matters more than making failure impossible** — especially in environments with audit requirements.

### 30.3.5 Migration Conclusions

- **Worth copying: the governance surface checklist.** The minimum five things for a homegrown harness — packaged capabilities, tool-level approval, append-only audit split by day, memory tiered by scope, and scheduled tasks sharing the main loop's tool surface.
- **Worth copying: the forensic method itself.** For any closed-source system, enumerate the on-disk directories and configuration surface first, then record three reproducible behaviors, and you obtain a design summary that never guesses the implementation.

The "append-only, split by day" item on the first checklist deserves an implementation-level footnote. Why is append-only audit stronger than "a modifiable log table"? Three reasons: appending is an irreversible operation — the cost of falsifying history is high enough that nobody does it; splitting files by day turns archiving and indexing into filesystem operations requiring no extra service; JSONL is one record per line, so integration with any audit system is line-by-line reading. None of the three reasons is a new invention — it is simply Chapter 11's "decision audit trail" landed in its lowest-cost form. **Most components of the governance surface are cheap; what is expensive is "not designing them as first-class citizens" in the first place.**

**One sentence to remember: the loops are all roughly alike; the gap is in the five surfaces of skills, permissions, audit, memory, and scheduling.** Closed source does not block forensics; it only drops the evidence grade from A to B.

## 30.4 Pi: Freezing the Kernel into 1,000 Tokens

The judgment first: no sandbox, no MCP, no subagent, no plan mode — this is not an unfinished product; it is "not doing" as policy. Pi (earendil-works/pi, formerly badlogic/pi-mono, MIT · TypeScript, Grade A evidence) deliberately cuts every "productization" capability and freezes the kernel into something tiny and wholly readable.

### 30.4.1 The Tool Surface and the Context Tax

Four tools: read / write / edit / bash. The system prompt is under 1,000 tokens — the context budget goes to the real task, not to behavioral instructions for the model.

| Approach | Tool count | Prompt overhead | Cost |
|---|---|---|---|
| Pi: 4 tools + bash fallback | 4 | extremely low | complex retrieval requires the model to write commands itself |
| Built-in grep / glob / apply_patch | 8–15 | medium | descriptions resident; failure semantics more explicit |
| Tools + connectors + skills | 20+ | high | needs a progressive loading mechanism to amortize |

Every tool must spell out its name, parameters, and return conventions in the prompt. As the tool count rises from 4 to 20, the first thing consumed is not compute but the attention budget. Why is grep not built in? bash can already do it; building it in only adds tool-description tax, not capability. The judging criterion is not capability but **auditability and the context budget**: handing grep to bash saves the description but also turns "did it read this file" into an undecidable log line.

The semantics of each of the four tools deserve a pass, because together they form exactly the minimal complete action set. read handles "seeing"; write handles "creating from nothing"; edit handles "modifying existing content"; bash handles "everything else" — retrieval, build, test, git. Behind this partition lies an implicit design judgment: **the first three are things models cannot reliably do with commands (they require structured file interaction), while bash covers the shell semantics models can already reliably assemble**. From this comes the minimal-set criterion for tool surface design: build dedicated tools for what the model cannot do well itself; hand the rest to general tools.

The context tax compounds. Tool descriptions are not a one-time fee — they are re-counted with the system slot at every turn of the conversation. A 20-tool harness may carry thousands of tokens of resident tool descriptions; in one 50-turn long task, those thousands of tokens are billed 50 times over, while also squeezing the context space of the task itself. Pi's accounting goes like this: 4 tools' descriptions cost a few hundred tokens, the saved budget goes to the real task, window pressure stays small, compaction triggers later, and compaction loses fewer details. **The tool surface decision point (row 1 of Chapter 29) and the context policy decision point (row 4) are one connected account.**

### 30.4.2 The Frozen Kernel

Minimalism is not "didn't write code"; it is concentrating code into very few files and deliberately refusing new abstractions:

```text
earendil-works/pi · packages/agent/src (Grade A evidence, snapshot 2026-11-11)
├── agent-loop.ts    # main loop: the one and only state machine
├── agent.ts         # state / queue
├── harness/         # prompt / skill / session
├── node.ts          # nodes and tool dispatch
├── proxy.ts         # provider proxy
└── types.ts         # type contracts
# packages/ai     unified multi-provider layer
# packages/tui    differential rendering
# packages/coding-agent  session tree / extensions
# four surfaces: TUI · print · RPC(stdio) · Node SDK
```

Three conclusions: the main loop lives in one file and a newcomer can read the entire kernel in half an hour — **"frozen" is the precondition of readability**; extensions are same-process TypeScript — being able to change everything means no isolation, and the capability boundary and the risk boundary vanish together; four surfaces share the same kernel, verifying that "kernel/shell separation" can be made very thin.

The word "frozen" is chosen with care. An open-source project's kernel usually evolves openly — issues add features, PRs change behavior, and half a year later the version you read is no longer the version you evaluated. Pi's freeze works in reverse: the kernel deliberately refuses requests like "add one more tool" or "add one more mode," steering feature demands to the shell (skills, extensions, the coding-agent package). **The kernel is small not because little was written but because much was refused.** The README's "won't-do list" is the public record of those refusals — it makes the kernel you read at evaluation time and the kernel that runs in production most likely the same one.

The same-process extension trade has two sides to tally. The benefit is zero glue: extensions call kernel types directly, no cross-process protocol needed. The drawback is zero isolation: one extension's infinite loop, one thrown exception, kills the main loop directly. So Pi's applicability preconditions must include "extension code reviewed, versions pinned" — it assumes you know everything that enters the process.

### 30.4.3 Session Tree and Model Swapping: State Survives Without the Window

Pi supports "swapping models mid-task" with a session tree plus cross-provider context rewriting: state lives in the tree, not in some model's context window.

- **Session tree:** branch storage in JSONL, fork / resume capable; swapping branches instead of deleting history — state decoupled from the window.
- **Cross-provider rewriting:** unified message representation, tool results rewritten per target model — swapping models does not replay history, controlling cost and avoiding lock-in.
- **Short prompt:** a system prompt under 1,000 tokens leaves no room for long rule books; it relies on model self-discipline plus skills loaded on demand.

The short prompt is a stance worth reviewing separately. The mainstream approach piles rules into the system prompt: output formats, safety clauses, tool usage guidelines — thousands of tokens at a stroke. Pi does the opposite: rules are delegated to two places — to the model itself (trusting modern models' default grasp of general coding conventions) and to skills (scenarios needing specific conventions become on-demand capability packages). The benefit: low fixed overhead, and rules never compete with the task for the window. The risk: behavioral consistency depends on model self-discipline, and the same short prompt varies more across models.

**The short prompt suits the positioning of "transparent kernel, behavior predictably evolving with the model"; long rule books suit the positioning of "behavior must stay stable across models."** For scenarios like FinBot that need stable output, the latter fits better.

Echoing Section 31.3: the session tree is one of the four "keep the context alive" strategies, at the cost of **no compaction** — the older the history, the more retrieval and branch management matter.

The mechanism of "swapping models without losing state" deserves dissection. A task's state usually lives in two places: the conversation history in the window, and the session files on disk. When swapping models, the former is voided (different models' contexts cannot be transplanted directly); the latter remains. Pi's cross-provider rewriting takes the on-disk unified message representation and rewrites the tool results and system prompt in the target model's format — history not replayed (saves cost), state not recomputed (saves time). **Moving state from the "window" into the "tree" is, in essence, answering the decision point at row 5 of Chapter 29: what carrier for state and recovery.** Choose the right carrier and model swapping, backtracking, and forking are all file operations; choose wrong (state only in the window) and swapping models equals re-running.

The cost of no compaction is recorded honestly too: the longer the session, the denser the branches, and finding "the conclusion from the last half-finished run" relies on retrieval rather than paging. Pi leaves this problem to the user — it has no built-in retrieval view, a shortcoming in audit-required scenarios and a freedom in exploratory ones.

### 30.4.4 The Unguarded Boundary: "No Sandbox" Is Not a Hole, It Is a Contract

Pi hands isolation to containers and the deployment environment: the process is the permission. This policy is written in the README; the user must add the isolation layer themselves.

| Boundary type | Pi's choice | Who fills the gap | Applicability precondition |
|---|---|---|---|
| Command execution | runs directly, no static rules | container / CI environment | one container per run, disposable |
| File writes | write / edit without approval | read-only mounts / workspace snapshots | artifacts rebuildable at any time |
| Network | unrestricted | network policy / firewall | offline or allowlisted egress |
| Extensions | same-process TS, can change the kernel | code review + pinned versions | small teams, trusted code |

**"Unguarded" holds only after the deployment layer completes the isolation**; copying this policy into a resident environment without containers is an incident.

Test whether the contract is self-consistent with one scenario. A code review task runs in CI: the container is spun up per task and destroyed after the run, file writes are confined to the mounted workspace, and the network opens only the package registry egress — of the four boundaries, three are filled by the deployment layer and the remaining "extensions changing the kernel" is handled by pinning dependencies at image build time. The chain holds, and Pi's minimalism is the optimal solution in this scenario: lowest startup overhead, thriftiest prompts, transparent kernel.

Put the same Pi into a developer's resident terminal — the container is gone, the mounts are gone, the network is wide open — and "unguarded" turns from policy into exposed surface. **Same set of defaults, changed preconditions, changed conclusion.** This is the sharpest case for Chapter 29's criterion, "the preconditions it assumes — does my deployment environment satisfy them?"

### 30.4.5 Migration Conclusions

- **Worth copying: a kernel readable as a whole.** The main loop frozen in one file, the system prompt compressed under 1,000 tokens, extensions and shell separated — these three turn "changing the kernel" into an affordable decision.
- **Do not copy blindly: cutting away the governance surface.** Without audit, approval, or isolation, it fits only disposable one-container-per-run environments. Before organization-wide rollout, the five surfaces from Section 30.3 must be restored first.

**One sentence to remember: only by making "not doing" a policy can the kernel stay small enough to read as a whole.** The precondition is your willingness to supply isolation and governance together at the deployment layer.

## 30.5 DeepSeek Harness: Side Effects Are Revocable

The judgment first: the kernel retains only three things — mount, unmount, dependencies; all nine capability surfaces are plugins, and every "registration" is a revocable side effect — the cleanest kernel boundary in this part. DeepSeek Harness (deepseek-ai/deepseek-harness, MIT · TypeScript, Cordis kernel, Grade A evidence).

### 30.5.1 The Phenomenon: Why Hook Callbacks Are Not Enough

Most plugin systems extend capability with a chain of hook callbacks. The problem: after a callback registers, there is no symmetric "unregister" semantics — on plugin unload, state lingers, event listeners leak, and capabilities hang half-open.

Take it apart: **registration is a side effect** — adding a tool, attaching a listener, changing a prompt segment all mutate process state; **revocation has no symmetric operation** — the hook list only grows, and after a plugin is turned off its old listeners remain. DSH's answer: register each registration as a revocable side effect and, on unload, execute the reverse of what was recorded.

**"Unload as rollback" is stronger than "a chain of hook callbacks"** because it solves the symmetry of the plugin system: where there is a mount there is an unmount.

Break the rollback down to operation granularity: at mount, a plugin does three things — registers a tool, attaches an event listener, adds a segment of instructions to the prompt. At unmount, it executes the recorded reverse: unregister the tool, detach the listener, remove the prompt segment. Each of the three steps has a corresponding inverse, and kernel state returns to how it was before the plugin was installed. In an ordinary hook system, the third step usually does not exist at all — the prompt segment was concatenated into the system string, and after unloading the plugin nobody remembers to extract it, so the "turned-off plugin" keeps quietly influencing model behavior. Such residue is the hardest to diagnose, because it leaves no error logs, only behavioral drift.

Dependency ordering is the other half of the kernel's duty. Plugins depend on each other (tool plugins depend on model plugins; sandbox plugins depend on the filesystem view); the kernel arranges mount order by dependency order and unloads in reverse. **The kernel implements no capabilities; it implements only "the ordering among capabilities"** — which lets it write none of the nine capability surfaces yet guarantee that mounting and unmounting never fall out of order under any combination.

### 30.5.2 Nine Capability Surfaces: Capabilities Live in Plugins; the Kernel Only Mounts

Every capability surface attached to ctx is provided by a plugin; the kernel implements no concrete capability, only lifecycle and dependency order:

| Capability surface | Contents |
|---|---|
| ctx.llm / ctx.tools | model and tools, the two most basic surfaces; all others depend on them |
| ctx.shell / ctx.terminals | command execution and terminals, isolating "running things" into replaceable backends |
| ctx.commands / ctx.jobs | command registration and background jobs |
| ctx.fs | filesystem view, swappable for virtual / sandboxed implementations |
| ctx.sandbox | the isolation backend itself is a plugin, not hard-coded in the kernel |
| ctx.events / telemetry | events and observability, consumed by the ledger and Trajectory |

**"Even the sandbox is a plugin" means the security boundary is replaceable** — maximum flexibility, and also a demand that the platform owner answer for plugin provenance (the first misalignment in Section 29.3.3).

### 30.5.3 Three Event Domains and One Ledger

Splitting "durable facts," "in-flight work," and "capability surfaces" into three domains lets the ledger store only what should be stored and Trajectory replay only what can be replayed:

```text
# Domain 1 · session/event — durable facts
session.started / tool.called / file.changed
# Domain 2 · agent/* — in-flight work (not written to the ledger)
agent.thinking / agent.plan / agent.step
# Domain 3 · capability — capability surfaces
fs/* / tools/* / telemetry/*
# Ledger: append-only session log
# Trajectory: look back by source; never stuff history back into the window
```

Three conclusions: only durable facts enter the ledger, and in-flight thinking does not, avoiding writing noise into audit records; capability-surface events are subscribable — an external system can listen only to `fs/*` for change audits without parsing the whole session; retrieval replaces stuffing back into the window — Trajectory's look-back by source is what makes the "append-only ledger" strategy viable (Section 31.3).

The way the three domains are drawn is itself a design demonstration. Domain 1 records "what happened" (tools called, files changed) — raw material for audit and replay. Domain 2 records "what is being thought" (thinking, plans, steps) — it has debugging value but no audit value, so it stays out of the ledger. Domain 3 records "changes to capability surfaces," for external systems to subscribe to on demand. **The criterion for event classification is not "who emitted it" but "who will consume this record"** — what enters the ledger must be what will later be audited or replayed; everything else stays in memory. The logs of most systems are unreadable precisely because these three message classes are mixed into one stream.

### 30.5.4 Four Modes: Configuration Composition Instead of Code Forks

The differences among Standard / Code(PTC) / Minimal / Creator come not from if-else but from three stacked configuration layers, profile → bundle → patch:

| Mode | Tool surface | Typical use | Configuration layer |
|---|---|---|---|
| Standard | full capability surfaces | general coding | profile=standard |
| Code (PTC) | code-specialized | heavy repo refactoring / long tasks | bundle=code |
| Minimal | shell + str_replace_editor | minimal / demo / low cost | bundle=minimal |
| Creator | composable | second-stage configuration by platform owners | custom patches stacked on top |

**"Configuration composition" is an order of magnitude cheaper than "code forks"** — adding a run mode takes one patch, not a new release branch.

The stacking order is the key to understanding this mechanism: profile sets the general direction (a general coding machine or a minimal one); bundle selects a set of preset capability packages (code specialization is a set of tool surfaces aimed at repo refactoring); patch makes final adjustments (a platform owner swapping a backend or adding an internal tool). Each layer may override parts of the layer above, but none can change the kernel. Compare with the three-tier defaults of Section 29.1.1: profile approximates product defaults, bundle approximates organizational defaults, patch approximates session defaults — **the point of layered configuration is that each layer changes only what it has the authority to change**.

The Minimal mode's tool surface (shell + str_replace_editor) is worth noting: it converges with Pi's four-tool philosophy by an entirely different route — Pi cuts the kernel, DSH trims the configuration. The difference between the paths is maintenance cost: Pi's minimalism must be sustained by constantly refusing new features; DSH's minimalism disappears with one bundle swap. Neither is absolutely better, but a team choosing between them must recognize which one it actually wants.

The Creator mode exposes this mechanism's real boundary: it opens configuration power to platform owners for second-stage assembly, meaning platform owners must answer for "the assembled combination" — a patch swapping ctx.sandbox for an empty implementation will not trip any ledger alarm. **Configuration composition converts the risk of code forks into the risk of configuration review**: forks are backstopped by code review; compositions must be backstopped by configuration review, and the latter is more easily skipped as "just tweaking some config."

### 30.5.5 Startup and the Ledger

One command starts a replayable session (Grade A evidence, README, snapshot 2026-11-11; for versions and ports defer to the repo's current docs):

```bash
# requires node >= 22.19; starts the web UI
npx @deepseek-ai/dsh web
# → http://127.0.0.1:3080
# configuration layers: profile → bundle → patch
# session artifacts: append-only session log
# Trajectory view: look back by source
```

Trajectory's "look back by source" is the last puzzle piece of the ledger design, and its interaction shape deserves a full explanation. After a long task ends, investigate "who changed this file and why": filter `fs/*` by source to get the event sequence of file changes, each entry jumping back to the tool call and approval records of the moment; to see "how the model decided then," switch to `session/event` and the in-flight records to see the thread of thinking and planning. Both views use the same ledger, differing only in filter dimension. **The value of the audit trail lies not in "stored" but in "queryable by question"** — which demands that domains be split by consumption mode at write time; that is the meaning of the three event domains in Section 30.5.3.

### 30.5.6 Comparison with Claude Code and Pi: Reversibility Is the Watershed

| Harness | Extension mechanism | Revocation semantics | Strong at |
|---|---|---|---|
| Claude Code | hook lifecycle callbacks | no symmetric revoke entry observed during the observation window (Grade B · behavioral observation; no implementation extrapolation) | changing behavior |
| DeepSeek Harness | paired plugin mount / unmount | side effects registered; unload as rollback | reversibility |
| Pi | same-process extensions, directly changing the kernel | constrained by versions and review | controllable and readable |

The three are not better-or-worse; they are three different kernel contracts: can change behavior / can roll back / can be read as a whole. Chapter 32 will place them on the "five tiers of programmability" ladder.

This comparison table has exactly one criterion: **is the extension action reversible?** After a Claude hook registers, revocation depends on manually removing configuration — how cleanly depends on whoever removes it. DSH's mount records the revocation path, and unmount is mechanical execution. Pi changes kernel code directly, so "revocation" means reverting a version. Three kinds of reversibility map to three operational risks: hook systems must compensate for irreversibility with audit; plugin systems guarantee reversibility by mechanism; kernel forks are backstopped by version management. Which one to choose depends on what your team is better at managing — configuration, code, or versions.

![Figure 30-3 Reversibility of DSH mount and unmount](../../figures-en/fig-30-3.svg)

### 30.5.7 Migration Conclusions

- **Worth copying: mount / unmount symmetry.** Everywhere a capability registers, record simultaneously "how to revoke it." This one constraint lets hot-swapping, A/B switching, and failure rollback share a single mechanism.
- **Worth copying: configuration composition instead of code forks.** Converge run-mode differences into profile / bundle / patch, avoiding a maintained branch per customer.

The applicability of the symmetry constraint goes far beyond plugin systems. Any interface with "register" semantics should be asked: where is the corresponding unregister? Does a feature flag's "on" have a symmetric "off" that turns off cleanly? Does a staged rollout's "expand" have a symmetric "reclaim"? Bring mount / unmount home as a general engineering discipline and it will keep paying off in permission grants, scheduled tasks, and data subscriptions — **any action that changes system state should, at registration time, write down how to undo it**.

**One sentence to remember: registration is a side effect; where there is a mount there must be an unmount.** Only revocable extensions deserve to be called a platform.

## 30.6 Five-Way Comparison Summary

Put the five harnesses back onto Chapter 29's coordinate system and read them side by side within the same column:

| Decision point | Codex | Claude Code | WorkBuddy | DSH | Pi |
|---|---|---|---|---|---|
| Permission boundary | OS sandbox (kernel level) | hooks + approval (callback level) | product policy + tool approval | sandbox as a plugin | none, left to the deployment layer |
| Context policy | mainly automatic compaction | compaction + session tree + skills | tiered memory + skills | ledger + Trajectory retrieval | session tree + short prompt |
| Extension mechanism | config + rules + MCP | hooks / skills / subagents | skills / plugins / connectors / experts | plugins are everything | same-process TS |
| Observability | approval and rule verdicts leave a trail | sessions JSONL | audit-log append-only by day | append-only ledger + event domains | most minimal |
| Kernel contract | can block | can change behavior | governable | can roll back | wholly readable |

Three horizontal conclusions:

1. **The five vendors' gaps concentrate in columns 3, 4, and 7** (permissions, context, observability), not in column 1 (tool surface) — the five tool lists look almost identical.
2. **The completeness of the governance surface is negatively correlated with the kernel's openness.** The more open the kernel (Pi, DSH), the more the governance surface depends on the user; the more converged the kernel (WorkBuddy), the more the governance surface is productized. There is no free lunch that is both fully open and fully governed.
3. **Each vendor pushed a set of defaults to self-consistency.** The question at evaluation time is not "what is it missing" but "what does it assume you will supply."

The basis of the first conclusion can be re-verified: the five harnesses' basic tools of the read / write / edit / bash class show no substantive difference in the feature matrix, but "at which layer rejection happens," "how history survives," and "what is left behind when something goes wrong" get five answers belonging to five different species. This again verifies Chapter 29's table-reading method — look at rows 2, 3, and 4 first, then the rest.

The second conclusion deserves another thought. Why is the governance surface "expensive"? Because audit, approval, and tiered memory are all constraints on the main loop: the more constraints, the harder for the model to roam free, and the more decisions the product must make for the user. Opening the kernel equals handing those decisions back to the user — this is the structural reason freedom and governance trade off, not a question of any vendor's engineering capability. **Stay skeptical of "open and easy to govern" marketing at selection time: the two usually cannot both score full marks.**

Operationally, the third becomes an "assumptions list": Pi assumes you have containers and network policy; DSH assumes you review plugin provenance; Claude Code assumes a trusted host environment; WorkBuddy assumes you accept the product's built-in policy; Codex assumes you are willing to maintain platform-level sandbox configuration. Check the assumptions list against your environment item by item, and you have the shortest selection conclusion.

A final reminder on this table's limits of use: it is a mechanism comparison under the 2026-11-11 snapshot, not a selection conclusion. Chapter 33 will overlay scenario dimensions on this table (personal productivity, enterprise governance, unattended CI, etc.), and Chapter 34 will add OpenCode for a six-way comparison. **This chapter answers "why they look the way they do"; selection questions go to the chapters that follow.**

## Chapter Summary

- Codex splits permissions into three independent gates — approval, static rules, OS sandbox; what full-auto skips is the asking, not the sandbox.
- Claude Code achieves "changing behavior without changing the kernel" via six hook events and a fixed verdict order; hooks intercept inside the host — leaving evidence is not the same as blocking.
- WorkBuddy proves closed source can be forensically examined: five governance surfaces on disk plus append-only audit split by day; Pi proves minimalism can be self-consistent: four tools + a thousand-token prompt + isolation left to the deployment layer; DSH proves extensions can be reversible: where there is a mount there is an unmount.
- **One sentence to remember**: the five harnesses are five kernel contracts; before copying, decide which one you want.

## FinBot in Practice

FinBot's investigation assistant needs an extension capability, "write verification scripts": the model can write a read-only Python script to verify transaction data. Each of the five harnesses' mechanisms yields one directly actionable insight; the team ultimately adopted three of them:

```yaml
# finbot/extension-policy.yaml — extension capability governance (snapshot 2026-11-11)
adopted:
  from: codex
  rule: "Script execution uses the two tiers of allowlist + always-sandbox; no homegrown rule engine"
  detail: "python sandbox_check.py prefix allow; everything else enters the sandbox, writable_roots keeps only /tmp"
  from: claude-code
  rule: "Lifecycle event table: PreToolUse validates the path before script execution; PostToolUse sanitizes after return"
  detail: "Denials do not degrade silently — explicit failure, written to audit-log"
  from: dsh
  rule: "Paired extension registration: register_check() must also register unregister_check()"
  detail: "On plugin teardown, execute the recorded reverse; capabilities must not hang half-open"
rejected:
  from: pi
  rule: "Four-tool minimal surface"
  reason: "Audit requires 'was it read' to be decidable; the bash fallback cannot provide that"
```

**Before/after**: in the first month after rollout, script-type calls numbered 412, of which the sandbox blocked 17 (all attempts to write outside the workspace); every block produced an explicit failure and an audit record. One plugin teardown, thanks to symmetric mount / unmount registration, left no residual listeners. Previously, the old version had an incident where a script's silent failure was treated as "no anomalies found" — by contrast, "make failure visible," the governance surface conclusion borrowed from WorkBuddy, was the highest-yield of the three constraints.

One methodological takeaway from this evaluation is also worth recording: not one of the five harnesses' mechanisms was imported wholesale; what was adopted were three boundary principles. This is exactly how to read Part 5 — **do not pick one harness and copy the whole family; copy from each the segment of defaults already pushed to self-consistency**. After the three principles landed, FinBot's extension governance went from "discussing it from scratch every time" to three YAML rules, and review time dropped from hours to minutes.

## Further Reading

- Eight decision points and the boundary-strength spectrum: Chapter 29, "The Eight Decision Points Coordinate System"
- Cross-cut comparisons within the same column (edit primitives / boundary models / context policy): Chapter 31, "Three Cross-Cuts: Tool Surface, Permissions, Context"
- The attack-surface view of security and the three sandbox tiers: Chapter 15, "Security, Compliance, and Human-in-the-Loop"
- Tool tiering and the action space: Chapter 5, "Pillar Two: Tool Engineering"
- The five tiers of extension points and the minimal kernel: Chapter 32, "Extension Points and the Self-Built Kernel"
