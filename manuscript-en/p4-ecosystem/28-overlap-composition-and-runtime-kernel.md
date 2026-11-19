<!-- translated from manuscript/p4-ecosystem/28-重叠组合与运行时内核.md on 2026-11-20 -->
# Chapter 28 Overlap, Composition, and the Runtime Kernel

> **How to read this chapter**: After this chapter you can answer the three closing questions of this Part: when both are installed, who has the final say (the overlap analysis of Superpowers × LoopX); the two routes for what a kernel looks like (DeepSeek Harness and Pi); and how the composition rules for all 25 tools in this Part converge into ten rules of thumb.
> **Original lectures**: Part 3-33 ~ 3-38 (overlap analysis, DeepSeek Harness ①②, Pi ①②, Muse Code)
> **Core takeaway**: **Scheduling authority belongs to LoopX, method authority belongs to superpowers; being able to replace everything does not mean you should replace everything — the more open the ecosystem, the more important the whitelist.**

The last chapter of this Part does three closing things. First, the overlap analysis: can the methodology layer (superpowers) and the control plane (LoopX) be installed together, and if so who has the final say — this is the question trainees ask most, and the most delicate application yet of the iron rule "stack across layers, pick one within a layer." Second, the runtime kernel: DSH and Pi represent two routes for making the harness itself small; this chapter only gives an overview, leaving the source-level anatomy to Part 5 (Chapter 30). Third, it converges the composition rules scattered across the previous three chapters into ten rules of thumb, as the closing deliverable of Part 4.

First, a background question: why does the overlap analysis matter? Because "no directory conflicts" is the most deceptive illusion of safety. The two sides' skill filenames have zero intersection and installation raises no error — the real conflict happens in the runtime trigger order. Section 28.1 starts right here.

What does the conflict look like on the ground? A real session snapshot: you tell the Agent "make this risk-control rule configurable," superpowers triggers brainstorming — clarify intent first, with a round of Socratic follow-up questions; LoopX simultaneously triggers its facade command — check goal state and quota first. Two entry disciplines take effect at once, and the Agent receives two equally reasonable "first steps"; whichever it obeys, the other side's state is left dangling. Note that this is not a bug: each tool is working exactly as designed; what breaks is that their claims on the "entry point" overlap. The entire work of the overlap analysis is to find such overlapping claims and put them in order.

## 28.1 Superpowers × LoopX: Overlap Analysis and Fit

**Conclusion first: the two are orthogonal; stacking is recommended.** One governs "how to do this step," the other governs "how to pick up weeks later after a break" — different scopes, so no conflict; precisely because the scopes differ, each alone has obvious gaps, so they complement each other.

**The basics.** superpowers (obra/superpowers), 286,083 stars (snapshot 2026-09), MIT, v6.3.0, 15 skills; re-checked on 2026-11-20: latest **v7.0.2 (2026-11-03)**, already in the official Claude plugin marketplace (2026-01-15); the third-party 2026-11 figure for stars (~107,000) conflicts with the manuscript's 2026-09 measured figure (286,000), to be re-verified, see Appendix D. LoopX (huangruiteng/loopx), 5,583 stars, Apache-2.0, v0.5.4, 9 skills. A 50-fold star gap does not mean a ranking — superpowers solves "the workflow every coding Agent needs" (a mass-market product), LoopX solves "governance and handoff after tasks run for days" (infrastructure). The audiences differ in width, so the star counts are not comparable; this is another appearance of Chapter 25's "governance completeness is inversely correlated with stars."

**Why they can stack, and why they should.** The similarities decide that they can stack: both ship as Agent Skills (SKILL.md + frontmatter), both run on top of a harness, both are multi-host, both emphasize evidence over claims, and both do parallel subagents. The differences decide that they must stack:

| Dimension | superpowers (method layer) | LoopX (control plane) |
|---|---|---|
| What it governs | How to do this step right | How to resume weeks later after a break |
| Process | Clarify → plan → TDD → two-stage review | Goals / todos / quota / gating / handoff / recovery |
| Scope | A single session (2–3 hours) | Across days, sessions, and weeks |
| State | Stores no history; re-injects via hooks each time | Persistent (registry + goal state files) |
| Cost | Uncapped | Quota-bound |
| Output | TDD-compliant code | An auditable evidence chain |

**The three-layer division of labor.** The concrete form of the stack is three layers each governing a segment: the outer layer, LoopX, decides "what to do and when to stop" (quota → todo claim → a work segment → spend-slot); the inner layer, superpowers, decides "how to do it" (brainstorming → plans → TDD → review); the execution layer, the harness, actually does the work. **The key join is on evidence: before LoopX writes off a work segment it needs receipts, and superpowers' verification and review produce exactly that evidence — written back to LoopX, the loop closes.** This is what "evidence over claims" means at the architecture level: the method layer's output becomes the governance layer's receipt directly.

A methodological note first: the "stack or clash" conclusion was not guessed. The analyst pulled down both sides' SKILL.md sources and compared them line by line (15 × 9), and ran two rounds of real tests — the first on 2026-09-14 (when superpowers had 14 skills), the second on 2026-09-21 (after v6.3.0 it became 15). The evidence grade for the overlap verdict is Grade A (verbatim source code), with one disclosure: the verdict rests on comparing source descriptions; no conflict was actually produced in a single session — that step is left to the reader in their own project, since trigger order depends on how you install.

Along the way, record a change in progress: `diagnosing-superpowers`, added in the second round of testing, already reaches into LoopX's territory functionally (self-diagnosis and repair). **The functional boundary of the two projects is converging** — 75% unique today, not necessarily in six months. So this overlap analysis has a limited shelf life: use it as a methodology (how to compare, how to judge, how to split), not as a conclusion.

**Clear away three misconceptions first.** On this question trainees usually step into three pits, each of which gets "stack or not" wrong. Misconception one: ranking by stars — 286,083 versus 5,583 is a 50-fold gap, but one is a mass-market product and the other narrow-audience infrastructure, and comparing them yields only audience width. Misconception two: no directory conflict means no problem — the filenames truly do not intersect and installation raises no error, but the two entry disciplines will fight for control at runtime. Misconception three: installing everything makes you stronger — LoopX has 2 project-level skills that are not in the global install; you find out only after installing that they never took effect. All three misconceptions point to the same thing: **sort out "scope" and "who drives" first; only then talk about installing.**

**24 skills, only 3 real clash groups.** After comparing all 15 × 9 SKILL.md files one by one, only three groups show high overlap, and each needs a different treatment:

| Overlap group | superpowers side | LoopX side | Treatment |
|---|---|---|---|
| Code review | requesting / receiving + finishing-branch | loopx-pr-review | Pick one |
| Pre-delivery verification | verification-before-completion | loopx-change-quality | Stackable (discipline + receipt) |
| Self-diagnosis | diagnosing-superpowers | loopx-self-repair | Split by time scale |

The criteria for the three groups can be written as three sentences. Review: **for a single PR in a single repo use superpowers (one review conversation); for a cross-repo PR swarm use LoopX (an auditable evidence chain)** — when a financial scenario needs an audit trail and formal bilingual conclusions, choose the latter. Verification: the former governs "which commands were run," the latter governs "whether a receipt was left"; one is discipline, the other a receipt, and stacking them is best; but the permission boundary on the LoopX side must be written clearly — authorize at most one security fix, never grant merge rights. Diagnosis: "this session went off track" goes to superpowers; "it drifted after running for days" goes to LoopX — different time scales, do not mix them. In total, 75% of the skills are unique to each side, which is exactly why the two can stack rather than replace each other.

**The biggest pit: two entry disciplines.** using-superpowers in superpowers is only 65 lines — its shortest skill, yet the most assertive: it demands to be invoked "before any reply" (including clarifying questions). If LoopX's facade command is also mounted, the two entry disciplines will fight for control at runtime and the Agent will not know whom to obey first. The handling rule is a single one, but it must go into the project convention: **when both demand control at the same time, LoopX's governed turn wins — scheduling authority belongs to LoopX, method authority belongs to superpowers.** LoopX decides how long this segment runs and when it stops; superpowers only governs how the work inside the segment is done.

One more easily miscounted place: LoopX has 2 project-level skills (change-quality and material) that are not in the global install and need separate installation — counting only the global install you would think it has only 7. If they do not take effect after installing, you probably missed this step.

**The install-or-not decision.** Task fits within half a day, closes out in one session, needs no handoff or audit — install superpowers only; LoopX is extra overhead there. Task spans days, will be interrupted, must be handed to someone else or resumed by a different person, needs audit, needs cost control — install both, but hard-write the division of labor into AGENTS.md. The anchor of the judgment is scope: **scope decides everything.**

After installing, you must also recognize three symptoms of "dual rhythms clashing." Symptom one, a clarification every two steps: brainstorming repeatedly interrupts LoopX's todo cadence, meaning the method layer's entry discipline has overridden the scheduling layer. Symptom two, a loop inside a loop: executing-plans and subagent-driven carry their own execution loops, competing with LoopX's turn driver for the right to decide "the next step." Symptom three, quotas that do not reconcile: superpowers has no cost ceiling, so LoopX's quota cannot account for actual consumption — because consumption happens outside its field of view. The prescription for all three symptoms is the same rule, strengthened: LoopX decides "how long this segment runs and when it stops," superpowers decides only "how to work inside the segment," and on control conflicts the governed turn prevails — write it into AGENTS.md, not into a verbal agreement.

## 28.2 DeepSeek Harness: Kernel and Ecosystem

**DSH's positioning in one sentence: what happens when a major vendor open-sources the "Agent runtime" itself and makes everything a plugin.** deepseek-ai/deepseek-harness, 237,497 stars (measured 2026-09-27), MIT, open-sourced 2026-08-13, developer preview. Chapter 25 already gave its execution-layer card; this section adds two pieces: the kernel's assembly philosophy, and the ecosystem's governance problem.

**Kernel: nine capability surfaces, all plugins.** Model, tools, skills, sessions, sandbox, storage, loop, scheduling, UI — all nine surfaces are composed of plugins, replaceable and recombinable. The base is called Cordis and provides four things: service discovery (plugins call each other through services), event decoupling (plugins need not know each other), lifecycle (loading, starting, stopping have explicit phases), and hot-plugging (installing or removing plugins requires no restart). Here is an echo of earlier chapters: **Chapter 3's "loop" and Chapter 22's "guardrails" are both replaceable plugins in DSH, not hard-coded behavior** — that is the substantive difference between a "runtime kernel" and a "finished CLI."

Pluginization hands you "freedom of capability" and also hands you "responsibility of assembly." Treat the nine surfaces as two classes:

| Class | Plugins | Principle |
|---|---|---|
| Capability plugins | Model / tools / skills / UI | Can be enriched; admit loosely |
| Boundary plugins | Sandbox / storage / scheduling / sessions | Must be tightened; go through review, two signatures |

The criterion in one sentence: **if installing it wrong leaks data or grants excess privilege, it is a boundary plugin.** The sandbox decides which files it can touch, storage decides where data lands, scheduling decides when it stops, sessions decide how history is kept — all four are checkpoints for data and permissions.

Place DSH beside Chapter 25's finished CLIs and the trade-offs of the pluginized route become obvious:

| Dimension | Monolithic harness (finished CLI) | Pluginized harness (DSH) |
|---|---|---|
| Where capabilities live | Built into the main program | All nine surfaces replaceable |
| Switching models | Often means switching tools | Swapping one plugin |
| Adding internal tools | Wait for official support or fork | Write a plugin and register it |
| Boundaries | Config switches; structure cannot change | Decided by the plugin composition |
| Fits | Out-of-the-box use, short-term gains | Long-term evolution, deep customization |

The table's last row is the decision key; the four rows before it explain the cost. The reason for choosing DSH should always begin with "we need long-term evolution" — if you only want to get moving quickly, the monolith is cheaper, and much cheaper.

Behind this trade-off is a shift in where industry competition sits: **competition is moving down from "the model race" to "the runtime race."** The model decides what AI can do; the harness decides how AI gets things done. Once models converge, the differences land on tools, memory, scheduling, and recovery. This explains why major vendors open-source runtime kernels — binding to a single harness hands your fate to someone else; a replaceable runtime is the long-term asset. The implication for users is symmetric: **when evaluating any harness, first ask how many of its nine surfaces you can independently replace.**

**Ecosystem: where plugins come from, and whether to trust them.** DSH's plugin discovery mechanism is a GitHub topic (`dsh-plugin`): an author tags the repo and it appears in the index. The upside is zero threshold and a fast-growing ecosystem; the cost is **a tag is a discovery mechanism, not an admission mechanism** — no review, no security scanning, no compatibility verification. Ecosystem numbers show the prosperity: the design plugin open-design has 98,283 stars (higher than most harnesses), and the desktop plugin anywhere-labs/dsh-desktop has 29,173 stars — while dataelement/dsh-desktop with 9,943 stars is another implementation from another organization, **same name, different origin**. High stars do not mean official; the same name does not mean the same thing.

The governance answer is a three-tier trust radius. L1 kernel: official repos, highest trust, safe to follow versions. L2 well-known plugins: high stars, clear organization, but evaluate the license and recent updates. L3 long-tail plugins: personal works, unclear licensing, high risk of abandonment — not installed by default. As team practice this becomes a PLUGINS.md whitelist: record the full repo name (org/repo; never just the plugin name), version, license, approver, and approval date; boundary-class plugins require two signatures; **a version upgrade is not security — a change must go through review again**. Keep the list in version control and review it with code, not lying idle in a document — for a financial team, this list is both an engineering asset and compliance evidence.

When writing your own plugin, the skeleton is four steps: declare which services it provides, declare which services it depends on, subscribe to events (at what moments it gets invoked), and register capabilities (tools / skills / storage). The key requirement sits on the lifecycle: **a plugin must stop cleanly — do not install a plugin you cannot uninstall**. One practical tip for the preview period: write "thin plugins" first, doing one thing, and do not pile business logic in — the API will change; rewriting a thin plugin costs an hour, rewriting a thick one costs a week.

How do you screen the whitelist? Score candidate plugins across five dimensions totaling 100 points: maintenance activity 25 (update frequency and Issue responsiveness over the last three months), license clarity 25 (explicit? commercial use allowed?), boundary blast radius 25 (does it touch files / network / credentials — the bigger the impact, the lower the score), replaceability 15 (is there a second implementation of the same kind), exit cost 10 (how much must change to uninstall). **Plugins below 60 points do not go to production in principle.** Write the standard into the documentation so a different reviewer reaches a similar conclusion — that is the point of the scorecard: it turns "I think it's fine" into a verifiable number.

**Three guardrails for the preview period.** First, breaking changes: the official docs explicitly state that compatibility-breaking changes are coming, so lock both kernel and plugin versions, upgrade via staged rollout (first get the minimal closed loop running on one dev machine, then push to the whole team), and every plugin must be individually uninstallable — **do not install a plugin you cannot uninstall**. Second, permission ramping: install read-only plugins first and observe "what it can see," then open single-directory write permissions with manual review, and widen the scope only after confirmation — the first principle in financial scenarios is see first, then modify, and only last dare to automate modifications. Third, observability as the backstop: the built-in token and cache-hit-rate metrics answer "how much was spent" but not "why it was spent that way" — deep tracing needs the observability stack from Chapter 11 to fill in.

A preview version entering a team must also pass five gates: stage (never the core production path), security (read SAFETY.md first; permissions at the minimal set), permissions (sandbox and storage plugins must be reviewed, not decided by one person), data (where sessions and storage land, how long they are kept, whether they can leave the country — set the policy first), cost (cache hit rate in daily observation). **If not all five gates pass, use it only in an experimental environment.**

One line to remember DSH: **being able to replace everything does not mean you should replace everything.**

## 28.3 Pi: Kernel and Team

**Pi's positioning is the other extreme from DSH: a terminal harness small enough that you can modify it yourself.** earendil-works/pi, 109,720 stars (measured 2026-09-27), MIT, last updated 2026-09-26. Its official self-description: "self extensible coding agent." DSH gives you open plugin interfaces; Pi gives you a skeleton that can grow into the shape you want — it does not hand you a whole system; it hands you the place where a system can grow.

**Kernel: does only three things; everything else is open.** The repo description "AI agent toolkit: unified LLM API, agent loop, TUI, coding agent CLI" unpacks into four things, and the philosophy behind it is that **the kernel does only three things — request the model, execute tools, store sessions — and opens everything else to extensions**. Seven npm packages across four layers: pi-ai unifies 30 providers with automatic accounting; pi-agent-core is the runtime (tool calls + state management + event streams); pi-coding-agent is the CLI (interactive / print / JSON / RPC modes sharing one set of session semantics); pi-durable handles persistence. Making the kernel small is not about having fewer features; it is about **handing decisions back to you** — how prompts are written, how skills are organized, which tools to expose: your decisions, not its defaults.

**Sessions are trees, not lines.** This is Pi's most distinctive design: `/tree` moves within the session file, `/fork` opens a new session from an earlier message, `/clone` copies the current branch, `/compact` compresses while the original entries stay in the tree. The persistence format is JSONL; every record has an ID and points to its parent — traceable, auditable, readable by its own tooling. The model only receives the active branch, not the whole tree. This design turns "trial and error" into parallel actions: from the same message, open two branches for the same question and run two strategies; the losing branch is discarded while its nodes remain.

**The loop's six steps.** Its agent loop runs six steps per turn: commit the message into the active branch → assemble the request (system prompt + branch + tools + skills) → the provider streams back text and tool calls → execute tool calls in order → write results back into the session tree → decide whether another round is needed. This structure is isomorphic to Chapter 3's four-beat loop (perceive → reason → act → observe), plus one step, "write back into the session tree" — and that is the step that gives sessions their tree shape. Three message insertion timings must also be distinguished: steering enters after the current assistant turn, follow-up enters after the current round's work completes, and abort stops the current run and returns queued messages to the editor.

**Five interfaces, one semantics.** Interactive mode (terminal rendering, human-in-the-loop), print mode (run one prompt, output the result), JSON mode (events written as JSONL, exits when done), RPC mode (a long-lived subprocess sending and receiving commands), and a TypeScript SDK (open sessions in-process). The key point: all five **share the same agent and session mechanics** — switching interfaces does not change behavioral semantics. That means results from JSON mode in CI and results from a human interacting in a terminal can cross-validate each other, and Chapter 11's observability stack plugging into the JSON event stream is a ready-made path.

**The real permissions of extensions.** One point must be made thoroughly in this overview, because it decides whether Pi can enter a team: **extensions are not a plugin sandbox; they are that process.** Extensions run in the same process as the main program, with the permissions of whoever launched it — able to read prompts, tool calls, files, credentials, and session history. So "installing an extension" is, in compliance terms, equivalent to "executing third-party code in the production process"; approvals should follow that framing. Pi also has no built-in permission system; boundaries can only come from containers or sandboxes (whole-process container, hosted sandbox, local sandbox, micro-VM — four tiers, chosen by strength).

**Team adoption: packages, trust, credentials.** From one person to one team, Pi's answer is three concrete mechanisms:

- **pi-package**: bundles extensions, skills, prompts, and themes into packages (plain directories or npm packages); npm pins exact versions, git pins tags or commits — capabilities go from "word of mouth" to "installable, version-pinnable, auditable."
- **Two-level scope + one trust gate**: personal-level goes in the home-directory config; project-level goes in `.pi/settings.json` but loads only after project trust is granted — a rule aimed squarely at "someone hands you a repo."
- **Three credential principles**: fetched from environment variables or a secret manager, never committed to the repo, never mounted into containers; if short-term least privilege works, never grant long-term.

There is one pitfall most easily missed when writing packages: host-provided core packages (pi-ai, pi-agent-core, and so on) must be declared in `peerDependencies` with the range `*`, and **must not be bundled into your own package** — otherwise the runtime ends up with duplicate classes, registries, and initialization, with the symptom "the same command registered twice." Error messages for such problems do not point at the root cause; the first encounter usually costs half a day of debugging, and remembering this rule saves that time.

Sessions-as-assets also carry governance implications: use `/name` to name sessions so your future self can recognize them, together with `--session-dir` to move sessions to a team-wide location; the artifacts of `/export` and `/share` contain prompts, tool arguments, command output, file contents, even credentials — **review before exporting**; for one-off tasks use `--no-session` so nothing is written to disk. These switches carry no security properties of their own; the way you use them does.

**Supply-chain hardening** is the most engineered passage of the Pi team section, worth copying verbatim into any project: `.npmrc` pins direct dependencies to exact versions (save-exact); `min-release-age` avoids pulling packages "published today"; the lockfile is the single source of truth, with pre-commit hooks blocking accidental edits; the released CLI ships with a shrinkwrap pinning transitive dependencies; installs always use `--ignore-scripts`; npm audit and signature checks run on a schedule; lifecycle scripts go through an explicit whitelist. These moves are language-agnostic and hold in any ecosystem.

**Five gates to close.** Trust (do not load unless project trust is granted), isolation (production and unattended runs always in containers), credentials (never in the repo, never in containers), provenance (read third-party packages' source first), audit (event streams into the data warehouse, self-modifications keep diffs). Missing any one gate, and it retreats to "personal toy." Adoption maturity has four levels: L0 personally usable (config lying in a personal home directory), L1 team-distributable (capabilities packaged, provenance and versions pinned), L2 bounded (containerization + project trust + credentials never in the repo), L3 auditable (event streams into the data warehouse, sessions exportable and reviewable). Most teams should target L2; financial scenarios need L3.

One easily overlooked benefit sits on the model side: pi-ai folds 30 providers into one API, including entry points for Chinese models such as DeepSeek, Kimi, MiniMax, and Qwen, and supports switching models mid-session. The Chapter 25 pain point — "switch the model and re-buy the entire toolchain" — is solved in Pi by exactly this: **switching models requires no rewriting of tool definitions or session formats**. For financial teams mixing Chinese and foreign models, this is often the first reason to pick Pi, ahead of "self-extensible."

One line to remember Pi: **a kernel small enough to finish reading, seams plentiful enough to afford changing; no sandbox, so you must draw the boundary yourself.**

**Comparing the two routes.** DSH and Pi answer the same question — "how do you organize everything beyond the model" — with sharply different answers: DSH says "everything is a plugin," open interfaces, nine replaceable surfaces, at the cost of assembly responsibility; Pi says "minimal kernel, self-extensible," all decisions yours, at the cost of building boundaries yourself. Muse Code (Chapter 25, Section 25.3.3) is a third answer: the model and harness are trained together and delivered as a whole. Three answers correspond to three organizational states; when selecting, look at the organization first and the tool second. The two's finer trade-offs — prompt strategy, the four-tool boundary, sandbox tiers — are left to Chapter 30's source-level anatomy.

## 28.4 Composition Rules: Converging to Ten

**This Part covered 25 tools, but the composition rules converge to just ten.** These ten are Part 4's closing deliverable; copy them verbatim into your team's selection template. Before giving the ten, compress the composition judgments recurring through this Part into one master chart — the stacking relations among the five layers, visible in a single matrix:

![Figure 28-1 Tool composition stacking matrix: five layers × five layers](../../figures-en/fig-28-1.svg)

Read the matrix as "whether the row tool can take effect alongside the column tool": the diagonal is same-layer, always pick one (L1 is pick-one-of-three); off-diagonal is cross-layer, stackable in principle; the only cell needing extra care is L3 × L4 — adjacent and both involving state, stacking is legal, but the responsibility boundary must be written into convention, or "what is remembered" and "what is controlled" will overwrite each other. This matrix is the full-chart version of Chapter 24's composition rules and the complete basis for rule 3 of the ten.

| # | Rule | One-line expansion |
|---|---|---|
| 1 | Layer first, then choose | Without layering, every comparison is wrong |
| 2 | Recency > stars | Stars are a historical vote; recency is a vote on the present |
| 3 | Stack across layers, pick one within a layer | Same-layer side-by-side competes for the right to decide "the next step" |
| 4 | Scheduling authority to the control plane, method authority to the method layer | On conflict, the governed turn prevails |
| 5 | Guardrails > tools | Tools get swapped; guardrails and evals are what accumulates |
| 6 | Account for memory and audit separately | Append-only and reworkable are opposite storage requirements |
| 7 | Boundary plugins strict, capability plugins loose | Anything that leaks or escalates privilege when mis-installed needs two signatures |
| 8 | Credentials never in the repo, never in containers | Environment variables or a secret manager; short-term least privilege |
| 9 | Add one at a time, never all at once | Add all at once and when something breaks you do not know which layer |
| 10 | Exitable > feature-complete | Before installing, think through how to remove it cleanly |

The ten are not peers; they have a hierarchy. Rules 1 and 2 are **judgment preconditions** (skip layering or recency and everything after is wrong); rules 3 and 4 are **structural rules** (they decide what can be installed together); rules 5 through 8 are **governance constraints** (they decide how to govern what is installed); rules 9 and 10 are **behavioral discipline** (they decide the pace of adoption and the way out). When a selection meeting deadlocks, walk the hierarchy top-down — most disagreements stall at rule 1 or rule 2 and never reach the point of arguing over which tool is better.

Every rule has a source; when you need the argument, trace it back: rules 1 and 2 come from Chapter 24's Five-Layer Coordinate System and Chapter 27's autogen case; rule 3 from the composition matrix and anti-patterns of Chapters 24 and 25; rule 4 from Section 28.1's overlap analysis; rule 5 from Chapter 22's methodology; rule 6 from Chapter 26's memory layer; rule 7 from Section 28.2's DSH ecosystem; rule 8 from Section 28.3's Pi team section; rule 9 from Chapter 24's four adoption steps; rule 10 from Chapter 24's five gates. The ten rules are an index for the whole Part, not a substitute — the argument behind each one is longer than the rule itself.

For practice, make it a checklist: before introducing any new tool, walk all ten; stop at the first that fails. Chapter 24's five gates are a subset of it (license, recency, layer, cost, exit correspond to rules 2, 1, 3, 5, 10); this chapter expands them to ten because four governance-side rules were added — in the single-machine tool era, five gates sufficed; in the team-ecosystem era, ten are needed.

**One meta-rule running through it all**: tools are replaceable; guardrails and evals are not. This year it is ruflo, next year something else; but the four things — "execution / control / memory / durability" — will not change within a decade. So every table in this Part will age out; only the Five-Layer Coordinate System and these ten rules will remain — which is why they sit at the very end of the Part.

## Chapter Summary

- superpowers and LoopX are orthogonal and complementary: 75% of the skills are unique to each side, and only 3 groups genuinely clash; scheduling authority belongs to LoopX, method authority to superpowers, and on conflict the governed turn prevails.
- DSH and Pi are the two routes of the runtime kernel: one makes everything a plugin (assembly responsibility is yours), the other keeps the kernel minimal and self-extensible (boundary responsibility is yours); the more open the ecosystem, the more important the whitelist.
- The composition rules converge to ten: two judgment preconditions, two structural rules, four governance constraints, two behavioral disciplines.
- **One line to remember**: scheduling authority to the control plane, method authority to the method layer; being able to replace everything does not mean you should replace everything.

## FinBot in Practice

FinBot is the final acceptance ground for every rule in this Part. The team's last act was writing the selections of the previous three chapters into a final version of "a three-layer division of labor + one whitelist."

The three-layer division goes into AGENTS.md; the actual execution order of one governed turn is as follows:

```
1  loopx quota should-run    # whether this turn should run at all, and how much quota remains
2  loopx todo claim          # claim one todo: refactor the risk-control rule to be configurable
3  superpowers writing-plans # in-segment method: write the implementation plan
4  superpowers tdd           # red-green-refactor
5  superpowers verification  # run commands and read output — produce evidence
6  loopx refresh-state       # write the evidence back into persistent state
7  loopx quota spend-slot    # write off this work segment
```

The key to the closed loop sits between steps 5 and 7: **superpowers' verification output is exactly the receipt LoopX needs to write off the segment.** The method layer's discipline becomes the governance layer's evidence, and the two layers interlock there. Quantified comparison after adoption: the refactor task went from "reconciling every morning what got done last night" to "read the goal state file and you know"; handoff time dropped from an average of 40 minutes to under 10; and every work segment has a receipt on record, so for the first time a regulatory inspection does not require scrolling chat logs.

The division's original text is only three lines; the version copied into AGENTS.md reads as follows — this is also the final form of Section 28.1's handling rule:

```
Scheduling → LoopX (quota should-run / todo claim / spend-slot)
Method     → superpowers (plans / tdd / review)
Entry      → only one side acts as the entry point per project; on control conflicts the governed turn prevails
```

Install order matters too: install superpowers first (once per host surface), then add LoopX's 2 project-level skills — `loopx-change-quality` and `loopx-material` are not in the global install and must be installed separately with the project-level install command. On first setup the team missed this step; the receipt in the verification stage never appeared, and only after half a day of debugging did they find the skills had never loaded. This lesson matches Section 28.1's misconception three exactly: **the easiest place to miscount in an overlap analysis is the project-level ones.**

The plugin whitelist (excerpt from PLUGINS.md) comes from the DSH section's three-tier trust radius:

```
# Kernel (L1 trust)
deepseek-ai/deepseek-harness  pinned version · MIT · owner: architecture group
# Capability plugins (loose)
Model plugins   default to the DeepSeek family, replaceable via API configuration
# Boundary plugins (strict, two signatures)
Sandbox plugin  project directories only; credential directories forbidden
Storage plugin  intranet storage; 90-day retention
# Unapproved items are never installed — including "just trying it out"
```

Finally, the ten rules' implementation check: FinBot walked them one by one, passing eight, and ran one round of remediation on rule 6 (memory and audit separated) and rule 10 (exit cost) — audit logs moved from mem0 to append-only storage, and two experimental plugins were removed from the whitelist because "uninstalling leaves residue." The check's output was not a score; it was the first time the team had written answers to the three questions "what is installed, why is it installed, and how do we remove it." Part 4 closes here: the Five-Layer Coordinate System is the map, the ten rules are the traffic code, and the next Part takes you into the source code — to see why the five harnesses are built the way they are.

## Further Reading

- The methodology layer in full: Chapter 22, "Methodology: Superpowers and Loop Engineering"
- LoopX's kernel and governance: Chapter 23, "Control Plane Kernel: LoopX"
- The Five-Layer Coordinate System and composition recipes: Chapter 24, "The Five-Layer Tool Coordinate System"
- Source-level anatomy of DSH and Pi: Chapter 30, "Deep Anatomy of Five Harnesses"
- The five-tier spectrum of extension points and the minimal kernel: Chapter 32, "Extension Points and Building Your Own Kernel"
