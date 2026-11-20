<!-- translated from manuscript/p1-principles/01-导论.md on 2026-11-20 -->

# Chapter 1 Introduction: From Using Models to Harnessing Them Through Engineering

> **Chapter brief**: After reading this chapter, you should be able to answer three questions: how an Agent differs from "a program that calls a model," why the harness viewpoint is needed, and which piece of the puzzle each of the next 38 chapters solves. This is the conceptual skeleton of the book; every later chapter hangs something on it.
> **Original lectures**: Part 1 overview (an eleven-lecture panorama)
> **Core claim**: **An Agent is not a smarter model; it is a loop and a set of contracts wrapped around the model. The model sets the capability ceiling; the harness determines delivery quality.**

## 1.1 What Exactly Is an Agent

Start with the judgment: **the definition of an Agent lives not on the model side but on the control-flow side.**

The industry has argued over the definition of "Agent" for three years, in roughly three camps: if it can plan autonomously it is an Agent; if it can call tools it is an Agent; if it can decide its own next step across multiple turns it is an Agent. None of the three is wrong, but none lands on the engineering dividing line. The real dividing line is: **who holds the control flow**.

- You write code that first fetches data, then assembles the prompt, then calls the model, then parses the result, then writes it to storage—the control flow lives in **your code**. The model is just one function in it. That is a "program that calls a model."
- You hand the decision "what to do next" to the model: whether to query the database again, whether to switch tools, whether to stop and ask a human—the control flow lives in **the model's output**. That is an Agent.

The distinction looks like mere wording; its impact is enormous. Once control flow passes to the model, you lose three things: **predictability** (the same input may take different paths), **terminability** (it may circle forever), **explainability** (why it took that path, only it knows). And those three are exactly what production systems need most.

So the first lesson of building Agents is not "how to make the model smarter" but "**how to restore those three things while delegating control**."

The means of restoring them is the entire content of this book:

| What you lose | How you restore it | Chapters |
|---|---|---|
| Predictability | Specs, graph orchestration, prompt contracts, tool-surface constraints | Chapters 2, 3, 8 |
| Terminability | Loop termination conditions, budgets, circuit breakers, quotas | Chapters 3, 22, 23 |
| Explainability | Tracing, decision audit trails, eval attribution | Chapters 10, 11, 15 |

One counterexample makes the point. A team built an "intelligent customer-service Agent" that could look up orders, change addresses, and issue refunds. Three days after launch, an incident: a user asked "where is my order," and the Agent called the query tool seventeen times in a row, blew up the context, and finally returned a piece of fabricated logistics information. The postmortem found three missing pieces—no maximum step count, no tool-call budget, no hard constraint of "if you cannot find it, say you cannot find it." The model was not at fault. What was missing was the harness.

### 1.1.1 A Model Is Not an Agent, and an Agent Is Not a Prompt

Beginners most often confuse the boundaries among these three layers:

```text
Model               — tokens in, tokens out. No state, no memory, no tools.
Agent               — model + loop + tool surface + state. Has control flow, can take multiple steps.
Agent System        — Agent + peripherals (gateway, storage, monitoring, approvals, evals). Can go to production.
```

The three layers draw their capability from entirely different sources: the model's capability comes from training, the Agent's capability comes from **orchestration**, and the Agent system's capability comes from **engineering discipline**. Many teams' predicament: the model advances a generation, the Agent stays the same, because they bet everything on the first layer and never seriously designed the second or the third.

## 1.2 Agent = a Loop + an Interface Contract

This is the book's master formula, and it deserves its own section.

**An Agent = one loop + one interface contract.**

The loop handles "how to proceed"; the contract handles "what it may do and what counts as done." Neither is optional: a loop without a contract runs wild; a contract without a loop only ever takes a single step.

### 1.2.1 The Loop: Four Beats and One Exit

The minimal loop has four beats; the industry calls it ReAct (Reasoning + Acting):

1. **Perceive**: assemble the current state into context—what the user wants, what the previous step saw, what is still missing.
2. **Reason**: the model decides from the context: answer directly, or call a tool.
3. **Act**: execute the tool call and get the raw result.
4. **Observe**: validate, trim, and format the result, then write it back to state.

Then back to beat 1. **The key is the exit**: with only these four beats, the loop never stops. The exit must be explicitly one of three decidable conditions—task complete (acceptance criteria met), budget exhausted (steps/tokens/time/money), human needed (insufficient confidence or a dangerous action triggered).

These three exits constitute the entire content of Chapter 3's "termination conditions." One sentence here: **fix the exit before you write the first line of code, not after the run goes off the rails.**

### 1.2.2 The Contract: Three Layers

The word "contract" appears throughout this book with unusual frequency. It has exactly three layers of meaning:

| Layer | Contract content | Concrete form | Consequence of violation |
|---|---|---|---|
| Task contract | What counts as done | Testable acceptance criteria (SDD, Chapter 2) | Never able to judge whether to stop |
| Capability contract | What it may call and how | Tool signatures + parameter schemas + error semantics (Chapter 5) | Hallucinated tools, wrong parameters, silent failures |
| Behavior contract | What it must not do | Permission policies + sandbox + approvals (Chapters 15, 31) | Unauthorized actions, data leakage, no auditability |

Of the three layers, the first gets skipped most often. "What counts as done" sounds like a product manager's concern; it is in fact an engineering problem: write the acceptance criteria vaguely and the Agent's loop loses its endpoint, leaving only a hard step cutoff—and a hard cutoff means killing the run at the very moment it is "almost done," throwing away everything before it.

A concrete contrast:

- Bad task contract: "Help me analyze whether this batch of transactions has anomalies."
- Good task contract: "For the given 1,000 transactions, produce a Markdown report containing: (1) a list of anomalous transactions (fields: transaction ID, amount, basis for the judgment); (2) a count per anomaly type; (3) if the anomaly rate exceeds 5%, mark the first line of the report `HIGH_RISK`. The missing-field rate must be 0 across all fields."

The latter is not just "more detailed." It turns "done" into a **decidable predicate**. With a predicate, the loop has an exit, evaluation has a baseline, and regression has meaning.

## 1.3 The Harness Engineering View: Why the Word "Harness"

Harness originally means horse tack—the whole set of gear fitted onto a horse that converts its power into usable pulling force while keeping it from veering off course. AI engineering has picked the word back up because it describes our work precisely: **the model is the horse; you are the harness maker.**

Four parts of horse tack map exactly onto four parts of Agent engineering:

| Tack component | Function | Agent engineering counterpart |
|---|---|---|
| Head collar and reins | Carry intent, control direction | Prompt contracts, specs (Chapters 2, 3) |
| Saddle and traces | Carry the load, distribute power | Context and tool surface (Chapters 4, 5) |
| Blinkers | Block distractions, keep focus | Context isolation, injection defense (Chapters 4, 15) |
| Brakes | Stop when it must stop | Termination conditions, circuit breakers, HITL (Chapters 3, 15) |

The analogy's value is not rhetorical; it sets **judgment priorities**: fit the brakes first, then talk about speed. Most teams run the order in reverse—they chase "more autonomy, less human effort" first, and one unauthorized action knocks them back to square one.

### 1.3.1 Boundaries with Neighboring Concepts

The harness view also separates several easily confused concepts:

| Concept | Control flow | Typical form | When to use |
|---|---|---|---|
| Prompt Engineering | In human hands | A carefully written instruction | Single-turn tasks, high-certainty scenarios |
| Workflow / DAG | In code or a graph | Fixed nodes + fixed edges | Stable steps, audit required |
| Agent | In the model's output | Loop + tools + state | Uncertain steps, exploration needed |
| Agent system | In the organizational process | Agent + gateway + approvals + evals | Going to production, entering a department |

One rule of thumb: **if a Workflow can solve it, do not use an Agent.** Workflow wins across the board on predictability, cost, and auditability. Delegate to an Agent only when "the path itself needs exploration"—say, triaging an unknown production incident, or locating change points in an unfamiliar codebase. Delegation has a price; Section 1.1 already listed it.

## 1.4 The Five-Layer Knowledge System

The ten chapters of Part 1 are not ten parallel topics; they are a five-layer structure. Understanding that structure matters more than memorizing any single concept.

![Figure 1-1 The five-layer knowledge system](../../figures-en/fig-1-1.svg)

**① Foundation: specs and documentation (Chapter 2).** Specs answer "what to build and what counts as right"; documentation answers "what this system is and which conventions hold." They are static, version-controlled, and reviewable. Without the foundation, the loop "does not know who it is or what rules it must obey."

**② Pillars: context, tools, memory, multi-agent (Chapters 4–7).** These four are the four classes of resources the loop draws on at every beat: what to look at (context), what to do (tools), what to remember (memory), who to work with (multi-agent).

**③ Engine: the loop and prompts (Chapter 3).** The loop is the heart; the prompt is the heart's pacing signal. The two are coupled most tightly and break together most easily.

**④ Orchestration: Graph Engineering (Chapter 8).** Once the loop grows branches, parallelism, retries, and human intervention, if/else in code can no longer hold it; the flow must be drawn as a graph. A graph makes the flow visible, modifiable, and replayable.

**⑤ Guardrail: evaluation (Chapter 10).** Evaluation is the only thing that runs through everything: define success before building, serve as the regression gate at runtime, feed conclusions back to correct the foundation. It occupies no single layer; it spans all of them.

Add one horizontal capability: **knowledge (Chapter 9, RAG)**. It is both a pillar (one source of context) and standalone infrastructure. It sits at the end of Part 1 because it needs every preceding concept as groundwork.

This structure carries one important implication: **the layer order is the debugging order.** When an Agent misbehaves, check bottom-up—first whether the spec is ambiguous, then whether the context is fed wrong, then loop logic, then graph orchestration, and only last suspect the model. The vast majority of "the model is no good" verdicts turn out, by layer three, to be context problems.

## 1.5 FinBot: The Case That Runs Through the Book

Theory needs a place to land. The whole book lands it on one system: **FinBot**, the internal risk-control assistant of an internet finance team.

**The need.** Investigating a suspicious transaction, a risk analyst switches back and forth between three systems: the account system (check balance, check account-opening info), the transaction system (check transaction history, check counterparties), and the rules library (check matched risk rules and historical precedents). An average investigation takes 25 minutes, of which 18 minutes go to moving information around.

**Capability boundary.** FinBot does exactly three things, and the tool surface is strictly limited to three:

| Tool | Type | Permission | Notes |
|---|---|---|---|
| `query_account` | read-only | read-only sandbox | Look up balance, account-opening date, and channel by account number |
| `query_transactions` | read-only | read-only sandbox | Look up transactions in a time window, 200 records max per call |
| `search_rules` | read-only | read-only sandbox | Retrieve the rules library and historical precedents (RAG) |

**Why read-only tools only?** Because this is version one. In risk control, any write operation (freezing an account, adjusting a limit) requires a human signature. The constraint is not a technical limit; it is a governance decision—it makes FinBot's harness treat HITL as "recommend + human executes," not "auto-execute + audit afterward."

**One typical run.** The analyst types: "Check whether account A8821 shows any anomalies in the last 7 days, and give me a conclusion."

![Figure 1-2 Six steps of one FinBot run](../../figures-en/fig-1-2.svg)

The six steps map to six chapters:

1. **Read the documentation** (Chapter 2): load `AGENTS.md` to learn the output format, the currency units, and the forbidden phrasing (for instance, it cannot write "suspected money laundering"; it can only write "matched rule R-107").
2. **Understand the task per the spec** (Chapter 2): translate "anomaly" into decidable conditions—a rule match, an amount that jumps 3x, a counterparty on the blacklist.
3. **Loop reasoning** (Chapter 3): query the account, then the transactions, then the rules, deciding each next step from the previous result.

4. **Call tools, write memory** (Chapters 5, 6): retry and annotate failed tool calls; write intermediate findings to a scratchpad to avoid repeat queries.
5. **Graph orchestration** (Chapter 8): if the transactions exceed 200, take the "batched query" branch; if a high-risk rule matches, jump straight to the "escalate to a human" node.
6. **Evaluation guard** (Chapter 10): before output, run structured validation and a golden-set comparison; regenerate on format errors or unsupported conclusions.

**How FinBot is used in this book.** Each chapter ends with a "FinBot in Practice" section showing the chapter's method applied concretely on FinBot: a config snippet, a set of parameters, or a before/after comparison. As you read, treat it as a translator for the question "which line of my own system does this method correspond to?"

## 1.6 The Book Map and Reading Paths

The six parts form one dependency chain:

- **Part 1 Principles** (Chapters 1–10): take the Agent apart into components and explain each one.
- **Part 2 Production** (Chapters 11–17): bolt on the dashboard, the brakes, the meter, and the security gate.
- **Part 3 Deployment** (Chapters 18–21): the same components, in four business contexts.
- **Part 4 Tools** (Chapters 22–28): what is on the market, how to choose by layer, what stacks with what.
- **Part 5 Anatomy** (Chapters 29–34): why five mature harnesses are built the way they are, and which part you should borrow.
- **Part 6 Multimodal** (Chapters 35–39): the other half beyond text—from noise to the production line.

Three reading paths (the route in the preface is the condensed one — 5 chapters, about 2 hours; this is the expanded route: 8 required + 3 optional chapters, about 3–4 hours):

| Path | Required | Optional | Estimated |
|---|---|---|---|
| Read-through for builders | All | — | 20–24 hours |
| Architecture decisions | 1, 8, 11, 15, 24, 29, 33, 39 | 17, 23, 31 | 3–4 hours |
| Department deployment | 1, 18 (or 19/20/21), 15, 16 | 5, 9, 10 | 5–6 hours |

One closing sentence for the chapter: **these 39 chapters are not about "what models can do" but about "how you make one reliably accomplish a specific task inside your system."** The former is news. The latter is engineering.

## Chapter Summary

- The dividing line of an Agent is control flow: hand control flow to the model and it is an Agent; the price is predictability, terminability, and explainability, and all three must be restored by the harness.
- The master formula is "loop + contract": the loop gives four beats and three exits; the contract splits into task, capability, and behavior layers—missing any one layer and production will break.
- Part 1's five-layer structure (foundation, pillars, engine, orchestration, guardrail) doubles as the debugging order: when something breaks, check bottom-up and suspect the model last.
- **One line to remember**: the model sets the ceiling; the harness decides whether you can cash it in.

## FinBot in Practice

When FinBot was chartered, the first thing the team wrote was not a prompt but a one-page "harness checklist" that pinned down, one by one, the three runaway risks from Section 1.1:

```yaml
# finbot/harness.yaml — defaults fixed on the day the project was chartered
loop:
  max_steps: 12            # force convergence past 12 beats; output "investigation incomplete"
  max_tokens: 60000        # cumulative token budget (billed across ticks; per-tick window cap is 38k — Appendix D F5)
  max_tool_calls: 8        # total tool-call ceiling
  exit:
    - task_done: "report.schema_valid and report.evidence_complete"
    - budget_exhausted: true
    - need_human: "risk_level >= HIGH or confidence < 0.6"
contract:
  task: "the report must contain an anomaly list, counts, and a risk flag; missing-field rate is 0"
  capability: "three read-only tools, 200 records max per query"
  behavior: "no write operations; no qualitative wording such as 'suspected money laundering'; every conclusion must carry an evidence ID"
```

This checklist preemptively killed three classes of incidents: circling (the step cap), context blowout (the token budget), and unauthorized action (read-only + the wording whitelist). Of the 1,842 calls in the first month live, 96 triggered `need_human` (5.2%), all genuine escalations from high-risk rule matches—never once because the Agent itself "could not think it through." That ratio later became a core FinBot metric—**an escalation rate too low means risk control is too loose; too high means the Agent is unusable.**

## Further Reading

- Full anatomy of the loop and its three forms: Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- How to write specs that are decidable: Chapter 2, "The Foundation: Spec-Driven Development and Documentation Engineering"
- Six principles from "can build" to "dare to ship to production": Chapter 11, "Observability"
- The five-layer tool coordinate system (the book's master selection map): Chapter 24, "The Five-Layer Tool Coordinate System"
