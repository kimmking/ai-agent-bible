<!-- translated from manuscript/p3-business/19-运营.md on 2026-11-20 -->
# Chapter 19 Operations

> **Chapter overview**: An operations team's time is spent in copy-paste, but its value is produced in judgment. After this chapter, you should be able to split a ticket into the three-stage "classify — draft — human confirm", use confidence-based triage to decide who handles it, and turn an SOP into a flow executable on a graph.
> **Original lecture**: Part 2-14 (Operations Agent)
> **Core takeaway**: **Hand the repetitive labor to the Agent, keep the decisions with people — the point of tiering is to let the automatic and the human each hold their own gate.**

## 19.1 Scenario and the Three-Stage Ticket Workflow

First, the verdict: **Operations' value is not in copy-paste, yet operations' daily work is almost all copy-paste.**

One operations person's day: in the morning, copy-pasting the "account opening failed" template to answer tickets, number 38; at noon, hunting through three group chats for the latest version of the "limit policy" and not finding it; in the afternoon, manually filling forms, reconciling, and chasing follow-ups in the CRM; by evening, the same question has been asked 20 more times. Four symptoms — repetitive, fragmented, error-prone, nothing retained — share one root cause: **the labor is not orchestrated.**

The operations Agent's four capabilities map to four kinds of labor:

| Capability | Labor it replaces | Key dependency |
|---|---|---|
| Intelligent support | Ticket classification, auto-routing | Ticket-system API |
| SOP execution | Step-by-step manual operations that follow a procedure | Flow graph + business-system APIs |
| User operations | Manual audience selection for activation, segmentation, win-back | Segment tags + outreach channels |
| RPA + LLM | Form filling, reconciliation, cross-system shuttling | MCP integration with CRM / tickets / risk control |

The four blocks are not four systems; they share one foundation: **knowledge (RAG), connectivity (MCP), fallback (HITL), observation (trace)**. This maps directly to the two things Chapter 17 "Protocol and Retrieval Infrastructure" delivers — MCP lets the Agent actually act rather than merely talk, and RAG gives it something to check against.

### 19.1.1 Three Stages: Classify, Draft, Human Confirm

The core ticket workflow has exactly three stages, as Figure 19-1 shows.

![Figure 19-1 Ticket three-stage flow](../../figures-en/fig-19-1.svg)

**Stage 1: classify and tier.** Every incoming ticket gets two tags first: a business tag (account opening / limits / complaint / reconciliation) and a tier tag (L0 / L1 / L2). Tier pre-judgment follows business rules, not model mood — anything touching funds, identity, or complaints is pre-judged L2 no matter how confident the model is.

**Stage 2: retrieve and draft.** Following the "check first, then answer" principle, retrieve the grounds from the operations policy library, then generate a reply draft. One real run looks like this:

```text
# User asks: Why did my account opening fail? What is my limit?
1  Classify  → tag as "account opening / limit" ticket, tier pre-judged L1
2  Retrieve  → call the RAG policy library, hit policy #POL-11
3  Execute   → check account status via MCP, confirm the failure cause
4  Answer    → generate draft grounded in the clause, with citation #POL-11
5  Triage    → confidence insufficient, escalate for human confirmation
```

Two details in this chain cannot be skipped. One: **the reply must carry citations** — without a policy number like #POL-11, the user gets a sentence no one can verify, and the reviewer has no way to judge right or wrong. Two: **answer only after checking** — once the policy library updates, answers align automatically; this is RAG's decisive advantage over "writing the policy into the prompt". A policy inside a prompt is a snapshot; a policy inside a knowledge base is alive.

**Stage 3: confidence-based triage.** The exit of the three stages is not "answered"; it routes by confidence into three lanes:

| Exit | Condition | Action | Audit trail |
|---|---|---|---|
| L0 automatic | FAQ / policy queries, high confidence | Answer directly, with citation | Full |
| L1 confirm | Answerable and actionable, medium confidence | Draft the reply, send after human confirmation | Includes human edits |
| L2 to human | Touches funds / identity / complaints, or low confidence | Straight to a human; no customer-facing script generated | Full |

Confidence only governs the boundary between L0 and L1; **L2 is rule-enforced and never looks at confidence**. The discipline rests on the asymmetry of failure cost: a wrong L0 answer, the user asks again; a wrong answer on a funds-related ticket is a complaint plus a compliance incident. Where costs are asymmetric, rules outrank probabilities.

### 19.1.2 How to Build the Classifier

Tiered routing sounds simple; what breaks most easily in engineering is stage 1 — the classification itself. Three practices pin it down:

**Freeze the tag set before training.** Business tags (account opening / limits / complaint / reconciliation...) must be finalized and frozen by the operations manager first, with two or three typical tickets per tag as few-shot examples. Adding tags while running means the same ticket gets classified as "account opening" today and "complaint" tomorrow; routing drifts, and metrics lose comparability.

**"Unclassifiable" is a legal tag.** Forcing a pick among four means one wrong ticket corrupts a whole route. Providing an "other / pending human labeling" exit that flows into L2 is far cheaper than letting it take the wrong path.

**Classification quality goes into evaluation.** Use historically classified tickets as the golden set; regress after every tag-set change, example change, or model swap. Classification accuracy dropping from 92% to 85% — discovering that through user complaints is far too late.

The secret of tiered routing is that it splits one "fully automatic vs fully manual" either-or into three subproblems that can be optimized and evaluated separately. Each one's failure cost is far smaller than a total blowup.

**Anti-pattern 1: one-size-fits-all auto-answering.** All tickets handled automatically regardless of tier, complex ones muscled through too. Short-term resolution looks great; two weeks later complaints and wrong answers rise together, and by the time you roll back, user trust is already gone. The point of tiering is not to limit automation but to **match automation's scope to the cost of its errors**.

Tiering is not one-time configuration either. After launch, check the three-lane split once a week: L0 share rising steadily means the knowledge base is accumulating; L2 share not falling means the classifier is leaking — tickets that belong in L0 get misrouted to L2, and humans end up doing the Agent's work.

## 19.2 Workflow Design (II): Digitizing SOPs

First, the verdict: **An SOP written in a document is only paper; written as a graph, it can be executed.**

The status quo of operations SOPs: a 40-page document, not updated for three years, with new hires learning by asking veterans. Digitization is not feeding the document to the model; it is **translating the SOP into Graph Engineering** — nodes are steps, edges are transition conditions, and human steps become explicit graph nodes rather than "we'll deal with it when it happens".

There are only three translation rules:

1. **Every node has a unique entry condition and a deliverable.** "Use discretion" is not a node; split it into branches with explicit criteria.
2. **Human steps are modeled explicitly.** Any SOP line reading "manager approval" is a HITL node on the graph, with input (approval materials), timeout (escalate to the superior), and output (signed record).
3. **Exceptions take escalation edges, not retry edges.** What the SOP does not cover flows to a human node; retry is only for technical failures (API timeout), never for business exceptions (policy gaps).

The third rule is the one most often done wrong. **Retry and escalation are two different kinds of failure**: retrying an API timeout three times is reasonable; a policy gap retried ten thousand times still yields nothing and only burns the context. The graph's semantics must distinguish these two edges, matching the conditional edges and circuit-breaker exits in Chapter 8 "Orchestration: Graph Engineering".

A graph fragment of a limit-adjustment SOP:

```yaml
# sop-limit-adjust.yaml — graph definition of the limit-adjustment flow
nodes:
  - id: classify        # classify: determine the adjustment type
    next: check_policy
  - id: check_policy    # check the policy library: is the adjustment within the authorized scope
    branches:
      - cond: "in_scope and amount <= limit_default"
        next: draft
      - cond: "in_scope and amount > limit_default"
        next: human_approve      # beyond authority: human node
      - default: human_escalate # not covered by policy: escalation node
  - id: draft           # draft the handling action; do not execute directly
    next: human_confirm
  - id: human_approve   # human approval node: escalate on 30-minute timeout
    on_timeout: human_escalate
  - id: human_confirm   # only after human confirmation, execute via MCP
    next: execute_and_archive
```

Not a single line of model prompt in this definition — **the output of SOP digitization is structure, not prose**. The model is called at exactly two nodes: classify and draft. The remaining nodes are deterministic control flow — this is the departmental version of that formula from Chapter 1: the model is uncertain; the process must be certain.

### 19.2.1 SOP Versions and Regression

Once graph definitions enter the version library, the SOP owns a "change history" for the first time. This brings two capabilities that did not exist before:

**Changes are reviewable.** When policy adjusts, what changes is an edge in the graph definition (say, a limit threshold going from one tier to two); the diff is plain to see, and it takes effect after the operations manager signs off. Compare the status quo: the document changes and nobody knows; a notice goes out in three group chats and two of them never read it.

**Changes are regressable.** Every graph change replays historical tickets: how they flowed before the change, how they flow after, affected ticket counts in plain sight. This is the same idea as shadow mode from Chapter 14 "Online Evaluation", applied at the process layer — validate in parallel first, then switch and ramp.

### 19.2.2 Observability Is the Process's Foundation

Once an SOP is on the graph, every step has a span: which node ran, which API was called, where it stalled. This is not optional — **a process run as a black box cannot be troubleshot (which step broke, what it answered), therefore cannot be reviewed, therefore cannot be improved**. Full-chain tracing, cost metering, and error attribution are covered in Chapter 11 "Observability"; the only addition the operations scenario needs is: make the "ticket number" the trace's join key, so every user follow-up attaches to the same trace.

## 19.3 Workflow Design (III): User Operations

First, the verdict: **The ceiling of outreach personalization is set by frequency capping and experience red lines, not by model capability.**

The three jobs of user operations — activation, segmentation, win-back — share one structure after Agent-ization: select the audience (query segments) → generate (personalized copy) → reach out (send via channels) → collect (performance data flows back). Audience selection and collection are data problems (see Chapter 21); this section covers only the disciplines of generation and outreach.

Of the four steps, the one most likely to cause damage is not generation but outreach. A generation error costs at most a batch of mediocre copy; an outreach error — pushed to the wrong person, pushed too often, pushed to a closed account — damages the user relationship itself, and it cannot be recalled. So the operations Agent's sending channel must have an independent gate layer of its own; the generation segment's "written well" is never a reason to send.

**Personalization is not free improvisation.** Generation takes exactly three inputs: segment tags, historical outreach performance data, and compliant script templates. The model's freedom is compressed into the template's variable slots — salutation, scenario, and product name may vary; return claims, disclaimer wording, and frequency promises may not. This is the same mechanism as Chapter 18's canon loading for marketing copy: **constraints become assets and are injected into the generation layer, not reviewed afterward.**

**Frequency capping is the first experience red line.** However good the copy, pushing it three times a day is harassment. Frequency capping must be a hard validation layer independent of generation: a per-user cap on outreach count within a cycle; over-cap copy is dropped outright and never enters the send queue; when multiple pieces compete for one send slot, business priority orders them, not generation time. Capping rules go into configuration and the version library and get reviewed together with copy — changing the cap and changing the copy follow the same review process, because both directly determine how much users get disturbed.

**The RPA + LLM division must also be drawn clearly.** Form filling, reconciliation, cross-system shuttling — traditional RPA already does these; adding a model pays off in two places. One: fallback where no API exists — RPA can only click fixed buttons and breaks when the UI changes; an LLM's screen-reading comprehension makes it more resilient to UI change. Two: covering judgment steps — after reconciliation finds a discrepancy, "is this entry a fee or a mis-posted account" requires reading the voucher's semantics; that step is the model's job, while transcription and ticking remain RPA's job. **Do not use a model to rewrite RPA scripts that already run stably** — that is a negative-return trade of determinism for uncertainty.

**Anti-pattern 2: letting the Agent answer policy questions and write outreach scripts from training memory.** The policy library has changed; it still cites the old version. The product has been delisted; it still pushes it. What makes this class of error frightening is that it does not error out — the output looks perfectly normal. There is exactly one line of defense: **statements about policy and products must come from current knowledge-base retrieval results, with citations; if retrieval finds nothing, say uncertain and hand it to a human.**

**Anti-pattern 3: answer and forget.** Tickets closed but not archived, nothing retained, the same question re-answered 20 times a day. Feedback must be a fixed closed-loop action: conclusions written back to the CRM, high-frequency questions into the knowledge base, escalated cases labeled and stored — every escalated ticket is training material for automating the next one.

## 19.4 Guardrails: Funds and Identity Demand Human-in-the-Loop

First, the verdict: **The operations Agent's permission boundary is drawn at "touching the account" — reads may be automatic; writes must be human-signed.**

Explicit requirements (non-negotiable):

- The Agent must not directly modify accounts, move funds, or verify identity — these three operation classes must go through HITL with authentication, executed by someone with the authority.
- Customer-facing scripts are bound by compliant templates; promise-class and disclaimer-class wording must pass sensitive-word review.
- All conversations leave a full audit trail, replayable for audit.

One judgment to be confirmed: ⚠ under what definition an automated reply constitutes a "formal promise to the customer", and how its legal effect is determined — institutions differ in practice; defer to legal counsel. Until then, L0 automatic-reply templates should avoid any promissory wording and keep a human-review entrance.

At the tool layer, "read-only" is not a boolean switch but a set of concrete constraints: the account-status API is called with dedicated read-only credentials, and those credentials carry no write permission on the business-system side — even if the model is injected and produces a write instruction, the call is rejected at the business system's permission layer. This is the departmental version of the defense-in-depth from Chapter 15: **guardrails cannot press only on model behavior; every downstream layer must keep one physical gate of its own.**

The right position of sensitive-word review is also worth stating clearly: it filters not "profanity" but **promises and disclaimers**. Words like "principal-protected", "guaranteed profit", "risk-free", "exclusive" in customer-facing scripts get intercepted and rewritten no matter how harmless the context. The reviewer shares the same banned-word list as Chapter 18's marketing gate — two departments facing customers should keep one red-line list, owned by one shared service, not two teams maintaining two lists that slowly drift apart. Consistent with Chapter 18, "历史业绩" (historical performance) is not on the literal list: it goes through combined judgment (blocked only when co-occurring with return-promise wording), otherwise mandatory disclaimer sentences such as "historical performance does not represent future returns" would be falsely blocked.

| Risk | Guardrail | Where it lands |
|---|---|---|
| Unauthorized account / funds operations | All writes go through HITL + authentication | Tool layer: read-only tool surface |
| Scripts cross the red line | Compliant templates + sensitive-word review | Generation layer + gate layer |
| Answers without traceable grounds | Mandatory policy-number citations | Generation layer |
| Process cannot be replayed | Full-chain trace + ticket-number join | Observation layer |

The full mechanism of HITL escalation thresholds, takeover, and handover protocols is in Chapter 15 "Security, Compliance, and Human-in-the-Loop"; this chapter stresses only one point: **in the operations scenario, HITL is not a price paid for efficiency; it is the third exit of the tiering system** — L2's existence is what lets L0 and L1 dare to automate.

## 19.5 Metrics: Resolution Rate, Takeover Rate, Latency

First, the verdict: **Self-service resolution rate means nothing in isolation; it must be read together with three things — escalation rate, latency, and satisfaction.**

| Metric | Definition | Gate reference | Trap |
|---|---|---|---|
| Self-service resolution rate | (L0 + L1 auto-closed count) / total tickets | Set per ticket type | Inflated by misrouting L2 into L0 |
| Escalation rate | L2 count / total tickets | Alert on abnormal movement | Too low = the ones that should escalate did not |
| Average handling time | Ticket intake to closure | Set per type | Counting only automated items, missing human waits |
| User satisfaction | Post-outreach feedback collection | Trend monitoring | Collecting feedback only from satisfied users |

Two explanations. First, **the escalation rate is a two-way gate**: too high means classification or retrieval is weak; too low is actually dangerous — the tiering gate is leaking, and tickets that should go to humans got auto-answered. Both directions need thresholds. Second, **handling time must include human waits**, otherwise L1's "draft + wait for confirmation" segment disappears from the statistics, and that segment is precisely the main component of duration.

Metrics enter the regression gate the same way as Chapter 10 "Guardrails: Evaluation Engineering": changing tiering rules, swapping the retrieval model, tuning script templates — all rerun the golden ticket set; if resolution drops below threshold, block the release.

One more launch-cadence discipline: **staged rollout by ticket type, not by percentage.** Turn on full automation for the "limit inquiry" type first, run it stable for a week, then open up "account opening failure" — because failure costs differ per ticket type; type-based rollout isolates a misbehaving type inside a small set, and rollback does not touch already-validated types. Review the three-lane split once a week: if L0 share suddenly jumps on one type, first check whether the classifier mislabeled hard tickets as easy ones, then celebrate the resolution-rate rise.

## Chapter Summary

- The ticket three stages: classify and tier → retrieve and draft → confidence triage; L2 is rule-enforced and never looks at confidence — where costs are asymmetric, rules outrank probabilities.
- SOP digitization translates the document into a graph: nodes with criteria, humans as explicit nodes, exceptions on escalation edges, never retry edges.
- Feedback is the loop's closing action: conclusions archived, high-frequency questions into the knowledge base, escalated cases labeled and stored.
- **One sentence to remember**: automate what can be automated; escalate to a human without hesitation when needed — tiering is the guardrail's first gate.

## FinBot in Practice

Operations borrows FinBot's foundation with the control flow unchanged: the read-only tools swap to ticket / policy / account-status queries (via MCP), replies must carry `#POL-xx`, the `need_human` predicate swaps for operations tiering, and the three exits correspond one-to-one.

The landing configuration derives directly:

```yaml
# opsagent.yaml — derived from finbot/harness.yaml
route:
  tier: {L0: auto, L1: agent, L2: human}   # tiered routing
kb: ops_policy                             # operations policy library
mcp: [ticket, crm]                         # ticket and CRM integration
guardrail: [hitl, compliance]              # guardrails always on
loop:
  max_steps: 10
  exit:
    - task_done: "reply.cited and reply.sent"
    - need_human: "ticket.involves(money,identity,complaint) or confidence < 0.6"
```

Operations' differences condense into one configuration card:

| Config-card element | Operations' value |
|---|---|
| Workflow difference unique to it | The ticket three-stage exit tiering (19.1.1): L0 automatic / L1 confirm / L2 to human — other departments block on "can this be done"; here the block is "after the answer is drafted, who sends it" |
| Key guardrail parameters | The to-human line: anything touching funds / identity / complaints goes L2 regardless of confidence (19.1.1) |
| Metric caliber | The self-service resolution rate counts sessions, not messages: five follow-up questions are still one ticket; counting messages books repeated follow-ups as multiple resolutions |

Sample readings: self-service resolution 78%, escalation 22%, satisfaction 95% (sample output, not production-measured, snapshot 2026-11) — read the resolution rate under the session caliber, and read it paired with the escalation rate.

The lesson operations adds on its own is the knowledge base's shelf life: **after a policy revision the old clauses still hit, replies carry expired numbers, and the self-service resolution rate slides first with complaints arriving later**. The fix is a weekly caliber review plus a delisting mechanism (pedagogical caliber): expired entries are delisted first, then re-entered.

## Further Reading

- Graph engineering's nodes, conditional edges, and circuit-breaker exits: Chapter 8 "Orchestration: Graph Engineering"
- MCP's three primitives and system-integration governance: Chapter 17 "Protocol and Retrieval Infrastructure"
- The HITL escalation-threshold matrix and handover protocol: Chapter 15 "Security, Compliance, and Human-in-the-Loop"
- Full-chain tracing and the four-way error-attribution method: Chapter 11 "Observability"
- The data-fetching foundation behind audience selection and performance collection: Chapter 21 "Data Analysis"
