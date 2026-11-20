<!-- translated from manuscript/p1-principles/06-记忆工程.md on 2026-11-20 -->
# Chapter 6 Pillar Three: Memory Engineering

> **Chapter guide**: By the end of this chapter, you should be able to design a memory for your Agent that "remembers accurately, deletes cleanly, and stays auditable": you will know what each of the three memory types — semantic, episodic, and procedural — should store, how to isolate the three scopes (user, project, global), and when to forget and how to validate a memory.
> **Original lecture**: Part 1-05 (Memory Engineering)
> **Core takeaway**: **The context window is volatile memory; memory is persistent storage. The hard part of Memory Engineering is not "how much to store" but "what to write, how to retrieve, and when to forget."**

## 6.1 Three Types of Memory: Semantic / Episodic / Procedural

Start with the judgment: **classifying memory is not about aligning with cognitive science; it is about deciding which table a piece of information goes into and how it gets retrieved.**

Memory lectures most easily devolve into "a vector store holds everything." In real engineering, the first question is not which store to pick but what form a given piece of information should take when it lands. Get the form wrong, and no amount of retrieval precision will save you — you cannot reliably pull "this user prefers cross-border settlement" out of a store that holds raw conversation transcripts.

Cognitive science layers memory, and that layering happens to fit. The bottom two layers are volatile: **sensory memory** holds only the current turn's observations, and **working memory** is the context window of the current session. The upper two layers are persistent: **episodic memory** is the sessions and events that have been experienced; **semantic memory** is the knowledge distilled from them. Engineering adds a fourth kind — **procedural memory**: learned skills, reusable prompt templates, and operating procedures.

| Type | What it stores | Typical form | What retrieval is for | Cost of misuse |
|---|---|---|---|---|
| Semantic memory | Denoised, stable facts | User profiles, conventions, rules | Personalization, default parameters | Treating conjecture as fact; errors become permanent |
| Episodic memory | Concrete events and session fragments | Timestamped event lists | Root-cause analysis, retrospectives, "that pitfall last time" | Piling up events without distilling them; noise drowns the signal |
| Procedural memory | Skills, templates, SOPs | Prompt templates, tool-call sequences | Reusing successful paths | Stale templates still in use; rigid behavior |

The division of labor compresses into two sentences: **semantic memory records "who the user is," episodic memory records "what happened," and procedural memory records "how it was done."** Semantic feeds personalization, episodic feeds root-cause analysis, procedural feeds reuse. Mix all three into one table and retrieval starts interfering with itself — querying "user preferences" and pulling back a complaint transcript is a common failure.

Why can't the context window just serve as memory? Three structural flaws, none of them avoidable:

| Flaw | Symptom | Consequence |
|---|---|---|
| Lost on close | The session ends and the context evaporates | The user re-introduces themselves every time |
| Holds only the present | No view of history, let alone across users | No profiling, no attribution |
| Resending is expensive | The full history gets crammed back into the window | Every turn pays for irrelevant history |

The course material offers a quantified feel for it: an Agent without persistent memory can answer roughly 70% of requests, while the remaining 30% get reworked because of amnesia. That ratio is not the model's fault; it is the architecture's — betting all state on volatile media is like showing up to every meeting without the minutes from the last one.

### 6.1.1 Minimal Implementation: Four Operations, Six Beats

Strip a memory system to its core and four operations remain: **Write, Read, Consolidate, Forget**. What they share is that all of them happen across loops — writing does not happen inside the current turn's reasoning, and reading does not necessarily serve the current turn either. Memory is therefore the loop's "external hard drive," not part of the context.

Unrolled into a sequence, that is six beats: observe → encode → store → retrieve → inject → forget. Consolidation does not happen mid-session — consolidation happens in the wrap-up beat (the sixth). Every beat must carry two fields: `user_id` and a TTL. Without ownership, memories get crossed between users; without an expiry, memories only accumulate dirt.

A minimal implementation makes the point (example code simplified per the course material):

```python
# memory.py — minimal memory: write, retrieve, consolidate
def remember(obs):
    emb = embed(obs)                  # encode: text to vector
    # illustrative: in production, pass the write criteria (see 6.3) before retaining — not a bulk upsert of every observation
    store.upsert(user_id, emb, obs)   # store: persist keyed by owner
    consolidate(user_id)              # consolidate: distill into semantic memory

def recall(query):
    hits = store.search(query, k=5)   # retrieve: top-k
    return hits                       # inject into the next turn's context
```

The most fragile line in this code is the third one, `consolidate`. It decides the **shape** of memory: do you dump raw observations as-is, or distill them into a single stable fact first? The former is easy to build but quickly fills the store with duplicates and noise; the latter costs one extra model call and is the only way memory stays usable over time. The course material puts the lesson bluntly — **active memory beats passive accumulation: summarize "what is worth keeping long-term" at the end of the loop, and only then write to the store, instead of saving every sentence.**

Of the three memory types, procedural memory is the most neglected. Most teams build "remember the user" and forget "remember the method": a successful multi-step investigation (check the account, then the transactions, then compare against the rules) is itself a reusable asset. Consolidate it into a template or a graph-node sequence, and the next similar task reuses it directly — far cheaper than letting the model explore from scratch again. This is also the seam between this chapter and Chapter 8 on Graph Engineering — **a graph is a strong form of procedural memory: it writes "how it was done" as an executable structure.**

A counterexample. A customer-service Agent wrote every conversational turn verbatim into its vector store; within two weeks a single user had accumulated over 3,000 fragments. When the user asked "where is my refund," retrieval hit 5 mutually contradictory fragments ("submitted" three days ago, "paid out" yesterday), and the model answered from whichever looked most similar — and answered wrong. The problem was not retrieval precision; the store had no concept of "current state" at all — just a pile of undistilled observations.

## 6.2 Cross-Loop Persistence: Three Scopes

The judgment: **the first design decision in memory is not the storage engine; it is the scope — every memory must be explicit about who owns it, how long it lives, and who may read it.**

Get the scope wrong, and no amount of correct technology prevents an incident. In a financial setting, "Customer A's profile retrieved for Customer B" is not a precision problem; it is a data breach. So scope must be designed together with the permission model, not patched with filters afterward.

Engineering practice splits it into three layers, with boundaries drawn by "whose lifecycle is longer":

| Scope | Key | Lifecycle | What it stores | Conflict handling |
|---|---|---|---|---|
| User-level | `tenant_id + user_id` | Follows the user; default 7-day TTL | Profile, preferences, past events | New facts supersede old ones; source retained |
| Project-level | `tenant_id + project_id` | Follows the project; archived with it | Conventions, terminology, precedents, SOPs | Version number increments; old versions read-only |
| Global-level | `scope=global` | Follows the system; goes through the release process | Rule base, compliance conventions, prohibited phrasing | Writable only through the release process |

The key difference among the three layers is not where they are stored but **write permission**. User-level memories are written automatically by the runtime; project-level after human confirmation; global-level only through a release. This constraint caps the blast radius of "memory pollution": a wrong convention can pollute at most one project, never the entire system at once.

Retrieval also stacks scopes rather than picking one. A typical retrieval is a three-way merge: global hard constraints (must follow), project conventions (should follow), user preferences (follow when possible). When they conflict, priority decreases top-down — **hard constraints always override personalization**. This rule belongs in code; do not expect the model to weigh it itself.

```python
# Three-way merge in recall: permission filter first, then assemble by priority
def build_memory_context(user_id, project_id, query):
    hits = vstore.search(
        embedding=embed(query),
        owner=user_id,        # permission isolation: fetch only one's own
        k=5,
        decay="7d",           # time decay: downweight old memories
    )
    return {
        "hard":  load_global_rules(),           # global: hard constraints
        "norm":  load_project_norms(project_id),# project: conventions
        "pref":  [h.text for h in hits],        # user: preferences
    }
```

Note the position of the `owner=user_id` parameter: it must be part of the query conditions, not a post-filter. Post-filtering means the unauthorized data has already been read out of the store and merely not returned — from an audit standpoint, that still counts as "read." This is the same principle that will recur when Chapter 15 discusses data classification: **permissions must take effect before data is fetched, not before it is returned.**

![Figure 6-1 Memory types × scope matrix](../../figures-en/fig-6-1.svg)

Read the figure rows first, then columns: the rows are the three memory types — semantic / episodic / procedural (they decide "what gets stored"); the columns are the three scopes — user / project / global (they decide "whose it is and who may read it"); the gray bar at the bottom is the context window available in the current turn — it carries only spot inventory, and memory feeds it through two channels, read and write — the graphical version of Section 6.4's converged view.

### 6.2.1 Key Design and Migration

Once scopes are fixed, changing them is expensive, so key design has to be right in v1. Four lessons, each from a real pitfall:

**First, keys must carry the tenant.** Key on `user_id` alone in a multi-tenant system and sooner or later "two tenants' user IDs will collide." The consequence of a collision is not dirty data — it is someone else's data.

**Second, do not bake timestamps into keys.** I have seen designs keying on `user_id + yyyyMMdd`; the result was "yesterday's profile is unreachable today" — memory degraded into a cache that resets daily. Timestamps should be entry fields participating in decay calculations, not partition keys.

**Third, keys must be anonymizable.** When compliance requires deleting a user's data, the mapping must be severable in one cut. Store a `subject_hash` instead of a raw phone number or ID number; keep the hash preimages in a separate mapping table, and delete only that table.

**Fourth, migrations must be replayable.** Memory formats change (new fields, adjusted distillation granularity), so migration scripts must be re-runnable against historical data and idempotent. Without that, every schema change forces a store wipe — and a wipe means every user experiences amnesia.

The three scopes also bring an operational benefit: eviction policies can be layered. User-level memories expire automatically by TTL; project-level gets batch-cleaned on archive events; global-level goes by version number — old versions are not deleted, just marked invalid. Three eviction rhythms that never interfere are far simpler to operate than "three lifecycles mixed in one store."

## 6.3 Write and Forget Policies

The judgment: **eighty percent of a memory system's quality comes from "what not to write" and "when to delete"; only twenty percent comes from the retrieval algorithm.**

Before writing, pass four questions. If you cannot answer them, do not write:

| Question | Wrong answer | Right practice |
|---|---|---|
| Preferences or raw text | Store all raw text | Store distilled semantics; keep raw text in logs |
| Record sensitive information? | "It's an internal network anyway" | Redact and require authorization before recording |
| What if it's wrong? | Just overwrite it | Carry source and confidence; appealable and correctable |
| When to forget | Never delete | TTL expiry, user-requested deletion, fact invalidated |

The row most often skipped is the third. A memory without "source" and "confidence" turns one conjecture into a permanent fact.

The course material includes a real lesson worth copying in full. An early version of FinBot memorized the judgment "this user is high-risk" — a judgment that came from a single misjudgment. From then on, in every session, as soon as the Agent retrieved that memory it raised friction for this user end to end: one extra verification, one extra round of questions, conservative conclusions. The user experience collapsed outright. The fix from the retrospective was not "delete that memory" but three mechanisms: **memories carry confidence, memories are appealable, memories are forgettable.**

```json
// profile.json — semantic and episodic stored separately
{
  "semantic": {
    "role": "business owner",
    "prefers": "cross-border settlement",
    "risk_level": { "value": "LOW", "source": "otp_ok", "confidence": 0.9 }
  },
  "episodic": [
    { "at": "2026-08-01", "event": "complaint about slow settlement", "ttl_days": 90 }
  ]
}
```

The `source` and `confidence` fields are the gates against pollution: on retrieval, memories below threshold may serve only as "hints," never as "premises," and must not be cited when drawing conclusions. This is the same pathology as the context pollution discussed in Chapter 4 — a wrong Observation entering the window causes a chain of errors; a wrong memory entering the store causes a chain of errors over an extended period.

Forgetting has three triggers, all indispensable:

1. **TTL expiry**: set per memory type — the semantic consolidation window is 7 days; episodic memory is retained for 90 days (see `memory.yaml` in FinBot in Practice); global conventions go by version number, not TTL.
2. **Time decay**: old memories get downweighted at retrieval time (`decay="7d"`); no need to actually delete, but they fall back in ranking.
3. **Explicit retraction**: the user requests deletion, the fact is falsified, or the source is revoked. This one is the compliance floor — it must be a hard delete or a provably equivalent soft delete.

Finally, the ledger. Memory must have logs, or the question "what does it actually remember about me" can never be answered:

```text
[mem] W +profile risk=LOW src=otp_ok      # write: what was recorded, and its source
[mem] R recall 3 hits                     # read: retrieval hits
[mem] D ttl expire                        # delete: forgotten at expiry
```

The three record types map to three capabilities: `W` supports audit (who had what recorded about them, and when), `R` supports tuning (a low hit rate means the encoding or the index is broken), and `D` supports compliance (the deletion actually happened).

### 6.3.1 Three Granularities of Consolidation

Consolidation is the easiest step to get wrong, because it answers a fuzzy question: when may an observation be promoted to a conclusion?

Three tiers by aggressiveness, each with a clear domain of applicability:

| Granularity | Trigger | Output | Fits | Risk |
|---|---|---|---|---|
| Per-turn consolidation | Distill at the end of every turn | Many fine-grained facts | Highly interactive sessions, fast-shifting preferences | Noisy; many duplicates |
| Per-session consolidation | One distillation at session end | The session's key points | General-purpose | Lost if the session crashes midway |
| Threshold consolidation | Write only after the same fact appears N times | High-confidence, stable facts | Risk control, compliance, profiling | Slow cold start; no short-term effect |

The course material recommends "distill at the end of the loop, then store," which corresponds to per-session consolidation. The reason is practical: mid-loop state is mostly incomplete intermediate conclusions, and writing that into memory is like binding a draft into a book. By session end, the context already contains the full chain of evidence, so distillation quality is highest.

Conflict merging needs a policy decided in advance. Three common approaches: **new supersedes old** (fits state-type facts, such as risk level), **accumulate and downweight** (fits preference-type facts, such as "asked about cross-border the last three times"), and **keep the disagreement** (fits contested facts, such as two sources giving different conventions). The worst approach is no policy at all — letting two contradictory memories coexist and trusting retrieval ranking to luck.

**Anti-pattern: accumulate everything + never forget.** The symptoms are easy to recognize — the store grows ever larger, hit rates keep dropping, and answers drift toward "knows a little about everything, accurate about nothing." The root cause is treating memory as a log. A log can be exhaustive and never deleted; memory cannot. Memory is **state in service of the next decision** — whatever cannot improve the next decision is a liability.

### 6.3.2 Three Measurable Metrics

Memory-layer quality cannot be judged by feel. Three metrics localize most problems:

| Metric | Definition | Low value means | High value means |
|---|---|---|---|
| Recall precision | Of the k retrieved items, the share actually used | Encoding or index problem | Normal; a good tuning baseline |
| Pollution rate | Of retrieved items, the share later falsified | Normal | Write bar too loose; validation missing |
| Forget rate | Share of items expired or retracted | Store inflating; TTL too long | Retention too short; memory not doing its job |

Read the three together. High recall precision plus high pollution rate means "retrievals are all relevant, but the content is wrong" — the problem is in writing, not retrieval. Low recall precision plus a low forget rate means the store is inflating uselessly; tightening the TTL is far more effective there than swapping embedding models.

## 6.4 Where Memory, Context, and Retrieval Converge

The judgment: **memory is "context at write time"; retrieval is "memory at read time" — two forms of the same thing at two points in time.**

Put the three concepts in one table and the boundaries become immediately clear:

| Dimension | Context window | Memory | Knowledge base (RAG) |
|---|---|---|---|
| Content source | Assembled this turn | Output of earlier loops | External documents and rules |
| Write timing | Rebuilt every turn | Distilled at loop end | Bulk-written at indexing time |
| Read timing | Visible within the turn | Retrieved on the next run | On-demand retrieval within the turn |
| Volatility | Lost when the session ends | Survives per TTL | Long-lived |
| Typical failures | Overflow, pollution | Wrong facts becoming permanent, cross-user bleed | Poor recall, unauthorized recall |

One unified view falls out of this table: **all three are different supply channels feeding the context window; they differ only in when the goods arrive and how long they stay fresh.** Context is the spot market, memory is your own pantry, the knowledge base is the public library.

The engineering value of this view is that governance mechanisms can be reused across all three. Context talks budget (Chapter 4), memory talks TTL and confidence, the knowledge base talks chunking and reranking (Chapter 9) — but the underlying three questions are identical: **who may write, how trustworthy is what gets written, and what happens when it expires.** So do not build a separate governance system for memory; it should reuse the same admission rules.

One concrete convergence move: put memory and the knowledge base into the same retrieval call, distinguish them with `source_type`, and rank them with the same reranker. Then "the user said last time their account is overseas" and "the risk-control convention for overseas accounts is X" come back together, and the model receives one complete body of evidence instead of two fragments it must stitch itself.

The cost must be stated plainly: convergence amplifies pollution. A wrong clause in the knowledge base affects one answer; a wrong judgment in memory affects every answer after it. So convergence presupposes layering — **memory entries must carry `confidence` and `source`; knowledge entries must carry `doc_id` and `version`** — and the two go into different template sections when the context is assembled, so the model can tell "a fact about this person" from "a fact about the rules."

### 6.4.1 When Not to Build Memory

Memory is not a default. In four situations, not building memory is the more professional choice:

- **Purely anonymous one-shot Q&A**: there is no "last time," and memory only introduces a pointless privacy surface.
- **Compliance forbids retention**: retention itself is the risk; the right move is to keep state within the session and destroy it when the session ends.
- **Memory cost > re-asking cost**: for a user who shows up once in a lifetime, asking one question beats storing a three-year profile.
- **No clear "what to remember" strategy**: first decide which metric you are improving, then decide what to store; otherwise you have merely moved the noise to a new home.

Before production, run this checklist; if any item cannot be answered, do not ship:

1. Does every memory carry the four fields `owner`, `source`, `confidence`, `created_at`?
2. Is the permission filter at retrieval time part of the query conditions rather than applied just before returning?
3. Is there at least one automatic forgetting path (TTL or decay) and one manual path (user request)?
4. When a memory write fails, does the main flow degrade and continue or block? (The answer should be: degrade and continue.)
5. Are all three log types `W/R/D` present and queryable by audit?

At this point, three of the four pillars are covered: what to see (context), what to remember (memory), and what to do (tools, Chapter 5). One remains — who to collaborate with: the Multi-Agent Systems of Chapter 7.

## Chapter Summary

- Memory splits into three types: semantic records "who the user is," episodic records "what happened," procedural records "how it was done"; mixing them makes retrieval interfere with itself.
- Scope before storage: three layers — user, project, global — with write permissions tightening layer by layer, and hard constraints always overriding personalization.
- Forgetting is a feature, not a defect: TTL, time decay, and explicit retraction are all indispensable; missing one is a compliance risk.
- **One sentence to remember**: memory's value lies not in how much it stores but in retrieving accurately at the next decision, being trustworthy enough to adopt, and being deletable.

## FinBot in Practice

FinBot's memory layer is a two-table structure of "user profile + key events." Two weeks into production, the figures are as follows (**teaching figures**, pedagogically calibrated; data taken from the course case snapshot 2026-11, not full production statistics):

| Metric | Value | Notes |
|---|---|---|
| User profile entries | 120k | Semantic memory; 3.2 entries per user on average |
| Cross-session hit rate | 88% | Share of new sessions whose first turn retrieves a valid profile |
| Repeat-question drop | 31% (relative) | Before-vs-after comparison with memory enabled |
| Default TTL | 7 days | Episodic memory 90 days; global conventions go by version |

The configuration changed only four parameters; the rest are defaults:

```yaml
# finbot/memory.yaml — teaching figures (pedagogical calibration)
memory:
  scope_keys: [tenant_id, user_id]
  semantic:
    ttl_days: 7
    require_source: true        # no source, no write
    min_confidence: 0.6         # below this, hint-only
  episodic:
    ttl_days: 90
    max_items: 200              # per-user cap; overflow evicted by age
  retrieve:
    k: 5
    decay: "7d"                 # downweight old memories
    owner_filter: pre_query     # permission inside query conditions, not post-filtered
  forget:
    on_user_request: hard_delete
    on_conflict: supersede      # new facts supersede; old entries become read-only
```

The before-vs-after comparison has an episode worth recording. In the first version with memory enabled, repeat questions did drop 31% (relative), but the escalation rate rose by 4 percentage points at the same time — episodic memories like "complained last time" were being stuffed into the context, the model treated them as current risk signals, and it turned conservative. The fix was not to delete memories but **segmented injection**: semantic memory goes into the "user background" section, episodic memory into the "historical reference" section, with the prompt stating explicitly that "past events do not represent the current state." After the change, the escalation rate fell back to within ±1 percentage point of baseline while the repeat-question drop held.

The conclusion of that episode matters more than any metric: **memory's effect depends not on what is stored but on where in the context it is placed after retrieval and in what capacity it appears.**

## Further Reading

- Assembling and budgeting the context window: Chapter 4, "Pillar One: Context Engineering"
- Chunking, reranking, and citation in the retrieval pipeline: Chapter 9, "Knowledge: Retrieval-Augmented Generation (RAG)"
- Three philosophies of memory products compared (mem0 and letta (memory layers) plus beads (a git-backed issue tracker that treats agent state as issues)): Chapter 26, "State & Memory Layers and the Durable Base"
- Data classification and redaction in memory: Chapter 15, "Security, Compliance, and Human-in-the-Loop"
