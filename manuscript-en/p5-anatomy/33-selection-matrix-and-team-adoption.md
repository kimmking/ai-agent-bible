<!-- translated from manuscript/p5-anatomy/33-选型矩阵与团队落地.md on 2026-11-20 -->
# Chapter 33 Selection Matrix and Team Adoption

> **How to read this chapter**: When you finish this chapter, you should be able to take your team's constraints — security, audit, cost, or programmability — and find a starting point in the six-scenario matrix; know where the boundary of combining tools lies, how many steps it takes to go from individual to organization, and which three things you should never build yourself. It is the exit of Part 5 and the closing link of the book's selection decision chain.
> **Original lectures**: Part 4-12 (Selection Matrix and Team Adoption)
> **Core takeaway**: **The five harnesses are not a pick-one-of-five; they are a combination table cut by scenario. Stack across layers only; never parallel two mechanisms in the same layer; never build shared infrastructure yourself.**

## 33.1 The Six-Scenario Selection Matrix

First, the verdict: **the right question in tool selection is "what are the hard constraints this time," not "which one is better."**

Ranking the five harnesses is the most common way to open a selection meeting — and the fastest road into a dead end. A ranking has no decision value, because the same tool's ordering flips completely across scenarios: running in CI demands kernel-level isolation and reproducibility; rolling out across an organization demands audit and a governance surface; personal daily development demands a mature tool surface and a smooth approval experience. Change the constraints and the answer changes. That is why the first column of this matrix is not tools — it is scenarios.

Before the selection meeting, write three questions into the meeting materials; if any one cannot be answered, adjourn the meeting first: **where is the boundary of combination** (which layers stack, which layers keep only one); **what to unify first when rolling out** (the answer must be permissions; see Section 33.3); **which three things not to build yourself** (see Section 33.4). These three questions guard the three lines of combination, rollout, and budget respectively; the rest of this chapter is their unfolding.

First, how to fill the five layers. Chapter 24's Five-Layer Coordinate System answers "what problem does each layer solve"; here we answer "what gets installed in each layer for each scenario" (Grade B: pedagogical calibration, for building intuition; per-tool conclusions go back to the Grade A evidence of Chapters 24 and 25):

![Figure 33-1 Six-scenario × five-layer tool selection matrix](../../figures-en/fig-33-1.svg)

Reading this matrix requires three disciplines: **read each row horizontally** — a scenario is only deliverable when its five layers are complete; **an empty cell is also a decision** — a cell marked "do not adopt" means the scenario does not need that layer, and forcing it in is over-engineering; **pick only one per layer** — the reason is in Section 33.2.

There is another commonly ignored reading: **the matrix holds by row, not by column.** Looking at a single column in isolation ("can every row just install langgraph?") is meaningless, because a layer's value depends on what sits upstream and downstream of it — the L1 durable-execution base has value only in rows where "tasks run long enough to die mid-flight," and L5 orchestration frameworks have value only in rows where "the flow has branches and parallelism." Before evaluating any tool, first confirm which row you are in.

The matrix figure and the table below are a "panorama vs. verdict" pair: Figure 33-1 gives the six-scenario × five-layer panorama (how to complete a row), while this table gives only each row's first choice and rationale (for making the call directly) — do not read the table as another arrangement of the matrix; it deliberately has no layer columns.

Next, how to choose the execution-layer cell. The first choice and rationale for each of the six scenarios (evidence grading follows the Part 5 convention):

| Scenario | First choice | Rationale | Avoid | Evidence |
|---|---|---|---|---|
| Personal daily development | Claude Code / Codex | Mature tool surface, smooth approval experience | Building it yourself | A |
| Team repo + CI | Codex | Kernel-level sandbox is reproducible; safe to run in CI | Sandbox-less options | A |
| High compliance/audit requirements | WorkBuddy / DSH | Audit logs and the event ledger are first-class citizens | Pure manual CLI flows | B + A |
| Multi-model / cost control | Pi | Cross-provider switching + short prompts | Solutions with a heavy prompt layer | A |
| Platform as a product | DSH | Plugin contracts + configuration composition | Forking an existing product | A |
| Offline intranet | Pi / DSH | Self-deployment + local models | SaaS hosting | A |

Row by row, why this table looks the way it does:

The table has one more column that did not make it into the main text — **cost magnitude**. The original courseware lists it as "to be backfilled after evidence is collected": cost must be split into three items — licensing and subscription fees (zero for most open-source harnesses), model channel fees (per token or subscription, hugely variable), and human maintenance costs (contract alignment, upgrade regression testing — the most easily omitted). The first two items have public reference points; the third can only be extrapolated from Phase One pilot data. So no numbers go in before real measurements exist — which is itself part of evidence discipline.

Also, the "Avoid" column is as important as the "First choice" column. It records the rejected options for each cell and why they were rejected; when someone re-proposes the same option six months later, this column saves a whole round of re-arguing. The most valuable thing in selection materials is often not what was chosen, but the clearly written "why the alternative was not chosen."

**Personal daily development** values loop-closing speed. A mature tool surface means common operations need no custom definitions; a smooth approval experience means fewer interruptions. Building it yourself always loses in this cell — not because you cannot make it, but because the maintenance cost cannot be amortized over enough uses.

**Team repo + CI** has reproducibility as its key constraint: in an unattended environment nobody clicks "allow," so interception must happen at the kernel layer, not in an approval dialog. Codex's three OS-sandbox gates (see Chapter 30) are the reason it is the first choice for this cell; any solution that depends on human approval becomes "approve everything" in CI. This cell also hides one exam question: failures in a CI environment must be attributable — a tool returned an error, the model made the wrong choice, the environment is missing a dependency — three classes that must be distinguishable, or the pipeline will just rerun indiscriminately.

In **high compliance/audit requirement** scenarios, how pleasant the tool is matters less; whether the ledger is complete matters most. WorkBuddy and DSH treat audit logs and the append-only ledger as first-class citizens (Chapter 30); a pure manual CLI flow in this cell is running unprotected.

For **multi-model / cost control**, the original answer is Pi: cross-provider switching plus thousand-token-scale short prompts, with models swapped freely. Chapter 34's supplementary lecture expands this cell into two candidates — Pi takes the minimalist route, OpenCode takes the BYOK plus policies-whitelist route (75+ providers, snapshot 2026-11-12) — and the trade-offs between the two routes unfold in Chapter 34. The shared criterion for this cell is "models are replaceable": any solution bound to a single model, or with the prompt layer deeply coupled to the model, turns a model swap into replacing half a configuration, and cost amplifies with task volume.

**Platform as a product** needs a stable extension contract. DSH's plugin model — registration is revocable, unloading is a rollback (Chapter 30) — is the only one of the five that treats "platform" as a kernel responsibility; forking an existing product in this cell means turning someone else's upgrade cycle into your delivery cycle.

For **offline intranet**, the veto criterion is often not features but "can it run without connecting to the external network." Pi and DSH support self-deployment and local models; SaaS-hosted solutions are straight out of this cell, no matter how mature.

The six rows above cover the choice of the execution-layer cell, but when the design lands there are three scenarios that require working on all five layers; they get separate treatment:

**Unattended CI.** The difference between this row and "team repo + CI" is task duration: the former is run-once-and-exit, the latter is a resident stage of the pipeline. Long tasks introduce two new problems — what if it dies midway (L1 durable execution; see the durable-execution semantics of temporal / restate in Chapter 26), and how to stop it when it runs wild (L3 quotas and gating). When these two cells are empty, unattended CI is just queueing up production incidents.

**Long-running tasks.** For scenarios where tasks are measured in hours (batch reviews, cross-repo refactoring), all five layers must be installed: L1 handles resuming after crashes, L2's extension mechanism must be revocable (DSH's symmetric mount / unmount), L3 uses the five-step tick plus quotas (Chapter 23, LoopX), L4 uses an append-only ledger, L5 adds circuit-breaker edges. This is the fullest row of the five layers — and also the easiest to over-engineer: first confirm the task really runs longer than an hour, then fill it in.

**Multi-agent collaboration.** The easiest place to err in this row is L3 and L4: the core problem of multi-agent is not "how many agents to spin up" but whether handoffs can be verified (Chapter 7 handoff contracts, Chapter 23 leases against collisions). For L2, the host's subagent mechanism suffices; L5's role-based frameworks (crewai) are quick to start but their ceiling is governance — so candidates for this cell are ranked by governance needs, not by ease of use. For the decision checklist see Section 7.5: if a single Agent with good tools can solve it, do not go multi-agent.

**Anti-pattern: selecting by star count.** No star counts appear in this table — deliberately. Chapter 24's hands-on testing already supplied the counterexample — autogen, ranked near the top with 60,000 stars (snapshot 2026-09), has stopped being maintained (re-verified 2026-11-20: the repository has been formally archived, with the official pointer to Microsoft Agent Framework; see Chapter 27). Stars measure attention; the scenario matrix measures constraint fit. The two coincide only by accident.

This matrix has a shelf life and needs quarterly maintenance: tools move (releases, contract changes, license changes), and scenario constraints move too (compliance requirements tighten year by year). The maintenance action is small — each quarter, re-verify the "first choice" of each of the six rows and flag any row where a contract change has occurred. The baseline snapshot this chapter was written against is 2026-11-11 (OpenCode-related data: 2026-11-12). Before you cite any cell's conclusion, first confirm that no breaking change has occurred between the tool's current version and the baseline point in time — and the way to judge "whether one has occurred" is precisely the contract-stability signals of Chapter 32.

## 33.2 The Boundary of Combination

First, the verdict: **combination is not installing five products together; it is taking one segment of defaults from each of different layers within the same architecture.**

Part 4's combination rules (Chapter 28) gave the general principle: stack across layers; never parallel within a layer. This section lands it on concrete selection for the execution layer and the control plane.

**What can be mixed: four segments of defaults, all cross-layer:**

| Taken from | Which segment of defaults | Which layer it belongs to |
|---|---|---|
| Codex | Kernel isolation (OS-sandbox approach) | L2 execution layer |
| DSH | Append-only event ledger | L1 / L4 |
| WorkBuddy | Capability-package distribution governance | L2 governance surface |
| Pi | Short-prompt context budget control | L4 context |

Why each of the four segments is portable deserves a line-by-line explanation: **kernel isolation** is portable because the sandbox takes effect at the process boundary, with no coupling to the host's tool surface — wrap an OS-level sandbox around any harness and the semantics are unchanged; **the event ledger** is portable because append-only is a file-format convention that any host able to write JSONL can adopt; **package distribution** is portable because it only specifies "capabilities enter as versioned packages," not package contents; **short prompts** are portable because they are a prompt discipline — not even code needs to change.

Note one commonality: all four segments are **data or format conventions**, not runtime logic. This is exactly the technical root of why cross-layer stacking works — conventions can move house; logic cannot.

**What cannot be mixed: two mechanisms in the same layer.** Two typical cases: two permission systems placed together — for one operation, which runs first? When A denies and B allows, whose word wins? Two compression policies placed together — summary and ledger overwrite each other, and you cannot know which version of history the model actually sees.

Same-layer conflict has a more hidden form: not two mechanisms side by side but **two versions of one mechanism** — half the team uses host A's permission configuration, the other half uses host B's equivalent, different in format but identical in semantics. It will not error out immediately, but the audit system must parse both formats at once, and by the time anyone notices, half a year of duplicate records has usually accumulated. So the "layer" in "pick one per layer" must be divided by semantics, not by product name.

Three conclusions close out this section:

1. **Cross-layer stacking works only if every layer has a clear contract** — event structure, permission interface, state format. "Combination" without contracts is mere stitching; when something breaks, no layer can be replaced or attributed independently.
2. **The typical symptom of same-layer parallelism is two contradictory records for one operation.** Invisible in normal times; when something breaks you cannot tell which record to trust, and audit fails outright.
3. **The first thing to unify in an organizational rollout is permissions**, then the tool surface, and only then models. Tools and models can converge gradually; without unified permissions there is no common baseline — this is the ordering basis for the Section 33.3 adoption route.

**Anti-pattern: whole-suite procurement.** The symptom: to "spare themselves the choice," the team installs two products from the same layer, dreaming of combining their strengths. What they actually get is two permission systems, two logs, two compression policies, and half a day spent settling "whose rules apply this time" every time an incident occurs. The correct approach: pick one per layer, keep the other in the matrix as a candidate, and switch only when the primary choice develops contract problems.

How to judge "time to switch" when that day comes also matters: it is not that features fall short, but that **the contract starts becoming unstable** — your hook breaks after a host upgrade, the event format changes, permission rules are silently rewritten. Feature gaps can wait; contract instability cannot, because it is the continuously compounding debt described in Section 32.1.

## 33.3 Three Adoption Routes

First, the verdict: **from individual to organization takes three phases, and the order cannot be reversed.**

| Phase | What to do | What explicitly not to do | Duration |
|---|---|---|---|
| One · Individual | Unify the tool surface and editing primitives; get the minimal loop working first | No governance; validate value first | Short |
| Two · Team | Unify the permission baseline + audit; distill team conventions into skills; pin versions, build the node whitelist | No platformization | Medium |
| Three · Organization | Capability-package distribution; ledger + review by source; cost / quota / multi-tenancy | No more per-person rule configuration | Long |

Why the order runs this way: **governance before validation drags the team into process without output** — governance facilities nobody uses are a quality gate on an empty room; **platformization before a unified permission baseline produces a platform nobody dares to use** — a platform's capability distribution is built on the permission baseline; with no baseline set, every capability distributed is a new risk.

One empirically observed failure path is worth writing down for comparison: a team spent two weeks building an "AI platform" (unified entry point, unified accounts), then required every department to integrate. The integrating teams' first question was "which directories can I let it read" — the platform could not answer, because the permission baseline was not set; the second question was "who can look up what it ran" — the platform could not answer that either, because the ledger was not built. The result: six months after launch, only the originating team used the platform. What that path lacked was not features — it was order.

Each phase has one acceptance sign. Phase One's sign is "everyone has completed at least one real delivery using the same set of editing primitives," not "the tools are installed"; Phase Two's sign is permission rules checked into version control and passing CI review (corresponding to default ③ in Chapter 32); Phase Three's sign is any capability package being reused by more than one department, with the ledger reviewable by source.

Between each pair of phases, set one rollback point — these are the two pages most easily cut and least that should be cut in a review meeting: at the end of Phase One, if the minimal loop's value has not been validated (no real deliveries, only demos), stop at Phase One; do not carry unvalidated value into governance. At the end of Phase Two, if anyone can still bypass the permission baseline (a gap exists where personal configuration overrides team rules), fix the baseline before entering Phase Three. Once governance facilities are rolled out, the cost of clawing them back far exceeds being one quarter late.

From a cost perspective, the three phases have completely different investment structures: Phase One is almost entirely human time; Phase Two starts to see infrastructure investment (ledger, whitelist, version management); Phase Three is genuine platform engineering. The point of budgeting the three accounts separately: Phase One's output can be taken directly to answer "is it worth continuing," avoiding the situation where the first demand to prove value comes only after the Phase Three investment.

The unification order during rollout deserves its own emphasis: **permissions → tools → models**. Permissions are the security baseline and must be unified first; the tool surface determines whether collaborative output can be cross-reviewed, so it comes second; models have the lowest switching cost and the smallest blast radius, so they come last. The common failure path is the reverse — unify models first (because it is the easiest decision to make), end up with each team doing permissions its own way, and the money saved on models is all paid back in incident handling.

## 33.4 Three Things Not to Build

First, the verdict: **permission systems, the skill marketplace, audit — the long-term cost of building these three yourself far exceeds adopting existing ones.**

**Do not build your own permission system.** OS sandboxes, policy engines, approval flows — each is a specialized discipline. A self-built version initially covers only your own three tools; the fifth tool exposes the gap, while existing solutions have seen enough bypass paths. This item corresponds directly to the three sandbox tiers in Chapter 15. The symptom check is simple: if every new permission rule requires changing code and shipping a release rather than changing configuration, it is no longer a "rule" — it is "logic." Rules should be data (Codex treats Starlark rules as data, OpenCode treats policies as data; both follow this principle; see Chapters 30 and 34).

**Do not build your own skill marketplace.** Package distribution, version management, trust, and review are governance problems, not file-server problems. With an intranet directory writable by everyone, after three months nobody knows which skill was reviewed by whom. OpenCode's HTTP skill directory and WorkBuddy's package distribution (Chapters 30 and 34) both build "who publishes, who reviews" into the mechanism; self-builders often only achieve "can download."

**Do not build your own audit.** An append-only log plus a search view looks like a weekend's work, but delivering "tamper-proof + archivable + regulator-integrable" all at once is far more work than expected; miss any one item and your audit is just a pile of text files at compliance inspection. Financial scenarios add one more: regulator-grade audit trails usually require replaying the complete decision chain by subject and by time range, which means the ledger needs session ID and source fields from day one — adding fields afterward is rewriting history.

The commonality of the three: they are all **shared infrastructure every harness must have** and do not constitute your business differentiation. The transferable conclusion in one sentence: **spend the budget on your business differentiation, not on shared infrastructure every harness must have.** The FinBot team's differentiation lies in risk-control rules and the evidence chain, not in sandbox implementation.

## Chapter Summary

- Cut selection by scenario, not by vendor: write down the hard constraints first, then find your row in the six-scenario matrix; star counts stay out of the decision.
- The boundary of combination: stack across layers, never parallel within a layer; the first thing to unify in an organizational rollout is permissions, then tools, then models.
- Permission systems, the skill marketplace, and audit — do not build these three yourself; shared infrastructure is not business differentiation.
- **One sentence to remember**: the five harnesses are not a pick-one-of-five; they are a combination table cut by scenario.

## FinBot in Practice

The FinBot team followed the three phases of Section 33.3 for ten months; the values at the three milestones:

**Phase One (months 1–2, a 5-person pilot).** Unified the execution layer on Claude Code, unified the editing primitive to unique-string replacement (consistent with the three schools compared in Chapter 31), and explicitly did no governance. The editing primitive was unified first because it determines everyone's commit form and failure-retry approach — five people, five styles, and later you cannot even settle "who broke it when the error appeared." Acceptance sign met: each of the 5 people completed one real risk-control report delivery; average investigation time dropped from 25 minutes to 11 minutes.

**Phase Two (months 3–6, expanded to 23 people).** Unified the permission baseline: deny by default plus a whitelist, with three read-only tools authorized by role; audit adopted a DSH-style append-only ledger, one event per tool call (time, tool name, argument summary, result summary, role). Rule conventions were distilled into 14 `SKILL.md` files checked into version control; any modification to one goes through the same review process as code. In this phase `deny_rate` converged from 7.4% to 2.1%, with no unauthorized calls; the ledger replayed the complete decision chain in about ten minutes for each of two dispute investigations — those two replays ended the argument over "whether the ledger is worth building" for good.

**Phase Three (months 7–10, opened to two departments beyond risk control).** Capability packaging: "transaction-flow anomaly scanning" and "rule-base retrieval" were made into versioned packages, distributed uniformly by the platform side; the ledger supports review by source (department / role / rule version). After Phase Three launched, the onboarding cost of a new department dropped from about 3 weeks in Phase Two to 4 days, because the permission baseline and ledger format no longer needed renegotiation. Another account matters just as much: Phase Three wrote no new permission engine or audit system — they reused the host's permission configuration and the append-only ledger format respectively; the only part the team built itself was the risk-control rule packages — a direct cashing-in of Section 33.4's "spend the budget on business differentiation."

One rejected proposal along the way is worth recording: someone suggested building a custom approval flow to integrate with the bank's internal sign-off system. The review bounced it under Section 33.4's criterion — approval flows are shared infrastructure. The final approach instead hooked into the host's hook events plus the bank's sign-off gateway, completed in two weeks, with no new self-maintained surface added.

## Further Reading

- The Five-Layer Coordinate System and the 43-repo hands-on test: Chapter 24, "The Five-Layer Tool Coordinate System"
- The ten combination rules and the stacking matrix: Chapter 28, "Overlap, Combination, and the Runtime Kernel"
- How to fill in the defaults review table: Chapter 32, "Extension Points and the Self-Built Kernel"
- Model and ecosystem selection, financial compliance criteria: Chapter 39, "Selection, Cost, and Financial Compliance"
- OpenCode's expansion of the "model-neutral / code-stays-in-domain" cell: Chapter 34, "OpenCode and the Six-Way Comparison"
