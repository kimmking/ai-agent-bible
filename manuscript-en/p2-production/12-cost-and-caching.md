<!-- translated from manuscript/p2-production/12-成本与缓存.md on 2026-11-20 -->
# Chapter 12 Cost and Caching: Never Pay Twice for the Same Answer

> **Chapter overview**: After this chapter, you should be able to take an Agent bill apart, point out which four items the money goes to, and use a three-tier interception — semantic cache, Prompt Cache, small-model downgrade — to cut the repeated spending. The core is to build a habit: before every generation, first ask "has this part already been computed — and paid for — once".
> **Original lecture**: Part 2-02 (Cost and Caching Optimization)
> **Core takeaway**: **Tokens are the Agent's electricity bill; reuse what can be reused, downgrade what can be downgraded — the same answer at one-tenth the cost.**

## 12.1 Anatomy of the Cost Structure

The verdict: **An Agent's cost is not "model unit price × number of calls"; that is only the part visible on the bill.**

Cost engineering sits where it does in Part 2 by design: Chapter 11 first makes you "see the spending"; this chapter lets you "cut the spending" — the order cannot be reversed. Optimizing without per-session metering is dieting with your eyes closed: you don't know whether you saved, and you don't know whether you saved in the wrong place. Every number in this chapter (a 60% hit rate, a 70% reduction, and so on) presumes the metering foundation laid in Chapter 11.

First, look at the shape of a money-burning scene: ten thousand users ask "what is my balance" on the same day. FinBot's handling — every time, it re-sends the 2,000-token product manual as the system prompt; every time, it runs full retrieval; every time, it generates with the flagship model. The same sentence was computed at full price, verbatim, ten thousand times; rates unchanged, market unchanged, yet the vectors were recomputed ten thousand times. That day's cost came close to ten times the budget.

The bill breaks into four items; miss one and you will optimize in the wrong direction:

| Component | What it covers | Common misconception |
|---|---|---|
| ① Prompt | System prompt, context, history | Believing "prompts are free" — they are billed at full price per input token |
| ② Completion | What the model generates | Optimizing only the input; an uncontrolled output is just as expensive |
| ③ Retrieve | Vector queries, reranking | Forgetting that embeddings themselves cost money |
| ④ Tools | External APIs, compute resources | Not on the model bill, but paid all the same |

### 12.1.1 Three Hidden Costs

Beyond the bill, three costs sit outside the "unit price" yet amplify it:

**Repeated computation.** The same question invokes the full model again and again. It is the most common of the three: in high-frequency Q&A scenarios, a large share of requests are semantically the same one. This is exactly what Section 12.2 solves.

**Context bloat.** Every turn stuffs in the product manual, the history, and the tool descriptions in full. More turns, bigger input; cost grows on the order of turns squared — the direct financial consequence of Chapter 4's Context Engineering. Context compression saves more than window space; it saves real money.

**Overkill.** "Dirty work" like intent classification and parameter extraction also runs on the flagship model. It needs none of the flagship's reasoning; a small model suffices, at a unit price an order of magnitude lower (for the tiering, see Chapter 16). There is a list of typically downgradable jobs: intent and difficulty classification, query rewriting, format conversion and field extraction, simple summarization. Conversely, anything involving multi-step reasoning, money-amount and risk judgment, or generation that must cite evidence — do not downgrade. The list itself must go into evaluation — **the boundary of downgrading is measured, not guessed**.

### 12.1.2 The Cost Formula and Per-Turn Amplification

To account for one multi-turn task precisely, the formula is:

```
cost(task) = Σ_turn ( input tokens(t) × input price + output tokens(t) × output price )
           + Σ external costs of retrieval and tools
input tokens(t) ≈ system prompt + accumulated history(t) + this turn's retrieval results
```

The key is the second line: **input accumulates across turns**. In a 12-beat task, even if each beat adds only 800 tokens, the input by beat 12 is already approaching the ten-thousand scale. That is why the first lever of "saving tokens" is always compressing the context (Chapter 4), never shrinking the output.

### 12.1.3 Averages or the Long Tail

The cost distribution is long-tailed just like the latency distribution: the overwhelming majority of requests are cheap, and a few are outrageously expensive. So the most important number on a cost dashboard is not the average but the **P95** — it says how expensive "the most expensive 5% of requests" are. Chapter 11's per-session metering provides the drill-down: when P95 anomalies appear, follow the trace to those few sessions, which usually reduce to three causes — context bloat, looping in circles, repeated retries. Each of the three has a remedy, but every remedy presupposes seeing first. A team without metering can only wait for month-end reconciliation, by which time the long tail has dissolved into the month's average, with nothing to grab.

The corresponding optimizations come in only three kinds; this chapter unfolds them in "interception order":

1. **Reuse**: the same thing is computed once (12.2, 12.3).
2. **Downgrade**: the simple stuff does not get the expensive model (12.4).
3. **Reduction**: tokens that need not be sent are not sent (covered in Chapter 4; this chapter only flags where it sits on the bill).

## 12.2 Semantic Cache

The verdict: **What a semantic cache solves is not "storage and retrieval" but "recognizing different phrasings of the same thing".**

Why ordinary caches fail on Agents already appeared in Section 11.1: an Agent's input is never exactly the same twice. Users do not repeat a question word for word; multi-turn dialogue changes the context every time; retrieval results fluctuate. So a cache that works for Agents must first perform a "semantic normalization" — mapping different surface texts onto the same intent. The essence of this step is adding a layer of **equivalence-class judgment** to each request, and equivalence-class judgment can itself err — which is why every discipline of the semantic cache (threshold, scene tag, negative-sample regression) is stricter than an ordinary cache's.

"What is my balance", "how much money do I still have", and "what remains in the account" are three different strings, one intent. An exact-match cache fails on all three — three requests, three full-price bills. A semantic cache embeds the question first, searches for a near neighbor in the cache-key space, and counts a hit once similarity crosses the threshold:

```python
# Minimal closed loop of a semantic cache
key = embed(q).nearest(cache_keys, threshold=0.92)
if key is not None:
    return cache[key]        # Hit: no LLM call; the entire prompt + completion is saved
```

The source material's effect figures: about 80% of FinBot's users ask high-frequency, homogeneous questions such as balances and common fees; after the semantic cache went live, the hit rate was 60%, the cost of the hit portion dropped about 70%, and it consumed no model quota at all. These two numbers (60%, 70%) are the main inputs to the cost ledger in Section 12.5.

### 12.2.1 Four Disciplines of Key Design

| Discipline | Rationale | Counter-example |
|---|---|---|
| Key on the semantic hash, not the raw text | "What remains in the account" must hit "What is my balance" | Exact strings as keys leave the cache effectively useless |
| Keys carry no user identity | Prevents cross-account mixing and privacy leaks | Concatenating user IDs into cache keys |
| Keys carry a scene tag | Rule-base answers and chit-chat answers must not cross-contaminate | One global cache space |
| Tune the threshold per scene | In high-risk scenes, prefer a miss | A uniform 0.92 across the system |

The threshold is the parameter that needs the most care. Raise it and the hit rate falls — the cache was built for nothing; lower it and "how is interest computed" wrongly hits "how are fees computed", and users receive wrong answers without ever suspecting. **The threshold is not a technical parameter; it is a contract clause between quality and cost** — which is why it must enter evaluation: Chapter 10's golden set should hold a dedicated batch of "synonymous but not identical" negative samples, purpose-built to catch a threshold set too loose.

### 12.2.2 Invalidation: A Cache Must Expire

A cache's danger lies not in being slow but in being **stale**. The market moved, the fees changed, and the stale cache is still serving users — that is "deciding on a wrong price", far worse than not answering. Two hard guardrails:

1. **Every cache must carry a TTL**, and critical business data (fees, quotas, rule versions) is wired to invalidation events: clear the cache the moment the data updates; do not wait for the TTL to lapse naturally.
2. **Answers carry a freshness stamp**: a cache-hit answer notes "per the fee schedule as of time X", making the staleness risk explicit.

The cross-account incident deserves a full description, because it is the easiest risk to underestimate: user A asks "my balance"; the cache happens to hold a near-identical question user B just asked; the key also mixed in session features — A receives B's balance. This is not a hypothetical risk; it is the standard consequence of the anti-pattern "using user identity as the cache key". The guardrail order is: **first make sure the key contains no identity (semantic hash + scene tag), then talk about hit rates**. No trick that pushes the hit rate up may come at the price of putting user features into the key.

### 12.2.3 Embeddings Are a Cost Too

The most easily ignored repeated charge is the vectors themselves. Query vectors: the same question is never recomputed (the cache key already is its vector; reuse it). Document vectors: computed once at index build, reused long-term, refreshed only when the corpus updates — the TTL follows the corpus version, not the calendar. Recomputing embeddings on every retrieval amounts to an invisible tax on every request.

In the same family as embedding caching is **request coalescing**: identical questions flooding in within the same second are computed once, and the result is broadcast to all waiters. When a hot event strikes (say, a fee announcement has just gone out), coalescing works more directly than the cache — the cache stops "what has already been asked"; coalescing stops "what is being asked simultaneously".

### 12.2.4 Fit: Caching Is Not Universal

| Tier | Measure | Effect figure | Fits |
|---|---|---|---|
| Low | Context de-redundancy only | Slight drop | Getting started, prototype validation |
| Mid | System prompt through Prompt Cache | 30%–50% reduction | Most production systems |
| High | Multi-level cache + small-model downgrade | Over 70% reduction | Production at scale |

Four scenarios should not adopt a cache: tiny call volume (hundreds per day; the optimization gains less than the maintenance costs); highly personalized answers (hits are naturally rare); strongly real-time (the market changes by the second; the staleness risk outweighs the savings); no observability baseline (caching before you know where the money goes means you cannot verify any saving). **A cache is built for high-frequency, homogeneous, weakly-real-time Q&A** — run your own traffic through that sentence before you start building.

## 12.3 Prompt Cache and KV Reuse

The verdict: **The system prompt's tokens are billed again every turn, yet they almost never change — this is the most free-of-charge optimization on the table.**

Think of every generation as running air conditioning: if one unit can be shared, do not install one per household. The semantic cache intercepts "the same question"; Prompt Cache intercepts "the same prefix". They are complementary, not substitutes — when the former hits, the model is not called at all; when the latter hits, the model is still called, only more cheaply. The mechanism lives on the model-serving side: the KV state generated for the input's prefix portion (system prompt, tool descriptions) can be reused, and the hit portion is billed at a steep discount. It changes no semantics; it is purely a wallet optimization.

To collect this discount, **the token-sequence prefix must be identical**:

| Technique | Practice | Counter-example |
|---|---|---|
| Keep the prompt stable | Put the product manual in the system prompt; do not churn the prefix | Dynamically prepending a timestamp to every request |
| Variants go at the tail | Concatenate per-turn changes (user input, retrieval results) at the end | Stuffing changing context into the head of the system prompt, so the cache never hits |
| Verify hits | Reuse by hash; on a miss, fall back to full price | Assuming a hit is guaranteed and building no fallback |
| Freeze tool descriptions | Once the tool surface is settled, freeze the text | Dynamic counters inside tool descriptions ("3 todos pending") |

The third row's counter-example deserves a name-check of its own: **"stuffing the changing user context into the head of the system prompt every turn" is the most common act of self-sabotage**. It makes the prefix different every turn, zeroes the discount, and yet looks "perfectly reasonable" — after all, context up front matches intuition. The correct assembly order is: stable prefix (role, rules, tool descriptions) → semi-stable (product manual) → volatile (history and this turn's input). This does not conflict with Chapter 4's "position is information" principle: volatile content belongs at the tail, which is also exactly where recent information should sit.

The last discipline: **Prompt Cache is a discount, not a free lunch**. The hit portion is still billed at the discounted rate and must be recorded separately as `cache_read` (Chapter 11's metering field); otherwise you cannot answer "how much did the discount actually save".

### 12.3.1 When the Cache Invalidates

The prefix cache's TTL is managed server-side; invalidation covers expiry and prefix changes. All four changes below zero out the discount; when configuring, know which one you are touching:

| Change | Consequence | Handling |
|---|---|---|
| Edited system-prompt wording | Entire cache invalidated; next day's bill rises | Align with releases; avoid frequent micro-tweaks |
| Changed model or version | KV state does not transfer; billing restarts from scratch | Handle centrally in an upgrade window |
| Changed tool surface | Tool descriptions sit in the prefix; same invalidation | Tie to the tool-surface review (Chapter 5) |
| Dynamic content mixed into the prefix | Every request invalidates | Enforce "variants go at the tail" strictly |

The fourth row was already discussed; it sits in the table because it is the only invalidation that happens **continuously** — the first three are event-shaped and can be planned around; the fourth is a design error paying a toll on every single request. Before launch, verify prefix hits with a probe set of requests; that beats reading the bill afterward by a wide margin.

## 12.4 Small-Model Downgrade and Tiering

The verdict: **The basis for downgrading is not "model size" but "task difficulty and risk".**

Of the three kinds of optimization, the downgrade decision is the hardest to get wrong and also the easiest to get wrong: done right, it saves an order of magnitude in money; done wrong, it hands a complex task to a small model, and the rework costs more than the savings. Route the judgment to a dedicated classification step — **use a small model to grade each request's difficulty** — which is itself an application of downgrading (classification is the canonical dirty work):

```python
# Entry of the three-tier interception: cache first, route on miss
if semantic_cache.hit(q):
    return semantic_cache.get(q)
route = small_model.classify(q)   # simple | standard | complex
if route == "simple":
    return small_model.answer(q)  # answer directly
# only standard / complex reach the large model; complex gets a reasoning budget cap
```

The interception order itself matters: **the cache precedes the router**. A request that hits the cache should not waste a classification call; conversely, the router's classification result can feed into the cache key (the scene tag) — the two are sequential, not either/or. The FinBot traffic structure in the source material bounds the upside: about 80% of users ask high-frequency, homogeneous questions like balances and common fees; after the three-tier interception, the flagship model serves only the remaining ~20% of genuinely hard problems — **the essence of downgrading is not making the model cheap; it is making the expensive model appear only where expense is warranted**.

The tiering chain observes two disciplines. First, **the downgrade chain must carry a quality gate**: the small model's output passes a structured validation or confidence check; failing that, it escalates a tier and re-answers — the floor of saving money is not getting worse, and answer consistency is regression-verified against the golden set (Chapter 10). Second, **reasoning models must have a budget cap**: slow thinking can burn several times the tokens of ordinary generation; without a cap, one complex request can devour a day's budget headroom (for the full discipline on reasoning models, see Chapter 16).

![Figure 12-1 Cost decision tree for request tiering](../../figures-en/fig-12-1.svg)

Figure 12-1 draws the three-tier interception as a decision tree: a semantic-cache hit returns directly (cost near zero); on a miss, the small model first grades difficulty — simple tasks answered by the small model, mid-tier tasks by the flagship model, complex tasks into the reasoning model with a budget cap; Prompt Cache is the discount layer spanning every missed request; in the end, all paths converge into the same accounting and evaluation.

### 12.4.1 The Downgrade Chain's Safety Net: When Wrong, You Can Escalate Back

The complete form of a tiering system is not "tier downward" but "tier downward + escalate back up". Every downgrade tier needs an escalation exit:

- After a small model answers directly, if confidence falls below threshold or the output structure fails validation, **automatically escalate a tier and re-answer**, recording the escalation in the trace (tag `escalated`).
- The same holds between flagship and reasoning models: when the reasoning model blows its budget without converging, fall back to the flagship for a "good enough" answer rather than reporting a timeout to the user.
- The escalation rate is itself a metric: **too high means the router misjudges; too low means the quality gate is decorative**. Investigate both; start with the router.

The complete design of "router failure falls through the downgrade chain" — intent split, difficulty split, query split, and confidence fallback — unfolds in Chapter 16. This chapter sets only two floors: every downgrade path must carry a return ticket; every escalation decision must leave an audit trail, or you cannot verify whether the tiering is earning money or losing quality.

### 12.4.2 Batch and Async: The Last Discount Tier

Beyond real-time requests there is a batch of work not in a hurry: offline reports, bulk annotation, overnight reconciliation. They take the batch-processing interface for the discount, queue asynchronously to shave peaks, and merge same-kind phrasings into one computation. The source material's figure: batch and async usually cut another 30 percent or more. The criterion is a single one — **is the user waiting**. The waiting go synchronous; the non-waiting go batch, no exceptions.

The engineering landing point is a "real-time tag table": every feature declares at registration whether it is synchronous (a user is watching) or asynchronous (running in the background). Requests declared async run on a separate queue, are processed in bulk during off-peak hours, and by nature enjoy the coalescing and batch discounts. FinBot's daily rule-base digest is the textbook case: it needs no sub-second response; moved to overnight batch, it took the discount and freed daytime concurrency for genuinely interactive requests. **Half of cost optimization is a scheduling problem, not a model problem.**

## 12.5 The FinBot Cost Ledger

The verdict: **Cost optimization must be booked by separate accounting bases; blending them into one percentage is the same as not measuring at all.**

After FinBot completed the three-tier interception, two numbers sound contradictory: tokens down 41%, per-request cost down about 70%. Both are right; they differ in accounting basis — the 41% is the input-token reduction from context compression (Chapter 4), the 70% is the end-to-end per-request cost (including the portion that returns directly on a cache hit; calibers in Appendix D F6: 41% overall, ~70% for cache-hit requests — both stand). The ledger breaks down like this (pedagogical calibration; each line's source is annotated earlier in the text):

| Optimization | Mechanism | Basis and magnitude | Source |
|---|---|---|---|
| Context compression | Select/Compress/Trim; peak window convergence | Input tokens down 41% | Chapter 4 |
| Semantic cache | Near-synonym hits (threshold 0.92); hit rate 60% | Hit-portion cost down about 70% | Section 12.2 of this chapter |
| Prompt Cache | Reuse of the 2,000-token product-manual prefix | Input-side discount, booked separately as cache_read | Section 12.3 of this chapter |
| Small-model routing | 80% of high-frequency questions never reach the flagship | Flagship serves only ~20% of genuinely hard problems | Section 12.4 of this chapter |

The rollout order matters too; FinBot climbed four steps from lowest to highest risk: step one, establish the observability baseline (Chapter 11) to obtain the denominator for every optimization; step two, switch on Prompt Cache only — it changes no semantics, carries the lowest risk, and banks the no-brainer discount first; step three, switch on the semantic cache, calibrating the threshold with negative-sample regression; step four, and only then, the small-model router, because it alters the answer-generation path and demands the most complete gating. Leave an observation window between steps; if the metrics miss the bar, roll back. **Cost reduction is not a switch you flip once; it is a pipeline with gates.**

The four items must not be summed: 41% is a token basis, 70% a cost basis, and they overlap (a compressed prefix makes the cache cheaper). The ledger's point is that **each item has an independent verification metric**: compression watches retrieval hits and answer accuracy; the cache watches hit rate and answer consistency; routing watches the escalation rate — "saved money and got no worse" is adjudicated by Chapter 10's evaluation gate.

The final anti-pattern is "saving for saving's sake": once cache hit rate becomes the team KPI, the most rational individual behavior is to move the threshold from 0.92 to 0.80 — the hit rate rises immediately, wrong hits rise with it, and wrong hits surface only when complaints arrive. **Any cost metric measured alone will be optimized into a caricature**; this is another cash-in of Chapter 11's "cost must be on screen next to quality": answer consistency always sits beside hit rate, and the two are read together.

## Chapter Summary

- Cost consists of four items: Prompt, Completion, retrieval, and tools; in multi-turn tasks input accumulates per turn, and compressing the context is the first lever.
- The three-tier interception fires in order: the semantic cache intercepts synonymous questions, Prompt Cache intercepts repeated prefixes, the small model routes away simple tasks; downgrading must carry a quality gate.
- Caches must expire: TTL plus invalidation events, keys as semantic hashes carrying no user identity — otherwise the money-saving system becomes the error-making system.
- **One sentence to remember**: what is cached is the answer, not the bill — ask "has this part already been computed once" before calling the model.

## FinBot in Practice

FinBot's cost configuration lives in one policy file, managed in the same repo as the instrumentation conventions (Chapter 11) (pedagogical calibration):

```yaml
# finbot/cost.yaml — three-tier interception and guardrails
semantic_cache:
  threshold: 0.92          # near-synonym hit threshold; raise it if negative-sample regression fails
  ttl_seconds: 3600        # ordinary answers live 1 hour
  invalidate_on: [rate_change, rule_version]   # clear immediately on fee/rule updates
  key: semantic_hash + scene_tag          # no user identity inside
prompt_cache:
  prefix: [role, rules, tool_schemas]     # stable prefix, frozen text
  dynamic_suffix: [history, retrieval]    # volatile content always goes at the tail
router:
  classifier: small_model                 # classification is itself a downgrade
  tiers: {simple: small, standard: flagship, complex: reasoning}
  reasoning_budget_tokens: 8000           # slow-thinking cap
metrics:                                   # wired into the Chapter 10 evaluation dashboard
  - cost_per_session     # cap ¥0.05 (linked to Chapter 11 alerts)
  - cache_hit_rate       # target 60%
  - p95_cost             # long-tail monitoring
  - answer_consistency   # consistency between downgraded answers and flagship answers
```

The before/after comparison (basis: the Section 12.5 ledger): before interception — every request at full price, the flagship handling all traffic, per-session cost uncapped; after interception — 60% of requests are intercepted by the cache with no model call, the flagship serves only the ~20% of genuinely hard problems, per-request cost is down about 70%, P95 cost falls in step, and answer consistency is verified unchanged by golden-set regression.

## Further Reading

- The complete method of context compression: Chapter 4, "Pillar One: Context Engineering"
- Answer consistency and regression gates: Chapter 10, "Guardrails: Evaluation Engineering"
- Cost metering fields and alert linkage: Chapter 11, "Observability"
- Tier selection and the full discipline of reasoning budgets: Chapter 16, "Model Selection, Routing, and Inference"
