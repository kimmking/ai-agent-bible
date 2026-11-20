<!-- translated from manuscript/p1-principles/08-图工程.md on 2026-11-20 -->
# Chapter 8 Orchestration: Graph Engineering

> **How to read this chapter**: After this chapter, you should be able to rewrite a flow buried in if/else as an explicit state graph of "nodes + edges + state": use conditional edges to express branching, guardrail-equipped loop edges to express retries, and a fuse exit as the backstop—and make the whole graph observable and replayable.
> **Original lecture**: Part 1-09 (Graph Engineering)
> **Core conclusion**: **A graph is not a fancier flowchart—it is an executable spec of the flow. Once the flow is made explicit, it gains controllability, observability, and reviewability all at once.**

## 8.1 Explicit > Implicit

First, the verdict: **A flow written in code makes every change a gamble; a flow drawn as a graph makes every change a review.**

A business flow with branches and retries, hidden in code, usually looks like this: dozens of if/else blocks nested inside each other, retry logic scattered across catch blocks, and "which step to fall back to after failure" written in comments. It runs, but three problems follow:

| Three sins of the implicit flow | Symptom | Cost |
|---|---|---|
| Not observable | You cannot see where it is stuck or why this edge was taken | Debugging means adding logs and bisecting |
| One change breaks everything | Touch one fallback branch and the main path collapses | Nobody dares touch it; the flow rots over time |
| Not replayable | Failures cannot be re-enacted precisely | Incident accountability becomes a war of testimonies |

The courseware recounts a failed day: in the morning, adding a fallback branch to the if/else broke the main flow; in the afternoon, a production error hit, nobody knew which node it was stuck on, and troubleshooting took two hours. Seven times out of ten things go fine; three times you crash on "the flow was never drawn clearly." The problem is not the logic—it is that the flow was never made explicit.

Once the flow is drawn as a graph, the change comes down to three words: **visible** (paths at a glance; everyone can follow the review), **modifiable** (adding a node touches only adjacent edges, not the whole), **replayable** (on failure, you can re-enact the exact path from the trace). All the value of Graph Engineering grows out of these three words.

So when should you upgrade from "single loop + if/else" to a graph? Here is a decision table:

| Symptom | Single loop still works | Time for a graph |
|---|---|---|
| Branch count | 2–3 branches, visible at a glance | Branches nest into each other; change one, break many |
| Fallback paths | No fallback needed | Fallback exists, and it requires a strategy change |
| Parallel steps | Fully serial | Independent steps that could run in parallel |
| Audit requirements | Verbal debrief after failures | Every run needs an audit trail and replay |
| Human involvement | Fully automated end to end | Explicit human approval nodes required |

If two or more rows hit "time for a graph," the migration is worth doing; if only one hits, first complete the logging for that item—don't rush the refactor. This section's design lever closes with a line from the courseware: **Extract the implicit if/else into a declarative graph—a flow that is visible, modifiable, and returnable—rather than buried deep in code.**

One misconception to clear up first: Graph Engineering is not "drawing a prettier flowchart." A graph is meant to be **executed**—the engine advances state along edges, picks paths with conditional functions, and pauses and resumes at checkpoints. A graph is therefore a strong form of flow spec, in the same lineage as the Spec-Driven approach of Chapter 2: the spec answers "what to do," and the graph answers "in what order, and how the branches flow."

## 8.2 Nodes + Edges + State

The verdict: **The entire mental model of a state graph is three things: nodes are pure functions, edges are transition rules, and state is the data passed along.**

### 8.2.1 The Four Elements

| Element | What it is | Engineering implication |
|---|---|---|
| Node | A step: LLM call / tool execution / decision | Typed inputs and outputs; failure is decidable |
| Edge | Transition rule: unconditional or conditional | A routing function decides which conditional edge is taken |
| State | Data shared across nodes | Nodes read and write it instead of maintaining their own |
| Checkpoint | A position where the graph can pause / resume | Connects to durable execution (Chapter 26) |

All four elements are **declarative**: the graph structure is independent of execution details. Change where an edge points without understanding node internals; change a node's implementation without re-reading the whole graph. This decoupling is the dividend of explicitness.

The key discipline for nodes is the **pure function**: take state in, return a state delta out; no reading global variables, no external side effects (side effects belong inside tool calls—the node only decides "what to call"). Pure-function nodes make replay possible: the same state into the same node always yields the same delta. One node sneaking in a "randomly skip the retry" hack, and the replayability of the entire graph is destroyed.

A counterexample shows how destructive breaking the pure-function discipline is. On one team, the execute node, besides advancing state, also carried notification logic that "posts the result to the business chat." Later, while debugging an "execution results sent twice" incident, they found: because of fuse-triggered retry, execute had run twice, and the notification had been posted twice. The fix was to move the notification out of the node into an explicit "notify" node on the graph—every execution of a side effect should be a visible edge on the graph, not a hidden stub buried in node internals.

The key discipline for state is the **single source of truth**: all nodes share one state object, with no hoarded "only I know this" fields. This is the same principle as the "shared blackboard" of the multi-agent body in Chapter 7—nodes inside a graph sit closer together than workers, and the state is the graph's blackboard. A minimal state object looks like this:

```python
class State(TypedDict):
    intent: str            # intent classification result
    risk_level: str        # risk level
    retries: int           # retry counter; the basis for loop-edge guardrails
    evidence_ids: list     # evidence references, for review and traceability
    last_node: str         # last executed node; used by fuse when packaging the handoff
    failure_reason: str    # most recent failure reason; used by the fallback edge and fuse
```

Each of the six fields has a job: `retries` is the counter behind the loop-edge guardrail—the routing function reads it to decide fallback or fuse; `evidence_ids` serves the review node and downstream auditing, echoing Chapter 15's requirement that "every conclusion is replayable"; `last_node` and `failure_reason` are written by the fallback edge and read by the fuse node (Sections 8.3.2 and 8.3.3). State fields are the graph's common language—before adding a field, ask: which nodes read it? Who writes it? Never add a field with no consumer.

### 8.2.2 Minimal Modeling: Six Beats

To draw an executable graph, walk six beats:

1. **List the nodes**: break the flow down to the granularity of "each node can be explained in one sentence."
2. **Define the state**: define the fields passed across nodes, with types and defaults.
3. **Connect the edges**: wire the normal path first to form the backbone.
4. **Add conditions**: write a routing function for each branch point—state in, target node name out.
5. **Add loop edges**: wherever fallback is allowed, add a loop edge—and always set a retry cap at the same time.
6. **Add checkpoints**: place checkpoints before and after slow and dangerous nodes.

Of the six beats, the most easily skipped is beat 6, "checkpoints." The selection principle: **after long-running nodes, before side-effecting nodes**. Persisting after a slow node means you don't rerun it after a failure; persisting before a dangerous node means you keep a full scene when the dangerous action fails. Checkpointing every step slows execution and bloats storage—picking 2–3 spots by these two principles is enough; FinBot's approval graph picks two: risk_check and execute.

The resulting minimal skeleton (LangGraph style, simplified per the courseware):

```python
# graph.py — minimal state graph skeleton
def build():
    g = StateGraph(State)
    g.add_node("plan", plan)      # node: pure function
    g.add_node("act", act)
    g.add_edge("plan", "act")     # unconditional edge
    g.add_conditional_edges("act", route, {   # conditional edges
        "ok":    "end",
        "retry": "plan",
    })
    return g.compile()
```

`route` is the most valuable three lines of code in the whole graph: all branching intent concentrates in the routing function instead of scattering across node implementations. To review the flow, review route; to regression-test the flow, test every branch of route.

### 8.2.3 Topological Orchestration: Parallel vs. Serial Is a Strategy

With the same set of nodes, how you connect them is the strategy. Four intents, four wirings:

| Intent | Wiring | Guardrail |
|---|---|---|
| Independent steps in parallel | DAG fan-out then join | The join waits for all branches to finish or timeout |
| Order must be preserved | Serial edges + state dependencies | Each stage validates the previous stage's artifact |
| Which branch to take | route conditional function | Exhaust all values; see Section 8.3.1 |
| Fallback allowed | Loop edge with a cap | Retry cap + fuse exit (Section 8.3) |

Parallel fan-out is the most overlooked capability: in the verification stage, "check the account" and "check the transaction history" do not depend on each other—serially that is two full round trips; in parallel, latency is the slower of the two. Write the parallel intent into the graph (rather than letting the runtime guess), and only then can the orchestration engine safely run them concurrently—**parallelism not drawn on the graph is parallelism the runtime will not dare to do for you.**

A slightly fuller routing function, showing what the two rules "read-only state" and "exhaust all values" look like in practice:

```python
def route(state) -> str:
    if state.ok:
        return "end"                       # goal met: go to end
    if state.risk_level == "HIGH":
        return "fuse"                      # high risk: fuse takes priority over retry
    if state.retries < 3:
        return "plan"                      # under the cap: fall back and change strategy
    return "fuse"                          # backstop: rather fuse than spin
```

Note the second if (the third branch): **in high-risk scenarios, fuse takes priority over retry**. The common wrong ordering is to check retry first and risk second, and the result is a high-risk operation retried over and over—every retry is a real execution of a dangerous action. Branch ordering is itself a safety design.

Routing functions also need tests. Their advantage: deterministic inputs and outputs, so plain unit tests cover them—give a set of state samples and assert the target node each one returns. This test costs orders of magnitude less than end-to-end evaluation of the whole graph, yet blocks most flow-level regressions—**branch coverage of route is the highest-ROI test investment in Graph Engineering.**

## 8.3 Loop Edges, Conditional Edges, and Fusing

The verdict: **Loop edges give a graph resilience; the fuse exit gives it a safety boundary—they must be designed together, and missing either one is an incident.**

### 8.3.1 Conditional Edges: Turning if/else into route

Conditional edges are the right home for branch logic moved out of code. Three design rules:

1. **The routing function reads state only and produces no side effects**—it may run many times (replay, debugging); with side effects it cannot be replayed.
2. **Every branch target must be a declared node**—if the routing function returns a nonexistent target, a runtime error beats silently taking a default path.
3. **Exhaust all values**—every possible route return must map to a target; if you cannot finish mapping them, the branch conditions are not defined clearly enough.

### 8.3.2 Loop Edges: Allow Fallback, But Don't Spin

Fallback loops come in two forms with different engineering meanings; do not mix them:

| Form | Fallback target | Meaning | Guardrail focus |
|---|---|---|---|
| Retry fallback | Back to the failed node itself | Transient fault; try again | Cap 2–3 times, exponential backoff |
| Reflection fallback | Back to the planning node | The strategy was wrong; change approach | Cap 1–2 times, must carry a difference constraint |

Reflection fallback (corresponding to Reflexion in Chapter 3), unconstrained, most often fails as "after the fallback, do exactly the same thing"—the plan node receives the same state as last time, naturally generates the same plan, and act fails the same way again. So reflection fallback must carry a **difference constraint**: the fallback edge writes the previous failure reason into state (e.g., `failure_reason: tool_timeout`), and the plan node, after reading it, must produce a different plan.

The typical fallback loop: execution fails → back to the planning node for a new strategy → execute again. But the real lesson from the courseware must be told in full:

In an early version of FinBot, when the act node failed it unconditionally fell back to plan, and plan dispatched the same act again—forming an infinite loop; after 8 rounds it had burned ¥120 without converging. The failure is unmistakable in the trace logs:

```text
[trace] plan → act → fail        # round 1
[trace] act → plan → act → fail  # no-difference fallback; same strategy fails again
[trace] ...                      # round 8, still not converging
[cost]  8 rounds ¥120            # budget eaten by the loop
```

The postmortem conclusion is one line: **a loop edge without guardrails = infinite-loop risk.** After the fix, every fallback edge carries two guardrails: a retry cap (e.g., 3 times) and a step budget (against infinity). Exceeding either triggers the fuse.

```python
# Decision logic for loop-edge guardrails
def route_after_act(state):
    if state.ok:
        return "end"
    if state.retries < 3:          # retry cap
        return "plan"              # fall back and change strategy
    return "fuse"                  # fuse exit
```

### 8.3.3 The Fuse Exit: Rather Refuse Than Continue on Bad State

The fuse exit is an explicit edge in the graph, pointing to a "human takeover" or "terminate now" node. Which conditions should wire to the fuse edge? List them in a table in advance, rather than judging on the fly at runtime:

| Trigger | Decision source | Action after fusing |
|---|---|---|
| Retry cap exceeded | `retries >= 3` | Package the state and escalate to a human |
| Step budget exhausted | State counter | Degraded output + marked incomplete |
| Insufficient confidence | Decision node output | Escalate to human review |
| Dangerous action hit | Tool-surface grading (Chapter 5) | Fuse + Human-in-the-Loop approval |

Its triggers go beyond an exceeded retry cap: an exhausted step budget, confidence below threshold, a dangerous action hit—all should point to the same fuse edge.

The fuse node itself needs design too: it is not "exit with an error" but a **handoff node**—packaging the current state, the completed work, and the failure reason into an artifact a human can take over. The cost of fusing is then "degrade to human handling," not "everything wasted." This is the same discipline as Chapter 7's avalanche prevention: "rather refuse service than continue with bad data."

```python
# fuse node: package a handoff artifact instead of raising an exception
def fuse(state):
    return {
        "handoff": {
            "intent": state.intent,
            "done": state.evidence_ids,      # completed work
            "failed_at": state.last_node,    # where it stalled
            "reason": state.failure_reason,  # why it fused
        },
        "next": "human_review",
    }
```

With this artifact, the human who takes over can continue from the failure point instead of starting over. The fuse node itself must be a pure function—it appears in replays, and any hidden side effect pollutes the replayed result.

Put the three together, and a fully guarded state graph looks like this:

![Figure 8-1 A StateGraph example](../../figures-en/fig-8-1.svg)

Four kinds of elements in the figure deserve individual identification: the unconditional edges on the main path (classify → risk → execute → verify), the two exits of the conditional edge (pass / block), the loop edge with fallback (fail and retries < 3 falls back to plan for a new strategy), and the fuse exit (retry cap exceeded → human takeover). **Reviewing a graph means reviewing each of these four kinds of edges once.**

## 8.4 GraphRAG: Graph-Structured Knowledge + Retrieval

The verdict: **Vector retrieval solves "looks like"; graph retrieval solves "is related to"—relational knowledge belongs in a graph.**

GraphRAG organizes knowledge into an entity–relation graph: `product -[belongs_to]-> category`, `user -[holds]-> product`. Retrieval does not look for similar text; it starts from the entities in the question, traverses along edges, and brings back a subgraph.

A complete graph retrieval runs in four steps:

1. **Entity recognition**: extract entities from the question—"the product of this transaction" → identify the product name.
2. **Anchor location**: find the node in the graph matching the entity; this requires unique entity IDs in the graph. A wrong anchor means everything after is wrong—so after entity recognition there is usually a "disambiguation" step: when two IDs share a product name, go back to the question context to confirm which one is meant; if it cannot be confirmed, handle it as "uncertain" rather than picking one at random.

3. **Edge traversal**: from the anchor, walk k hops, collecting adjacent nodes and edges (holds, belongs_to, related_to). k of 1–2 hops is usually enough; the more hops, the bigger the subgraph and the more noise; guard against re-traversing back edges (cycles of mutual reference).

4. **Subgraph assembly**: hand the retrieved subgraph, together with the source of every edge, to the generation node—the path is the evidence.

Walk through a risk-control question. The question: "What are the risk-control rules for the category of the products this user holds?"

```text
Question entity: user U-1024
Anchor:          (U-1024)
Traverse edges:  (U-1024)-[holds]->(P-77 Shanying No. 1)-[belongs_to]->(C-9 Cross-border Fixed Income)
Subgraph:        three nodes, two edges; each node carries attributes and source document IDs
```

Pure vector retrieval would struggle to answer this question—the question contains no sentence that "looks like the answer," and the three relations are scattered across three documents; graph retrieval got the full chain along just two edges, and brought back the provenance of each edge for free.

Its three advantages over pure vector RAG:

| Advantage | Why | Typical scenario |
|---|---|---|
| Multi-hop answerable | Reasoning along edges; queries across two levels of relations still work | "The risk-control rules for the category of the products this user holds" |
| Explainable | The path is the evidence; answers carry their own reasoning chain | A regulator asks "how did you reach this conclusion" |
| Fewer hallucinations | Answers are confined to the graph and cannot escape its boundary | Rule-definition questions tolerate no improvisation |

The costs must be stated too: the graph needs manual or semi-automatic maintenance, entity and relation extraction makes mistakes, and a wrong edge is more dangerous than a missing edge—it gets cited as fact. So GraphRAG is usually **combined** with vector retrieval rather than replacing it: vectors handle candidate text recall, the graph handles structured verification and multi-hop expansion. This "vector + graph" hybrid route becomes a full pipeline in Chapter 9 on hybrid retrieval.

Remember the division of labor in one line: **vectors answer "what related materials exist"; the graph answers "how are these materials related."** Vectors alone miss multi-hop questions; a graph alone misses long-tail phrasings (the same question said differently). Financial risk control cannot dodge either—rule-definition questions count on the graph for accuracy, case-type questions count on vectors for recall.

## 8.5 Graph Versioning and Replay

The verdict: **Graph definitions belong in version control, and execution traces must be replayable edge by edge—together, these two make the flow "operable."**

Putting graph definitions in version control brings three direct benefits:

- **Reviews have a target**: every change is a diff of the graph—an edge added, a routing branch changed—perfectly clear.
- **Rollback has a basis**: after an incident, roll back to the previous graph version instead of doing archaeology in code.
- **Regression has a baseline**: the Chapter 10 evaluation golden set can be pinned to a graph version—when the graph changes, run the same golden set and check whether path accuracy has degraded.

The concrete form of versioning is pulling the graph declaration out of code into diffable configuration:

```yaml
# graph_v7.yaml — graph definition in the repo; every change is a diff
version: 7
change: "verify failure now falls back to execute (was: fuse directly)"
nodes: [classify, risk_check, execute, verify, reject, fuse, human_review]
loop_guard: { max_retries: 3, max_steps: 20 }
reviewers: [risk_team]
```

Version number + change note + guardrail parameters + reviewers: all four present. Graph versions are archived paired with golden-set versions—any evaluation result can answer "which graph version and which golden set produced it." This gives Chapter 10's regression gates their coordinates.

Execution replay relies on two things: checkpoints (persist state every step) and trace logs (record which edge was taken at every step). Together, the full path of any execution can be re-enacted offline:

```text
[trace] T005 [OK]    classify→risk→execute→verify        # normal path
[trace] T008 [OK]    risk(block)→reject                   # rejected via conditional edge
[trace] T010 [WARN]  act retry=3 → fuse → human           # fuse exit
```

The debugging value of replay is "re-enacting the third path": load T010's checkpointed state, step through node by node, and see why the retry count climbed to 3—if the tools kept timing out, the problem is in the tool layer; if the tools returned normally but act judged failure, the problem is in the node's success criteria. **Graph Engineering turns troubleshooting from "reasoning by reading code" into "stepping along the trace."**

The graph itself must also be evaluated. Four graph-level metrics, run together with Chapter 10's regression suite:

| Metric | Definition | What degradation means |
|---|---|---|
| Path accuracy | Of the samples that should take a given edge, the fraction that actually did | The routing function or a condition is wrong |
| Fallback count | Average fallback-edge triggers per case | Upstream node quality is slipping |
| Step distribution | P50/P95 of execution step counts | Unbalanced graph structure or loosened loop edges |
| Replay rate | The share of executions that replay completely | Missing checkpoints; fix the base first |

These four metrics share a trait: **no labeled answers needed**—they measure flow behavior itself, so they can be collected at full volume. Path accuracy is the exception; it needs the "expected path" label and is usually enabled only for golden-set samples.

The courseware's quantitative figures (two weeks in production, teaching case): after introducing Graph Engineering, troubleshooting time dropped 63%, 99% of nodes are observable, 100% of flows are replayable, and 3 fallbacks trigger a fuse. The numbers themselves are case-specific figures, but the structure is universal—**observability and replayability convert directly into operability.**

**Anti-pattern: over-engineering.** Graph Engineering has its limits too; do not build a graph in these four situations:

- The flow is a straight line, no branches, no fallback—a sequential script is more straightforward than a graph.
- Only one or two steps, visible at a glance—the graph's orchestration benefit is below its maintenance cost.
- The team has not yet gotten the single loop working (Chapter 3)—a graph is an organizing layer on top of the loop; if the base is shaky, fix the base first.
- The observability benefit is smaller than the maintenance cost—at small scale, logs are enough.

## Chapter Summary

- A graph is an executable flow spec: nodes are pure functions, edges are transition rules, state has a single source, checkpoints support pause and resume.
- Fallback loops must carry a retry cap and a step budget; exceeding them routes to the fuse exit and a human—design loop edges and fusing together.
- Graph definitions in version control + replayable traces turn troubleshooting from "reasoning by reading code" into "stepping along the trace."
- **One line to remember**: explicitness is all of Graph Engineering—only visible paths are trustworthy; only returnable scenes can be reviewed.

## FinBot in Practice

FinBot rewrote its "intent classification → risk control → execution → review" approval flow from if/else into a state graph. Two weeks in production (**teaching figures**, data from the courseware case, snapshot 2026-11):

| Metric | Before | After |
|---|---|---|
| Troubleshooting time | Baseline (about 2 hours per case) | Down 63% |
| Node observability | Scattered logs | 99% |
| Flow replayability | Not replayable | 100% |
| Fallback guardrail | No cap | Fuse at 3 |

Graph definition and guardrail parameters (teaching figures):

```yaml
# finbot/graph.yaml — teaching figures
nodes: [classify, risk_check, execute, verify, reject, fuse, human_review]
edges:
  unconditional:
    - [classify, risk_check]
    - [execute, verify]
  conditional:
    - node: risk_check
      route: { pass: execute, block: reject }
    - node: verify
      route: { ok: END, fail: retry_gate }
  loop:
    retry_gate: { to: execute, max_retries: 3 }
  fuse:
    retry_gate: { to: human_review, when: "retries >= 3" }
checkpoints: [risk_check, execute]   # persist before every execution
state_fields: [intent, risk_level, retries, evidence_ids]
```

The detail most worth remembering from the before/after comparison: in the first real incident review after the rewrite, going from "alert received" to "located the inverted success condition in the verify node" took 11 minutes, done entirely by stepping through trace replay, with nobody reading implementation code. The same scenario took two hours on average before the rewrite. **The direct payoff of this graph was not faster execution—execution speed did not change—it was that every minute now happens "on the graph": visible, stoppable, returnable.**

## Further Reading

- How to write loops and reflection (Reflexion) inside nodes: Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- How the fuse exit connects to HITL human takeover: Chapter 5, "Pillar Two: Tool Engineering," and Chapter 15, "Security, Compliance, and Human-in-the-Loop"
- GraphRAG's relation to the hybrid retrieval pipeline: Chapter 9, "Knowledge: Retrieval-Augmented Generation (RAG)"
- Framework implementations of graph-as-code (langgraph): Chapter 27, "General Orchestration Frameworks"
- The full solution for checkpoints and durable execution: Chapter 26, "The State & Memory Layer and the Durable Base"
