<!-- translated from manuscript/p5-anatomy/31-横切三刀.md on 2026-11-20 -->
# Chapter 31 Three Cross-Cuts: Tool Surface, Permissions, Context

> **How to read this chapter**: Chapter 30 looked at the five harnesses vertically; this chapter makes three horizontal cuts — different answers on the same column placed side by side: how editing primitives set tokens and rollback, at which layer a rejection must land to actually block, and which strategies keep context alive. When you finish, you should walk away with three side-by-side conclusions you can copy straight into the review sheet for your own harness.
> **Original lectures**: Part 4-07 ~ 4-09 (tool-surface cross-cut / permission cross-cut / context cross-cut)
> **Core takeaway**: **The difference is not what the tools are called, what the permissions are called, or what the policies are called — it is whether failures can be located, which layer the rejection lands on, and whether the audit trail and retrieval come as a matched pair.**

Chapter-wide baseline snapshot 2026-11-11; the evidence blends Grade A (open-source code and tool claims) with Grade B (reproducible closed-source behavior), annotated case by case.

## 31.1 Tool Surface Cross-Cut: The Same read / edit / bash

**Judgment first: put the five vendors' tool lists side by side and you get five nearly identical tables; the real fork is the granularity of the editing primitive — it decides token cost, failure rate, and rollback difficulty all at once.**

All five can read files, modify files, and run commands. read / edit / bash is only the surface naming; the same name does not mean the same behavior: the same "change one line" produces completely different failure semantics and retry costs across the three schools. This section is the first of the three cuts, and the deepest — Chapter 29 said the editing primitive is the root of the eight decision points; this section gives the full argument.

The three schools are divided not by product but by primitive semantics: **structured patch** (a diff with contextual anchoring), **unique-string replacement** (requires the old value to be unique within the target), and **full-file rewrite** (resend the entire file), plus a crossover player — **delegate to the shell** (modify files with commands like sed / echo; the weakest semantics). One harness can offer several primitives at once (Pi offers write as well as edit; Codex offers apply_patch as well as shell), so the real choice is "which path is the default," not "which paths are available."

"Which path is the default" matters because the model takes the path of least resistance: whichever primitive appears first in the tool list, whichever fails less, that is the one it uses. On a harness whose default is full-file rewrite, even when fine-grained primitives are offered, the overwhelming majority of edits still go through rewrite — after all, "no need to read the file first" is easier for the model. **Choosing the default path is signing a behavioral contract**; that is why Chapter 29 lists it as the root decision: you can change the default afterward, but every edit made before the change has already run through the old default.

### 31.1.1 The Three Schools of Editing Primitives

The same "change one line" has a completely different fate in each school:

| School | Representative | Failure semantics | Token cost | Rollback difficulty |
|---|---|---|---|---|
| Structured patch | Codex `apply_patch` | Diagnosable: fails when context does not match | Medium (longer descriptions) | Low: precisely invert the diff |
| Unique-string replacement | Claude Code `Edit` / `str_replace` | Ambiguity raises an error, forcing the model to read first | Medium (more file reads) | Medium: the old value must be recorded |
| Full-file rewrite | Pi `write` | Almost never fails, but errors hide in the content | High: the whole file enters context | High: only whole-file restore |
| Delegate to shell | Pi `bash` / various exec | Depends on command exit codes; weak semantics | Low (saves tool descriptions) | High: requires an external snapshot |

![Figure 31-1 Comparing the three schools of editing primitives](../../figures-en/fig-31-1.svg)

Apply the three primitives to the same piece of code and the difference is visible at a glance:

```text
The same rename, written three ways:

① Structured patch (carries its own location info)
   *** Update File: src/api.ts
   @@ function fetchUser() {
   -  return call('/user')
   +  return call('/v2/user')

② Unique-string replacement (requires old to be unique within the file)
   old: "return call('/user')"
   new: "return call('/v2/user')"

③ Full-file rewrite (resend the entire file)
   <the entire content of src/api.ts>
```

Three conclusions (Grade A evidence plus Grade B behavioral observation):

- **The patch carries its own location info.** When it fails you know "which line's context did not match," so you can retry automatically or narrow the scope and try again. A diagnosable failure is the precondition for automatic retry.
- **Unique-string replacement turns "reading" into a precondition for "editing."** Ambiguity raises an error — trading failure rate for correctness: to land an edit, the model must first read the file and confirm that string is unique. The price is more file reads.
- **Full-file rewrite has no failure signal.** The model may quietly break something elsewhere — the file writes successfully, and the damage succeeds with it. Rollback can only restore the whole file, the coarsest granularity.

Walk through one real retry flow and the value of diagnosability becomes concrete. The model edits `src/api.ts` with a patch and gets back "context mismatch: the function signature near line 42 does not match expectations." That error message contains three things: which file, which span of context, and the gap between expectation and reality. The model's next step is determined: re-read that span, fix the patch, try again. The whole retry loop needs no human intervention and no extra state.

Swap the same edit to a full-file rewrite and the task returns "success." Three hours later CI breaks: another call to `/user` in the same file was not updated in sync. Looking back at the records, that write returned success; the only clue is a full-file diff against the previous version — and if the harness did not keep the previous version, even that clue is gone. **The difference between the two operations is not "success versus failure" but "at which step the failure appears, and who sees it."**

### 31.1.2 Failure Diagnosability Decides Everything

The root of the differences among the three schools is one property: **how much information is available for diagnosis at failure time**.

| Diagnostic question | Structured patch | Unique-string replacement | Full-file rewrite | shell |
|---|---|---|---|---|
| Do you know where it went wrong on failure? | Yes: which span of context did not match | Yes: string not unique or not found | No | Only an exit code |
| Can it retry automatically? | Yes: narrow the scope and retry | Yes: read first, then edit | No: nothing to locate on | Hard: weak semantics |
| Rollback granularity | A single diff | A single replacement | The whole file | Requires an external snapshot |
| Can the error be masked? | No | No | **Yes: success is the mask** | Possibly |

The "can the error be masked" row deserves the hardest stare. Full-file rewrite always succeeds at the protocol layer — the file got written — errors exist only in the content. That means: automatic retries based on tool return values, eval regressions based on failure rates, and alerts based on error logs all stop working on this school of primitive. **Choosing an editing primitive is not choosing a tool; it is choosing a failure-detection mechanism.**

Each school has its own turf; there is no global optimum. Structured patch suits coding tasks with "high edit density and a need for automatic retry"; unique-string replacement suits fine-grained tasks with "few, precise edits where forcing a read first is desired"; full-file rewrite suits "short files, new files, template-generated output" — for generating a 30-line config file, a full rewrite is actually the cheapest; shell editing suits "bulk mechanical transformations" (global replace, formatting) — those operations are more reliable in deterministic commands than in the model. Mixed use is the norm; what you must manage is the **default path**: which path the overwhelming majority of edits take determines the observability profile of the whole.

One level deeper: failure diagnosability also decides the loop's **convergence speed**. A diagnosable failure turns "edit until correct" into a search process with feedback: every failure shrinks the search space. A non-diagnosable failure degrades the search into blind replay: run the same strategy again and hope for a different outcome. In the loop termination conditions of Chapter 3, "convergence" depends on the quality of the feedback signal — **the editing primitive determines that signal's quality, which is why Chapter 29 calls it the root decision.**

### 31.1.3 Should grep Be Built In or Delegated to the Shell

Pi does not build in grep; Codex and Claude Code ship built-in retrieval tools. This is not "who has more features" — it is two orientations toward auditability:

| Orientation | Advantage | Cost |
|---|---|---|
| Delegate to shell | Cheapest tool descriptions; the model assembles commands itself | The log has only one command line; hard to tell "whether anything was read" |
| Built-in retrieval | Structured parameters and returns; hit counts and paths are enumerable | Tool descriptions permanently consume budget |
| Hybrid | Common retrieval built in, the long tail delegated to bash | Decided by call frequency; requires a whitelist |

The criterion fits in one sentence: **any read operation that must enter the audit chain gets built in; one-off exploration goes to the shell.** FinBot's transaction queries must enter the audit chain, so `query_transactions` has to be a structured tool; a quick peek at some file's encoding can go through the shell.

Expand that criterion into a small checklist and ask each item when deciding what to build in:

| Check item | If the answer is "yes" |
|---|---|
| Will the hits from this read operation be cited in conclusions? | Build in: structured returns are traceable to their source |
| Do you need to account for "what was read and how many times"? | Build in: hit counts and paths are enumerable |
| Do you need rate limiting or billing? | Build in: call sites are explicit, easy to attach quotas |
| It is one-off exploration and the conclusion will not cite it | Delegate to shell: saves tool descriptions |

Only when all four answers are "no" does it fall to the shell. The flip side of this table matters just as much: **not every tool deserves to be built in**. Built-in carries a maintenance fee — parameter schemas, failure semantics, and return formats all have to evolve with the business; build in the long-tail operations and the maintenance fee eats the description tax you saved. The hybrid school (common ones built in, long tail to the shell) is the practical choice for most products precisely because this ledger balances.

The hybrid school has one extra duty: **the boundary between the two sides must be written into a whitelist, not left to model discipline**. If "common retrieval is built in" is merely a convention, the model will naturally fall back to assembling shell commands whenever the retrieval tool is not at hand — an operation that should be structured on the audit chain degenerates into one command line. The workable move is to give the shell a restricted view (exposing only exploration-type commands) and move audit-sensitive read operations out of the shell's reach. Only when the boundary lives in configuration does the hybrid school hold.

### 31.1.4 How to Account for the Context Tax

The tool surface is where cost enters. Tool descriptions, parameter schemas, and return examples are all resident overhead: they produce no output, yet every round they are billed again:

| Item | Grows with | Magnitude (illustrative) | Can it be amortized? |
|---|---|---|---|
| Tool descriptions | Tool count × description length | 4 tools ≈ several hundred tokens; 20 tools can reach thousands | Progressive loading |
| Reading files | File length | Full-file rewrite puts roughly the whole file into context | Structured patch |
| Failure retries | Primitive granularity | Non-diagnosable failure → redo the whole span | Diagnosable semantics |
| Feeding results back | Tool return length | Full stdout stuffed straight back | Summarization / truncation |

Magnitudes are teaching illustrations, not measured commitments (baseline 2026-11-11). Three conclusions to take away: prefer primitives whose "failures are diagnosable"; build in read operations that need auditing; size the tool list by call frequency, not by a capability wishlist.

The "failure retries" row in the table deserves expansion. Retry cost is not just the tokens of that one failure — a non-diagnosable failure means the only retry strategy is "redo the whole span," so every failure is billed at full-span price. A diagnosable failure allows "partial redo": a patch retry resends only that diff; a read retry re-reads only that span. **The gap in retry cost is not a function of failure rate; it is a function of failure granularity.** That is why the table gives it its own row instead of folding it into tool descriptions.

One more word on the "progressive loading" column, because it is the most overrated amortization trick. Progressive loading amortizes only the "tool descriptions" item, by keeping descriptions resident and loading details on demand — it does nothing for reading files, failure retries, or feeding results back. Even with progressive loading across the board, a 20-tool system still pays "the whole file enters context" whenever a full-file rewrite happens. **Amortization targets resident overhead only; one-off overhead is controlled by primitives and return formats** — these are two separate ledgers; do not merge them.

**One red line: never fix the tool list before fixing the editing primitive.** Get the order backwards and every tool you add later forces a fresh calculation of tokens and rollback.

### 31.1.5 Anti-Pattern: Choosing a Primitive by Failure Rate

Some people pick a primitive by "which school has the lower failure rate" — that measures the wrong thing. Full-file rewrite's "failure rate" is near zero precisely because it moves all errors into the content, out of sight. The right metrics are the **failure diagnosability rate** (what fraction of failures can be located) and the **error masking rate** (what fraction of successes are actually wrong). On both metrics, the three schools rank exactly opposite to their failure-rate ranking.

One more hidden mismatch deserves naming: choosing a primitive by model capability. The claim usually goes "a strong enough model can handle full-file rewrite." Stronger models change the probability of "breaking something elsewhere" inside the error masking rate; they do not change the masking mechanism itself — without a failure signal, evaluation and monitoring are permanently missing a piece. A gap at the mechanism level cannot be patched by capability upgrades.

## 31.2 Permission Cross-Cut: Five Boundary Models

**Judgment first: "we have permission control" carries zero information. Ask instead: is the block in kernel space or inside the app? Can changed code bypass it? Does it leave evidence?** Where the rejection lives decides whether it can be bypassed, audited, and reused.

The five models are not five product features; they are the five possible landing spots for the act of rejection. The same "deleting files is not allowed" can live in a kernel sandbox profile, in a host callback, in a plugin's deny method, in a product settings toggle — or be written nowhere at all, left to the deployment environment. The landing spot determines every downstream property: bypass cost, audit shape, reuse method. This section lines up the five landing spots on one screen and gives each one's failure modes and scope of fit.

### 31.2.1 The Five Boundary Models

| Tier | Representative | Where it lands | Can it be bypassed? | Auditable | Fits |
|---|---|---|---|---|---|
| Kernel level | Codex OS sandbox (Seatbelt / Landlock / seccomp) | Kernel space | Hard: unless you escape the sandbox | Medium | CI / strong isolation |
| Callback level | Claude Code hooks + canUseTool | Inside the host process | Edit the host code and it is done | High | Programmable / enterprise takeover |
| Plugin level | DeepSeek Harness sandbox backend plugin | Plugin process | Swap the plugin and it is done | Medium | Platform / replaceable |
| Product policy level | WorkBuddy settings.sandbox + tool approval | Product implementation | Depends on the implementation | High (audit logs) | Organization-level governance |
| None | Pi: process-as-permission | — | Unguarded by design | Low | One container per run |

Evidence grades: Codex / DSH / Pi are Grade A; Claude is Grade A plus official docs; WorkBuddy is Grade B behavioral observation.

Read this table starting from the "where it lands" column — it determines every other property in the row. Kernel space means the judge and the judged do not share a process; nothing at the application layer can touch it. Inside the host process means judge and judged are neighbors, and neighbors have no strong boundary between them. Plugin level sits between the two; boundary strength depends on whether the plugin mechanism has process isolation. Product policy level cannot be generalized — it depends on implementation details, which is exactly why Grade B evidence can only "report what was observed." **"Where it lands" is the only property of the five models that does not shift frequently across versions**; every other column can move as implementations evolve.

Write "reject rm -rf" once at each of the five tiers and see what it leaves behind and who can alter it:

```text
① Kernel    Codex       sandbox profile: deny file-write* (outside the writable roots)
② Callback  Claude      PreToolUse returns permissionDecision: 'deny'
③ Plugin    DSH         ctx.sandbox.backend.deny('rm -rf')
④ Policy    WorkBuddy   settings.sandbox + mcp-approvals.json
⑤ None      Pi          executes directly; isolation is the container's job
```

Three conclusions (illustrative configs; for syntax, defer to each product's current documentation):

- **The closer to the kernel, the more it "can actually block"; the closer to the application, the more it "leaves evidence" — the two are not substitutes but a division of labor between security and compliance.** Security = can block (Chapter 15); compliance = evidence that stays; approvals, hooks, and audit logs are the landing spots on that side.
- **Making the sandbox a plugin is double-edged.** Replaceable means portable — and it means one wrong plugin swap loses the whole game; the platform owner answers for plugin provenance.
- **"None" is not a zero.** As long as the deployment layer gives every run its own container and artifacts are rebuildable, it is self-consistent; copying it into a resident environment is the disaster.

The "auditable" column needs a reading note. Kernel level is marked "medium" not because it keeps no audit trail, but because what it keeps is the "outcome" (the write was denied by the kernel), not the "intent" (who wanted this command to run, who clicked approve on the approval chain). Callback level and product policy level capture intent naturally — every deny is a record with context. **Auditing needs exactly the intent layer**, which is why the compliance landing spot sits on the application side, not the kernel side. Conversely, anything at the intent layer can be altered by the application layer itself, so it cannot prevent tampering; only disk disciplines like "append-only" shore that up — each layer guards one span, and neither gets to overclaim.

The "can it be bypassed" column also has a universal test: **ask "what would you have to change to nullify this boundary?"** If the answer is "the kernel," it blocks; if the answer is "one line of config," there is no boundary — unless audit alerting is there to catch it. That is more direct than any security pitch.

![Figure 31-2 The spectrum of five boundary models: what blocks versus what leaves evidence](../../figures-en/fig-31-2.svg)

### 31.2.2 Rejection Granularity: Command / Path / Capability

One rejection can come in three granularities, with different false-positive rates and bypass difficulty:

| Granularity | Judged by | Strength | Weakness | Fits |
|---|---|---|---|---|
| Command level | Command name + argument shape | Easy to write, readable | Aliases / pipes / variables slip through easily | The first coarse filter |
| Path level | Writable roots / read-only mounts | Command-independent; cannot be routed around | Requires enumerating directories up front | CI / workspaces |
| Capability level | Network / process spawning / writes | Stable semantics, hardest to bypass | Requires kernel or backend support | Strong isolation |

**Combination recommendation: capability level as the foundation (kernel), path level to narrow the range, command level only for experience polish (the fast path).** Never give command level a security job — Codex's three-layer defense is the model for this combination: command-level static rules split fast and slow paths, path-level writable_roots controls scope, capability-level OS sandbox holds the final boundary. The coarser the granularity, the easier to write and the easier to over-block; the finer, the more precise and the harder to maintain. Three layers each guard a stretch, so maintenance cost is shared out.

The failure modes of the three granularities differ; learn each one. Command level loses to mutation: aliases, pipes, and variable expansion can all produce "a command name you have never seen"; whitelist-style judgment mitigates this (a miss degrades), blacklist-style always leaks. Path level loses to omission: any path not listed in read-only mounts is writable by default — so path level demands the discipline of "enumerate everything up front," and for directories you cannot fully enumerate, deny by default. Capability level loses to missing backends: "no process spawning" is empty words unless the kernel supports it. **The maintenance focus of the three granularities is respectively: the rule set, the directory inventory, and kernel capabilities.** When choosing, first ask which of the three you can maintain long term.

### 31.2.3 Approval Cache Keys: Never Let One Approval Amplify into Permanent Allow

Approval caching (like Codex's ApprovalStore) solves the "asking every time" experience problem; the risk lives entirely in the cache key design:

| Cache key | Effect | Risk | Advice |
|---|---|---|---|
| Session ID only | Ask once, allow for the whole session | Extreme: all similar dangerous commands get allowed | Forbid |
| Session + command name | Similar commands stop being asked about | High: argument changes are ignored | Read-only commands only |
| Session + command shape | Different arguments still prompt | Medium: shape normalization must be done well | Recommended |
| Add TTL / count | Re-prompt after expiry or overage | Low | Stack in enterprise settings |

"Command shape" means the normalized command structure: command name plus argument pattern (which positions are paths, which are flags), with concrete values normalized away. `rm /tmp/a.log` and `rm /tmp/b.log` have the same shape and different values — a shape-level cache prompts again, while a command-name cache just allows. **The cache key must include the action shape and carry an expiry; otherwise "ask once" equals "never ask again."** This key design is the same class of problem as semantic cache key design in Chapter 12: key granularity allocates hit rate and risk.

Why is "session ID only" a "forbid" and not merely a downgrade? Say its semantics out loud and it is clear: the first approval in a session authorizes **that specific action**; the session ID key expands it to **every action in the session**. The entire value of approval is "a human signs off on a specific thing"; widen the key granularity one notch and approval turns from a gate into a rubber stamp — starting right after the first approval, with the human oblivious the whole way. Adding TTL and count caps in enterprise settings at least makes the rubber stamp expire.

One reproducible incident path plays the risk out. Task: "clean up this project's temp files." The model first requests `rm ./tmp/cache.bin`; the human confirms; the cache key is the session ID. The model then keeps "cleaning": `rm ./config/local.yaml` (it judged it a temp config) is allowed too — same session, same command name. Two hours later someone discovers the test environment's local config is gone. Every link in that chain was "compliant": the first time it did ask, the human did approve, the log did record it. The hole is only in the key's granularity. Switch to "session + command shape" and the second rm in the same session prompts again — one extra interruption, in exchange for independent confirmation of every deletion in "cleanup"-type tasks.

### 31.2.4 Deny by Default + Whitelist: Write Policy as Configuration, Not Process

```yaml
# policy/permission.yaml · illustrative (not the real syntax of any product)
default: deny
allow:
  - read:  ["**/*.ts", "**/*.md"]
  - edit:  ["src/**"]
  - exec:  ["git status", "npm test"]
sandbox:
  network: ["registry.npmjs.org"]
  writable_roots: ["$WORKSPACE"]
approval_cache:
  key: "session + command_shape"
  ttl: 300
```

Read the illustrative config segment by segment; each segment answers one granularity from Section 31.2.2: exec in allow runs at command level (for the fast path), writable_roots in sandbox runs at path level (narrowing scope), and sandbox itself provides the capability-level backstop. Three granularities each hold their place in one file — exactly the on-disk form of the combination recommendation in Section 31.2.2. The two key-design lines in approval_cache are the conclusion of Section 31.2.3. **A good policy file should be the sediment of all the preceding criteria, not entries improvised on the spot.**

The point is not the specific key names but the form: **policy is data that can be versioned, reviewed, and fed into CI — not a process memo saying "everyone please be careful."** Criteria: can this policy be diffed, can a script verify it automatically, can CI catch it when it is wrong. If any of the three questions fails, it is not configuration.

"Deny by default" also deserves its own review. default: deny means the whitelist is "the list of what may exist," and everything outside it is blocked — the error direction is "false block" (availability hurt; adding one rule fixes it); default: allow's error direction is "false allow" (a security incident, possibly discovered only after the fact). **The error costs of the two defaults are asymmetric: a false block costs a pause; a false allow may cost data leaving the domain.** In financial settings the asymmetry only steepens.

Ask two questions first in any selection meeting. First: do you need "can block" or "leaves evidence"? CI and production take the former (kernel level); organizational governance takes the latter (callbacks plus audit); if you need both, layer them — do not expect one layer to do everything. Second: **what does a bypass cost?** A boundary that one line of config can bypass is equivalent to no boundary — unless audit and alerting are there to turn it into "leaves evidence."

## 31.3 Context Cross-Cut: Compaction, Trees, Ledgers, On-Demand

**Judgment first: context is the only genuinely scarce resource in a harness. When long tasks collapse, it is usually not that the window was too small — it is that the audit trail and retrieval were never built.**

### 31.3.1 Why Long Tasks Always Collapse

Many people assume the context problem is just "the window is not big enough." The real problems are three, and the window is only one:

- **You cannot afford to lose.** The decision rationale that got compacted cannot be recovered afterward; the audit chain breaks at the summary.
- **You cannot fit it in.** Stuff the full history back into the window and cost and control go out of control together.
- **You cannot find it.** A ledger kept without a retrieval view equals not keeping it — a pile of text nobody can work through.

The three problems wound differently. "Cannot afford to lose" is a compliance problem: risk control demands "every conclusion be replayable to evidence"; a summary is not evidence, and an evidence chain that breaks at the summary is no chain. "Cannot fit in" is a cost and quality problem: feeding everything back dilutes attention, and the model grabs the wrong thread more easily in a long history — the "position is information" effect from Chapter 4 gets amplified in extra-long histories. "Cannot find" is a retrieval problem: the audit trail is effort on the write side; without read-side companions (views, indexes, filter-by-source), the harder you write, the worse the pile grows. **Three problems need three mechanisms — which is exactly why the four strategies exist.**

The four strategies are four trade-offs against those three problems:

| Strategy | Representative | How it survives | Cost | Fits |
|---|---|---|---|---|
| Auto-compaction | Codex / Claude Code | Summarize old turns to free the window | Loses detail, irreversible | Short-to-medium tasks, cost-sensitive |
| Session tree | Pi / Claude Code | JSONL fork / resume; swap branches instead of deleting history | Branch management and retrieval cost | Exploratory, needs backtracking |
| Append-only ledger | DSH / Muse | Full audit trail + Trajectory review by source | Needs a retrieval view to match | Audit / platformization |
| On-demand loading | Skill (several vendors) | Description resident; body loaded when used and discarded after | Trigger timing must be designed | Many capabilities, rarely used |

**Key point: the four strategies stack** — compaction manages the window, the ledger manages audit, skills manage the attention budget, the session tree manages backtracking. They act on different resources and do not exclude each other.

Each strategy answers the scarcity of a different resource; nail down the mapping first. **Window scarcity** (context length is finite and billed per token) is handled by compaction; **time scarcity** (the rationale for decisions happened in the past and must be checkable later) is handled by the ledger; **attention scarcity** (the model's capacity to allocate over prompt content is limited) is handled by on-demand loading; **process scarcity** (exploratory intermediate states may need revisiting) is handled by the session tree. A long task usually has all four scarcities at once, so mature harnesses stack them instead of picking one of four. To judge whether a harness's context design is good, check whether it acknowledges these four scarcities and what mechanism it gives each layer.

The distribution of the four strategies across the five harnesses is worth a second look: Codex and Claude Code lean on compaction, assisted by session trees and skills; WorkBuddy builds layered memory and skills into its governance surface; DSH turns the ledger and Trajectory into an event-domain design; Pi pairs the session tree with a short thousand-token prompt, lowering window pressure at the source. **No vendor fills all four layers — each invests its resources, per its own kernel contract, in the layer it needs most.** Read the distribution map backwards and you get the source of the five vendors' context decision-point defaults.

![Figure 31-3 Illustration of stacking the four context strategies](../../figures-en/fig-31-3.svg)

### 31.3.2 The Irreversibility of Compaction

Auto-compaction saves window, but it is lossy and one-way: once the summary is generated, the detail is gone.

| Combination | Window | Audit trail | Consequence |
|---|---|---|---|
| Compaction only | Least pressure | None | Detail lost irreversibly; the audit chain breaks at the summary |
| Compaction + ledger | Window manages the present | Ledger manages the whole run | When something breaks, replay the original events |
| No compaction + session tree | Everything retained | The tree is the audit trail | History gets harder to manage as it grows; fits exploratory work |

The three combinations map to three real scenarios. Short-to-medium, cost-sensitive tasks (one-off coding, Q&A): compaction only — lost is lost, and a ledger is not worth it for this. Audit scenarios (risk-control investigations, compliance reviews): compaction plus ledger is the floor combination — compaction saves money, the ledger saves your life. Exploratory tasks (architecture research, debugging): no compaction plus session tree — the value of exploration is precisely in the intermediate process, and compaction wipes out "which paths were tried and why they were abandoned," which is the most important input to the next decision. **Before choosing a combination, ask: what does this task lose if the intermediate process is gone.**

**Transferable conclusion: compaction is not a "context strategy"; it is a "window strategy."** Design the window strategy and the audit-trail strategy separately, or you will save your way out of your audit too. One red line: anywhere with audit requirements, compaction must coexist with the ledger.

The ledger side has a matching problem too. DSH's append-only session log, without Trajectory's by-source review, is just a pile of text nobody can work through (Grade A evidence; the event-domain design is in Section 30.5.3). Keeping the ledger is not enough; you need the view — **the retrieval view is half of the ledger**.

The property "append-only = tamper-resistant by construction" also deserves its own note. No extra anti-tampering mechanism is needed — provided the on-disk directory has read-only permissions or WORM storage: once written, the file is never modified; any change shows up as new lines, and every record on the audit chain carries the order in which it happened. Contrast the "updatable log table" — the schema allows UPDATE and DELETE, so tamper resistance depends on the permission system, which is itself managed by the same harness: a self-certifying loop. The choice of on-disk form (append-only file versus updatable table) is one cell of the "state and recovery" decision point in Chapter 29; here it additionally carries compliance duties.

Keeping in-flight process out of the ledger has another easily missed benefit: **ledger readability**. If thinking and interim plans all land in the ledger, one investigation produces thousands of lines, and auditors hunt facts in noise. Keeping only durable facts shrinks the ledger by an order of magnitude, and review efficiency rises with it. The balance point between audit trail and readability is "filter by consumption pattern before writing."

### 31.3.3 Skill Progressive Loading and RAG Are Fundamentally Different Things

| Dimension | Skill progressive loading | RAG retrieval |
|---|---|---|
| Trigger | The model judges "which body should I read" | The retriever recalls by similarity |
| Unit of recall | The whole SKILL.md (structured document) | Sliced chunks |
| Controllability | High: the directory is fixed and enumerable | Medium: depends on slicing and thresholds |
| Resident content | Only the description (one sentence) | Index + retrieval configuration |
| Failure mode | The model fails to realize it should read | Irrelevant chunks get recalled |

The last row deserves its own assessment: the two failure modes call for two different monitoring methods. The skill's failure is "should have read, did not" — it shows up as missing behavior and can only be caught by putting a few "can only be answered with a specific skill" samples in the eval set (echoing Chapter 10's golden set). RAG's failure is "read the wrong thing" — it shows up as content contamination and can be monitored with recall hit rates and human spot checks (the retrieval quality metrics of Chapter 9). **Different failure modes need separately built guardrails**: regression samples of "should have been used, was not" for skills; recall quality metrics for RAG. Fit the wrong guardrail and neither side will ever test positive.

The two complement each other: skills manage "determinate capability documentation," RAG manages "indeterminate knowledge bases." Stuff skill-destined knowledge into RAG and controllability drops; turn RAG-destined knowledge into skills and the directory bloats beyond enumeration. **The criterion is whether the knowledge boundary is determinate**: determinate and enumerable, use a skill; open and continuously growing, use RAG.

One more dimension is routinely confused: **the update mechanism**. A skill's body is a version-controlled file; updates go through review and can be rolled back. A RAG knowledge base goes through an ingestion pipeline; updates are batch operations of slicing, embedding, and indexing, and the rollback granularity is the entire index. Risk-warning content (say, "which phrasings may not appear in risk-control conclusions") must live in a skill — it needs deterministic triggering and precise updates; case libraries and rule libraries go to RAG — they keep growing and tolerate fuzzy recall. In FinBot's tool surface, `search_rules` is RAG while the phrasing standards are a skill — a direct application of this criterion.

### 31.3.4 subagent, Explained Again: It Is a Context Device

A subagent starts with a fresh context and returns exactly one final message — none of the intermediate process enters the main window. Saving tokens is the byproduct; isolation is the point:

```text
Main context ──task delegated──▶ fresh window (the subagent runs independently)
                          │ intermediate process stays in the sub-window
Main context ◀──one message── final conclusion feeds back
```

"Return exactly one final message" protects the main context's cleanliness; it is not parallel computing. Use it as a parallel accelerator and you step on two rakes at once: sharing state between subagents is hard (each has its own independent window), and the main loop loses control of the process (conclusions without evidence). The Chapter 30 analysis of Claude Code shares this root.

One criterion for what to delegate to a subagent: **delegate subtasks whose conclusions are self-checkable** — only when the main loop can verify the subagent's returned conclusion at low cost (run a test, check a field) is it safe to trust a single message; for subtasks with high verification cost (say, qualitative conclusions needing human judgment), delegation must require bringing back evidence, or not happen at all. The "verifiable handoff" principle in Chapter 7's multi-agent chapter states exactly this; the subagent is its minimal implementation on a single machine.

One last word on its relation to the session tree. The subagent's isolation is "spatial" — the subtask opens its own window; the session tree's isolation is "temporal" — different exploration routes of the same task each become a branch. They complement each other: the main loop uses subagents to gather conclusions and the session tree to preserve its own exploration routes. In the four-strategy stack diagram, the subagent usually appears as a companion to the "attention layer," not an independent fifth strategy — its output still has to pass through the window, the ledger, and the tree.

### 31.3.5 A Stackable Default Configuration

Recommended stack: window layer auto-compaction; audit-trail layer an append-only ledger with by-source review; attention layer resident skill descriptions; backtrack layer session-tree forks. **Four layers, each managing one thing, none substitutable for another.**

The maintenance cost of this stack deserves an honest accounting. Ledger plus view needs an event-domain design (what enters the ledger, what does not); the session tree needs branch management discipline (when to fork, how to name branches); skills need directory governance (who may add a skill, how often it is reviewed). The four layers' operating overhead together is a lot higher than "compaction only" — which is exactly why most teams configure compaction only. The compromise is staged enablement: compaction plus ledger first (the two highest-yield layers), then skills and the tree once task volume and audit requirements rise. **Audit requirements decide the audit-trail layer; task complexity decides the attention and backtrack layers.**

The enablement priority holds one counterintuitive point: most teams configure compaction first because it is the easiest to trigger (one threshold); but by risk ordering, the ledger should come first — it is the only layer that cannot be reconstructed after the fact. Compaction losing detail means a rerun at controllable cost; with no ledger, when something breaks you cannot even reconstruct "what happened." **The most expensive layer is the one you cannot go back to — and it is precisely the simplest to configure: one append-only file.**

Anti-pattern: treating compaction as the only context strategy. One long-running task was configured with compaction only; two hours in, the user asked "why did you just delete the config file," and the log held only the summary "cleaned up temp files" — the decision chain was not replayable, and audit failed on the spot. The fix is simple: add an append-only ledger; compaction keeps running.

## 31.4 The Three Cuts Combined

With the three cuts done, the transferable conclusions about the same spot done differently collapse into one table:

| Cut | Root question | The criterion this cut yields | Anti-pattern |
|---|---|---|---|
| Tool surface | Failure diagnosability | Fix the editing primitive first, then the tool list; build in read operations on the audit chain | Configuring tools from a feature wishlist |
| Permissions | Which layer the rejection lands on | Blocking comes from the kernel, evidence from audit; cache keys include the action shape | Treating callbacks as a security boundary |
| Context | Resource scarcity | Window, audit trail, attention, backtrack designed as four separate layers | Treating compaction as the only strategy |

The three cuts share one deep structure: **every decision point is asking "when the error happens, what does the system leave behind."** The editing primitive leaves behind "whether the failure can be located"; the permission model leaves behind "evidence of rejections and traces of bypasses"; the context strategy leaves behind "whether the basis for decisions still exists." The eight decision points of Chapter 29 are, at root, this one question.

That shared structure also explains why cross-cuts transfer better than deep dives. Mechanisms described in depth are bound to concrete implementations (Codex's execpolicy does not travel); criteria distilled by cross-cuts are not bound to implementations ("failure diagnosability," "rejections have a landing spot," "allocate scarce resources" work anywhere). **Read source to learn mechanisms; read cross-cuts to learn criteria — mechanisms age out, criteria do not.** Beyond the three cuts, the remaining five columns (state, extension, observability, distribution, tool surface) get wrapped up in Chapter 32's five tiers of programmability and the eight defaults.

So the review sheet for a self-built harness can shrink from five sheets to three questions:

1. When an edit goes wrong, can it be located? (editing primitive)
2. When a privilege is exceeded, at which layer is it blocked, how hard is the bypass, did evidence get left? (permission boundary)
3. When the run collapses, can the rationale still be found? (context strategy)

Answer the three questions and the other five columns mostly answer themselves — they are decided by these three.

## Chapter Summary

- The essential difference among the three schools of editing primitives is failure diagnosability: diagnosable gives automatic retry and precise rollback; non-diagnosable "high success rates" are just masked errors.
- The five boundary models are a division of labor, not a ranking: security relies on blocking (kernel level), compliance on evidence (callbacks and audit); approval cache keys must include the command shape and carry an expiry.
- The four context strategies stack: compaction manages the window, the ledger manages audit, skills manage attention, the session tree manages backtracking — do not make one layer do four jobs.
- **One sentence to remember**: the cross-cut blade has only one edge — when the error happens, what does the system leave behind.

## FinBot in Practice

FinBot lands each of the three cuts' conclusions as one line of configuration, forming the investigation assistant's "three-cut baseline":

```yaml
# finbot/crosscut-baseline.yaml — three-cut baseline (snapshot 2026-11-11)
tool_surface:
  edit_primitive: "structured-patch"     # diagnosable failure, auto-retryable
  built_in_reads: ["query_transactions", "search_rules"]  # read ops on the audit chain are built in
  shell_allowed: true                    # one-off exploration goes to the shell, not the audit chain
permission:
  granularity: "capability-first"        # capability-level backstop, path level narrows
  sandbox: { writable_roots: ["$WORKSPACE/reports"], network: [] }
  approval_cache: { key: "session + command_shape", ttl: 300 }
context:
  window: "auto-compact"                 # compaction manages the window
  ledger: "append-only jsonl + view"     # ledger manages audit, paired with by-source review
  attention: "skill-description-resident"  # skills manage attention
  backtrack: "session-tree-fork"         # the tree manages backtracking
```

**Before and after**: before the baseline took effect, 34% of FinBot's edit failures could not be located (the editing tool then was full-file rewrite), and the audit group ruled the permission approvals "one approval, allowed for the whole session" because the cache key held only the session ID; three months after the baseline took effect, the edit-failure location rate rose to 100%, all 200 sampled approval reviews traced back to "shape-level" approval records, and one interrupted investigation recovered via a session-tree fork without rerunning any completed query. The three-cut baseline now runs as the admission checklist for every new FinBot extension.

Two entries in the baseline came from lessons paid for in blood; worth recording separately. First, `network: []` is intentional: the investigation assistant has zero outbound-network needs, and an empty allowlist is far safer than "open on demand, then tighten" — opening is easy, closing is hard, and every opening is a fresh attack-surface decision. Second, the approval cache TTL of 300 seconds came from measurement: consecutive similar operations within 5 minutes are a normal working rhythm; a "similar operation" past 5 minutes is usually a new decision and should re-prompt. Neither parameter comes from any product's defaults; both were set to FinBot's own operating rhythm — **you may copy a default's criterion, never its numbers.**

## Further Reading

- The coordinate framework of the eight decision points: Chapter 29, "The Eight Decision Points Coordinate System"
- Harness-by-harness depth on the five harnesses (the source of this chapter's evidence): Chapter 30, "In-Depth Anatomy of Five Harnesses"
- The full attack surface and defense in depth: Chapter 15, "Security, Compliance, and Human-in-the-Loop"
- Tool grading and the action space: Chapter 5, "Pillar Two: Tool Engineering"
- The four context concerns and three paradigms: Chapter 4, "Pillar One: Context Engineering"
