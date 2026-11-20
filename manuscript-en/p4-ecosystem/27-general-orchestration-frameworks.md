<!-- translated from manuscript/p4-ecosystem/27-通用编排框架.md on 2026-11-20 -->
# Chapter 27 General Orchestration Frameworks

> **How to read this chapter**: After this chapter you can answer one L5 question: when you need a framework like langgraph, crewAI, or OpenHands and when writing the loop directly is enough — and why autogen, with the highest star count, is precisely the one that least belongs in a new project.
> **Original lectures**: Part 3-29 ~ 3-32 (langgraph / crewAI / OpenHands / autogen)
> **Core takeaway**: **Frameworks answer "how to build"; the control plane answers "how to govern." Before picking a framework, ask: "Is your complexity real, or imagined?"**

L5 is the top of the Five-Layer Coordinate System: general orchestration frameworks, answering "how to put an agent together." Its relationship to the earlier chapters must be stated first: it does not solve "what to do next, when to stop" (that is L3), does not solve "what to remember across runs" (that is L4), and does not solve "what happens when it crashes" (that is L1). **What frameworks raise is the speed of assembly, not the certainty of running long.**

This chapter covers four frameworks; the last one (autogen) has stopped being updated, yet it may be the most instructive of the four — it used 60,795 stars to prove that star count and availability are two different things.

One more opening judgment: star counts in this layer are generally high — OpenHands 86k, autogen 60k, crewAI 58k, langgraph 41k; apart from the L3 leader ruflo (70k) and the L4 leader mem0 (65k), they sit above the rest of the L3 and L4 tools overall. The reason is the same one behind the execution layer's star-drawing power in Chapter 25: **assembly is everyone's first step; governance is the second step of the few.** First-step choices naturally gather crowds; second-step choices test engineering judgment. So this chapter should be read in reverse: read the selection principles in Section 27.5 first, then the four frameworks — reading with the question "do I need a framework at all" yields more reliable conclusions than reading with "which framework do I pick."

![Figure 27-1 Where the four frameworks sit in the "abstraction level × governance capability" quadrants](../../figures-en/fig-27-1.svg)

## 27.1 langgraph: Graph-as-Code

**Positioning**. langchain-ai/langgraph, 41,023 stars (snapshot 2026-09), MIT, last updated 2026-09-03. Official description: "Build resilient agents." It is the representative of graph orchestration: draw the process as a graph, and it becomes controllable and observable. The lecture's one-line positioning is worth remembering verbatim — **structure the Agent process with a graph — it solves structure; the control plane solves time.**

**Minimal closed loop**. Three steps: define nodes and edges with the official package; get one process with conditional branches running; add a governance layer only when you need it to run long. Every step before the third is a structure problem — what the nodes are, how the edges route, how state flows; only the third step enters the time dimension.

**Key features**. Four of them: graph structure (the process is explicit and controllable), state machine (state transitions are observable and replayable), mature ecosystem (backed by the LangChain family), observability (process visualization and tracing). The first two are its substance; the last two are its ecosystem dividend.

**Mechanism, expanded**. Its core model is "nodes + edges + state": nodes are functions, edges are transition rules, and state is an object flowing through the graph. On FinBot: four nodes — retrieve, generate, validate, output — with conditional edges deciding that when transactions exceed 200 the flow takes the batching branch, and when a high-risk rule is hit it jumps straight to the escalate-to-a-human node. This is exactly the engineering implementation of the StateGraph model from Chapter 8 — Chapter 8 explains "why"; this section explains "what to write it with."

Three engineering details decide whether you use it well. First, **write nodes as pure functions wherever possible**: take state in, output a delta, and never quietly read global variables. Only then does graph replay mean anything — replay's essence is "walking the same state sequence again," and side effects hidden in nodes turn replay into theater. Second, **give every loop edge a circuit-breaker exit**: expressing "if validation fails, go back to the generate node" in a graph feels natural, but that loop edge must have a cap, or it is the runaway loop Chapter 3 warned about, merely redrawn. Third, **put the graph definition under version control**: the graph is code; changing it goes through review — because the graph's shape is the business process, and changes to it should require the same approval level as business code.

**Relationship to the control plane**. Not a replacement; complementary across layers. langgraph governs "form": nodes and edges, state transitions, process visualization; LoopX governs "time": state across days of running, quotas, human-machine tiering. However clearly a graph is drawn, it cannot answer "after running for three days, who decides whether it continues or stops." The lecture's combinations are stated directly: langgraph + LoopX (structure to the graph, governance to the control plane), + mem0 (a graph process with external memory), + temporal (graph structure + a durable-execution base). The third pairing deserves attention: with graph structure on a durable-execution base, the execution state of every node in the graph can be written to disk — this is the natural interface between Chapter 26's durable execution and graph orchestration.

**Fit and non-fit**. Fit: the process structure is complex and needs explicit definition, you are already in the LangChain ecosystem, and you need process observability. Non-fit: you only want long-run governance, you cannot afford the thickness of the abstraction layer, or you need vendor neutrality.

**Pitfalls and guardrails**. Three: thick abstraction levels — debugging must cut through multiple layers; out-of-bounds use — do not use it to govern long runs; long-horizon governance is not its design goal; and lock-in to the LangChain ecosystem, making a stack change expensive. The first is the most underestimated: when your graph misbehaves, the localization path runs through four layers — "inside the node → edge judgment → the state object → the framework runtime" — each with its own log format. The guardrail is one rule for debugging: look at the edges first (did a transition judgment go wrong?), then the nodes (did something go wrong inside a function?), and only last suspect the framework — with the order reversed, you get lost in framework source code.

**One line to remember**: the graph solves structure, the control plane solves time — however clearly the structure is drawn, running long still needs a layer that governs time.

A division-of-labor table nails down Section 27.1's conclusion. Three things inside the same process belong to three different places; mix them and you have the starting point of an incident:

| Thing | Governed by | Form |
|---|---|---|
| Which edge to take after this step finishes | langgraph | Edges and conditions in the graph definition |
| Whether to stop when this step overspends | LoopX (L3) | Quotas and gating |
| Which file this step changed | The execution layer (L2) | Tool calls |

The three rows correspond to three different error severities: an error in row one is a logic bug, in row two it is runaway cost, in row three it is a security incident. langgraph users most easily stuff row two into the graph as well — writing "if over budget, return early" inside a node. It runs, but the budget judgment is now scattered across nodes and the quota is no longer the single source of truth; the correct approach is that nodes handle structure only, and the timeout judgment is made by the control plane outside the graph.

## 27.2 crewAI: Roles Are an Organizational Metaphor, Not a Control Mechanism

**Positioning**. crewAIInc/crewAI, 58,067 stars (snapshot 2026-09), MIT, last updated 2026-09-04. Official description: "Framework for orchestrating role-playing, autonomous AI agents." It organizes multi-agent work with the metaphor of "roles + division of labor + collaboration": researcher, analyst, reviewer — each role has a role and a goal, and tasks flow between roles. Extremely fast to pick up, with rich community cases.

**Minimal closed loop**. Three steps: define roles and goals; chain the task flow and get it running; add explicit validation on the critical path — do not rely on role conscience alone. The third step is the essence of this section, and the one most tutorials skip.

**Key features**. Role abstraction (an intuitive, easy-to-understand division-of-labor model), fast onboarding (a gentle learning curve), large community (58k stars, abundant cases), collaborative flow (tasks move between roles).

**Key judgment**. The crewAI lecture contains the heaviest sentence of the whole chapter: **roles are an organizational metaphor, not a control mechanism.** They let you hand out the work; they do not guarantee the work is governed. A metaphor being easy to understand does not make behavior controllable — the role name "reviewer" contains "review," but that does not mean it will actually reject a substandard deliverable; a real rejection must be decided by an explicit rule, not by the role "feeling" it should reject. This sentence matches Chapter 7's conclusion: multi-agent determinism comes from handoff contracts, not from role-play.

How do you retrofit the metaphor into a mechanism? Three moves. First, define **decidable acceptance conditions** for each role's output (the predicates of Chapter 2), so the "reviewer" has grounds to review. Second, handoffs between roles go through **structured deliverables**, not free text — the next leg reads a schema-validated object. Third, add **hard exits** to critical judgments — when failed reviews hit the cap, the process either escalates to a human or terminates; there is no "one more round of negotiation." Only with all three moves in place do crewAI's ease of use and determinism hold at the same time.

**Relationship to the control plane**. Not a replacement. crewAI handles division of labor, collaboration, and fast assembly; the control plane handles governance, explicit judgment, and the audit trail. Combinations: crewAI + external governance (division of labor to roles; governance added separately); + guardrails constraining each role's actions; + mem0 so roles share memory. One caution on the shared-memory pairing: when multiple roles write the same memory, the merge rule for conflicting writes must be set first — otherwise "the conclusion the researcher just overturned" gets overwritten back by "the analyst's old conclusion."

**Fit and non-fit**. Fit: multi-agent division-of-labor scenarios, the need to prototype quickly, and no high requirement for process determinism. Non-fit: financial-grade determinism requirements, hard cost ceilings, or audit-grade traceability.

**Pitfalls and guardrails**. Three: collaboration determinism is weak — do not hand critical judgments to "negotiation"; there are no quota gates — long-run costs need external attachment; and a metaphor is not a mechanism — easy to understand does not mean controllable. The second is amplified in multi-agent settings — four roles each burning tokens, and with no quota the cost burns at four times the speed. Setting a separate budget cap for each role is the first guardrail of multi-agent scenarios.

**One line to remember**: division of labor raises efficiency; governance is what keeps things from going wrong.

Here an anti-pattern must be put up on a signpost: **treating role count as architecture.** The most common crewAI misuse we have seen lines up seven roles — "analyst, reviewer, researcher, architect, tester..." — and has them speak in turn. More roles mean more handoff surfaces, and every handoff surface is a place that can go wrong; meanwhile the benefit (diversity of perspective) diminishes rapidly after the third role. Chapter 7 gave the checklist: **a single Agent with good tools is often better than multiple Agents**, unless you need all three of context isolation, specialization, and parallelism at once. crewAI makes multi-agent too easy, which is exactly why people forget to ask "do we need multi-agent at all."

The correct usage presses the role count to a minimum: if two prompts can solve it, do not use two agents; if you do use two roles, the handoff must have an explicit contract. The value of role-ification is "making the expression of division of labor cheap," not "making division of labor itself cheap" — not a single one of the real costs of division of labor (handoffs, consistency, cost amplification) goes away.

## 27.3 OpenHands: The Platform Answers "What Can Be Done"

**Positioning**. OpenHands/OpenHands (formerly OpenDevin), 86,132 stars (snapshot 2026-09), MIT, last updated 2026-09-04. Official description: "OpenHands: AI-Driven Development." The highest star count of the four, taking the platform route: sandbox, multi-agent, a complete development environment. Its lecture positioning is a matched pair — **the platform answers "what can be done"; the control plane answers "do we dare run it."**

**Minimal closed loop**. Step one: evaluate deployment cost (the platform is heavy). Step two: run one complete task end to end in the sandbox. Step three: add a governance layer when you need it to run long. Note that step one is already "evaluate the cost" — the ticket to the platform route is not the license; it is operations.

**Key features**. Complete platform (development and runtime environment in one), sandbox isolation (a securely isolated execution environment), multi-Agent (orchestration inside the platform), large community (86k stars).

The three characters of "platform-ization" deserve unpacking, because it is the heaviest form choice of the four. A platform means it ships its own runtime: commands run in its sandbox, the file system is its to manage, agent orchestration is built in. What you get is "a complete environment out of the box"; what you pay is three things: operations (someone must watch the service), customization freedom (deep customization means a fork), and portability (your process definitions grow on its platform; moving them means rewriting). These three correspond to the heaviest tiers on Chapter 32's "five tiers of programmability" spectrum.

**Relationship to the control plane**. Not a replacement. OpenHands handles the environment (sandbox and tools), capability (what can be done), and orchestration (multi-agent inside the platform); the control plane handles governance, cross-day runs, and Human-in-the-Loop. One corollary holds across the whole chapter: **the more complete the capability, the less constraints can be absent** — the larger the platform's action space, the more someone must set boundaries. The sandbox answers "what can it touch," not "should it do this"; the former is isolation, the latter is governance, and neither of the two gates can be missing.

**Fit and non-fit**. Fit: you need a complete AI development platform, you can carry deployment and operations, and tasks close the loop inside the platform. Non-fit: you only want lightweight loop governance, you have no operations resources, or you need to embed into an existing harness. The third deserves expansion: if you already have opencode or claude-code running, adding OpenHands means maintaining two execution environments in parallel — that is not a selection problem; it is duplicated construction.

**Pairings**. OpenHands + LoopX (platform is platform; governance is governance); + guardrails constraining in-platform actions; inventory your existing assets before adopting — if you already have a platform, do not build another one.

**Pitfalls and guardrails**. Three: the platform is heavy — deployment and operations costs cannot be ignored; it does not handle cross-day runs — long-horizon governance needs external attachment; and it may overlap with your existing platform — inventory first, before adopting. One hidden cost of the first is "upgrades": version upgrades of platform-grade tools often drag sandbox images and dependencies along, and the team needs someone dedicated to watching them.

**One line to remember**: the platform multiplies what "can be done" — and makes "do we dare" matter more.

Put OpenHands and Chapter 25's ready-made CLIs into one table and the platform route's trade-offs become completely clear:

| Dimension | Ready-made CLI (opencode et al.) | Platform (OpenHands) |
|---|---|---|
| Onboarding | Use right after install | Requires deployment |
| Sandbox | Per configuration or external | Built in |
| Customization depth | hook / plugin level | fork level |
| Portability | Process lives outside; easy to move | Process lives inside the platform; hard to move |
| Fit for | Embedding into an existing workflow | A standalone product line |

The table has no winner column, because the two routes serve different organizational states — it is the L5 version of the same logic as the table in Section 25.3.4 of Chapter 25. The key question for judgment: **is your Agent platform a "tool" or a "product"?** For a tool, pick the light one; only a product justifies keeping a platform.

## 27.4 autogen: Lessons from a 60k-Star Project That Stopped Updating

**Positioning**. microsoft/autogen, 60,795 stars (snapshot 2026-09), license CC-BY-4.0, last updated 2026-04-15. It is this chapter's — possibly this whole book's — most important **negative example**: 60k stars, yet already converted to maintenance mode, with updates stopped since 2026-04. Re-checked on 2026-11-20 (Grade A · official documentation): the repository has been **formally archived**; the official position points to the successor **Microsoft Agent Framework** (GA 1.0 in 2026-04, carrying forward both the autogen and Semantic Kernel lines), and an official migration guide is provided. Its reminder to anyone selecting tools: look at the last-updated date, not the star count.

**What it once was**. Microsoft's multi-Agent programming framework, centered on conversational collaboration: multiple agents advance tasks through conversation, working alongside the Microsoft stack. Rich in materials and cases; historically one of this layer's representative projects.

Its collaboration mechanism is worth a note, because it is a complete implementation of Chapter 7's "group-chat topology": multiple agents speak in one conversation, each sees the others' outputs, and tasks advance by speaking order and assignment. The mechanism is intuitive, and it carries all the costs Chapter 7 warned about — conversational collaboration is less deterministic than explicit flows; whose utterance gets executed by whom depends on the model's attention, not on code. autogen's historical standing lies exactly here: it proved the "multi-agent conversation" road can be walked, and it exposed that the road cannot go far on governance — what this road ultimately needs is an explicit graph (langgraph) or a control plane (LoopX), not more rounds of conversation.

**What it is now**. Maintenance mode: critical fixes only, no active evolution. Evaluating it takes only three fields, and those three fields compose a complete cautionary tale:

| Field | Reading | Interpretation |
|---|---|---|
| Stars | 60,795 | Looks safe |
| Last updated | 2026-04-15 | Actually stalled for 5 months |
| Status | Maintenance mode | Critical fixes only; no evolution |

**Key judgment**. The three fields together are the sentence in this chapter's title: **the star count is a historical vote; the last-updated date is a vote on the present.** Star highs and lows reflect "how many people once thought it was good"; the update date reflects "whether anyone is still tending it." When selecting for a new project, the second field matters an order of magnitude more than the first.

One more detail completes the autogen case: its license is CC-BY-4.0 — a Creative Commons license, which needs extra legal confirmation when applied to code (repo license recorded as CC-BY-4.0; verify against the GitHub LICENSE — Grade-A re-check item). This reminds selectors that **license review cannot stop at "is it open source"**: within the open-source license family, MIT / Apache-2.0 are commercial-friendly, while the boundaries of the CC-BY family need legal review item by item. autogen's stalled maintenance plus its license — the two stacked — made it fail two of the five gates in a row.

**Fit and non-fit**. Fit: maintaining existing systems (already in use, no near-term migration), studying its design patterns (the multi-agent conversation pattern is worth reading), and auxiliary scenarios that will not evolve in the short term. Non-fit: new production projects, needs for long-term maintenance assurance, or dependence on community activity.

**Pitfalls and guardrails**. Three: stalled maintenance — no updates after 2026-04; maintenance mode no longer evolves. License — CC-BY-4.0 on code needs extra legal confirmation (it is a creative-works license; evaluate cautiously before using it on code). Illusion — a high star count does not mean alive; this is the single most important point of this lecture.

**Pairings**. Not recommended for new projects; for existing systems, draw up a migration plan and prioritize moving to an active alternative; the learning value remains — its conversational-collaboration design is a historical footnote to Chapter 7's multi-agent theory.

**One line to remember**: a high star count does not mean it is still alive — look at the last-updated date.

What about existing systems? In autogen's case, migration is not one action; it is a plan. An executable four steps: step one, inventory — list every place in the code that depends on autogen semantics (conversation orchestration, agent definitions, message routing); this step usually turns up more than expected. Step two, isolate — add an adapter interface between the dependency and the business code so autogen calls appear in only one module. Step three, replace — implement the same semantics with an active alternative in the new module, using Chapter 10's Golden Set for equivalence regression. Step four, retire — delete the autogen branch from the adapter layer. The four steps usually take one quarter, but they turn "an abandoned dependency" into "a controlled replacement."

autogen's lesson can be pushed one step further. Of Chapter 24's five introduction gates, the second asks exactly "was it updated within the last three months?" autogen demonstrates with an extreme case why that gate exists: **a framework's life cycle is often shorter than the life cycle of the business code you write on top of it.** The routing, validation, and state management you build on the framework become "abandoned dependencies" after the framework stops evolving — no upgrade path, painful migration. This is why Chapter 32 teaches the "200-line minimal kernel": hold the most core loop in your own hands and let the framework be scaffolding only.

## 27.5 Framework Selection Principles: When to Use a Framework, When to Write the Loop Directly

**With the four frameworks laid out, the selection question is really "framework or no framework."** The criterion is not team size, nor stars, but one question: **is your process complexity real, or imagined?**

| Your situation | Recommendation | Why |
|---|---|---|
| The process is a straight line with a few branches | Write the loop directly | A 200-line kernel is enough (Chapter 32) |
| The process has real branches, parallelism, retries, human intervention | Use langgraph | These spin out of control with if/else; the graph's explicitness is a hard requirement |
| You want a multi-agent division-of-labor demo or prototype | Use crewAI | Fastest to pick up; know the price going in |
| You want a complete development platform and can afford the operations | Use OpenHands | Pay the platform tax for the capability surface |
| Your existing system is on autogen | Draw up a migration plan | No new investment |

Behind this table sits Chapter 8's "explicit > implicit," but it needs a converse corollary: **explicitness has a cost.** The gains of drawing the process as a graph are visibility, modifiability, and replayability; the price is that every added node passes through the framework's abstraction layer. When the process is simple, that price exceeds the gain — a directly written 200-line loop is easier to maintain than a graph with only two nodes.

There is a hands-on way to judge "is the complexity real": draw the process on a whiteboard and count the branches and the parallelism. One main line plus two or three branches is genuinely simple; if you find yourself needing a second whiteboard, it is genuinely complex. **Choosing a framework based on day-one imagination almost guarantees choosing heavy** — imagined complexity is always higher than the reality two weeks later. So the advice in this section carries a time dimension: judge complexity after running for two weeks, not on day one of the project.

So the selection order is: first ask whether the complexity is real (run two weeks and look; do not judge on day one); then ask where governance lives (frameworks cannot give it; it must always be layered on); finally ask the exit cost (the fifth gate of Chapter 24 — can the framework be removed cleanly, and can the node code you wrote be carried away?). Once the three questions are answered, each framework's position is clear.

The last one is reserved for autogen: **write "last updated" into the first line of your selection template.** This chapter's four frameworks have three endings — langgraph is actively evolving, crewAI is actively evolving, OpenHands is actively evolving, autogen is in maintenance mode. The difference is not philosophy, not stars — only that final date.

One more anti-pattern deserves its own signpost: **the framework is the governance.** This is L5's most common illusion — "we adopted langgraph, the process has a graph, so governance presumably counts as present." What a graph provides is **visibility** (you can see how the process flows); what governance demands is **binding force** (someone can pull it back when it drifts). Visibility is a precondition of governance, not governance itself: however clearly drawn, a graph whose nodes hide an uncapped retry loop will still burn straight through the budget. The relationship among framework, control plane, and guardrail was fixed at the opening of Chapter 22 — tools get swapped; guardrails and evaluation are what persists. A framework can be swapped out; governance cannot be absent.

## Chapter Summary

- Each of the four frameworks covers one segment: langgraph covers structure (graph-as-code), crewAI covers division of labor (role metaphor), OpenHands covers the platform (sandbox and environment), autogen is the negative example (stars do not equal alive).
- Frameworks raise "the speed of assembly," not "the certainty of running long"; governance must always be stacked across layers.
- Use a graph only when the complexity is real; for straight-line processes, write the loop directly.
- **One line to remember**: frameworks solve how to build, the control plane solves how to govern; the star count is a historical vote, the last-updated date is a vote on the present.

## FinBot in Practice

In Chapter 25 the FinBot team settled L3 and L2; this chapter's question for them was: should yet another framework layer be added in between? They ran a two-week experiment, writing the same "transactions over 200 go to batching" process three times.

The first pass wrote the loop directly: about 230 lines, branch logic in three if/else spots, and changing one branch meant reading the whole file. The second pass used langgraph: four nodes and three conditional edges, 80 lines of graph definition, but with framework wiring and state objects the total came to 400 lines; the benefit appeared immediately — the flowchart could be printed and shown directly to the risk-control specialist, and each round's state transitions came with ready-made visualization. The third pass built a role-based prototype with crewAI: researcher, analyst, reviewer — three roles, assembled in two days, but the reviewer "waved through" a report with missing fields — the cause was exactly that sentence: roles are a metaphor, not a mechanism; the release logic ended up needing an explicit validation patch anyway.

The conclusion was a layered decision, not a pick-one-of-three:

| Part | What to use | Why |
|---|---|---|
| The main flow of a single investigation | Write the loop directly | A straight line plus a few branches; the graph's abstraction tax is not worth it |
| Batch review (multi-task across days) | langgraph | Real branches, real parallelism; replayability needed |
| Prototype demos of new requirements | crewAI | Fast to pick up; output is reference only, never decisions |
| Governance and quotas | LoopX (already in place) | Frameworks do not provide it; always bolted on |

The experiment's biggest gain was not the conclusion but the process: writing the same process three times amounted to a field test of the question "is the complexity real?" After three passes, the team's judgment of branch count moved from "feels fairly complex" to "one branch, half a sheet on the whiteboard" — with that measurement, the next argument over whether a new process needs a graph can be settled in a ten-minute discussion.

The experiment's second gain was the field version of that lesson: the incident of the reviewer waving through a report with missing fields happened in the crewAI prototype demo, not in production — **when the risk of metaphor-as-mechanism exposes itself during a demo, that is its best possible ending; exposing itself in production, it is an incident.** So the qualifier in row three, "reference only, never decisions," is not modesty; it is a guardrail.

The easiest row to overlook is the third: crewAI was not rejected; it was confined to the "prototype zone." A framework's value is bound to its scenario — in the right scenario it is an accelerator; in the wrong one, an abstraction tax.

## Further Reading

- The theoretical foundation of graph orchestration (nodes, edges, state, circuit breaking): Chapter 8, "Orchestration: Graph Engineering"
- Multi-agent division of labor and handoff contracts: Chapter 7, "Pillar Four: Multi-Agent Systems"
- The execution layer and the control plane (the frameworks' lower and upper neighbors): Chapter 25, "A Tour of Execution-Layer and Control-Plane Tools"
- The 200-line minimal kernel (the no-framework option): Chapter 32, "Extension Points and the Self-Built Kernel"
- From single-project selection to a team selection matrix: Chapter 33, "The Selection Matrix and Team Rollout"
