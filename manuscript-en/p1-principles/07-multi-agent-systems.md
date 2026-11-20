<!-- translated from manuscript/p1-principles/07-多Agent系统.md on 2026-11-20 -->
# Chapter 7 Pillar Four: Multi-Agent Systems

> **Chapter guide**: By the end of this chapter, you should be able to judge whether a task should be split into multiple Agents, which topology to split it into, how to define handoff contracts, and how to prevent deadlock and avalanche. The decision checklist is in the last section — conclusions first, reasons after.
> **Original lecture**: Part 1-06 (Multi-Agent Orchestration)
> **Core takeaway**: **The value of multi-agent comes from three ceilings — context isolation, specialization, and parallelism; but splitting is itself a complexity tax, and a single Agent with good tools is often the better choice.**

## 7.1 Why Multi-Agent

Start with the judgment: **multi-agent is not about "looking more like a team"; it exists to solve three structural ceilings of the single loop.**

A single Agent must think, search, write, and review all at once — cognitive overload. This is not a metaphor; it is the physical constraint of the context window: every role's reasoning, every tool's return, every intermediate conclusion, all crammed into the same window. The window is a scarce resource (Chapter 4 covered this); one Agent carrying every task is one employee handling four cases on one desk.

The three ceilings, one at a time:

| Ceiling | Single-agent symptom | Multi-agent fix |
|---|---|---|
| Context explosion | Past 32k the Agent starts drifting | Each role carries only its own subtask context |
| No specialization | One prompt stuffed with four duties | Each role gets a tuned prompt and a narrowed tool surface |
| Serial drag | Steps must execute in queue | Independent subtasks run concurrently; latency tracks the slowest subtask |

The course material narrates a typical failure day: one Agent doing "answer + search + review + send" all at once. In the morning it still runs; by noon the context is stuffed full and it starts drifting; in the afternoon one error collapses the whole chain; in the evening someone wants to change the verification logic and discovers it means touching the entire prompt. About seventy percent of requests still work; thirty percent fail from "cramming everything into one brain." The problem is not the model; it is the absence of division of labor. The full symptom list of single-agent overload has three entries:

| Symptom | Presentation | Root cause |
|---|---|---|
| Cognitive overload | Think + search + write + review squeezed into one window | Four duties sharing one context and prompt |
| Single point of failure | One error collapses the whole chain | No failure isolation between duties |
| Hard to iterate | Touch one thing, break everything | All behavior logic grows on the same prompt |

The essential benefit of division of labor is **isolation**: context isolation (one role's garbage observations cannot pollute another role), failure isolation (one Worker failing does not take down the rest), and iteration isolation (verification logic can be changed and evaluated on its own, without touching anything else). The third is the most valuable in production — it turns "touch one thing, break everything" into "change one thing, test one thing."

The organizational analogy says it plainly, but it only counts once it lands in engineering: a single Agent is an intern who does everything; multi-agent splits the work across a team with clear roles. In code, the "team" manifests as three things — a role table (each role gets a prompt and a tool surface), a topology (who connects to whom), and a message protocol (what crosses each seam). Section 7.2 covers topology, Section 7.3 covers protocol; the role table's principles were already covered in Chapter 3 on Prompt Engineering.

But say the ugly part first: the complexity multi-agent introduces often exceeds the problems it solves. Coordination cost, message protocols, debugging difficulty, token amplification (every role's system prompt is paid for again and again) — all real costs. Section 7.5 gives the checklist for "when not to split." Everything in this chapter rests on one premise: **you have confirmed the single loop has genuinely hit a ceiling.**

## 7.2 Topologies: Four Organizational Shapes

The judgment: **topology decides who talks to whom; choosing a topology is choosing a bundle of communication cost and failure modes.**

Take the word "orchestration" apart and it is four things: **Role** — the division of duty, who owns what; **Channel** — the message protocol, how to talk; **Topology** — who connects to whom; **Handoff** — when to transfer. All four happen above the loop: each Agent is still a spinning Loop of its own (Chapter 3), and orchestration governs the "handshakes" between them without entering any single Loop's interior. This layering matters — it is what lets you distinguish "some Agent looped wrong" from "some handshake failed" when debugging.

Four common topologies — first one figure for a side-by-side comparison, then each one's applicability:

![Figure 7-1 Four multi-agent topologies compared](../../figures-en/fig-7-1.svg)

### 7.2.1 Manager-Worker

One manager dispatches, aggregates, and decides; a set of workers each execute subtasks; add a reviewer role to double-check when needed. This is the most common and the most stable topology, bar none.

It is stable for three reasons. First, the communication structure is star-shaped: no two workers talk directly, so message volume grows linearly with the worker count, not quadratically. Second, failure is isolated at the worker layer: one worker going down lets the manager redispatch or degrade without touching other workers. Third, workers are swappable — replacing the verification worker's small model with a large one is completely invisible to the manager and the other workers.

A full manager-worker round is seven beats: decompose → dispatch → execute (concurrently) → report → aggregate → review → deliver. Every beat carries a timeout and ownership. As skeleton code, roughly a dozen lines:

```python
# orchestrate.py — minimal manager-worker skeleton
def run(task):
    plan = manager.decompose(task)          # split: a list of acceptance-testable subtasks
    results = [worker.run(p, timeout=8000)  # illustrative: sequential; real concurrency uses asyncio.gather / a thread pool (see Chapter 8)
               for p in plan]
    report = manager.aggregate(results)     # aggregate: merge artifacts
    return reviewer.check(report)           # review: check, then deliver
```

Note that `timeout` sits at the worker-call layer, not in the manager's global config — each subtask has a different time profile, so each gets its own timeout. A manager-worker run log looks like this:

```text
manager: split → routing / verify / compliance / respond
worker.verify: query_balance → OK      # runs independently, with its own timeout
worker.compliance: check permissions → PASS
manager: aggregate → deliver response [OK]
```

The mantra is **"thin manager, specialized workers"**: the manager does only four things — split, dispatch, aggregate, decide — with no business logic; each worker owns one slice, with prompt and tool surface narrowed to its own subtask. Once the manager thickens (starts making business judgments for the workers), it degenerates into that overstuffed single Agent — only now paying message-passing costs on top.

### 7.2.2 Pipeline

Like a factory line: one Agent's output is the next Agent's input, artifacts passed along stage by stage. Fits scenarios where **order must be preserved** — drafting, validation, and finalization each have professional requirements, and the sequence cannot shuffle.

The pipeline's strength is maximal predictability: every stage has a clear input/output schema, so you can evaluate, cache, and canary stage by stage. Its weakness is that throughput is set by the slowest stage, and one error mid-line makes everything after it wasted work. So every stage needs its own retry and degradation; errors must not pass through raw.

A pipeline seam can be pinned down with a schema:

```text
draft stage      →  output {draft, refs[]}        # must carry a citation list
validation stage →  output {verdict, issues[]}    # verdict ∈ {pass, fix, reject}
final stage      →  output {final, cite_map}      # every conclusion traceable to refs
```

When the validation stage returns `fix`, the artifact goes back to the draft stage with `issues` attached — the minimal form of the verifiable handoff in Section 7.3; a `reject` terminates immediately, never reaching the final stage. The boundary between stages lives in the schema, not in the prompt, because a model can be negotiated with; a schema cannot.

### 7.2.3 Debate

Two or more Agents answer the same question independently, pick apart each other's answers, and a judge (or the manager) rules at the end. Fits **high-stakes qualitative judgments** — for example, "is this transaction suspicious": the accusing side hunts for evidence of suspicion, the defending side hunts for exculpatory evidence, and the judge weighs both sides' evidence into a conclusion.

Debate's value is forcing the model to face counterexamples. A single Agent tends to run one road to the end (the premature convergence discussed in Chapter 3); structured adversarial debate pulls out that thorn. A usable debate prompt skeleton:

```text
Accuser: cite only evidence IDs E-x; list your three strongest points supporting "suspicious."
Defender: cite only evidence IDs E-x; list your three strongest points supporting "not suspicious."
Judge: verify item by item that each cited piece of evidence actually exists; adopt only
     evidence both sides accept; mark conflicting evidence "uncertain" and escalate to a human.
```

Note the judge's duty of "verifying that the evidence actually exists" — debate's biggest pitfall is both sides inventing arguments the other never made; a judge who only summarizes without verifying turns debate into doubled hallucination. On cost: token spend multiplies with the number of participants, and the number of rounds must be capped (usually 1–2), or the two sides will loop in "politely contradicting each other" until the budget runs out.

Debate also has an easily missed applicability check: it suits only questions with a **decidable verdict**. After the two sides argue, the judge must be able to deliver a clear conclusion from the evidence chain — "suspicious / not suspicious / uncertain, escalate." If the question is too open to have a right answer (for example, "which copy is better"), debate degenerates into parallel monologues and judging becomes a coin toss — for tasks like that, A/B experiments (Chapter 14) are far more reliable than debate.

### 7.2.4 Group Chat

Multiple peer Agents speak freely in one shared channel, everyone seeing all messages. It has the highest flexibility and the highest failure rate: message volume grows quadratically, speaking order is nondeterministic, and one chatty role can flood the channel.

The course material lists "chaotic group chat" outright as an incident form: structureless peers chatting freely, deadlock-prone, hard to hold accountable, quality left to luck. What actually works in production is "group chat with a moderator" — a manager holds speaking rights and the agenda, and the group chat degenerates into manager-worker with a free-discussion phase. If you must use pure group chat, add at least two things: speaking budgets (a max number of messages per role per round) and a round cap.

The selection logic for the four topologies compresses into one table:

| Topology | Fits | Communication cost | Main risk |
|---|---|---|---|
| Manager-worker | Independent subtasks; parallelism needed | Linear | The manager becomes the bottleneck |
| Pipeline | Strong ordering; per-stage QC | Linear | Slowest stage sets throughput |
| Debate | High-stakes qualitative judgment | Medium | Doubled cost; rounds run away |
| Group chat | Cross-role information sharing | Quadratic | Deadlock; channel flooding |

Topologies can also be combined locally: the whole is manager-worker, with a pipeline segment between the "verify → compliance" workers; a debate embedded in one of the manager's decision nodes. The precondition for combining remains a clear message contract at every seam — the next section covers how to define one.

## 7.3 Task Decomposition and Handoff

The judgment: **in multi-agent systems, what tips over most easily is not a single Agent but the seam — the granularity of decomposition and the contract of the handoff.**

### 7.3.1 Decomposition Granularity

Answer four questions before splitting; the answers decide the split:

| Question | Answer | Action |
|---|---|---|
| Are subtasks independent? | Yes | Split into Workers, run concurrently |
| Does it need review? | High risk | Add a reviewer role or two-layer review |
| Do they depend on each other? | Yes | Use a pipeline, or add halt conditions |
| Is cost controllable? | Concurrency is pricier | Do the math before fixing the concurrency level |

The test for granularity is "can a subtask's context stand on its own." A worker receiving a task should not need to ask the manager "what did the earlier context say" before starting — if it does, the cut was drawn in the wrong place. The course's rule of thumb: split too fine and dispatch overhead eats the gains; split too coarse and you never split at all. Just enough is enough.

Dispatch itself needs code discipline. The course's skeleton is the seven beats "split, dispatch, run, report, aggregate, review, deliver," where split and dispatch are two separate actions — split generates the decomposition, dispatch sends each task out with a timeout:

```python
def orchestrate(task):
    plan = manager.decompose(task)      # split: decompose into acceptance-testable subtasks
    results = []
    for p in plan:                       # dispatch: structured message + timeout
        results.append(dispatch(worker[p.role], p, timeout=p.timeout_ms))
    report = manager.aggregate(results)  # aggregate: merge artifacts
    return deliver(reviewer.check(report))
```

An operational test: write the decomposition as n subtask specs, each stating "what goes in, what comes out, what the acceptance criteria are." If any spec cannot state acceptance criteria, do not split — that is a subtask not yet understood, and splitting it off only manufactures a worker destined to fail.

### 7.3.2 Handoff Contract: Artifacts Only, Never Control

The handoff is the multi-agent system's interface contract (the three-layer contract from Chapter 1 all holds at the seams). Three hard rules in engineering:

1. **Hand over artifacts, never control.** What the verification worker hands the compliance worker is a structured verification report, not an authorization to "keep investigating on my behalf." The receiver gets data, not write access to the upstream state.
2. **Every handoff carries a timeout.** A handoff without a timeout is unbounded waiting — the seed of deadlock.
3. **The manager holds final decision rights.** Workers do not approve each other's dangerous actions; dangerous actions always go back to the manager for confirmation.

In implementation, a handoff is one structured message. The minimal form given in the course material is worth copying verbatim:

```json
{
  "from": "manager",
  "to": "worker.verify",
  "task": "query_balance",
  "timeout": 8000
}
```

Five fields, each with engineering meaning: `from`/`to` support after-the-fact attribution (who dispatched to whom, where it stalled), `task` is an executable subtask identifier, and `timeout` is the deadlock fuse. Timeout values deserve care too: do not pick one uniform number — set each at 1.5–2x the worker's historical P95 duration. Too tight, and normal executions get falsely killed and redispatched, amplifying latency; too loose, and deadlock takes ages to surface. After launch, timeout parameters need periodic review as P95 drifts — like the alert thresholds in Chapter 11, they are configurations that drift.

One more discipline beyond the message: **workers may not rewrite each other's state; they only pass messages; key artifacts go on a shared blackboard, publicly readable.** The communication chain then doubles as a naturally traceable audit trail.

The "shared blackboard" deserves its own explanation. It is the only permitted form of cross-role data sharing in a multi-agent system: key artifacts (such as verification reports and compliance conclusions) are written to a storage area readable by all roles, and roles never pass state privately. The blackboard's benefit is a single source of truth — when two workers cite the same verification conclusion, they cite the same version. Its cost is governance (who may write, when to clean up), so every artifact on the blackboard carries its writer and timestamp, and expired artifacts are archived by the manager.

### 7.3.3 Verifiable Handoff

The stronger handoff contract is the **verifiable handoff**: on receiving an artifact, the downstream does not accept it wholesale but first validates it against declarative rules — are the fields complete, are the value ranges right, do the cited evidence IDs exist. Validation fails, and the artifact goes back upstream with the reason attached; upstream either fixes and resubmits or escalates to the manager.

```yaml
# Compliance worker's admission checks for verification artifacts (teaching figures)
handoff_schema:
  worker: compliance
  accept_from: verify
  required_fields: [account_id, tx_ids, evidence_ids]
  rules:
    - "evidence_ids is non-empty and every entry exists on the blackboard"
    - "tx_ids count <= 200"          # matches the tool cap
    - "conclusion value ∈ {suspicious, clear, uncertain}"
  on_fail: reject_with_reason      # reject with reason; silent dropping is an anti-pattern
```

The value of this mechanism is turning "seam errors" from runtime failures into decidable rejection events: the location, the reason, and the responsible party are all on record, instead of "finally noticing a missing field in the report and spending three hours tracing it back." Chapter 23's LoopX upgrades this mechanism into a formal Capability contract with leases; the rules here are its minimal version.

## 7.4 Preventing Deadlock and Avalanche

The judgment: **multi-agent failure is not "error" but "non-convergence" — the most dangerous failure is one that looks alive while producing nothing.**

### 7.4.1 Deadlock: Waiting on Each Other

A real case from the course material: two Agents each waiting for the other to conclude first. A says "wait for B to verify first"; B says "wait for A to classify first." They politely waited 30 rounds for zero output. There is exactly one fix: **every handoff has a timeout and a termination condition, and the manager has halt authority.**

Deadlock detection needs no fancy algorithm — two signals suffice: hop count (how many times a message changes hands between Agents) exceeds a threshold, or message round-trips between the same role pair exceed 2. Either one trips, and the manager force-halts, persists current state to disk, and escalates to a human or redispatches:

```python
def deadlock_watch(msg):
    if msg.hops > MAX_HOPS:            # a message changed hands too many times
        return halt("hop_limit")
    pair = (msg.from, msg.to)
    if roundtrip_count(pair) >= 2:     # the same role pair is spinning in round-trips
        return halt("idle_roundtrip")  # persist state, escalate to a human or redispatch
```

On design levers, the course's insight is **"concurrency > serial"**: hand parallelizable subtasks to multiple workers spinning at once, and leave the decisions that must be serial to the manager — latency halves, quality does not drop. Conversely, stuffing decisions into concurrent workers as well buys two mutually contradictory conclusions plus one extra round of arbitration overhead.

### 7.4.2 Avalanche Prevention: Blocking Error Propagation

The three handling paths after a worker fails must be decided in advance, not improvised by the manager at runtime:

- **Retry**: for transient faults (timeouts, rate limiting), retry with a cap — usually 2–3 attempts.
- **Degrade**: when retries fail, a weakened path steps in — for instance, if the verification worker dies, the manager degrades to "conclude from evidence already gathered, flagged as incomplete."
- **Circuit-break**: consecutive failures hit the threshold and the whole chain stops, escalating to a human. Better to refuse service than to keep going on bad data.

The other face of avalanche prevention is **budget isolation**: every worker has its own step, token, and time budget, stopping the moment it runs out and reporting "budget exhausted." In a multi-agent system without budget isolation, one worker going in circles burns the whole round's budget. Chapter 3's termination conditions must be provisioned per member in a multi-agent system, plus one global set:

```yaml
# Budgets at three levels: member → subtask → global
budget:
  global:
    max_total_tokens: 120000      # global cap; first limit hit stops the run
    max_wall_time_ms: 90000
  per_task:
    max_tool_calls: 8             # per-subtask, so one subtask cannot eat everything
  per_worker:
    verify: { max_steps: 6, max_tokens: 30000 }
    compliance: { max_steps: 4, max_tokens: 20000 }
    respond: { max_steps: 3, max_tokens: 15000 }
  on_exhausted: report_and_stop   # report "budget exhausted"; silently swallowing it is forbidden
```

Note that `on_exhausted` must be an explicit report, never a silent failure. When a worker's budget runs out, the manager should receive a structured "incomplete + budget spent + artifacts so far," which is what lets the manager choose to redispatch, degrade, or circuit-break — if exhaustion gets swallowed into an empty result, the manager mistakes "found nothing" for "checked and there wasn't any," and the conclusion is simply wrong.

### 7.4.3 Recording Orchestration as Traces

Debugging multi-agent is an order of magnitude harder than single-agent, because failures happen on "hops" rather than "steps." So orchestration logs must be recorded per hop:

```text
[trace] mgr→verify  8ms  OK          # message: who sent to whom
[trace] mgr→compliance  12ms OK      # latency: per-hop delay
[trace] verify→mgr  reply            # report: artifacts returned
[trace] compliance→halt timeout      # circuit-break: timeout/termination
```

The four record types (message, latency, report, circuit-break) together form a replayable distributed trace. When troubleshooting, read the halt and timeout records first, then slow hops, and only last the internal trace of a single worker — the root cause of most "Agent behaving oddly" cases is found in some hop's timeout or redispatch.

### 7.4.4 Orchestration-Level Evaluation and the Closed Loop

Evaluation in multi-agent systems runs at two levels. Per-worker: each worker has its own golden set, and a change only regresses its own slice (the methods of Chapter 10, reused at worker granularity). Orchestration-level: three metrics — end-to-end latency, success rate, and "single-worker degradation" — where the last means one worker's failure rate rising abnormally, which the orchestration layer must be able to distinguish from a whole-system failure.

With tiered evaluation, failure handling can close the loop. The course's loop has three stages: a worker degrades → the manager redispatches (one more chance) → if it still degrades, degrade to single-Agent mode to finish (preserve output, flag quality) → afterwards, attribute and fix from the trace logs. The degradation path must be rehearsed in advance, not invented at the first incident — a multi-agent system that has never run its degradation path does not have one.

**Anti-pattern: multi-agent without halt.** The test is simple: can this orchestration be force-stopped with one switch? Can it answer "who is waiting on whom right now"? If neither, do not put it anywhere it can spend money or send anything out.

## 7.5 When Not to Go Multi-Agent

The judgment: **multi-agent exists for complex, long-horizon, review-requiring tasks; putting it on a simple task is fitting a differential gear to a bicycle.**

Four situations where you clearly should not split:

- **One clear subtask**: one Agent with good tools finishes it; splitting only adds seams.
- **Strongly coupled subtasks that cannot parallelize**: every step depends on the previous step's complete conclusion; parallelism gains are zero and only coordination cost remains.
- **Dispatch overhead > parallelism gains**: splitting into four workers saves 10 seconds of latency while message passing and review add 8 seconds and triple the tokens.
- **No halt/timeout mechanism**: deadlock is certain. This is not a "risk warning"; it is an inevitability.

One hidden cost deserves its own mention: the observability bar is higher for multi-agent. A single Agent is legible from one trace; a multi-agent task needs n traces stitched together to reconstruct the whole run. The observability scheme in Chapter 11 (trace ID threading, span hierarchies) is not "nice to have" on multi-agent — it is "without it, don't ship." Until the team's troubleshooting ability catches up, get the multi-agent trace logs running smoothly in a staging environment first.

The course material gives one quantified feel: after FinBot split into four roles — routing, verification, compliance, response — latency dropped 43%, with two review layers and zero single points of failure (two-week production figures). But note the premise — it proved first that verification, compliance, and response could each be independently acceptance-tested before splitting. The decision order for splitting is always: confirm subtasks can be independently accepted, confirm the gains exceed coordination costs, and only then pick a topology.

Put the three approaches side by side and the boundary is clear:

| Approach | Structure | Failure mode | Iteration | Fits |
|---|---|---|---|---|
| Single Agent | One brain | Single-point collapse | Touch one, break all | Small tasks |
| Chaotic group chat | Peers chatting freely | Deadlock | Hard to trace | Incident scenes |
| Role-based orchestration | Roles + orchestration | Isolated | Independent | Production |

Once orchestration is in place, six levers double as acceptance criteria: faster (concurrency cuts latency), steadier (no single point), clearer (one duty per role), testable (per-role regression), controllable (timeouts and circuit-breakers), scalable (adding a role adds capacity). A multi-agent system that scores none of them is left with nothing but cost.

Self-check list — pass all five before you start:

1. Of the three ceilings (context, specialization, parallelism), how many have you hit? Hit none, don't split.
2. Can every subtask be written up with the triple "input / output / acceptance criteria"?
3. Does every seam have a timeout, validation, and a fallback path?
4. Do the global level and every member each have independent budgets?
5. When something goes wrong, can the trace logs answer "who is waiting on whom"?

## Chapter Summary

- Multi-agent solves the single loop's three ceilings — context isolation, specialization, parallelism; hit none of them, don't split.
- Topology selection: manager-worker by default, pipeline when order must hold, debate for high-stakes qualitative calls; pure group chat is basically an incident form.
- The seam is the contract: artifacts only, never control; a timeout on every hop; the manager holds final decision rights — all three are indispensable.
- **One sentence to remember**: a team of spinning Loops beats one overloaded brain — provided every Loop has a budget and every seam has a timeout.

## FinBot in Practice

FinBot split the single Agent into four roles — routing, verification, compliance, response — with the manager handling dispatch and aggregation. Two-week production figures (**teaching figures**, pedagogically calibrated; data taken from the course case snapshot 2026-11):

| Metric | Before split | After split | Notes |
|---|---|---|---|
| Role count | 1 | 4 | Manager + 3 dedicated workers |
| End-to-end latency | Baseline | Down 43% | Mostly from verification and compliance running concurrently |
| Review layers | 1 | 2 | Compliance + a format check before responding |
| Single-point failures | Whole chain collapses | 0 | Failure isolated at the worker layer |

Core orchestration config parameters (teaching figures):

```yaml
# finbot/orchestrate.yaml — teaching figures (pedagogical calibration)
topology: manager-worker
manager:
  max_workers: 4
  halt_on:            # conditions on which the manager force-breaks
    - "hops > 12"             # message hop count exceeded
    - "roundtrip >= 2 and no_artifact"   # same role pair spinning idle
    - "total_timeout_ms > 60000"
workers:
  verify: { timeout_ms: 8000, max_steps: 6, tools: [query_account, query_transactions] }
  compliance: { timeout_ms: 8000, max_steps: 4, tools: [search_rules] }
  respond: { timeout_ms: 5000, max_steps: 3, tools: [] }
handoff:
  verify_schema: true        # verifiable handoff: missing fields bounce back
  artifact_only: true        # artifacts only, never control
escalation:
  dangerous_action: to_manager   # dangerous actions go back to the manager for confirmation
```

The most convincing item in the before-vs-after: before the split, changing the verification logic meant regressing the entire monolithic prompt, and an average change dragged in two unrelated behaviors; after the split, the verification worker is evaluated and shipped independently, and a change only regresses its own slice of the golden set. **The real dividend of multi-agent is not that 43% latency cut — it is "change one thing, test one thing, ship one thing."** The cost is just as real: total tokens rose by about thirty percent, mostly each worker's system prompt and message overhead — this bill gets tallied again in Chapter 12 on cost accounting.

## Further Reading

- Loop termination conditions and budgets: Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- Verifiable handoff in full form (the Capability contract and leases): Chapter 23, "The Control Plane Kernel: LoopX"
- The token bill that multi-agent amplifies: Chapter 12, "Cost and Caching"
- Getting started with, and the limits of, the role-based multi-agent framework (crewAI): Chapter 27, "General Orchestration Frameworks"
