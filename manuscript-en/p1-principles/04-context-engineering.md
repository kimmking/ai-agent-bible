<!-- translated from manuscript/p1-principles/04-上下文工程.md on 2026-11-20 -->

# Chapter 4 Pillar One: Context Engineering

> **Chapter guide**: after reading this chapter, you should be able to account for every token fed to the model in one loop — which block it belongs to, why it is in this turn, how much budget it takes, and when it should be dropped. Context Engineering is the loop's logistics; get the logistics wrong and every battle fought before it was fought for nothing.
> **Original lecture**: Part 1-03 (Context Engineering)
> **Core conclusion**: **context is not a warehouse but a workbench reassembled every turn; the engineering move is not "write a good prompt" but four trade-offs made every turn.**

## 4.1 The Window Is a Scarce Resource

First, the verdict: **the window's capacity, billing, and position bias together decide that "what you feed" matters more than "how well you write."**

Most teams' understanding of context stops at "the bigger the better." So you get a day like this: at 09:00 the full knowledge base is stuffed into system, context at 32k; at 11:00 the conversation grows long and the beginning gets truncated, and the model forgets preferences the user just stated; at 14:00 the same 200 lines of tool descriptions are resent on every call, burning another round of tokens; at 18:00 important information is buried, and the model guesses in the noise.

The first seventy percentage points go fine; the last thirty blow up — same cause as the previous chapter, only this time what breaks is not the loop but the loop's **input**.

The window has three hard properties, each with an engineering consequence:

| Property | Meaning | Engineering consequence |
|---|---|---|
| Finite capacity | 128k sounds large, but long-horizon tasks still overflow | You must have compression and truncation strategies |
| Billed per token | Anything resent each turn is paid for again and again | The shorter the fixed sections the better; the steadier the cache the better |
| Position-sensitive | Beginning and end carry more weight; the middle is easily ignored | Put the information you can least afford to lose at the beginning and end |

First, run the numbers — few teams actually do. A 1.2k-token system prompt, in a 12-beat loop, gets billed 12 times over: an actual cost of 14.4k. Tool descriptions at 200 lines run about 4k tokens; over the same 12 beats, 48k. In other words, a loop that "did nothing" spends 62k tokens just reciting its fixed content 12 times over. Conversation history not yet included.

This account explains why "expanding context from 32k to 128k triples the bill while accuracy stays flat" — more capacity does not change the repeat-billing structure; it just makes you more comfortable stuffing garbage in.

One more, more fundamental judgment: **context is not a warehouse but a workbench.** A warehouse optimizes for storing much; a workbench optimizes for placing things right — tools at your left hand, materials straight ahead, finished work pushed aside. In code it shows up as the function `build_context(state)`: rearranged fresh every turn, not one ever-growing giant string maintained forever.

Warehouse thinking and workbench thinking give opposite answers in four places:

| Question | Warehouse thinking | Workbench thinking |
|---|---|---|
| The model answered wrong | Feed it more background | First check which block this beat lacked |
| The window is not enough | Expand capacity | Compress + retrieve on demand |
| It is slow | Switch to a faster model | Cut what gets resent each turn |
| A new requirement | Append a paragraph to system | Decide whether it belongs to a block or to retrieval |

Of the four, the third is the easiest to overlook: the bulk of latency is usually not model inference but the time to first token of a long context. Squeeze system from 6k to 1.2k and the first token arrives noticeably faster — a second benefit beyond "saving cost."

### 4.1.1 A Typical Failure

Treat stuffing as feeding, and the failure path is nearly deterministic. The team's day recorded in the courseware breaks into four breakpoints:

| Time | Action | Actual consequence |
|---|---|---|
| 09:00 | Full knowledge base into system, 32k | First token slows down, costs go up |
| 11:00 | Conversation grows, the beginning gets truncated | Preferences the user stated are lost |
| 14:00 | 200 lines of tool descriptions resent every turn | About 4k extra tokens paid per turn |
| 18:00 | Important information buried mid-window | The model guesses in the noise |

The four breakpoints map onto the four moves of Section 4.3, with none missing. Note the mechanism behind the 11:00 line: **truncation cuts from the oldest end, and the oldest end usually holds the original constraints** — premises like "this investigation covers only the last 7 days" are spoken earliest. So before sliding-window truncation, confirm "whether the early context holds constraints that cannot be dropped"; if it does, extract them first.

This is also why "summarize" beats "truncate" for long conversations: summarizing keeps the conclusions; truncating keeps only the most recent filler.

## 4.2 Anatomy of the Context

The verdict: **every decision the model can make in a given beat is bounded by the single string assembled from these four blocks.**

The four blocks' division of labor is stable:

| Block | Contents | Rate of change | Written by |
|---|---|---|---|
| system | Role, boundaries, rules, project conventions | Very low | Human (the foundation of Chapter 2) |
| tools | Tool signatures and descriptions | Low | Human (Chapter 5) |
| history | Turns and observations that have happened | Grows every beat | The loop |
| scratch | Drafts, intermediate conclusions, todos | Refreshed every beat | The loop |

![Figure 4-1 The four context-window blocks stacked](../../figures-en/fig-4-1.svg)

The four blocks have utterly different temperaments; manage them as one mixture and you will get it wrong:

- **system is the constitution.** It should be compressed to the bare minimum, because it is paid for every turn, and it is the last thing that should change — a change means the behavior baseline changed, and evaluation must rerun.
- **tools is the capability inventory.** Its length directly decides the odds of "picking the wrong tool," and directly decides the bill. FinBot's lesson: the wordier the tool descriptions, the higher the mis-selection rate (Chapter 5 gives the data).
- **history is the only monotonically growing part.** Every compression strategy exists for it.
- **scratch is working memory.** It should be structured (see Section 4.4.1), because the model reads JSON more reliably than prose.

Anti-pattern: **stuffing the knowledge base into system.** It violates three rules at once: it bloats the fixed section (paid every turn), crowds out history (recent information cannot get in), and treats static knowledge as permanent truth (knowledge expires, and the system block is the least likely to be updated).

The correct move is to let knowledge take the read-time path of Section 4.4.2 — retrieve on demand, and put only the relevant few passages into the window.

### 4.2.1 What One Assembly Looks Like

Assemble the four blocks and the thing actually sent out looks roughly like this (ellipsis marks real content):

```text
[system]
You are FinBot, a compliance assistant for licensed financial institutions. Answer only from tool results.
Forbidden: write operations, definitive conclusions, fabricated yield figures.
Output: JSON {action, arg, evidence[]}

[tools]
query_account(account_id: string) -> {balance, opened_at, channel}
   Purpose: balance and account-opening info for a specified account (read-only)
query_transactions(account_id: string, from: date, to: date, limit<=200)
   Purpose: query transactions in a time window (read-only)

[history]
user: Check whether A8821 has anything unusual in the last 7 days
assistant: [call query_account] -> {balance: 1280.00, ...}

[scratch]
{"user_id":"u_8821","verified":true,"pending":["rules"],"facts":[...]}

[last_observation]
{"count": 37, "max_amount": 8600.00, "earliest": "2026-11-09", ...}
```

Three things in this assembly deserve attention.

First, **every block has an explicit boundary marker** (`[system]`, `[tools]`, ...). Boundary markers are not for humans; they exist for later compression and trimming — `trim` needs to know what each segment is before it can delete only the middle of history.

Second, **`[last_observation]` has been distilled to four numbers** rather than the raw JSON. This happens in the `observe` beat (Chapter 3), not because the raw data is useless, but because the decision needs only these four numbers.

Third, **`[scratch]` and `[history]` overlap in information**. This is deliberate: history keeps causality (why we queried), scratch keeps facts (what we found). When history is compressed, the facts do not get lost, because they live in scratch.

Once you understand this assembly, you understand the basis for every trade-off that follows: **each block exists to answer "what should be done in this beat," not to record "what has happened."**

### 4.2.2 The Four Blocks' Budget Temperaments

Put the four blocks side by side and another pattern appears: they differ in how sensitive they are to the budget.

| Block | How it accrues cost | Cost of cutting | Difficulty of cutting |
|---|---|---|---|
| system | Fixed payment every turn | The behavior baseline may shift | Low (change once, takes effect globally) |
| tools | Fixed payment every turn | Mis-selection rises | Low (edit the descriptions) |
| history | Increases every turn | Forgetting | High (compression must be designed) |
| scratch | Rewritten every turn | Losing intermediate conclusions | Medium (field completeness must be guaranteed) |

The first two are "one-time investments"; the latter two are "recurring investments." So the order of optimization should be: **cut the first two first, then manage the latter two.** Many teams do the reverse — spending weeks tuning compression algorithms while a three-year-old architecture document still sits in system.

A rough rule of thumb: if the fixed sections (system + tools) exceed 40% of the total budget, there is still plenty of space to harvest, and tuning compression is wasted effort.

## 4.3 The Four Moves: Select / Order / Compress / Trim

The verdict: **every turn, you make four decisions: what to let in, in what order, how much to compress, and what to delete.**

These four are not optional features; they are four actions executed every beat, and missing any one causes a failure in some scenario:

| Move | Decides | Criteria | Consequence if missing |
|---|---|---|---|
| Select | Which states enter the window | Relevance, permissions, freshness | Noise drowns the signal |
| Order | Which position each piece goes to | Head-tail weighting, causal order | Critical constraints get ignored |
| Compress | What density to compress to | Token budget | Long tasks inevitably overflow |
| Trim | Which ones to delete | Stale, redundant, duplicate | Costs run away, attention diluted |

### 4.3.1 Select: First Ask "Does This Beat Need It?"

Selection applies three criteria, filtered in order:

1. **Relevance**: does this beat's action involve it? A balance query does not need the full rules corpus.
2. **Permissions**: may this user see this data? Data the user is not entitled to must not appear in context — it will be repeated back out loud.
3. **Freshness**: when was this fact true? Yesterday's balance should not inform today's judgment.

Of the three, the second is the easiest to skip and the most consequential: **data that enters the window is, in effect, authorization for the model to repeat it.** So permission filtering must happen before data enters context, not as masking at output time.

In engineering terms it is a three-level funnel, each level with explicit inputs and outputs:

| Level | Input | Action | Output |
|---|---|---|---|
| Level 1: candidates | All available data sources | Take a candidate set per this beat's intent | 20–50 items |
| Level 2: filtering | Candidate set | Permissions, freshness, domain | 10–20 items |
| Level 3: reranking | Filtered set | Sort by usefulness, take top k | 3–5 items |

The three-level funnel does two more steps than "a single retrieval with top_k=5" and buys two guarantees: over-privileged data certainly never enters the window, and relevance is decided by reranking rather than similarity. The price is one extra model call — money usually well spent.

The counterexample here is concrete: one team put all of a user's account data into context at once and masked at the output layer. Under coaxing, the model repeated another account's balance — it had read it, so it could say it. **Filter at the entrance, not the exit.**

### 4.3.2 Order: Position Is Weight

Order is not a typography problem. Information at the beginning and end carries more weight; the middle is the easiest to ignore. So the ordering strategy is fixed at three rules: core instructions go once at the head and once at the tail; recent first, distant as summaries; for conflicting information, the newer one goes later. Section 4.5 expands all three.

One operational addition here: **order should follow causality.** history is ordered chronologically (earliest first), scratch by importance (todos first, completed last). Mix the two and the model can no longer tell "this is already done" from "this still needs doing."

### 4.3.3 Compress: Preserve Density, Not Word Count

The goal of compression is not "getting shorter" but "leaving what matters more within the same budget." Three techniques, each with its own scope:

| Technique | How | Fits | Risk |
|---|---|---|---|
| Summarization | Have the model distill history | The distant part of long conversations | The distillation itself may distort |
| Sliding window | Drop the oldest few turns | Short tasks with stable topics | Drops early critical constraints |
| Priority queue | Keep key entries by importance | Structured state | Importance labels must be maintained |

To choose, ask whether your state is "narrative" or "itemized." Conversation is narrative — summarize; a scratchpad is itemized — use a priority queue. Mixing them fails both ways.

Compression must answer two questions; miss one and you compress something you needed:

- **When to compress**: three tiers — 85% warn, 90% graceful compact, 92% hard backstop. Waiting until 92% is already too late; usually "compression plus hard truncation" happen together, and hard truncation does not pick its targets. The warn and graceful-compact tiers act early, leaving a comfortable margin.
- **What must never be compressed**: `system` never; this beat's `last_observation` never; constraints the user stated explicitly never. These three belong in the code's `keep` set, not in a document.

### 4.3.4 Trim: Deleting Takes More Discipline Than Adding

Trimming targets three kinds: duplicates (the same fact appearing three times), stale items (old observations already superseded by new results), and decoration (pleasantries and formatting that never affect decisions). The third is the most hidden — the model's many "Certainly, let me look that up for you" lines both consume tokens and dilute attention, yet are often mistaken for "a good experience."

To identify the three kinds of redundancy, use three mechanical checks:

| Type | Check |
|---|---|
| Duplicate | The same key appears multiple times in scratch → keep only the latest |
| Stale | Entries flagged `superseded_by` → move to the log, out of the window |
| Decorative | Matches fixed pleasantry templates → strip at output time |

The third check needs only a regex, costs nearly nothing, and saves a few hundred tokens of noise per turn. **"A good experience" is the rendering layer's job; the context should not pay for it.**

### 4.3.5 The Six-Beat Minimal Assembly

The four moves land in code as six beats:

```python
def build_context(state, budget):
    ctx  = system_prompt                       # ① fixed anchor
    ctx += retrieve(state.query, top_k=5)      # ② retrieval at read time
    ctx += state.scratchpad                    # ③ state written at write time
    ctx  = compact(ctx, budget)                # ④ compress if over budget
    ctx  = trim(ctx, keep={"system", "last_obs"})  # ⑤ trim redundancy
    return send(ctx)                           # ⑥ send
```

Note the `keep` argument in ⑤: `system` and `last_obs` are the two items that are never trimmed. Which two items get protected is a design decision, not an implementation detail — it decides what the system sacrifices first under pressure.

The order of the six beats also matters: ④ compression comes before ⑤ trimming. Compression needs the full history to distill conclusions, while trimming deletes part of it first. Reversed, compression receives a mutilated history, and the summary misses key clues.

Another detail: `send` is its own beat. It looks redundant, but it is the only place you can instrument: call `count_tokens(ctx)` right before every send, and you get the ledger of Section 4.7. **Without this beat you have only a bill, not a ledger.**

### 4.3.6 Single Points of Failure Across the Four Moves

The reason these four must be done together is that missing any one produces a recognizable failure:

| Missing move | Symptom | User perception |
|---|---|---|
| Missing Select | The window is full of irrelevant content; the model answers off-target | "It seems not to understand" |
| Missing Order | Critical constraints sit mid-window and get ignored | "We told it not to, and it did it anyway" |
| Missing Compress | Sudden truncation at beat 8; early constraints forgotten | "It forgot what we said earlier" |
| Missing Trim | Every turn is expensive; latency creeps up | "It gets slower and pricier the more we use it" |

The four symptoms look different in support tickets, but the root causes all live in this section. **Matching the symptom first is much faster than reading the code line by line.**

## 4.4 Three Paradigms: Write-Time / Read-Time / Compaction

The verdict: **context has only three sources: written in advance, fetched on demand, or compressed smaller. Every scheme is a combination of these three.**

![Figure 4-2 Data flow of the three paradigms: write-time / read-time / compaction](../../figures-en/fig-4-2.svg)

### 4.4.1 Write-Time: Write State into a Structured Draft

The core of Context Writing: **intermediate state is a first-class citizen; write it down in structured fields, not scattered through the conversation.**

```json
{
  "user_id": "u_8821",
  "verified": true,
  "pending": ["otp"],
  "last_tool": "query_balance"
}
```

Four disciplines:

- Replace long narration with structured fields. The model reads `verified: true` more reliably than "the user has just passed verification."
- Update only what changed each turn; do not rewrite the whole draft.
- The draft goes to the logs and can be replayed (Chapter 11's trace consumes it directly).
- Field names stay stable, because prompts reference them.

The counterexample is writing the draft as a diary: "The user asked about the balance; I checked and found 1,280 yuan; then the user asked...". Three turns later this text occupies 500 tokens while carrying the information of four fields.

Another benefit of write-time mode is **verifiability**. Fields can be asserted (`verified` must be a bool); a diary cannot.

Its boundary must also be stated clearly: **structured fields are a poor carrier for "reasoning."** You cannot express "why this transaction looks suspicious" in fields. The right division of labor: facts go into scratch fields, reasoning goes into history (or skips the window entirely and goes only to the logs — the `reasoning` field in Chapter 3's output schema is exactly this log channel; it never enters the context window). Force reasoning into fields and you get a long, unmaintainable JSON.

### 4.4.2 Read-Time: Don't Memorize — Retrieve

Context Retrieval is the query side of RAG: instead of stuffing all knowledge in, fetch a few pieces when needed.

```python
hits = vectordb.search(
    query=state.query,
    top_k=5,
    filter={"scope": "kb_finance"},
)
ctx += format(hits)
```

Each of the four parameters carries its own pitfalls:

| Parameter | Purpose | Common mistake |
|---|---|---|
| `query` | Retrieval intent | Using the user's raw words, with no rewriting |
| `top_k` | How many to fetch | Too many (noise) or too few (misses) |
| `filter` | Restrict knowledge domain and permissions | No permission filtering; over-privileged data enters the window |
| Reranking | Fetch 20, rerank down to 5 | Taking the top 5 by vector similarity alone |

The last row is the main source of quality differences. Vector similarity recalls "similar"; a reranking model judges "useful" — not the same thing. Chapter 9 gives the full pipeline; here only one point matters: **into-window utilization is not recall; it is "the share of retrieved content that is actually used after entering the window."**

The `query` item deserves its own paragraph. Retrieving with the user's raw words usually hits poorly, because colloquial speech lacks domain terms. The common fix has two steps: first, one lightweight call rewrites "check whether A8821 has anything unusual in the last 7 days" into "account A8821 transaction records anomaly rule hit"; then retrieve. Rewriting costs a call, but the hit-rate gain usually outweighs the cost.

If even the rewrite is too expensive, fall back to a cheaper trick: concatenate the previous turn's conclusion into the query, because "what we just looked up" is often closer to the retrieval intent than "the user's raw words."

Retrieved results must carry source labels, for two reasons: traceability (the audit trail of Chapter 15) and hallucination resistance (when the model knows a passage has an origin, it fabricates less).

### 4.4.3 Compaction: Slim Down When the Window Fills

Compaction is the one paradigm that "must be designed proactively," because it is usually remembered only when the budget alarm fires — and by then it is too late.

Use the three techniques together: history summarization (an LLM distills the distant conversation), sliding-window truncation (drop the oldest), priority queue (keep the critical). Add one hard gate: **over budget means compress; system is never compressed; if the incompressible core gets washed out, raise an alert.**

That verdict bears repeating: **compression is not losing information; it is preserving density.** With the same 8k budget, before compression you have "a running log of the last 20 turns"; after, "3 conclusions + 2 open questions + 1 piece of key evidence" — far more useful for decisions.

Compaction has one more counterintuitive property: **its effect depends on the window's quality before compression.** If the window is noise, compression just makes shorter noise; if the window holds structured entries, compression can keep the conclusions. So the order is always Select first, then Compress — never reversed.

The product of compaction must be traceable too. A summary without "which turns it distilled" leaves you unable to tell, after a failure, whether the conclusion was lost in the distillation. Adding a turn range (`summary_turns: 1-8`) costs a few tokens.

### 4.4.4 How the Three Combine

In production the three are chained together, in a fixed order:

```text
Fixed anchor (write-time, human-written) → dynamic retrieval (read-time) → compaction (preserve density) → trim (remove redundancy) → send
```

Anchor first, fetch new material second, slim down third, prune last. Reverse the order and two problems appear: compress before retrieving and you do not know what to keep; trim before compressing and you delete context compression needed.

### 4.4.5 A build_context Ready for Production

The minimal implementation is six lines; the production version adds four things: per-block accounting, a hard budget gate, a never-trim set, and failure degradation.

```python
def build_context(state, cfg):
    parts = {}

    # ① Write-time: fixed anchor + structured draft
    parts["system"]  = load_system(cfg)              # resident, human-written
    parts["scratch"] = dump_json(state.scratchpad)   # update only changed fields

    # ② Read-time: retrieve on demand, filter first, then rerank
    hits = retrieve(state.query, top_k=20, filter={"scope": "kb_finance"})
    hits = rerank(hits, state.query)[:5]
    parts["retrieval"] = cite(hits)                  # source ID on every hit

    # ③ History: recent verbatim + distant summary
    parts["history"] = recent(state.history, turns=4) + summary(state.history[:-4])

    # ④ Compaction: compress when over budget; system and last_obs untouched
    used = count_tokens(parts)
    if used > cfg.compact_at * cfg.window:
        parts["history"] = compact(parts["history"], ratio=0.5)
        log.warn(f"compact triggered: {used} -> {count_tokens(parts)}")

    # ⑤ Trim + hard gate
    parts = trim(parts, keep={"system", "last_observation"})
    if count_tokens(parts) > cfg.window:
        raise BudgetExceeded(count_tokens(parts))    # fail rather than truncate

    return assemble(parts)                           # ⑥ assemble with boundary markers
```

Two design choices deserve a defense.

`raise BudgetExceeded` instead of continuing to truncate — because **truncation silently produces wrong conclusions**, while an error at least shows up in monitoring. A context overflow is a configuration problem; it should surface during development, not be paid for by production users.

`cite(hits)` stamps a source ID on every retrieved item — both hallucination resistance (Chapter 9) and an audit requirement (Chapter 15). A few dozen extra tokens buy back a traceable chain of evidence.

### 4.4.6 The Cost Account of the Three Paradigms

The three paradigms have entirely different cost structures; talking about "context optimization" without separating them is meaningless:

| Paradigm | Cost shape | Main expense | Optimization focus |
|---|---|---|---|
| Write-time | Linear in turns | Rewriting the draft each turn | Update only changed fields |
| Read-time | Linear in query count | Retrieval + rerank calls | Caching + filtering early |
| Compaction | Linear in trigger count | One extra model call per trigger | Grow the first half of the window more slowly, so compaction triggers less often |

Read-time cost is the most underestimated: a top_k=20 retrieval plus rerank may itself be a model call. Retrieve every beat and 12 beats mean 12 extra calls. So cache retrievals — the same query in the same run is fetched once.

Compaction's cost is the opposite: expensive (a full distillation per trigger) but infrequent. The way to save it is not compressing harder but **letting the window grow less in the early turns**: slimmer fixed sections, leaner tool descriptions, summarized Observations. Teams that do these three things often trigger compaction only once every few turns.

## 4.5 Position Is Information

The verdict: **the same sentence placed in different positions gets different levels of compliance from the model.**

Position bias is an empirical fact; engineering treats it as a hard constraint: **information you can least afford to lose goes once at the head and once at the tail.**

Four concrete questions and answers:

| Question | Practice | Why |
|---|---|---|
| Where core instructions go | Once at the head, once at the tail | Guards against the middle being ignored |
| How to lay out long history | Recent first, distant as summary | Freshness |
| How to order conflicting information | The newer goes later | Later statements supersede earlier ones |
| How long tool descriptions should be | Signature + one-line purpose only | Long descriptions crowd out and raise mis-selection |

The third rule and the override rule of Section 2.6 are two ends of one mechanism: at the file level "the specific overrides the general"; at the window level "the later overrides the earlier." The two must agree, or you get self-contradictions like "the document says yuan while the prompt says cents."

Head-and-tail placement also has a cost: it lengthens the fixed sections. So do it only for constraints that are **truly non-negotiable** — usually three or fewer (no write operations, evidence required, confidence must be labeled). Putting ten constraints at head and tail each is the same as having no priorities.

One boundary of position bias needs stating clearly: **it worsens as the window grows; it is not a constant.** In a short window the middle still gets read; in a 128k window the middle's decay is dramatic. This is why "the same prompt works in testing and fails in production" is common — production conversations are longer.

The engineering countermeasure is not "keep tuning the prompt" but **don't let the window grow that long**. This is one coin with Section 4.3.3's compaction: compress successfully and position bias stops mattering; fail to compress and even the best wording drowns.

One last counterexample: putting the most critical sentence on line 40 of a tool description. Tool descriptions are skimmed by the model, not read closely; a constraint on line 40 is effectively unwritten. Either move it to line 1 or into the first paragraph of system.

One side effect of the placement strategy to know in advance: **head-and-tail placement means "the same sentence appears twice," and the model sometimes treats it as two things.** For example, with "write operations are forbidden" appearing twice, the model may answer "Confirmed there are no write operations, and no write operation was executed either," which reads redundantly. The fix is slightly different wording: the head states the rule ("write operations are forbidden"), the tail states the check ("before output, confirm no write tool was called"). One constraint, two phrasings; the model does not treat it as duplication.

## 4.6 Context Pollution and Isolation

The verdict: **once a wrong observation enters the window, it is treated as fact and compounds in every later beat.**

The courseware recorded one cascading error:

```text
Observation : balance ¥1,280      # correct
Observation : balance ¥999,999    # one-off tool glitch, recorded anyway
Thought     : the user is rich → give high-risk advice   # cascading error
```

The model did nothing wrong. What it read was ¥999,999, and its subsequent reasoning was fully self-consistent. The fault was **letting the number into the window without anyone validating it**.

Pollution comes in three kinds, handled differently:

| Type | Source | Handling |
|---|---|---|
| Wrong data | Occasional tool failures, timeouts returning empty | Validate before entering the window: range, type, magnitude |
| Stale data | A previous turn's conclusion overturned by new results | Explicitly invalidate the old entry; do not append duplicates |
| Injected content | Retrieved documents, user input | Mark and isolate; treat as data, not instructions (Chapter 3) |

The first kind's validation must be specific to business rules: the balance cannot be negative, cannot exceed 10× the account's historical peak, currency units must match. Such assertions are easy to write; the hard part is **deciding what to do when validation fails** — drop, flag, or escalate. FinBot flags `UNVERIFIED` and lowers that conclusion's confidence rather than silently dropping, because silent dropping leaves later reasoning missing a piece without knowing it.

The second kind hinges on the act of invalidation. Append-only, no overwrite (Chapter 3, Section 3.3.2) does not mean accumulating without ever deleting: old entries get a `superseded_by` mark so the model knows they are void. Otherwise two versions of the balance lie in the window at once.

The third kind is isolation. The most thorough approach is **keeping untrusted content out of the main window entirely**: a sub-Agent reads external content in its own window and returns only a summary to the main loop (Chapter 7). This costs more but is safer — one underrated benefit of multi-agent architecture is context isolation.

Anti-pattern: **stuffing a tool's raw output into the window wholesale.** An endpoint returning 200 transactions can emit 40k tokens of raw JSON, while the decision needs four numbers: count, max amount, earliest and latest times. Stuffing it all in costs you the bill, the latency, and critical information buried in noise.

### 4.6.1 The Pre-Window Validation Checklist

Validation must land as concrete assertions, each expressible in one line of code:

| Target | Example assertion | On failure |
|---|---|---|
| Amount | `amount >= 0` and `amount < 10 × historical peak` | flag `UNVERIFIED` |
| Unit | `unit in {CNY}` | reject entry, raise error |
| Count | `0 <= count <= 200` | flag `TRUNCATED` |
| Time | Falls within the requested time window | flag `OUT_OF_RANGE` |
| Source | `source_id` non-empty and re-traceable | reject entry |

Of the five, the last is the most often skipped and the most valuable: **an observation with no source is an assertion no one can be held to.**

### 4.6.2 Three Granularities of Isolation

Isolation is more than "not putting it in the main window"; it has three granularities, with cost and effect increasing:

| Granularity | Practice | Cost | Interception effect |
|---|---|---|---|
| Text-level | Wrap with delimiters + label "data" | Very low | Blocks low-grade injection |
| Session-level | Sub-Agent in its own window, returns only a summary | Medium | Blocks most indirect injection and pollution |
| Process-level | Sandbox execution, returns only structured output | High | Blocks privilege overreach and resource abuse |

Which level to pick depends on the content's risk. Retrieving from an internal knowledge base: text-level suffices. Reading user-uploaded documents: session-level. Executing external code: process-level, no exceptions (Chapter 15, Chapter 31).

The judgment is one sentence: **if this content were executed as an instruction, what is the worst outcome?** Reversible — text-level. Irreversible — go up a level.

### 4.6.3 The Handling Flow for One Pollution Incident

Chaining the Section 4.6.1 checklist together, incident handling runs along this path:

1. **Detect**: a validation assertion fails (`amount < 10 × historical peak` is false).
2. **Flag**: the entry gets `UNVERIFIED`, with the failed assertion's name and the raw value attached.
3. **Downgrade**: any downstream conclusion citing the entry has its confidence lowered per the rules.
4. **Recompute**: re-fetch the same fact by another path (different tool, different time window); on success, invalidate the old entry.
5. **Audit trail**: the whole process goes into the trace, including the failed assertion and the re-fetch result.
6. **Review**: if the same assertion fires three or more times within a week, treat it as a tool-quality problem and route it to the tool-side fix queue.

Of the six steps, the fifth is the most easily skipped and the most critical. **Downgrading without an audit trail means the system quietly lowered conclusion quality and nobody knows.** When someone asks "why is this conclusion's confidence so low," you must be able to find which assertion failed in which beat.

## 4.7 How to Allocate the Budget

The verdict: **the budget is not "stuff in whatever is left"; each of the four blocks has a cap, and the caps sum to less than the window.**

An allocation you can use directly (38k available budget as the example, output reserve already deducted):

| Block | Share | Quota at 38k | On overflow |
|---|---|---|---|
| system fixed section | ≤ 30% | 11.4k | Compress documents; delete decorative content |
| Retrieval results | ≤ 25% | 9.5k | Lower top_k; add reranking |
| History and draft | ≤ 35% | 13.3k | Summarize + sliding window |
| Reserve buffer | ≥ 10% | 3.8k | Off-limits; absorbs per-beat bursts |

Why keep a 10% buffer? Because a single beat's Observation size is uncontrollable — one query may return 3 items, another 200. Without a buffer, some beat suddenly overflows and triggers an expensive emergency compaction, and emergency compaction is the most likely to squeeze out critical content.

After allocation, monitor. The courseware's context ledger looks like this:

```text
# basis: 38,000 = 34.2k content + 3.8k reserve
[ctx] T005 [OK]   sys=1.2k hist=4.1k retr=2.0k = 7.3k
[ctx] T008 [OK]   +retr 0.9k  compress -1.4k   = 6.8k
[ctx] T010 [WARN] budget 90% → triggered compact → gate
```

Three kinds of information: **usage** (actual tokens per turn), **hits** (whether retrieval was truly relevant), and **throttling** (how much compression saved). This ledger is a shared observation surface for cost and quality — look only at the bill and you know it is expensive; read the ledger and you know which block is expensive.

Set the thresholds in three tiers: 85% warn, 90% graceful compact, 92% hard backstop — act only at 92% and compaction usually has no time left; hard truncation is all that remains.

Allocation is not gut feel; four steps tune it in:

1. **Measure before allocating.** Take the ledgers of twenty real runs and tabulate the actual occupancy distribution of the four blocks (P50 and P95).
2. **Set caps by P95.** Caps set by P50 make half the runs trigger compaction; by P95, only the long tail does.
3. **Compress the biggest block.** Usually not history but tools or retrieval — because they quietly grow with nobody watching.
4. **Keep one margin.** The buffer is not waste; it absorbs per-beat bursts. Without it, compaction becomes incident response instead of routine maintenance.

After the four steps you reach a counterintuitive conclusion: **what really needs optimizing is usually not "how to compress history" but "why the fixed sections are this big."** The fixed sections are the only part paid every turn that can be fixed once and for all.

## Chapter Summary

- The window's three hard properties (capacity, billing, position bias) decide that "what you feed" matters more than "how well you write"; the fixed sections are billed again every turn and dominate hidden costs.
- The four blocks (system / tools / history / scratch) have different temperaments: only history grows monotonically, and every compression strategy exists for it.
- Make four trade-offs every turn: what to select, in what order, how much to compress, what to delete; missing any one of the four moves fails some class of scenario.
- The three paradigms (write-time, read-time, compaction) chain into one fixed pipeline: anchor first, fetch new second, slim down third, prune last.
- Pollution compounds: validate before entry, explicitly invalidate old entries, isolate untrusted content into sub-windows.
- **One sentence to remember**: context quality depends not on how long it is, but on whether each block belongs in this beat.

## FinBot in Practice

FinBot's context configuration lives in a single file; its parameters share a source with the Chapter 3 loop configuration (teaching figures):

```yaml
# finbot/context.yaml
budget:
  window: 38000            # peak window = 34.2k content + 3.8k reserve (Appendix D F5)
  reserve_output: 3800     # reserve 10% for output and bursts
  warn_at: 0.85            # warn at 85%
  compact_at: 0.90         # graceful compaction at 90%
  hard_at: 0.92            # hard backstop at 92%; fail rather than truncate
blocks:                    # per-block maxes sum to ≤ 34.2k (content budget), plus the 3.8k reserve
  system:
    max: 10200             # ≤ 30%, includes the CLAUDE.md summary
    never_trim: true
  tools:
    max: 4000
    style: "signature + one-line purpose"   # no long descriptions
  history:
    max: 11500
    strategy: summarize    # distant summary + recent verbatim
    keep_last_turns: 4
  retrieval:
    max: 8500
    top_k: 5
    rerank_from: 20
    filter: {scope: kb_finance}
scratch:
  format: json             # structured, not prose
  fields: [user_id, verified, pending, last_tool, facts]
verify:
  observation:
    - "amount >= 0"
    - "amount < 10 * historical_peak"
    - "unit in {CNY}"
  on_fail: mark_unverified  # flag and downgrade; never silently drop
```

Three key design choices deserve their own paragraphs.

**First, `tools.style` set to "signature + one-line purpose."** 200 lines of long description became 40 lines of signatures; the tools block dropped from about 4k to 1.2k, and mis-selection fell at the same time — fewer distractors.

**Second, `history.strategy: summarize` paired with `keep_last_turns: 4`.** The most recent four turns stay verbatim (details matter); earlier turns collapse into one summary (conclusions matter). The cutoff was tuned: at 3 turns the model often forgets why the previous turn failed; at 5 the budget falls short.

**Third, `on_fail: mark_unverified`.** Validation failures are flagged, not discarded, so the model sees "this number is questionable" and expresses uncertainty in its conclusions. This choice maps directly onto Chapter 1's `need_human` exit.

Before/after comparison (two weeks in production, teaching figures, same batch of calls as Chapter 3):

| Metric | Without design | With design | Notes |
|---|---|---|---|
| Peak window | Uncontrolled (hit the ceiling repeatedly) | 38k | Hard budget ceiling |
| Into-window utilization | Not tracked | 92% | Reranking + domain filter (Appendix D F7) |
| Truncation loss rate | High (long conversations often lost early constraints) | 3% | Summaries preserved conclusions |
| Token consumption | Baseline | Down 41% | Slimmer fixed sections + on-demand retrieval |
| Cascading errors from pollution | Occurred (¥999,999) | 0 times | Pre-entry validation |
| Average turns per investigation | 14.2 | 9.6 | Cleaner context converges faster |

The 41% reduction splits into three blocks: fixed sections from about 6k down to 1.2k (that saving recurs every turn), tool descriptions from 4k down to 1.2k, and retrieval changed from "stuff it all" to top-5 (the biggest saver, but visible only in long-document scenarios).

The three blocks contribute unevenly: estimated over 12 beats, fixed sections plus tool descriptions save about 7.6k per turn — 91k across 12 beats; retrieval saves about 2k per beat — 24k across 12 beats. **So the highest-value change is "write the stable content short," not "delete all the dynamic content."** This conclusion matches the budget temperaments of Section 4.2.2: cut the two one-time investments first.

The tuning process is worth recording too, as a real application of the four-step method:

| Step | Practice | Result |
|---|---|---|
| Measure | Ledgers of 20 runs; look at the four-block distribution | tools took 35% — surprisingly large |
| Allocate | Set caps by P95 | tools cap changed from "unlimited" to 4k |
| Compress | Trim the tools descriptions first | 4k → 1.2k; mis-selection fell at the same time |
| Reserve | Keep a 10% buffer | Long-tail runs no longer trigger hard truncation |

The discovery that "tools took 35%" was the turning point of the tuning. The team assumed the problem was history, because "the conversation keeps growing" is visible to the naked eye; the ledger showed history at only 30%, while an unmaintained tool-description document took 35%. **The growth you can see is often not the real cost driver.**

The "zero pollution" row deserves its own note. It came not from a smarter model but from three assertions plus one `mark_unverified`. **Assertions are cheap; cascading errors are expensive** — the highest return-on-effort change in this chapter.

## Further Reading

- How specs and documents become the fixed sections: Chapter 2, "The Foundation: Spec-Driven Development and Documentation Engineering"
- How the perception blocks interface with the loop: Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- How to write tool descriptions short and precise: Chapter 5, "Pillar Two: Tool Engineering"
- The complete design of the retrieval pipeline (chunking, reranking, hybrid retrieval): Chapter 9, "Knowledge: Retrieval-Augmented Generation (RAG)"
- How the four context strategies stack in a mature harness: Chapter 31, "Three Cross-Cuts: Tools, Permissions, Context"
- How per-turn tokens and costs are measured: Chapter 11, "Observability"; Chapter 12, "Cost and Caching"
