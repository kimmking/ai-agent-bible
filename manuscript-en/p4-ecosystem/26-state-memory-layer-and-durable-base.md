<!-- translated from manuscript/p4-ecosystem/26-状态记忆层与持久底座.md on 2026-11-20 -->
# Chapter 26 The State & Memory Layer and the Durable Base

> **How to read this chapter**: After this chapter you can answer two across-runs questions: what the Agent "remembers" the next time it wakes up (three philosophies: mem0 / beads / letta), and whether anything is "lost" once the process dies (three bases: temporal / inngest / restate). You can also stack these two layers together with the execution layer into a combination that actually runs.
> **Original lectures**: Part 3-17 ~ 3-19 (the state & memory layer), Part 3-26 ~ 3-28 (the durable-execution base)
> **Core takeaway**: **Memory answers "what to remember across runs"; the base answers "what happens when it crashes." Both are plugins, not the foundation — install the loop first, then add them; the order cannot be reversed.**

None of the 18 tools in the previous chapter answers these two questions: will the Agent still remember yesterday's events the next time it wakes up? After the process crashes at step three, where does the workflow resume? This is no oversight — they belong to two other layers: the L4 state & memory layer handles the former, the L1 durable-execution base handles the latter.

First, the verdict: **both layers are easy to buy wrong, because their problems look so "foundational" that people assume heavier is better.** The opposite is true: for the memory layer pick something light (a plugin); for the base pick something that matches your failure rate (most teams never need anything at temporal's weight). There is only one criterion — how high are your failure rate and your forgetting rate?

One more reading tip: the two halves of this chapter look like two topics, but they share one underlying judgment — **"remembering" and "not losing" are both state-management problems, and the first principle of state management is layering**: which state belongs to the context (Chapter 4), which to the memory layer, which to the control plane, which to the base. Putting state in the wrong layer is the common starting point of every incident in this chapter: pack facts that belong in the memory store into the context and the window blows up; write decisions that belong in the audit log into the memory store and they cannot be found when you do the postmortem. "Memory ≠ governance" and "base ≠ control," both recurring throughout this chapter, are aliases of this layering principle.

## 26.1 The State & Memory Layer: mem0 / beads / letta

**The three candidates in this layer represent three very different philosophies: mem0 says "memory is a plugin," beads says "memory is a patch for coding scenarios," and letta says "memory is a platform."** All three statements are true, but they correspond to three entirely different cost structures.

Chapter 6 divides memory into semantic, episodic, and procedural categories and gives a theoretical framework for write and forgetting policies. This layer is the engineering answer to that theory: mem0 uses "extract → store → retrieve" to persist semantic memory across sessions; beads focuses the same idea on coding scenarios; letta simply lets the Agent hold its own state, internalizing memory as a platform capability.

In this layer's name, "state" comes before "memory" for a reason: state is broader than memory. Which step the workflow has reached, which story has been marked done, how many todos remain — these are state, not memory; they belong to the control plane (Chapter 23). This layer handles the information that is **valuable across runs yet should not permanently occupy the context window**. Draw this boundary clearly and none of the three tools' responsibilities gets overestimated.

| Tool | Philosophy | Form | Stars (snapshot 2026-09) | License | Last updated |
|---|---|---|---|---|---|
| mem0 | Memory as middleware | Plugin | 64,674 | Apache-2.0 | 2026-09-04 |
| beads | Memory as a coding patch | Plugin (scenario-specific) | 26,865 | MIT | 2026-09-03 |
| letta | Memory as a platform | Platform (formerly MemGPT) | 24,614 | Apache-2.0 | 2026-08-23 |

### 26.1.1 mem0: Extract, Store, Retrieve — Three Steps, One Closed Loop

**Positioning**. mem0ai/mem0, 64,674 stars (snapshot 2026-09), Apache-2.0, last updated 2026-09-04. Official description: "The Memory Layer for AI Agents. Context that persists. Built for production." It is the most mature choice in this layer's ecosystem, and the key judgment sits right in the lecture's heading — **you can add memory without swapping your control plane**: it is a plugin, not the foundation.

**Minimal closed loop**. Three steps: choose hosted or self-hosted mode (self-hosted is recommended for compliance scenarios); wire two actions, memory read and memory write, into your Agent; validate recall accuracy on a small sample. Financial scenarios need one extra step — sensitive fields in memory must be masked before they enter the store.

**Key features**. Its mechanism is a pipeline: extract facts worth remembering from conversations (for example, "the user prefers PostgreSQL"), persist them to an external memory store (no context-window cost), and recall them by semantics in the next session. Each of the four features maps to one link of the chain: works out of the box (low integration cost), mature ecosystem (the highest star count in this layer), dual hosted/self-hosted modes, semantic recall (retrieval by meaning, not keywords).

This pipeline maps to Chapter 6's three questions: when to write, how much to write, and how to decay. The engineering answer: an explicit write policy beats an automatic one — in financial scenarios "worth remembering" must be an explicit judgment, because automatic extraction also records the noise of intermediate steps; the evaluation metric is recall accuracy, not the size of the store — a large store full of noise is far more dangerous than a lean small one.

**Relationship to the control plane**. Complementary; often stacked with LoopX. The division of labor is clean enough to write directly as an architecture comment: mem0 handles cross-session facts and semantic recall; the control plane handles goals, gating, and the evidence for "why it was decided this way." One inequality here must be written down: **memory ≠ governance** — remembering is not the same as doing right.

**Fit and non-fit**. Fit: you only want to patch a memory weakness, cross-session continuity is the main pain point, and you do not want to swap your existing control plane. Non-fit: you want it for task scheduling, you need governance and gating, or you treat memory as an audit trail.

**Pairings**. LoopX + mem0 is the recommended stack: process state belongs to LoopX, semantic memory to mem0; Ralph + mem0 adds cross-round memory to a minimal loop; it conflicts with no execution layer and can be cut in crosswise.

**Pitfalls and guardrails**. Three pitfalls. First, role confusion: memory is not governance; installing mem0 does not make the Agent err less. Second, recall quality depends on embeddings, and **a wrong recall is more dangerous than no recall** — a false fact enters the context carrying the authority of "memory," which is harder to correct than a blank. Third, compliance: when sensitive information enters the memory store, financial scenarios must mask and encrypt it.

**One line to remember**: mem0 is a plugin — it works as soon as it is installed, but it will not make decisions for you.

### 26.1.2 beads: Built Only for Coding Agents — Focus Buys Fit

**Positioning**. gastownhall/beads (formerly steveyegge/beads), 26,865 stars (snapshot 2026-09), MIT, last updated 2026-09-03. One sentence of official description says everything about its positioning: "A memory upgrade for your coding agent." It is more focused than mem0: it does not build memory for general Agents, only for coding Agents. That is exactly why it spread so fast among developers.

**Minimal closed loop**. Three steps: complete installation and initialization on your development machine; let it ride along with your existing coding Agent for one round; compare before and after — are rounds actually more continuous now? The before/after difference fits in one sentence: before the retrofit, every new session re-read the code and re-guessed the intent; after it, the previous round's decisions and progress are remembered, and the work continues from there.

**Key features**. Coding-Agent only (serves coding scenarios alone; high fit), long-horizon memory (aimed at retrofit tasks that run for a long time), lightweight integration (usable without refactoring your existing process), popular community (second-highest star count in this layer).

It also proves a selection principle along the way: **focus buys fit**. General-purpose memory must cover every scenario, so every memory entry has to carry enough context to be recalled correctly; coding memory only needs to answer three questions — what was done this round, why it was done that way, and where to pick up next. Once the problem domain narrows, both writing and recalling get simpler. The same principle appeared once in Chapter 25, between goose (extensible) and codex (lightweight): capability surface and fit are often two sides of the same coin.

**Relationship to the control plane**. Complementary; coding-Agent only. It still does not know "should we stop, how much more can we spend" — remembering "what was done" is not the same as judging "what should be done." The boundary is identical to mem0's; only the scenario is narrower.

**Fit and non-fit**. Fit: your coding Agent loses memory across rounds, you want a low-integration-cost memory option, and you focus on coding without needing general memory. Non-fit: you need general Agent memory (pick mem0 for that), you need governance and gating, or you need audit-grade traceability.

**Pairings**. Ralph + beads is the most common light pairing (minimal loop + coding memory); LoopX + beads keeps governance and memory responsibilities from overlapping; gastown + beads come from the same gastownhall organization — territory and memory come as a set.

**Pitfalls and guardrails**. Rename: steveyegge → gastownhall; searching the old name finds nothing. Boundary: it only solves memory; do not expect scheduling or governance from it. Expectations: **memory quality accumulates; the first round shows no gains** — it records "what this round did," so the evaluation window must span at least three rounds.

**One line to remember**: memory is a plugin, not the foundation; what to do after remembering still takes a control plane.

### 26.1.3 letta: Not a Plugin but a Stateful Platform

**Positioning**. letta-ai/letta, 24,614 stars (snapshot 2026-09), Apache-2.0, last updated 2026-08-23. Formerly MemGPT. Official description: "Platform for stateful agents: AI with advanced memory that can learn and self-improve over time." It takes the other road: not a memory plugin but a stateful Agent platform — the Agent itself holds state and can self-improve.

**Minimal closed loop**. The first step is not installation; it is answering a multiple-choice question: do you need a "plugin" or a "platform"? If you only want to patch memory, mem0 and beads cost far less. Once you decide on the platform: deploy the service and connect a model; validate state continuity with one long-horizon task.

**Key features**. Stateful Agents (state is resident; it does not vanish with the session), self-improvement (learns and adjusts from historical interactions), platform form (runs as a service with complete capabilities), academic lineage (born from MemGPT research).

"Self-improvement" deserves a sentence of its own, because it is double-edged: an Agent learning and adjusting from history is a capability, but it also means **behavior drifts** — a habit learned last quarter may already be wrong this quarter. Adopting the platform means accepting the premise that "behavior will change," and treating regression evaluation (Chapter 10) as a necessity, not an option. A team without evaluation driving letta is driving a car that retunes its own throttle onto the open road.

**Relationship to the control plane**. Adjacent layer; a platform, not a plugin. It does not conflict with LoopX, but the responsibilities are easy to blur: both involve "state" — one manages Agent-level memory and self-improvement, the other manages process-level goals and quotas. **Stateful ≠ governed** — persistent state does not mean controllable decisions.

**Fit and non-fit**. Fit: you need a long-running stateful Agent service, you accept platform deployment and operations, and you need self-improvement. Non-fit: you only want to add memory to an existing harness, you cannot take on more operations burden, or all you want is loop governance.

**Pairings**. letta + external governance (the platform brings its own state; governance still needs to be bolted on); either/or with mem0 — want a platform, pick letta; want a plugin, pick mem0; running it alongside LoopX is not recommended: different layers, but both involve state, so the responsibilities must be written down clearly.

**Pitfalls and guardrails**. Three pitfalls. Platform form equals operations burden: deployment, monitoring, and upgrades all cost. "Stateful ≠ governed" is the assumption most easily written into a proposal and most easily wrecked. Do not use it as a memory plugin — it is a platform, with an integration cost far above mem0's; the reason for adopting it must be stronger than "we want memory."

**One line to remember**: being stateful is a capability and an operations burden; first ask yourself whether you want a plugin or a platform.

### 26.1.4 The Three Philosophies Compared, and the Mapping to Chapter 6

Put the three tools back into Chapter 6's framework and the choice becomes very direct.

| Dimension | mem0 | beads | letta |
|---|---|---|---|
| Where memory lives | External memory store | External (coding scenarios) | Inside the Agent |
| Who writes it | Extraction pipeline | Follows coding rounds | The platform itself |
| Integration cost | Low | Low | High (deployment and ops) |
| Maps to Chapter 6 | Semantic memory persistence | Episodic memory (project-level) | All three memory types as a platform |
| Relation to the execution layer | Cross-cutting compatible | Cross-cutting compatible | Self-contained |

Chapter 6 said memory is "context at write time" and retrieval is "memory at read time." All three tools validate that sentence, but in different postures: mem0 and beads make writing and reading two explicit actions that the Agent invokes explicitly each time; letta hides writing and reading inside the platform, and the Agent "just naturally remembers." The former is controllable and auditable; the latter is smooth but a black box — **this trade-off has no right answer, only whichever your governance requirements permit.**

Now look at an anti-pattern from the other side: **choosing letta for "it might be useful someday."** The platform's operations cost is paid every day, while self-improvement is a capability the vast majority of business systems never use. The right question in selection is not "which is more advanced" but "is my pain point cross-session amnesia, or the need for a resident stateful service?" The former needs only a plugin; only the latter justifies a platform.

Finally, one acceptance criterion that applies to all three: **the launch acceptance test for a memory layer measures not "can it store" but "does it recall accurately."** The method: prepare a set of probe questions — each one mapped to a fact you are confident was written in — and check whether the recall results hit them and whether they drag back things they should not. Maintain the probe set alongside the memory store; this is Chapter 10's evaluation mindset transplanted into the memory layer.

## 26.2 The Durable-Execution Base: temporal / inngest / restate

**The question this layer answers: what happens when it crashes.** All three give the same answer — durable execution: workflow state is written to disk, and after a process crash it resumes from the breakpoint instead of rerunning from the start.

Unpack that semantics first, because it is the easiest part of this chapter to leave vague. Take a workflow A → B → C; the start and end of every step are written to an **append-only event log**. After the process crashes midway through B, the restarted process reads the log first: it sees "A completed" and skips A; it sees "B started" but no "B completed," so it resumes from B's breakpoint. That is everything Figure 26-1 draws.

![Figure 26-1 The durable execution state machine](../../figures-en/fig-26-1.svg)

But replay itself raises two new questions, and the answers are not in the base — they are in the code you write:

- **Idempotency**: replay must not duplicate side effects. B is a debit; on replay it must not debit twice — the judgment key must be checked for duplicates before execution. The base guarantees "B will be executed again"; it does not guarantee "executing twice equals executing once."
- **Compensation**: external effects that already happened must be reversible. A deleted a resource; after the crash and replay you want to switch approaches, so that resource must be deletable back. Actions that cannot be undone (sending money, sending notifications) belong after human approval.

Only all three together form the complete engineering answer to "what happens when it crashes." All three bases provide the first piece (the log and replay); the other two are always your own code.

One counterexample shows what it costs to lack a base. Teams without an event log recover from crashes by one of two means: rerun the whole workflow — the money A already debited gets debited again, with downstream "reject duplicates" as the safety net, and when the net fails it is a monetary loss; or rely on in-memory variables — the process dies and the variables vanish, so recovery equals guessing. Both fail inelegantly: the former errs by duplication, the latter errs by invention. The event log turns "recovery" from a guess into a deterministic read operation. That is the base's entire value — and its entirety.

| Tool | Positioning | Stars (snapshot 2026-09) | License | Operations form |
|---|---|---|---|---|
| temporal | The industrial standard for durable execution | 22,816 | MIT | Self-managed cluster |
| inngest | Serverless durable steps | 5,805 | NOASSERTION (license per repo LICENSE; to re-verify — Appendix D) | Hosted / serverless |
| restate | Fault tolerance built into the base | 4,375 | NOASSERTION (license per repo LICENSE; to re-verify — Appendix D) | Self-hosted, lighter |

### 26.2.1 temporal: Use It for "Not Losing"; Use LoopX for "Control"

**Positioning**. temporalio/temporal, 22,816 stars (snapshot 2026-09), MIT, last updated 2026-09-04. Official description: "Temporal service — durable execution for resilient applications." It is the industrial standard for durable execution. The lecture's contrast is worth remembering verbatim: **use temporal for "not losing," use LoopX for "control"** — it and the control plane solve two different problems.

**Minimal closed loop**. The first step is evaluation, not deployment: does your workflow truly need durable execution? Once you are sure: deploy the temporal service (or start with the local development version); rewrite one long process as a workflow and verify crash recovery. Operations complexity is the main cost of adopting it — do not skip that step.

**Key features**. Crash-recoverable (continues from the breakpoint even after the process dies), event sourcing (the whole workflow is replayable and auditable), multi-language SDKs (Python / Go / Java / TS), industrially proven (validated in large-scale production environments).

Event sourcing also has an often-underestimated byproduct: the audit dividend. The log is append-only and every step is replayable, which exactly meets the traceability requirement of financial scenarios — when something goes wrong, you can replay every step's inputs and outputs exactly as they were. But add one boundary note: it records "what happened," not "why it was decided that way"; the latter still relies on the control plane's decision trail. Only the two logs read together make complete postmortem material.

**Relationship to the control plane**. Different problem domains; it can serve as the state base. It manages durability (no state lost in a crash), replay (event sourcing), and step-order orchestration; the control plane manages semantics (what to do next), gating (when to stop), and handoffs (Human-in-the-Loop). The two can be stacked: LoopX's state kernel can use temporal as its base.

**Fit and non-fit**. Fit: the workflow must not lose state, you need event sourcing and replay, and you have operations capacity to support it. Non-fit: you only want to govern an Agent's loop, you have no operations resources, or all you want is semantic-level governance.

**Pairings**. LoopX + temporal (state kernel + industrial base); temporal + any harness (no conflict with the execution layer); if it feels too heavy, use inngest or restate — pick one of three within the layer.

**Pitfalls and guardrails**. Operations: deployment and operations are complex; the adoption cost is more than code. Misplacement: **it is not Agent-specific**; it does not know what "what to do next" means — that semantic judgment lives in the control plane, always. Overkill: do not introduce it for short workflows; bringing a sledgehammer to crack a nut is this layer's most common waste.

**One line to remember**: durability and judgment are two different things; do not expect one tool to cover both.

### 26.2.2 inngest: Durable Execution without Building It Yourself

**Positioning**. inngest/inngest, 5,805 stars (snapshot 2026-09), license NOASSERTION, last updated 2026-09-04. Official description: "Run stateful step functions and AI workflows on serverless, servers, or the edge." The positioning is clear: if you want durable execution but do not want to operate temporal's entire apparatus — look at it.

**Minimal closed loop**. First confirm the license (NOASSERTION) is usable in your scenario; then define a multi-step function with the official SDK; finally verify failure retry and resumption from the breakpoint. If you use the hosted form, add one more step: evaluate cross-border data transfer and compliance.

**Key features**. Step functions (each step persists and retries independently), serverless (no cluster to operate yourself), AI-friendly (suited to long-running AI steps), lightweight (faster to adopt than temporal).

**Relationship to the control plane**. Adjacent layer; temporal's lightweight alternative. Same layer, same responsibilities: it manages durability, retries, and the operations form; it does not manage semantics, gating, or Human-in-the-Loop. Its difference from temporal is not the capability model but the **operations form** — not "new versus old" or "good versus bad," but "who operates it": self-managed cluster, pick temporal; hosted service, pick inngest. This division is far more reliable than dividing by star count or feature lists.

**Fit and non-fit**. Fit: you want durable execution with light operations, AI workflow scenarios, and you accept platform dependency. Non-fit: you require fully self-built and controllable, you need semantic-level governance, or the license review has not passed.

**Pairings**. inngest + any harness (base and execution layer do not conflict); LoopX + inngest (durable execution holds up long-horizon state); either/or with temporal — heavy operations, pick temporal; light operations, pick inngest.

**Pitfalls and guardrails**. Platform dependency: the hosted form requires evaluating cross-border data transfer and compliance. License NOASSERTION — confirm before commercial use. Boundary: it makes no semantic judgments; do not treat it as a control plane.

**One line to remember**: the base can be bought or borrowed; judgment can only be built yourself.

### 26.2.3 restate: Fault Tolerance as a Base Capability

**Positioning**. restatedev/restate, 4,375 stars (snapshot 2026-09), license NOASSERTION, last updated 2026-09-03. Official description: "The platform for building resilient applications that tolerate all infrastructure faults." Its slogan is blunt: let applications tolerate every infrastructure fault — fault tolerance is a base capability, sparing you from writing piles of compensation logic for distributed failures.

**Minimal closed loop**. Confirm the license and deployment form; pick a failure-prone process as the pilot; compare the amount of compensation code before and after adoption — this is its most honest benefit metric. If the compensation code did not shrink, you are using it wrong.

**Key features**. Built-in fault tolerance (failure recovery is the platform's job; no hand-writing), durable execution (state is recoverable), relatively lightweight (more focused than temporal), fault transparency (business code is written along the normal path).

The "delete compensation code" benefit metric deserves unpacking. Built-in fault tolerance means the retry wrappers, compensation transactions, and state-reconciliation logic you used to hand-write can be deleted — however many lines you delete is however much it carried for you. It is also the most honest way to evaluate it: pilot a failure-prone process and count the difference in that code before and after adoption; a difference near zero means your process never needed it.

**Relationship to the control plane**. Adjacent layer; fault tolerance first. It manages fault tolerance, recovery, and business-code simplification; semantics, gating, and handoffs remain in the control plane. **Fault tolerance is a base capability, not a governance capability** — an application that does not crash has not thereby decided correctly.

**Fit and non-fit**. Fit: distributed failure handling is a real pain point, you want lightweight durable execution, and you accept a smaller community. Non-fit: you need a mature large community (pick temporal), you need semantic governance, or the license review has not passed.

**Pairings**. restate + any harness (base and execution layer decoupled); one of three with temporal / inngest (choose by operations tolerance); + a control plane — durability belongs to the base, judgment to the control plane.

**Pitfalls and guardrails**. Community: 4.4k stars is relatively small; documentation and cases are scarcer than temporal's, and you may end up reading the source yourself when problems arise. License NOASSERTION — confirm before commercial use. Boundary: it is not a governance tool; fault tolerance does not equal controllable decisions.

**One line to remember**: the base answers "what happens when it crashes"; the control plane answers "should this continue."

### 26.2.4 Picking One of Three Bases: Choose by Failure Rate and Operations Capacity, Not by Stars

The differences among the three compress into one decision table.

| Your situation | Pick | Why |
|---|---|---|
| The workflow cannot lose state + you have an operations team | temporal | Industrial standard; event sourcing complete |
| Want durable execution but no operations staff | inngest | Serverless form; fast to adopt |
| Failures are frequent + you want to delete compensation code | restate | Fault tolerance built in; business code stays clean |
| The workflow finishes in minutes | None of them | Do not put a base under short workflows |

The last row matters most. A base's value is proportional to **workflow duration and the cost of failure**: a two-minute workflow whose failure just means rerunning gains nothing but burden from a base. Chapter 24 said "add one at a time"; in this layer that means — the base is always the last layer you add, and before adding it, first prove "things are actually being lost."

If you decide to pilot, the method matters too: pick a workflow where **failures have actually happened**, not one that merely might fail hypothetically. The former's crash scene can be carried straight into the rewritten workflow, and the validation result is credible; the latter only proves "recovery works in a demo," and every failure in a demo is a dignified one. At the end of the pilot there is exactly one acceptance question: kill that workflow's process manually — after restart, where does it resume, and what was lost? Whatever you cannot answer is the part neither the base governed nor you wrote — precisely the lesson idempotency and compensation must make up.

## 26.3 Combination Patterns: Memory Layer × Base × Execution Layer

**This section puts the six tools into one combination map. The rules have not changed: stack across layers; within a layer, pick one.**

| Layer | Candidates | Within-layer rule |
|---|---|---|
| L4 memory | mem0 / beads / letta | mem0 and beads can coexist by scenario (general vs. coding); letta is either/or with the other two |
| L1 base | temporal / inngest / restate | Pick one of three, by operations form |
| L2 execution layer | The six tools of Chapter 25 + the three kernels | Stackable with both layers of this chapter |

Three stacking rules, each learned from a real stumble:

**Rule one: the loop first, memory after.** The memory layer's benefits depend on "having something to remember" — without a stable loop running, the memory store holds only scattered conversation fragments. The rollout order matches Chapter 24's four steps: add the loop only → add exit detection → add memory → add governance. Teams that jump straight to step three always end up backing out.

**Rule two: keep memory and audit in separate ledgers.** mem0's memory store is not an audit log. Audit demands "every decision traceable and tamper-proof"; memory demands "recall by semantics, mergeable and forgettable" — the two goals make opposite storage demands (one append-only, one needs tidying). Using a memory store as audit evidence is like writing medical records with an eraser. By the same logic, the control plane's quota and gate data must not live in the memory store either — what they need is deterministic reads and writes, not semantic recall.

**Rule three: choose a base by failure rate, not by stars.** temporal's 22,816 stars and inngest's 5,805 stars differ by a factor of four, but they serve different operations forms. Your decision inputs are only three: workflow duration, the cost of failure, and operations headcount.

Beyond the three rules there is also a "what comes when" table, asked about even more often than the rules: what to add, and when.

| Stage | What to add | Criterion |
|---|---|---|
| Step 1 | The loop only (L3 / L2) | A stable task is running |
| Step 2 | Exit detection and quotas | It can run, and it can stop |
| Step 3 | The memory layer (mem0 / beads) | It is genuinely re-querying and re-guessing |
| Step 4 | The base (the temporal family) | Things are genuinely being lost, and the loss is expensive |
| Step 5 | A platform (the letta kind) | A resident stateful service is genuinely needed |

One counterexample closes this section: a team deployed temporal and letta first, with no loop in place at all — two weeks later they owned two idle operations burdens. The postmortem verdict was one sentence: **these two layers are worth paying for only after the facts "ran for a long time, crashed a few times, forgot a few times" already exist.** Tools do not create problems; they only solve them.

View this chapter inside the Five-Layer Coordinate System: L4 and L1 sandwich the middle three layers — above sits the L3 control plane (what to do next), below sits the L2 execution layer (who does the work). Memory and durability are both **supporting** layers: they produce nothing directly, but without them the middle two layers collapse in two directions — horizontal collapse (discontinuity across runs) and vertical collapse (a crash wipes everything to zero). That is also why, in the rollout order, they come after the loop and before governance: governance (quotas, audit) presupposes "something that can keep running," and keeping running depends on these two layers.

## Chapter Summary

- Three philosophies of the memory layer: mem0 turns memory into a plugin (extract → store → retrieve), beads focuses it on coding scenarios, letta turns it into a platform; if a plugin suffices, do not move up to a platform.
- The complete answer of durable execution comes in three halves: the event log keeps state from being lost, idempotency keeps side effects from duplicating, compensation keeps effects reversible — the last two halves live forever in your own code.
- The combination iron rules stand: stack across layers, pick one within a layer; keep memory and audit in separate ledgers; choose the base by failure rate.
- **One line to remember**: memory answers what to remember across runs, the base answers what happens when it crashes — the loop first, then add them.

## FinBot in Practice

FinBot's memory need originated in one concrete incident: for the same transaction, the specialist asked about it once on Monday, and on Thursday the Agent re-pulled the transaction history from scratch — and reached an intermediate conclusion inconsistent with Monday's. Following this chapter's method, the team did three things.

Step one: install mem0 self-hosted (compliance requires data to stay inside the intranet) and wire in two explicit actions — write a summary when an investigation ends, recall by account when one begins. The write policy is explicit: only "conclusive facts of this case's investigation" may enter the store; exploratory queries along the way are never recorded. Before launch, recall was validated with 30 probe questions: 28 hits, 2 false recalls — both coming from expired old rules, fixed by adding timestamp-based filtering to memories. Before/after: duplicate queries dropped from an average of 3.2 per investigation to 1.1, and Thursday's intermediate conclusions no longer contradicted Monday's.

Step two: take the "audit trail" out of mem0 — decision rationale goes into a separate append-only log, and mem0 stores only tidy-able semantic facts. This boundary paid off three months later in a regulatory inspection: the auditor asked "why was the conclusion A at the time," and the answer was in the audit log, not in memories that might already have been merged.

Step three was the base decision. After evaluating, the team **did not adopt temporal**: FinBot's single investigation averages 25 minutes, and the cost of rerunning a failure is low — it fails the "long workflow that cannot lose state" test. They redirected that budget to exit detection and quotas. This "not choosing" proved more correct than any "choosing" — because the base's biggest cost is not the license; it is operations.

| Decision point | Choice | Rationale |
|---|---|---|
| Memory form | mem0, self-hosted | Data stays inside the intranet; the pain point is cross-session amnesia |
| Memory vs. audit | Stored separately | Append-only and tidy-able are opposite storage requirements |
| L1 base | Not adopted for now | Short workflows, cheap reruns; the failure rate cannot justify the operations cost |

## Further Reading

- The theoretical framework of memory (semantic / episodic / procedural): Chapter 6, "Pillar Three: Memory Engineering"
- The read/write relationship between the context window and memory: Chapter 4, "Pillar One: Context Engineering"
- The execution layer and the control plane (this chapter's lower and upper neighbors): Chapter 25, "A Tour of Execution-Layer and Control-Plane Tools"
- General orchestration frameworks (L5, this chapter's upper layer): Chapter 27, "General Orchestration Frameworks"
- The final convergence of the combination rules: Chapter 28, "Overlap, Combination, and the Runtime Kernel"
