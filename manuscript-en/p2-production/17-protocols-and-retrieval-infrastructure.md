<!-- translated from manuscript/p2-production/17-协议与检索基建.md on 2026-11-20 -->
# Chapter 17 Protocols and Retrieval Infrastructure

> **Chapter overview**: After this chapter, you should be able to make two infrastructure decisions and write their configurations: whether tool capability is wrapped with MCP or connected directly via Function Calling (the two are not mutually exclusive; the division of labor is in 17.1 — FC governs what the model picks, MCP governs how capability is connected); and whether retrieval uses pure vectors, or vectors plus BM25 plus reranking. Together these two decisions determine how much capability an Agent "can reach" and "how precisely it can find material" — two pieces of foundation that cannot be bypassed before scaling.
> **Original lecture**: Part 2-11 (Agent Protocols and Interoperability: MCP / A2A / Function Calling), Part 2-12 (Retrieval Infrastructure: Vector DB & RAG Infra)
> **Core takeaway**: **Protocols solve the N×M wiring hell, and retrieval sets RAG's ceiling; both are "wrap once, reuse everywhere" infrastructure, not one-off projects.**

## 17.1 Tool Standardization: MCP

First, the verdict: **a protocol does not solve "whether tools are pleasant to use"; it solves "whether tools can be reused" — and once you scale, reuse is worth more than pleasantness.**

Chapter 5 covered Tool Engineering — how to sign a tool, how to write its description, how to grade it. That is the **single-Agent view**: assuming you have only one Agent and asking "is this tool well designed". Six months after landing, the question changes: the wealth Agent's `position lookup` cannot be used by the service Agent; every time a new Agent comes online, the tool adapter layer gets rewritten from scratch.

The numbers make the predicament concrete. With 3 Agents and 9 internal systems, point-to-point direct connections need 27 adapter layers. On Monday the wealth Agent launches and writes `tools/positions.py` to integrate the position middle platform — three days. On Wednesday the service Agent also needs position lookup; different framework, different schema, another adapter — three more days. On Friday the middle platform renames a field, and 3 adapter layers all break — and **nobody knows how many there are in total**. The problem is not a shortage of tools; it is inconsistent wiring — every integration becomes a bespoke project.

The fix is not "write better glue" but **turning N×M into N+M**: insert a standard protocol layer in the middle.

Three protocols, each governing one layer; discuss them mixed and you stay confused:

| Protocol | Position | What it solves | Output |
|---|---|---|---|
| Function Calling | Model side | How the model declares "which function to call, with what arguments" | A structured call intent |
| MCP | Service side | Exposing tools, resources, and prompts to Agents | Capability endpoints any host can connect to |
| A2A | Agent side | Task delegation, capability declaration, and result return between Agents | Cross-organization collaboration |

Remember the division of labor in one sentence: **FC decides "what to call", MCP decides "how to connect", A2A decides "who handles it".**

> **Protocol version baseline (reviewed 2026-11-20)**: The latest MCP specification is currently **version 2026-07-28** (the largest revision since release — a stateless, cacheable, routable web-scale architecture with enterprise readiness; the previous version was 2025-06-18); A2A has been donated to the **Linux Foundation** for stewardship, and v1.0 has shipped. The three primitives covered in this book (tools / resources / prompts) and the two transports, stdio and HTTP, remain compatible across the two versions; the key point for upgrade evaluation is the new version's official support for stateless deployment and caching.

![Figure 17-1 MCP's three primitives and their relation to the host](../../figures-en/fig-17-1.svg)

Figure 17-1 draws MCP's internal structure. An MCP server exposes three primitives to the host; telling them apart is the most commonly botched part of designing an MCP server:

| Primitive | Semantics | Who uses it | Typical examples |
|---|---|---|---|
| tools | Executable actions with side effects | The model decides to call | `place_order`, `get_positions` |
| resources | Readable data, addressed by URI | Read by host or model | Rule-store files, position snapshots |
| prompts | Reusable prompt templates | Chosen by user or host | A "compliance checklist" template |

The decision rule is simple: **has side effects and takes parameters — make it a tool; it is only "reading one thing" — make it a resource; it is only a fixed instruction — make it a prompt.** The most common mistake is making everything a tool — the tool surface then balloons to dozens, and the model's tool-selection accuracy drops (Chapter 5's "the tool surface is the capability boundary" takes effect here for the second time).

There are two transports: `stdio` (local processes; fits command-line and single-machine setups) and HTTP (remote; fits service deployments). The choice follows deployment shape, not performance — both are fast enough; the difference lies in process lifetime and authentication.

A minimal working MCP server whose three tools exactly cover read, write, and sensitive write:

```python
# finbot/mcp_server.py
server = MCPServer("finbot-core", version="1.2.0")

@server.tool(scope="read")                      # read-only, no approval needed
def get_positions(cust_id: str) -> Positions:
    """Query a customer's positions (returned after masking)"""

@server.tool(scope="read")
def get_fee_rate(product: str) -> FeeRate:
    """Query a product's fee rate (including tiered brackets)"""

@server.tool(scope="write", approval=True)      # sensitive → HITL
def place_order(cust_id: str, product: str, amount: Decimal):
    """Place an order; requires human confirmation + dual review"""
```

This code's value is not in the three functions but in the two declarations, `scope` and `approval`. **Permissions are not the caller's business; they are the capability provider's business.** Once permissions travel with the server, any Agent that connects to it automatically inherits the same constraints — that is what "change once, effective everywhere" means.

A complete call passes through six steps, each mapping to an observability point:

```text
01 Discover   tools/list            → 12 tools
02 Inject     put the schema into context
03 Decide     FC picks the tool     → get_positions{cust_id:"C8821"}
04 Authorize  scope check           → scope=read [ok]
05 Execute    MCP forwards to the middle platform → 178ms · 3 records
06 Audit      trail returned        → op=read actor=svc-agent [ok]
```

Between steps 01 and 02 hides a cost: **tool schemas consume context tokens.** The schemas of 12 tools can run to several thousand tokens, carried on every request. This is why "the tool surface must converge" — it is not only an accuracy problem but also a token-ledger problem (Chapter 4's context budget appears here for the third time).

Four tiers of interoperability maturity; most teams are stuck on the first:

| Tier | Practice | Reuse | Governance |
|---|---|---|---|
| Hard-code each one | Every integration hand-written | None | By people |
| FC schema direct connection | Tool definitions inside one Agent | Low | By people |
| MCP standardization | Capabilities wrapped as a server | High | Policy files |
| MCP + A2A + registry | Full-stack interoperability | Very high | Platformization |

**MCP standardization is the jump with the best value-to-cost ratio**; the registry waits until after scaling (expanded in 17.2). Be restrained about A2A's role: you need it only when multiple teams and multiple organizations must collaborate across boundaries; inside a single team, the MCP layer alone is enough.

**When should you not adopt MCP?** This is the reverse question you must answer, or the protocol becomes the new over-engineering. Five tests; if any one hits, connect directly:

| Condition | Why |
|---|---|
| Only 1 Agent and 2 internal interfaces | The protocol layer's benefit is smaller than its maintenance cost |
| Ultra-low-latency path (millisecond-level real-time risk control) | One extra protocol hop does not pay for itself in latency |
| One-off scripts, temporary data reconciliation | Use and discard; wrapping returns nothing |
| Single team, no cross-organization collaboration | A2A is pure burden; MCP can wait |
| No one maintains the registry | Stale entries are worse than none |

The common logic behind these five: **a protocol's payoff comes from "the second consumer".** With a single consumer, wrapping produces no reuse value at all, only abstraction cost. So the launch order should be "get it working with a direct connection first; extract a server when the second consumer appears" — but note that this order cannot be delayed for long. That anti-pattern sentence from the original material deserves copying down: **"quickly write a tool inside the Agent now, extract it later" — that "later" never comes, and it ends as 27 layers of glue.** The test is "is there a concrete plan for a second consumer": if yes, extract now; if no, connect directly.

## 17.2 Plug-and-Play and Governance

First, the verdict: **a protocol amplifies reuse and amplifies blast radius — one bad server can pollute every Agent that connects to it, so governance is not optional.**

"Plug-and-play" sounds like pure gain, but it brings four new questions: who may call, how far the call may go, how versions evolve, and whom to find when something breaks. Four questions, four governance facilities.

**① Permissions: read/write tiers + amount thresholds + human-in-the-loop.**

```yaml
# finbot/mcp.policy.yaml
tools:
  get_positions:   { scope: read,  approval: false, pii: masked }
  get_fee_rate:    { scope: read,  approval: false }
  place_order:     { scope: write, approval: human, limit: 100k }
  refund_transfer: { scope: write, approval: dual,  limit: 10k }
```

Three design points to notice. `pii: masked` means this tool's return values get field-level masking (Section 15.5's de-identification pipeline lands here at the protocol layer); `approval: human` versus `approval: dual` is "one person signs" versus "two people sign", matching "separation of decision and execution"; `limit` is an amount threshold — exceed it, and HITL is forced.

Anti-pattern: **putting "place order" and "look up fee rate" at the same permission level.** Technically this works perfectly; in incident terms it is inevitable — one Agent hallucination is real money. Read and write must be tiered; this is the protocol layer's first red line.

**② Versions: run the server like a public API.**

| Practice | How | What happens without it |
|---|---|---|
| Semantic versioning | Breaking changes bump the major version | Downstream fails silently |
| Two versions in parallel | v1 / v2 coexist, giving a migration window | Forced synchronized upgrades; one upgrade and everything falls |
| Deprecation with a deadline | Mark + announce + retire on expiry | Old interfaces live forever; debt accumulates |

Anti-pattern: renaming a field or deleting a parameter directly on the production server. The consequence is not an error but **5 downstream Agents failing silently** — the field is gone, the tool returns empty, the model keeps reasoning on the empty result, and finally confabulates an answer. This class of failure is the hardest to locate, because it throws no exception.

**③ Documentation: write "docs for Agents to read".**

```markdown
# finbot/mcp/finbot-core/AGENT.md

## When to use this server
Customer positions / product fee rates / placing orders. Do **not** use it for historical market data (use the market server).

## Key conventions
- cust_id must come from session context; **never let the user dictate it**
- amount is denominated in CNY yuan, at most 2 decimal places
- when place_order returns pending, wait for the approval callback; **do not retry**
```

This document is written differently from human-facing API docs: it states explicitly "when not to use it", "do not retry", "what the unit is". The mistakes models make most often are not "cannot call" but "wrong scenario" and "wrong retry". A one-line docstring like `"""place an order"""` leaves the model guessing parameters, guessing units, guessing retry policy — wrong in every imaginable way.

This document must be versioned together with the server — separating docs from implementation is the direct cause of "Agents working from stale docs" (Chapter 2's documentation rot appears here for the fourth time).

**④ Registry: make reuse the default path.** (`mcpctl` is an illustrative CLI, not an existing tool, showing the registry's product shape.)

```text
$ mcpctl registry list --domain finance
NAME           VER     OWNER          SCOPE   HEALTH
finbot-core    1.2.0   wealth-platform  r/w     99.9%
market-data    2.0.1   market-data team  r       99.8%
risk-rules     1.4.0   risk-control   r       100%
kyc-verify     0.9.0   compliance     r/w     [beta]
```

All four fields are indispensable: `OWNER` decides whom to find when it breaks, `VER` decides compatibility, `SCOPE` decides what can be called, `HEALTH` decides whether you can depend on it. The anti-pattern is "server addresses scattered across team wikis and chat logs" — the result is unnoticed duplicate builds, or three servers connected with identical functionality.

The registry has one honest precondition: **someone has to maintain it.** An unmaintained registry fills with stale entries, which is worse than none — because you will trust it.

**⑤ Security boundaries: three hard constraints.**

- Servers must have authentication + sandbox + least privilege, with an egress allowlist.
- Untrusted servers go only into sandbox environments; production uses only the audited list (supply-chain risk).
- Every tool call is fully audited for traceability.

The second is the one this chapter most easily overlooks. A community third-party server is code that "someone else wrote, can read your data, and can call tools in your name"; wiring it straight into production amounts to outsourcing your production permissions. **In a protocolized world, supply-chain security is permission security.**

Governance also has a time dimension: **changes must be discoverable.** The four facilities handle "before the fact"; one more is needed for "after the fact" — change notification. When `risk-rules` goes from 1.4.0 to 1.5.0, every subscriber should be notified and able to run a round of regression on their own eval set. Without this mechanism, a server upgrade becomes a silent global behavior change: it looks like nobody changed any code, yet every Agent's answers changed. Diagnosing this class of failure is extremely expensive, because it defies the "who changed it owns it" intuition.

One feasible minimal implementation: each registry record carries a `changelog_url` and a `notify` field (mailing list / IM group / webhook), and the release process mandates filling in the change description and blast radius. **This is not heavy, but it turns "silent change" into "explicit change".**

One more, often underrated, governance item: **multi-tenant isolation must be done at the protocol layer, not only at the application layer.** If `get_positions`'s tenant isolation relies on "the caller remembering to pass the right cust_id", then any single mistaken Agent reads someone else's data. The correct approach is for the server to take tenant information from the authentication context and ignore tenant parameters passed by the caller — **"never trust the caller" is the protocol layer's basic assumption**, the two directions of the same discipline as Section 15.1's "never trust external content".

Likewise, the retrieval store's tenant isolation must filter before recall, not after. Filtering after recall brings two problems: first, the top-k gets filled by other tenants' data, causing insufficient recall; second, the filtered-out segments may already have entered the logs. **Permissions must take effect at the earliest position** — stated once already among Chapter 15's six gates, and equally true on the retrieval path.

## 17.3 Vector Database Selection

First, the verdict: **choosing a vector database is not comparing feature lists; it is locating yourself in the scale—latency—cost triangle.**

What this means: the three dimensions cannot all be optimal at once; you must be clear about which corner is yours. The first step of selection is not opening a comparison table but answering three numbers: **how many vectors are in the store, how many milliseconds of P95 you need, and how much budget you get per month.**

The triangle's interactions deserve unpacking, because they determine the shape of your cost curve:

- **Scale goes up**: the index must switch from exact search to approximate search, or latency explodes linearly; after the switch, recall is no longer 100%, and reranking must compensate.
- **Latency pushed down**: you can only add memory, cut precision (quantize), or shrink the candidate set — all three sacrifice recall.
- **Cost pushed down**: cutting memory means cutting precision or replicas; the former hurts recall, the latter hurts availability.

So the right question is not "which vector database is fastest" but "at my scale, how much recall loss can I accept in exchange for latency and cost". **The business must give this answer; the infrastructure team cannot just call it.** For a customer-facing compliance Q&A, recall loss means wrong answers; for an internal search tool, recall loss means one extra click.

Index type determines the triangle's shape:

| Index | Characteristics | Suitable scale | Price |
|---|---|---|---|
| Flat (exact) | Brute-force comparison, exact results | Below tens of thousands | Latency rises linearly once scale grows |
| IVF family | Cluster first, then search buckets | 100K to 10M | Requires training; recall depends on bucket count |
| HNSW | Neighbor graph, layer-by-layer hops | 100K to billions | High memory footprint, slow to build |
| Quantized variants | Compress vectors, then search | Above a billion | Slightly lower recall; reranking compensates |

HNSW is the current mainstream landing point, because it turns "second-level pinpointing among massive clauses" into a default capability — which is also why most teams can use it out of the box the first time they build RAG. Its price is memory: both the graph structure and the original vectors live in memory, and as scale grows, machine cost becomes the main expense.

Six questions worth checking in selection, more useful than a feature comparison table:

| Question | Why ask it |
|---|---|
| Does it need scalar filtering (by tenant, by effective date) | The execution order of filtering versus vector search significantly affects recall |
| Does it support hybrid retrieval (built-in BM25 or sparse vectors) | Decides whether you must maintain a second system |
| Is the update mode incremental or rebuild | Decides whether the index's "shelf life" can be short |
| Does it support multi-tenant isolation | Decides whether you can safely serve B-end customers |
| Backup and restore granularity | Decides whether a failure lets you restore only one collection |
| Operations form (self-hosted / managed) | Decides whether you have the staffing |

The first row is the easiest trap. If the database filters "search first, then filter", queries with strict filter conditions will under-recall — because most of the top-k gets filtered away. The correct approach is "push the filter conditions down into the search"; many databases support it, but it needs explicit configuration.

**Indexes expire; this must be written into the ops runbook.** Regulatory clauses carry effective and repeal dates; without rebuilding the index, it will recall repealed clauses — a compliance incident, not a UX problem. A workable approach is "daily incremental + weekly full rebuild", with every chunk carrying an `effective` and an `expired` field, filtered by the current date at search time.

One honest conclusion about selection: **below the million-vector scale, most options suffice; the difference lies in ecosystem, not performance.** At this scale, the selection criteria should be "can the team use it, and can problems be diagnosed", not benchmark numbers. Only above tens of millions do index types and memory models truly diverge.

The boundary must be drawn just as clearly: when knowledge is scarce and stable, writing it into the system prompt is enough — no vector database needed; pure creation and casual chat never needed factual grounding in the first place; when maintenance cost exceeds the correction cost it saves, a lighter solution wins. **Retrieval infrastructure exists for knowledge that is "private, changing, and requiring traceability"** — miss any one of the three conditions, and the payoff shrinks.

## 17.4 Hybrid Retrieval and Reranking Infrastructure

First, the verdict: **pure vector retrieval will inevitably miss exact terms; pure keyword retrieval will inevitably miss paraphrases. Walking on two legs is not an optimization; it is a requirement.**

This verdict has very concrete failure shapes. The user asks "which risk-control rule does this transaction trigger", and pure vector retrieval may float up a semantically similar but repealed clause ("similar" does not mean "in force"); the user asks "how many days is our refund policy", and without BM25, exact strings like clause numbers cannot be recalled at all. The model is confident and wrong by a mile — **because the model merely faithfully used the (wrong) material you gave it.**

A complete retrieval pipeline has six stages: the first three offline, the last three online:

```text
Offline: ① Chunk → ② Embed → ③ Index HNSW
Online:  ④ Query → ⑤ Hybrid (BM25 + vector fusion) → ⑥ Rerank
```

![Figure 17-2 The hybrid retrieval pipeline](../../figures-en/fig-17-2.svg)

**Decoupling offline from online is this infrastructure's most important structural decision.** Once decoupled, you can rebuild the index without touching production, swap embedding models without changing application code, and run A/B without touching business logic.

The interface of the decoupling is **chunk metadata**. Every chunk must carry at least six fields, or none of the filtering, repeal removal, provenance, and hot/cold tiering described above is possible:

```json
{
  "chunk_id": "reg-R042-v3#2",
  "doc_id": "reg-R042",
  "version": 3,
  "effective": "2026-07-01",
  "expired": null,
  "section": "Article 3, Paragraph 2",
  "parent_id": "reg-R042-v3",
  "text": "..."
}
```

The six jobs rest on different fields: `version` supports provenance and invalidation (a revised clause gets a new version), `effective` / `expired` support date filtering, `section` lets answers cite "which article, which paragraph", `parent_id` supports parent—child chunking (children recall, parents enter the window), and `chunk_id` is the anchor for citations. **How complete the metadata design is directly determines what retrieval strategies are possible later** — this matters far more than which database you pick.

Five practices, each mapping to one class of real failure:

**① Chunk along semantic boundaries, not fixed lengths.** One clause or one section per chunk; for structured documents use parent—child chunking: parents keep complete semantics, children keep recall precision. The anti-pattern is a hard cut every 512 characters — a sentence split in two halves, neither half recallable.

**② Do not rely on vectors alone; go hybrid.** Vectors catch semantic similarity, BM25 catches exact terms (clause number `R-042`, product codes, proper nouns), and the fusion layer does weighted merging. **Semantics and literal text complement each other; only then is recall complete.**

Two mainstream fusion methods; which to pick depends on whether you can calibrate weights:

| Fusion method | Principle | Advantage | Price |
|---|---|---|---|
| Weighted score fusion | Normalize both score streams, then weighted sum | Controllable; tunable per domain | Needs calibration; weights drift with the corpus |
| Rank fusion (e.g., RRF) | Look only at ranks in both streams, not raw scores | No calibration; stable | Loses the "how far apart" information |

In practice, start with rank fusion, because it works without tuning; once you have accumulated a batch of annotated queries, consider weighted fusion to squeeze out the last few points. **"Stable" first, "accurate" second** — this order is almost always right in infrastructure.

**③ Recall wide first, then rank precisely.** Recall 50, rerank to 8. Recall aims for completeness, reranking for precision — only the two stages together keep the noise down. The anti-pattern is "hand the model a vector-similarity ranking", with noise sentences on top and the right ones sunk to the bottom.

**④ Rebuild the index on a schedule, with versions.** Every clause carries effective/repeal dates; rebuild daily or weekly. The anti-pattern is "build once, never update".

**⑤ Hot/cold tiering.** Recent high-frequency clauses go into memory/fast indexes; historical archives go into object storage. Hot path fast, cold path cheap. The anti-pattern is "everything in memory" — costly and slow.

A complete retrofit pipeline, walked through on the case's regulatory clause store (2026-11 snapshot, pedagogical calibration):

```text
User asks: which risk-control rule does this transaction trigger?
① Vector coarse recall     clause vectors, top-50      recall 0.96
② Keyword fine ranking     BM25 + rerank top-8         relevance rises
③ GraphRAG verification    cross-check along "product—clause" → #R-042
Result: accuracy 78% → 94%, with source and effective version attached
```

The 16 points from 78% to 94% come mostly not from the model but from **the three stages "recall + fine ranking + verification" each patching a part**. This also explains the saying "seventy percent rides on infrastructure": swapping model generations usually buys a few points, while one round of fixing the retrieval pipeline can buy a dozen or more — **because most wrong answers are rooted in the "fetching" stage, not the "processing" stage.**

Be restrained about reranker selection: it is a hop on the **online path** that adds latency directly. In the case, the full-pipeline retrieval latency is 76 ms, and reranking takes a considerable share of it. So the test is "is the accuracy gain from reranking worth this much latency", not "reranking is always better than none". On low-latency paths (millisecond-level real-time risk control, for instance), reranking may simply not pay.

## 17.5 Retrieval Quality Evaluation

First, the verdict: **without metrics there is no retrieval engineering — only retrieval mysticism.**

Retrieval's metric system is simpler than generation's, because it has an objective "right answer" — you know which chunks are relevant. Four core metrics:

| Metric | What it measures | Target direction |
|---|---|---|
| Recall@K | Whether relevant results were recalled | Higher is better |
| Precision@K | Of what was recalled, how much is relevant | Higher is better |
| Post-rerank relevance | Whether fine ranking floats the right ones up | Higher is better |
| Retrieval latency P95 | Whether the online path is acceptable | Lower is better |

Read the four metrics together, because they fail in different directions: low recall means "not in the store, or not recalled", low precision means "too much noise", low post-rerank relevance means "wrong ordering", high latency means "not enough infrastructure". **Looking only at hit rate masks one class of problems: high recall but poor ranking** — the model got the right material, but it sits at position 47, and the context window cannot fit it.

One more metric is easily ignored: **position bias.** The same chunk at position 1 versus position 10 gets completely different usage from the model. So evaluation must ask not only "was it recalled" but "at which rank". The practice: record each chunk's final rank and track "the share of relevant chunks landing in the top 3".

Where does the eval set come from? Three sources, used in combination:

- **Real-question sampling**: drawn from production logs, covering the real distribution (Chapter 10's golden-set method).
- **Constructed queries**: 2–3 phrasings per key clause, covering paraphrase and colloquial forms.
- **Failure backflow**: production misses, labeled "which clause should have been recalled", before joining the set.

The third matters most, because it maps directly to "how not to repeat the mistake". A healthy retrieval eval set should draw more than half its samples from failure backflow.

Evaluation must run in the pipeline. **Every change to chunking strategy, embedding model, top-k, or reranking runs a round, and metrics must not regress.** This is the same discipline as Chapter 10's regression gate, with the retrieval pipeline as the object under evaluation. The case's acceptance baseline is "recall 0.96, precision@K 0.91, latency 76 ms" — three numbers signed together; missing any one means not passed.

When metrics regress, you must be able to locate which stage broke, so evaluation should **run per stage**, not only end-to-end:

| Stage | What to ask when looking only at this stage | Signature when broken |
|---|---|---|
| Recall layer | Did the correct chunks enter the top-50 | Low recall → chunking or embedding problem |
| Fusion layer | Did anything that entered the top-50 get pushed down by fusion | Ranking drops after fusion |
| Rerank layer | Did the correct ones enter the top-8 | Low post-rerank relevance → reranker ill-suited to the domain |
| Generation layer | Given the right chunks, does it still answer correctly | Retrieval good but answer wrong → prompt or model problem |

This table's value lies in **elimination**. In real scenarios, the attribution chain for "the answer was wrong" is long; without staging, all you can do is guess. With stages, the problem converges to one: if the recall layer's recall is 0.94 while end-to-end accuracy is only 0.72, the bottleneck must be reranking or generation — changing the chunking is pure waste.

One real failure sample is worth dissecting. The user asks "how many days is our refund policy"; the system answers 7 days when the truth is 3 days, and BM25 never recalled the correct clause at all. Three-stage diagnosis:

1. Recall layer: the correct chunk reads "refunds completed within three working days", while the user asked "how many days". **Literally, "3" and "three" do not match, so BM25's exact match fails; semantically, both "three working days" and "7 days" live in the refund context, so vectors rank the wrong one first.**
2. Conclusion: this is not a model problem; it is a **chunking and query-rewriting problem** — the correct fix is number normalization on the ingest side (three → 3) and synonym expansion on the query side.
3. Verification: rerun the eval set after the fix and check whether recall rises for this class of questions; if only this one improves while the whole does not move, the sample size is insufficient — add more phrasings of the same kind.

This example shows something important: **retrieval quality improvements usually happen on the data side, not the model side.** Number normalization, synonym dictionaries, alias tables — these "unsexy" jobs often pay more than swapping in a stronger embedding model.

Finally, close the loop on this chapter's place in the book. Chapter 9 covers RAG's **principles**: the full pipeline of chunking, embedding, retrieval, augmentation, and generation, plus citation provenance and hallucination prevention. This chapter covers RAG's **infrastructure**: which vector database, hybrid or not, how to choose reranking, how to wrap protocols. The division between the two is "knowing what to do" versus "knowing what to do it with". Chapter 10's evaluation provides the ruler for measuring both. Only the three together make a retrieval pipeline fit for production.

## Chapter Summary

- Protocols solve N×M, turning "every integration is a bespoke project" into "wrap once, reuse everywhere"; FC decides what to call, MCP decides how to connect, A2A decides who handles it.
- Protocols amplify reuse and blast radius alike: permissions, versions, docs, and the registry — all four governance facilities are indispensable, and supply-chain security is permission security.
- Retrieval's bottleneck is in "fetching", not "processing": hybrid retrieval + reranking + scheduled rebuilds usually buy more accuracy than swapping models.
- **Remember it in one sentence**: wrap capability once, verify knowledge once; what remains is the model's job.

## FinBot in Practice

FinBot's infrastructure retrofit ran two parallel tracks, each with its own acceptance baseline (2026-11 snapshot, pedagogical calibration).

**Protocol track: three capabilities wrapped into one server.** Before the retrofit, 3 Agents × 9 systems = 27 adapter layers, and one middle-platform field rename broke everything at once. After, all capabilities consolidate into the single `finbot-core` server:

```yaml
# finbot/mcp/finbot-core/policy.yaml
server:  { name: finbot-core, version: 1.2.0, transport: stdio }
tools:
  get_positions:   { scope: read,  approval: false, pii: masked }
  get_fee_rate:    { scope: read,  approval: false }
  place_order:     { scope: write, approval: human, limit: 100k }
  refund_transfer: { scope: write, approval: dual,  limit: 10k }
```

Results: onboarding a new Agent drops from 3 days to half a day (reuse the existing server; add one line of mcp.json configuration); a middle-platform field rename changes one place in the server; `tools/list` stably returns 12 tools, 178 ms per call.

**Retrieval track: the clause store becomes a three-stage pipeline.** (`vdbkit` is an illustrative CLI, not an existing tool; defer to current-version docs.)

```bash
# build store + semantic chunking + hybrid index
vdbkit index ./regulations --chunk semantic --hybrid
# add reranking + daily rebuild (clauses carry effective/repeal dates)
vdbkit serve --rerank bge-reranker --rebuild daily
```

Before versus after:

| Metric | Pure vectors + no rerank | Hybrid + rerank + graph verification |
|---|---|---|
| Vector coarse recall, Recall@50 | — | 0.96 |
| End-to-end accuracy | 78% | 94% |
| Precision@K (after rerank) | — | 0.91 |
| Retrieval latency P95 | — | 76 ms |
| Repealed-clause false recall | Occasional | 0 (filtered by effective) |

The two tracks share one pitfall worth recording: **you must run both in parallel during the retrofit.** When the server goes from v1 to v2, v1 and v2 coexist while downstream Agents migrate one by one; when the retrieval pipeline switches, the old and new pipelines take the same batch of queries simultaneously and their results are compared. **The danger of infrastructure retrofitting is not changing things wrongly — it is that nobody knows it went wrong while the change happens.** Dual running is the only way to surface differences early.

## Further Reading

- RAG's full-pipeline principles and citation provenance: Chapter 9, "Knowledge: Retrieval-Augmented Generation (RAG)"
- Tool design, tool surface, and grading: Chapter 5, "Pillar Two: Tool Engineering"
- Multi-Agent handoffs and A2A scenarios: Chapter 7, "Pillar Four: Multi-Agent Systems"
- Evaluation gates for retrieval and routing: Chapter 10, "Guardrails: Evaluation Engineering"
- Context budget and the trade-offs of chunks entering the window: Chapter 4, "Pillar One: Context Engineering"
