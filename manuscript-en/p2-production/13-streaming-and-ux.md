<!-- translated from manuscript/p2-production/13-流式与体验.md on 2026-11-20 -->
# Chapter 13 Streaming and Experience: Users Wait for a Reaction, Not an Answer

> **Chapter overview**: After this chapter, you should be able to turn one 8-second Agent computation into an experience where the user is "following along" from second 1: first token back at speed, progress on tool calls, interruptible at any moment, and a clean wrap-up after interrupting. Latency engineering treats not slowness but "perceived slowness".
> **Original lecture**: Part 2-03 (Streaming Output and Latency Experience)
> **Core takeaway**: **Users wait for a reaction, not an answer; streaming turns "currently computing" into "perceivable progress".**

## 13.1 Feeling Fast Matters More Than Being Fast

The verdict: **Perceived latency is not real latency; the first lesson of experience engineering is to read the two numbers separately.**

An early FinBot production scene, in the classic mold: the user says "run a portfolio diagnosis for me", the screen sits still for 8 seconds with no reaction, then the answer appears — "your portfolio leans toward equities; rebalancing is advised". The answer itself was decent, but the user had switched away at second three. The post-mortem conclusion was blunt: **what users perceive is not "slow" but "broken"**. The same 8 seconds — black screen or "working" — decides whether the user stays.

Diagnosing this problem takes only three symptoms: synchronous blocking (no text until everything is computed), zero intermediate state (thinking and database lookups invisible throughout), and perceptual distortion (perceived latency far exceeding real latency). Note that not one of them is "slow computation" — a real 8 seconds is not outrageous for a multi-step diagnosis; what is outrageous is eight seconds of a dead-silent interface.

### 13.1.1 Why Agents Are Slow by Nature

An ordinary API is slow in its single processing pass; an Agent is slow through **the stacking of multiple beats**. One answer passes through an N-beat loop, each beat one model call plus zero to two tool calls, and any beat's jitter adds into the total latency. Two consequences follow: first, an Agent's total latency has enormous variance — the same question can take 3 seconds or 30, with P99 far from the mean; second, the slowness is structural, and "make the model faster" via prompting is nearly useless.

Structural slowness yields only to structural measures, along three directions spanning three chapters: **let the user see something sooner** (streaming, this chapter), **make each beat itself faster** (model tiers and caching, Chapter 16), **make the wait interruptible and resumable** (Section 13.3 of this chapter and durable execution in Chapter 26). This chapter handles only the first direction, yet it is precisely the one with the highest return on effort: it changes no computation, only the order of presentation.

### 13.1.2 The Mental Model: An Elevator with a Floor Display

You cannot shorten the elevator's ascent, but the floor display — "floor 3… floor 5…" — makes the wait anxiety-free. Streaming output is the floor display installed on the Agent's computation: the Agent "climbs the stairs" in the background while the interface announces in real time "which floor we have reached". The source material's quantified impression: **for the same duration, a wait with visible progress feels twice as fast**.

This mental model yields this chapter's design goal directly: not to crush total latency (that is Chapter 16's routing and model tiers), but to **pull first feedback forward to the hundred-millisecond scale and turn the intermediate process into visible events**.

### 13.1.3 First Token: The Foundation of All Experience

Time to first token (TTFT) is the primary metric of streaming experience; the reference target is under 200 milliseconds:

- **Ack first**: on receiving a request, reply immediately with an acknowledgment ("Sure, starting your diagnosis…"); this line depends on no computation and can be sent in parallel with task startup.
- **Skeleton screens**: the interface reserves placeholders before data arrives; do not wait for content to lay out.
- **Silence forbidden**: the user sends a message and nothing on screen changes — the most expensive experience incident; silence equals departure.

FinBot's measured figure is TTFT of 180 milliseconds: acknowledgment at 0.1 seconds, tool progress at 0.4 seconds, conclusions streaming out segment by segment from 1.9 seconds. The real computation is still 8 seconds, but from second 0.1 the user is "following along".

Two implementation details decide success or failure. First, the acknowledgment must be parallel with task startup, not serial — if "Sure, working on it" waits for the first beat's model return before being sent, TTFT is dragged back to the seconds scale. Second, monitor TTFT by P95, not the mean: a system averaging 200 milliseconds may have half its requests above 800, and every time, the user experiences that bad tail. Write TTFT into Chapter 11's technical dashboard, on screen alongside latency and errors.

## 13.2 Streaming Protocols and the Step Stream

The verdict: **Streaming is not one channel; it is a family of protocols whose feedback granularity gets finer level by level.**

The source material divides output forms into four paradigms, feedback granularity from coarse to fine:

| Paradigm | Feedback granularity | Black-screen duration | Fits |
|---|---|---|---|
| Full return | Everything delivered at once | Longest | Internal tools, batch processing |
| Token stream | Emitted character by character | Only the blank before the first token | General Q&A |
| Structured step stream | Plan and tool status precede prose | Nearly none | Multi-step Agents |
| Optimistic UI | Placeholder first, backfill later | None | Customer-facing products |

The single-channel character stream (Token stream) solves only "the text does not stall"; it does not solve "what is the Agent doing". What a multi-step Agent really needs is the **step stream**: pushing every beat of the loop — which tool is being called, what stage it has reached, what it obtained — to the interface as structured events. This requires the loop itself to have an event outlet, and Chapter 11's span system is exactly a ready-made event source: **the start and end of every span is naturally a step event**. The mapping is direct: a `tool.call` span's start/end become `tool_start` / `tool_end` events, `llm.call`'s first output block becomes a `chunk` event, and the trace's end state becomes the `done` event. Observability and experience engineering are here two consumers of the same infrastructure — which is also why instrumentation must be explicit: without solid instrumentation, there is no experience to speak of.

### 13.2.1 Choosing Between SSE and WebSocket

The selection criteria are directionality and degradation needs:

| Dimension | SSE | WebSocket |
|---|---|---|
| Direction | Server → client, one-way | Bidirectional |
| Transport | Plain HTTP, auto-reconnect | Separate protocol; heartbeats are your job |
| Interruption | Client disconnect cancels | Needs a custom cancel message |
| Fits | Q&A-style streaming (most scenarios) | Two-way collaboration, real-time co-editing |

The dominant shape of Agent Q&A is "one question, one answer, the server streams"; SSE's one-way semantics match exactly, and auto-reconnect throws in weak-network tolerance for free. WebSocket is necessary only in genuinely bidirectional scenarios. The minimal implementation is a few lines:

```js
// Server: emit SSE segment by segment
res.setHeader('Content-Type', 'text/event-stream')
emit('Sure, running your diagnosis…')            // first token: acknowledgment precedes computation
emit('[Tool] Fetching positions…')               // step event
for (const chunk of gen()) emit(chunk)           // body, segment by segment
```

### 13.2.2 Three Design Rules for Step Events

1. **Events carry a type**: `ack` / `tool_start` / `tool_end` / `chunk` / `done`. The interface renders by type; never guess from strings.
2. **Events carry a sequence number**: on out-of-order arrival you can drop stale events and detect stream breaks.
3. **Translate the wording for customers**: engineering details inside events (`tool_call`, `LLM reasoning`) must not be broadcast verbatim; the interface side maintains a translation table — "calling an API" is rendered as "querying your positions". Progress the user understands is the only progress that counts.

The event sequence assembled by the three rules looks like this (the first few entries of one FinBot diagnosis):

```
{"type":"ack",        "text":"Sure, starting your diagnosis…",     "t":0.1}
{"type":"tool_start", "tool":"query_positions", "seq":1,  "t":0.4}
{"type":"tool_end",   "tool":"query_positions", "seq":1,
                      "status":"ok", "t":1.0}
{"type":"tool_start", "tool":"risk_scan",       "seq":2,  "t":1.2}
{"type":"chunk",      "text":"Portfolio leans equities, ", "seq":1,  "t":1.9}
...
{"type":"done",       "reason":"completed",                "t":8.1}
```

What the interface presents is another language: tool progress bars, character-by-character bubbles, stage checklists. **Event density exists for machines to align on; presentation density is for humans to read** — the translation layer between them is precisely this section's three rules.

![Figure 13-1 Streaming rendering sequence diagram](../../figures-en/fig-13-1.svg)

Figure 13-1 draws one complete streaming session as three swim lanes: user actions on the left, the server's event stream in the middle, interface rendering on the right. Watch two key positions — the first row, where the ack event arrives at second 0.1, parallel with task startup: that is where TTFT comes from; and the four rows after the interruption line, the complete wrap-up sequence from "stop clicked" to "completed stages retained", each step corresponding to one mandatory item from Section 13.3.

The third rule is the most commonly committed error: broadcasting internal implementation as progress. Seeing "executing tool_call" only confuses the user more. **The audience of progress announcements is the user, not the developer.**

### 13.2.3 The Measure of Mid-Step Visualization

The step stream has an excessive form too: a message pops on every beat, a five-beat loop fires a dozen notifications, and progress itself becomes noise. Two principles set the measure:

**Merge by stage**. Multiple tool calls within one stage merge into one status line ("fetching positions and transactions", not two), updating only when the stage changes. Never show more than three in-progress statuses on screen at once.

**Broadcast failures immediately; successes can batch**. Tool failures, triggered retries, escalations to a human — such events must be visible instantly; they are the basis on which the user decides "keep waiting or cancel". Normal progress may be announced at the stage's rhythm. In one sentence: **progress may be merged; anomalies must go straight through.**

## 13.3 Interruptible and Resumable

The verdict: **A stream you can start but not stop is not an experience feature; it is a runaway risk.**

Long tasks must give the user a "Stop" button, and the button must actually stop things. Semantically, interruption must answer three questions: **what to stop** (stop generating, or cancel the whole task), **what to keep** (retain or clear what was already generated), and **whether to resume** (can it continue from the breakpoint).

### 13.3.1 Three Things a Clean Wrap-Up Requires

First distinguish interruption's three levels — what exactly is being stopped when the user clicks "Stop":

| Level | Semantics | Interface behavior |
|---|---|---|
| Stop generating | No more text; the task terminates | Completed parts retained, the half sentence withdrawn |
| Cancel the task | The whole task is voided | Return to the pre-question state |
| Redo | Discard this round and re-execute | Context retained; runs again from the start |

Most products need only the first level, but the button label must match the semantics — a button that says "Stop" yet voids the whole round takes away what the user already waited eight seconds to get.

After the user clicks "Stop", the system must do three things; missing any one is an incident:

1. **Stop generating**: send a cancel signal to the model side and halt further token consumption — interruption is not only an experience problem but a cost problem; the runaway loop nobody stops is backstopped by Chapter 3's termination conditions, and the loop someone does stop is backstopped here.
2. **Transactional rollback**: no half sentence on screen. Paragraphs already sent but unfinished must be withdrawn from the interface, and uncommitted intermediate state in the database must roll back; leftover half-sentence dirty data from an interruption damages trust worse than a black screen.
3. **Keep the usable parts**: step results that completed and passed validation are retained and labeled ("position analysis completed, diagnosis not completed"), so interruption does not void everything.

Three anti-patterns correspond to the absence of the three items: "generating…" that cannot be closed, forcing a page refresh — no cancel entry; a half sentence left on screen after stopping — no rollback; returning after stopping to find the task starting from zero — no checkpoint. To judge whether a product's streaming is finished, look at exactly these three: **the completeness of the interruption chain separates toys from production better than streaming itself**.

### 13.3.2 Resuming from Checkpoints and the Durable Base

How deep "resumable" goes depends on where task state lives. State kept only in the front-end session dies on refresh; state kept in server-side checkpoints allows resuming from "beat 3 completed" after an interruption. The precondition of resume-from-breakpoint is **writing a checkpoint at the end of every beat** — which is precisely the problem durable execution exists to solve: task state externalized, replayable, idempotent. The full durable-execution mechanism (checkpointing, replay, compensation) unfolds in Chapter 26; this chapter only requires you to remember the dependency: **streaming makes users dare to start long tasks; persistence makes interruption not mean voiding; only together do they make long tasks usable.**

Resumption has two easily missed details. First, resumption must be idempotent: when restoring from a checkpoint, beat 3's tool call must not actually fire again — actions that already produced external side effects (sending notifications, writing to the database) are marked "completed" in the checkpoint and skipped on restore, not replayed. Second, resumption must re-enter the budget ledger: 40,000 tokens were spent before the interruption, and the remaining budget on resume continues from there — otherwise "interrupt and resume" becomes a back door around the budget. Neither detail is a streaming-layer feature, but the streaming layer must know they exist, or the interface will announce fake progress of "doing it all over again".

## 13.4 Progress Design for Long Tasks

The verdict: **Progress has two expressions: percentages and staged outputs; most tasks can honestly use only the latter.**

An Agent's total duration is hard to estimate — how many tools the next beat calls is the model's call. Faking a progress bar stuck at "99%" is worse than showing none. The honest approach is to cut the task into stages the user understands, reporting per stage "what was completed" rather than "what percentage is complete":

```
▸ Fetch positions          [Completed]    1,240 records
▸ Risk scan                [In progress]  Equity class covered
▸ Industry comparison      [Waiting]
▸ Generate diagnosis       [Waiting]
```

The staged checklist beats the progress bar in two more ways: the user can tell what each stage is doing (paired with Section 13.2's wording translation), and any stage's output can be retained independently — which directly serves Section 13.3's "keep the usable parts".

### 13.4.1 The Waiting-Experience Pattern Library

Converge the interface forms of long waits into five patterns, chosen by wait duration:

| Pattern | Form | Suited wait |
|---|---|---|
| Instant acknowledgment | "Received, processing" | Hundreds of milliseconds |
| Skeleton screen | Gray blocks as placeholders, backfilled on arrival | Seconds |
| Stage checklist | Items light up one by one (this section's example) | Several to tens of seconds |
| Summary first, detail later | A good-enough conclusion first, details backfilled | Minutes |
| Closable background run | Task moves to notifications/push messages | Minutes and up |

The criteria are wait duration and user intent: how long the wait is changes what the user expects. For hundred-millisecond waits, any decoration is superfluous; for waits of minutes or more, the user must be allowed to leave, recalled by a notification on completion — which relies on Section 13.3's checkpoints: **the user leaving does not void the task**.

The pattern library means something only when bound to metrics: each pattern maps to a guarding metric — instant acknowledgment watches TTFT, the stage checklist watches the stage-advance interval, summary-first watches the summary trigger rate and its consistency with the final answer, the closable background run watches task completion rate. Once these metrics enter Chapter 10's regression dashboard, experience changes can be guarded like feature changes: **perceived experience can be regression-tested too, as long as it is quantified first** (the source material's four measures: TTFT, streaming completeness rate, user dwell time, satisfaction).

### 13.4.2 When Stuck, Lead with a Summary

When the wait exceeds the threshold, rather than leaving the user empty-handed for the full answer, degrade to a conclusion summary first and backfill the detailed analysis in the background: lead with the good-enough conclusion "the portfolio leans toward equities and volatility runs high", then supply the detailed attribution. One fallback discipline accompanies it: **the source of degraded output must be labeled** ("detailed analysis in progress; the following is a preliminary conclusion") — never let the user take the summary for the final answer.

### 13.4.3 The Boundaries of Streaming and Its Guardrails

Four scenario classes should not stream: responses that are fast anyway (pure database lookups returning within 300 milliseconds — streaming only adds complexity); batch and offline tasks (nobody is watching an interface); results that must be atomically consistent (an error mid-stream is hard to roll back); compliance requiring review before release (you cannot emit while screening).

Streaming itself carries three guardrails; missing one is digging a pit for experience engineering: **every frame passes compliance filtering** — emitting while skipping checks hands violating content straight to the user; **interruptions go through transactional rollback** — see Section 13.3; **never fabricate progress** — a stage checklist is always preferable to a fake percentage.

## Chapter Summary

- Perceived latency is not real latency: ack first (TTFT under 200 milliseconds), skeleton screens, silence forbidden — these three turn "8 seconds of black screen" into "a reaction at second 0.1".
- Feedback granularity gets finer from full return to Token stream to structured step stream to optimistic UI; a multi-step Agent's step events reuse Chapter 11's span system directly.
- The three things of interruption: stop generating, transactional rollback (no half sentence on screen), keep the usable parts; resume-from-breakpoint depends on server-side checkpoints (Chapter 26).
- **One sentence to remember**: users wait for a reaction, not an answer — keep the user present first, deliver the conclusion after.

## FinBot in Practice

FinBot's event protocol and front-end conventions live in one interface spec (pedagogical calibration; event names are FinBot internal conventions):

```yaml
# finbot/stream.yaml — step-stream event protocol
events:
  ack:       "Immediate acknowledgment; target TTFT <= 200ms"
  tool_start: {fields: [tool, label_zh, seq]}    # label_zh holds the customer-facing wording
  tool_end:   {fields: [tool, seq, status]}
  chunk:      {fields: [text, seq]}              # body, segment by segment
  done:       {fields: [reason]}                 # reason: completed | user_cancel | budget
rules:
  first_token: "the ack event is emitted in parallel; never wait for task startup"
  translation: "tool name → customer-facing wording map; broadcasting engineering details is forbidden"
  interrupt:   "stop clicked → send cancel → stop generating + roll back the half sentence + retain completed stages"
  fallback:    "on waits over 5s, give a summary first, labeled 'preliminary conclusion'"
  guard:       "every chunk passes the compliance gateway; a hit truncates immediately"
metrics:                                         # wired into the Chapter 10 regression dashboard
  - ttft_p95            # target 200ms (measured 180ms)
  - stream_complete_rate  # streaming completeness rate (measured 98%)
  - cancel_latency      # time from stop click to a clean interface
```

The before/after comparison comes from the same "portfolio diagnosis" request: before — 8 seconds of black screen, user churn, no interrupt entry; after — acknowledgment at 0.1 seconds, tool progress at 0.4 seconds, conclusions streaming from 1.9 seconds, interruptible throughout, with completed stages retained after interruption. The real computation time did not change (still 8 seconds); what changed is that from second 0.1 on, the user sees every step.

## Further Reading

- The mapping between step events and spans: Chapter 11, "Observability"
- Termination conditions and budget circuit-breaking: Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- Checkpoints and the durable-execution mechanism for resuming from breakpoints: Chapter 26, "State & Memory Layers and the Durable Base"
- Compressing real latency with model tiers: Chapter 16, "Model Selection, Routing, and Inference"
