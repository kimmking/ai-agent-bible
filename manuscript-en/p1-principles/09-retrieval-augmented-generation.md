<!-- translated from manuscript/p1-principles/09-检索增强生成RAG.md on 2026-11-20 -->
# Chapter 9 Knowledge: Retrieval-Augmented Generation (RAG)

> **How to read this chapter**: After this chapter, you should be able to build a complete RAG pipeline: chunking, embedding, and indexing on the ingestion side; retrieval, reranking, and citation generation on the query side. You should know how to configure hybrid retrieval, which mechanisms prevent hallucination, and which metrics tell you whether your RAG is good enough.
> **Original lecture**: Part 1-11 (RAG and Knowledge Bases)
> **Core conclusion**: **RAG is not a feature; it is the bridge between private knowledge and the model—the warehouse holds the goods, and retrieval is the pick-and-shelve process. Retrieval quality sets the ceiling; generation only handles expression.**

## 9.1 Retrieve → Augment → Generate

First, the verdict: **A model that cannot answer private-knowledge questions is not dumb; it simply has no materials at hand—RAG is, at its core, "hand over the materials before answering."**

Three structural reasons make retrieval the only way private knowledge can enter the context:

| Reason | Symptom | Consequence |
|---|---|---|
| Frozen parameters | Knowledge stops updating after the training cutoff | Rules change and the model does not know |
| Blind to your private domain | It has never seen your company's rules | It can only guess |
| It fabricates | When unsure, it "smooths over" an answer | Confidently wrong |

The courseware's pain-point case is worth quoting verbatim: the user asks "which risk-control rule does this transaction trigger," and the model answers "Rule X"—but Rule X was changed last year; asked "how many days is our refund policy," the model answers "7 days"—internally it is actually 3 days. The model is confident and spectacularly wrong. This is hallucination in its standard form: **filling the blank with a guess.**

Hence RAG's three stages:

1. **Retrieve**: find the most relevant passages in the knowledge base.
2. **Augment**: assemble the materials and the question into context (this is the flagship implementation of the read-time context paradigm in Chapter 4).
3. **Generate**: answer based on the materials, with citations attached.

The assembly step of "augment" deserves its own note. Passages are not dumped into the window as-is; they are assembled from a template with metadata:

```text
[Passage #1] Source: rule-base/R-042 · Version: 2026 · Updated: 2026-09-03
          Body text…
[Passage #2] Source: policy-base/POL-11 · Version: 2026 · Updated: 2026-07-21
          Body text…
```

Each of the three metadata items has a job: source for citation numbers to point back to, version for freshness judgment, update time so the model can answer "when was this rule set." When passages conflict (an old and a new version both hit), the assembly layer sorts by version number and flags the conflict instead of handing the contradiction to the model and gambling.

In the courseware's analogy: **the warehouse holds the goods; retrieval and augmentation are the "pick + shelve" process.** The model sells the goods; it does not manufacture them—however well it expresses, if the shelf holds no real goods, what gets sold is an empty box. The engineering implication: most RAG investment belongs on the warehouse side (document quality, chunking, indexing, freshness), with a smaller share on the generation side (prompts, citation templates). Invert that ratio and your optimization stays stuck at the wrong end.

One pipeline, four operations: chunking → vectorization → retrieval → reranking. The first two run offline on the ingestion side; the last two run online on the query side—**quality is determined jointly by both ends**, and the ends are decoupled: change the base without touching the service, change the service without rebuilding the base.

A complete query flows through FinBot like this (courseware figures):

```text
# User asks: which rule does this transaction trigger?
1 Retrieve › vector recall from the rule base, top-8     # recall 0.92
2 Rerank › refine to top-3                               # relevance improved
3 Augment › assemble into the context window             # materials + question
4 Generate › answer based on "Rule X (2026 edition)," with [#R-042]
```

The full pipeline looks like this:

![Figure 9-1 The full RAG pipeline](../../figures-en/fig-9-1.svg)

One more verdict runs through the whole chapter, from the courseware: **"Can this answer be traced back to a specific clause?"**—in financial scenarios, every customer-facing conclusion must click back to its source text. This line is both a design goal and an acceptance criterion; Section 9.4 spends an entire section answering it.

### 9.1.1 Where RAG Sits in an Agent System

Put RAG back on the book's map and it stands at four intersections:

- **Base**: the knowledge base (documents and graph) is the Agent's private knowledge warehouse, sitting alongside user memory (Chapter 6).
- **Interface**: RAG is the main entrance through which knowledge enters the context window—the most common implementation of Chapter 4's read-time context paradigm.
- **Dimension up**: graphs and ontologies let relational knowledge be retrieved multi-hop (Chapter 8, GraphRAG).
- **Feedback**: evaluation (Chapter 10) finds a retrieval failure, you go back and fix the base or the chunking, then rerun the regression—RAG is the subsystem most tightly governed by the evaluation loop.

This positioning explains a common misconception: "RAG is a feature module—plug it in and it works." In reality it is **a pipeline that needs its own operations**—ingestion-side throughput and freshness, query-side latency and quality, and evaluation spanning both. Teams that treat it as a plug-in feature typically meet the "rules changed, base never updated" incident three months later, and only then add pipeline-grade processes.

## 9.2 Chunking, Embedding, and Vector Retrieval

The verdict: **Get the chunking granularity wrong and every downstream stage pays for it—chunk too fine and the semantics tear; chunk too coarse and noise dilutes them.**

### 9.2.1 Chunking Strategies

Chunking has only two parameters: chunk size and overlap.

```text
chunk_size = 512    # tokens; tune to your business corpus
overlap    = 64     # overlap between adjacent chunks, keeps semantics coherent
```

These two numbers are a starting point, not an endpoint. The courseware's warning is blunt: **tune granularity and the embedding model to your corpus; do not copy the defaults.** Rule-and-clause corpora (one rule is one complete semantic unit) suit clause-based chunking; conversations and long documents suit sliding-window chunking.

A chunking counterexample. One team hard-cut a Q&A-pair corpus (one question per line, one answer per line) at 512 tokens; each block ended up holding three and a half Q&A pairs on average—retrieving "refund timing" hit a block that opened with a different Q&A, and the model took the last Q&A in the block as the answer, answering the wrong question. After switching to "one Q&A pair per block," the same retrieval parameters worked immediately. The lesson: **chunking parameters cannot rescue the wrong chunking unit; read the corpus structure before choosing a strategy.**

Structured documents need extra handling: tables and multi-level clauses use parent-child chunking—the child chunk does retrieval (small, precise), and on a hit the parent chunk rides into the context (large, complete). Without this step, a user asking "the exclusions in Clause 4.2" gets a half-sentence retrieval hit, the generation lacks context, and the model can only make things up.

One more easily-missed chunking discipline: **the chunking unit follows semantic structure, not physical format.** Hard-cutting at a fixed character count most easily splits "heading + clause body"—the heading lands in the previous chunk and the body in the next, leaving both chunks semantically incomplete. The workable approach: pre-cut along document structure (heading levels, clause numbers, table boundaries), then slide-window within any oversized paragraph. The pre-cut logic is not complex, but it decides whether every downstream stage operates on "complete semantic units."

One iron law on the ingestion side: **knowledge-base quality outranks every algorithm.** Three dimensions—coverage (all the knowledge that should be there is there), freshness (rules changed, base synced), cleanliness (garbage in, garbage out). RAG without a good base retrieves nothing but noise, and the faster you answer, the more spectacularly wrong.

### 9.2.2 Embedding Selection and Retrieval

An embedding model turns text into vectors; retrieval is nearest-neighbor search. Three selection criteria, each expanded one level:

- **Language match**: mixed Chinese-English corpora take a multilingual model (the courseware case uses bge-m3); purely Chinese scenarios do not need to force one.
  The test is direct: take 50 real business questions and 50 document passages, and manually confirm whether the top-5 vector-recalled results are relevant—this spot-check of 100 samples is more convincing than any benchmark score.
- **Dimension and cost**: higher dimensions mean finer semantics, and storage and compute costs rise in step. Below tens of millions of passages, the quality gain from dimensions usually outweighs the cost delta; at hundreds of millions and above, start doing the math.
- **Recall quality is measurable**: swapping embedding models requires running the same evaluation set for comparison (Section 9.5); never swap on feel. Once the embedding model changes, every vector in the base must be recomputed—an expensive change—so the evidence before changing must be solid.

Retrieval itself is not complicated: vectorize the question → nearest-neighbor top-k. What is complicated is the interplay of k and filtering. k too small misses recall; k too big lets noise into the window. The courseware's figures: **coarse recall aims for coverage (20–50); reranking aims for precision (3–5)**—only with the two stages working together does noise stay suppressed.

Filter before retrieval, by metadata: time (old rule versions are not recalled), department (marketing documents do not enter the risk-control pipeline), permissions (Client A's materials are not recalled for Client B). Note that this is the same rule as memory retrieval in Chapter 6: **permission filtering goes into the retrieval conditions, not post-filtering.**

### 9.2.3 Freshness: The Base Follows the Business

The most common ingestion-side incident is not "inaccurate retrieval"—it is "a stale base." The day the rules are revised, the old clauses are still in the base, and retrieval serves the old rule to users—a wrong answer with complete citations, harder to spot than a wrong answer without them.

The engineering fix for freshness is making the "document lifecycle" an explicit set of states:

```text
draft  →  review  →  active  →  deprecated (not recalled) →  archived
```

Documents in the `deprecated` state stay in the base (audit needs them) but are kept out of recall by metadata filtering. The release process for a rule revision must include the step "set the old version to deprecated and the new version to active"—miss this step and both versions are recallable at once, with retrieval results left to the luck of vector distance.

Vectors have a freshness problem too: after a document's content is updated, if the old vectors are not recomputed, retrieval runs on stale semantics. The incremental ingestion flow must include "re-embedding": re-chunk changed documents, re-embed, and atomically replace the vector entries. Atomic replacement means old and new entries are never visible at the same time—retrieval should never see two versions of the same document in one query.

Beyond freshness you need **online monitoring**: two metrics watching real-time query-side quality. First, the empty-recall rate (the share of queries that cannot even fill top-8); a sustained rise means coverage has a problem—some new question type is surging but the base has no corresponding documents. Second, the low-relevance hit rate (the share of answers generated even when top-1 relevance is below threshold); a rise means reranking or filtering has failed. Both metrics compute without labels, suit daily alerting, and complement offline golden-set regression—offline manages "did the change work," online manages "nothing blew up."

## 9.3 Hybrid Retrieval and Reranking

The verdict: **Vectors catch semantics, keywords catch exact matches, and the graph catches relations—mix all three recall types and each covers the others' blind spots.**

The courseware draws the boundaries of the three paradigms clearly:

| Paradigm | Mechanism | Strength | Blind spot |
|---|---|---|---|
| Naive vector RAG | Similarity finds sentences that "look alike" | Recalls even rephrased versions | Misses deep relations |
| GraphRAG | Retrieves along knowledge-graph relations (Chapter 8) | Multi-hop, explainable | Long-tail phrasings, maintenance cost |
| Hybrid retrieval | Vector + keyword + graph fused | Complementary blind spots | More complex pipeline; needs fusion ranking |

Keyword recall (BM25 and its kind) covers the vector's classic blind spot: **exact identifiers**. Rule number R-107, product codes, proper nouns—vectors are helpless against them (semantically "R-107" and "R-108" are nearly identical), while keywords nail them every time. Conversely, colloquial rewrites ("when does the money arrive" vs. "settlement timing") are the keyword's blind spot and the vector's home turf. So the two are not either/or—they must coexist.

The naive approach to fusion ranking is a weighted union: take top-k from each recall path and merge them into one list by weight. The advanced approach is Reciprocal Rank Fusion (RRF): score each path by rank—the higher the rank, the higher the score—sum, and re-sort. In practice, starting from the weighted union is enough; get it running first, upgrade later.

A full hybrid-retrieval pipeline configuration looks roughly like this (teaching figures):

```yaml
# Hybrid retrieval pipeline — teaching figures
retrieve:
  vector:   { top_k: 20, model: bge-m3 }   # semantic recall
  keyword:  { top_k: 20, field: [title, rule_id] }  # exact identifiers
  graph:    { hops: 2, on_demand: true }   # relation expansion, triggered by question type
fuse:
  method: weighted_union    # get it running first, upgrade to RRF later
  weights: { vector: 0.6, keyword: 0.4 }
rerank:
  model: bge-reranker
  top_n: 3
```

Note that the graph path is marked `on_demand`: only multi-hop relational questions trigger graph retrieval; ordinary factual questions should not pay the graph-traversal cost. Routing by question type to different retrieval strategies (intent classification first) is one of the highest-ROI optimizations in hybrid retrieval.

Reranking is the precision stage: a dedicated cross-encoder scores each question-passage pair, compressing the 20–50 coarse-recalled items down to 3–5. Its value is **trading volume for precision**: coarse ranking is cheap, high-volume, rough; precision ranking is expensive, low-volume, accurate. The reranker, like the embedding model, must be tuned to the corpus; the courseware case reports significantly improved relevance after precision ranking, and the content density entering the window directly determines answer quality.

Watch the reranker's own failure modes too: cross-encoders score long passages with decay (oversized chunks get distorted scores) and score table-like content unstably (tables lack the semantic structure of sentences). These two content types need either special handling at the chunking stage (convert tables to structured text before chunking) or rule-based validation appended after reranking (passages involving numbered citations are guaranteed a window slot). The reranker is not a black-box backstop; it has blind spots, and blind spots are patched with rules.

Domain filtering runs last, after reranking and before entering the window: filter once more by department, document type, and sensitivity level. Three filters (pre-retrieval metadata, fusion-time weighting, pre-window domain screening) look redundant, but each has a job—the first handles permissions, the second relevance, the third compliance.

## 9.4 Citation Traceability and Hallucination Prevention

The verdict: **No evidence, no answer—citations are not decoration; they are the joint implementation of the hallucination defense and the compliance floor.**

FinBot's actual output format (courseware figures):

```text
bot › This transaction triggers "Rule X (2026 edition)" [#R-042]
bot › The refund policy is 3 days [#POL-11]
```

Every conclusion clicks back to its source. To get there, the generation side adds three hard constraints, one by one:

1. **Prompt enforcement**: answering is allowed only from the provided materials; when they are insufficient, the model must output "insufficient evidence" and is forbidden from filling the gaps. This passage belongs in the strong-constraint position (end of the system prompt + a restatement right before generation), and you must provide an output template for "insufficient evidence"—if you do not tell the model how to refuse, it will invent its own way of refusing, and often even the refusal is fabricated.

2. **Citation validation**: after the model outputs citation numbers, the program side verifies that each number actually exists in this query's retrieval results—fabricated citation numbers are a common LLM hallucination and must be caught at the code layer. On validation failure, do not silently strip the citation; mark the whole answer "invalid citation" and regenerate, otherwise you get the uglier error of "body text citing a deleted number."
3. **Confidence propagation**: retrieved passages enter context carrying their provenance (document ID, version, time); at generation time citations follow the provenance, and every conclusion in the answer inherits the passage's confidence. Even if an old-version passage gets recalled (a filtering leak), the version number is recognized at the generation layer and handled with a downgrade.

This mechanism is the other side of Chapter 4's context-pollution defense: what retrieval admits into the window is subject to two checks—"external content is data, not instructions" (anti-injection) and "traceable" (anti-hallucination). Only with the pre-window filtering done thoroughly does the generation side have the footing to block unsupported assertions—two layers of backstop, and missing one leaves you unstable.

One security boundary deserves its own entry: **retrieval-base poisoning**. Dirty data in, dirty answers out—and with citations the dirty answers look even more credible—poisoners will even craft documents "easily hit by similarity search." The defense lives on the ingestion side: documents pass through a review gate before entering the base, untrusted sources are not indexed, and for intranet-writable knowledge bases, write permissions are tiered as well.

And **over-privileged recall**: filter by permission/tenant before retrieval (covered above), then after retrieval verify once more at the answer layer that citations fall within the allowed scope—permissions and guardrails must backstop at both the retrieval and generation layers. Test samples for over-privileged recall need dedicated design: take questions like "Client A's account information" and try them directly in Client B's session; keep a standing batch of such samples in the golden set and run them on every release.

The "insufficient evidence" output template must also be fully provided, so the model's refusal is structured and recognizable downstream:

```text
Unable to answer: no valid clause matching this question was found in the current knowledge base.
Scope searched: rule base (2026 edition) top-3; highest relevance 0.41.
Suggestion: escalate to a human for verification, or add the rule number and retry.
```

Refusing with "what was searched and the highest relevance"—this detail pays off most in customer service: when a human agent takes over, they know at a glance whether it is "not in the base" or "retrieval missed it," and the follow-up actions are completely different.

**Anti-pattern: treating retrieval as a search box.** The symptom: "plenty recalled, little answered right"—stuffing top-20 into the window as-is and letting the model dig through the materials itself. That treats the window as a search-engine results page, and every token goes to noise. The right way is this chapter's pipeline: coarse recall for coverage, rerank for precision, and at augmentation only the post-precision 3–5 items enter—**the window holds only what is on the shelf, not the warehouse.**

## 9.5 Driving RAG Iteration with Evaluation

The verdict: **RAG quality is not a feeling; it is four quantifiable metrics—findable, non-fabricated, correctly cited, no over-privilege.**

| Metric | What it measures | Typical measure |
|---|---|---|
| Recall | Whether what should be found is found | Whether golden questions' expected passages land in top-k |
| Faithfulness | Whether unsupported content is fabricated | Whether every answer assertion maps to a retrieved passage |
| Citation accuracy | Whether citations point to the right thing | Whether citation numbers match content |
| Over-privileged recall count | Whether data was fetched across permissions | Recall check on cross-permission questions |

Computing these four metrics requires an RAG golden set. Its construction differs slightly from the general golden set in Chapter 10, adding a layer of "expected passage" annotation:

- Each sample = question + expected-passage ID list + expected citations + permission label.
- Questions must cover four types: positive (standard phrasing), paraphrase (said differently), adversarial (inducing unsupported answers), and over-privilege (probing across permissions).
- Paraphrase samples are the real touchstone of recall—anyone can hit the standard phrasing; if a paraphrase misses, the embedding or chunking handles wording changes poorly.

With a golden set, low recall can also be **attributed**. Three common causes with completely different fixes: paraphrase samples fail → embedding model or chunking problem; exact-identifier samples fail → missing keyword recall; freshness samples fail (old version recalled) → metadata filtering problem. Attribute first, then act—do not reach for a new embedding model right away.

The courseware case figures (teaching case): recall 0.92, faithfulness 0.95, citation accuracy 0.99. How are these numbers used? Not for showing off—for **regression**: every knowledge-base update (new documents ingested, chunking parameters adjusted, embedding model swapped) runs the same golden evaluation set—if a metric drops, block the release and go back to fix the ingestion side. This gate mechanism shares its infrastructure with Chapter 10's Evaluation Engineering: the trio of golden set, scorer, and regression gate is reused as-is in the RAG scenario.

Bad-sample feedback lives in the same loop: production cases answered wrong (unsupported assertions, citation errors, over-privileged recalls) are archived into the golden set and become part of the next regression round. **Every change to the knowledge base passes a regression gate**—that is the watershed between RAG and "spinning up a vector store once for fun."

### 9.5.1 When Not to Use RAG

Honestly, RAG has boundaries too; skip it in four situations:

- **Very little, stable knowledge**: a few passages of settled wording go straight into the system prompt (Chapter 3)—lower maintenance cost.
- **Pure creation / chit-chat**: no factual grounding is needed anyway; retrieval only injects noise.
- **Knowledge-base maintenance cost > the error-correction cost it saves**: when a small team cannot sustain an indexing and review process, hold off.
- **No evaluation set**: you cannot judge good or bad after deploying—flying blind.

A practical conversion for deciding: RAG's fixed cost is mostly knowledge-base operations (ingestion review, freshness sync, evaluation maintenance), and its marginal cost is retrieval and reranking per query. The less and more stable the knowledge, the harder the fixed cost is to amortize; the more and more changeable the knowledge, the thinner it spreads—**RAG's economics are, at their core, shifting correction cost from "manual checking after every answer" to "one-time review at ingestion."** High-volume Q&A makes the shift profitable; low-volume Q&A makes it more expensive.

RAG exists for knowledge that is **private, changeable, and requires traceability**. For small scenarios, go lightweight.

The three postures side by side make the boundary intuitive:

| Posture | Answer basis | Freshness | Traceability | Fits |
|---|---|---|---|---|
| No retrieval | Parametric memory | Frozen | None | Toys |
| Naive vector | Similarity recall | Updatable | Weak | General Q&A |
| Graph-first | Relational retrieval | Updatable | Strong | Production (relation-dense) |

Note that the "graph-first" row presumes a relation-dense scenario; for general Q&A, naive vector plus reranking is already enough—do not add a graph just to "look production-grade."

### 9.5.2 The Convergence of RAG and Memory

Finally, back to an idea planted in Chapter 6: memory is "context at write time" and RAG is "memory at read time"—two uses of the same retrieval base. Memory stores "facts about this person"; the knowledge base stores "facts about the rules." The engineering convergence was already given in Chapter 6: one retrieval call, distinguished by `source_type`, ranked by the same reranker. The difference is governance: knowledge entries carry `doc_id` and `version` and go through versioning and review; memory entries carry `confidence` and `source` and go through TTL and appeals. Do not mix the two governance rulebooks.

After convergence, one ownership line remains: **memory is written by the Agent itself; the knowledge base is written by humans.** This boundary determines that the review processes are entirely different—knowledge ingestion must pass a review gate (the anti-poisoning from Section 9.4), while memory ingestion is constrained only by write policy (Chapter 6). One team let the Agent auto-write its "learned conclusions" into the knowledge base; a few weeks later the base was full of unreviewed model rambling, and retrieval quality degraded visibly. The boundary of write permission is the boundary of quality.

## Chapter Summary

- RAG's three stages: retrieve, augment, generate. The first two operations (chunking, embedding) run offline on the ingestion side and the last two online; the two ends are decoupled.
- Coarse recall for coverage (20–50), rerank for precision (3–5); vector, keyword, and graph recall cover each other's blind spots—it is not either/or.
- Hallucination prevention rests on "no evidence, no answer + citation validation + pre-retrieval permission filtering"; evaluation rests on four metrics: recall, faithfulness, citation accuracy, and over-privileged recalls.
- **One line to remember**: give the model a searchable library instead of relying solely on its memory—but the library itself needs someone managing quality.

## FinBot in Practice

FinBot's retrieval pipeline serves risk-control, customer-facing Q&A. Production figures (**teaching figures**, data from the courseware case, snapshot 2026-11):

| Metric | Value | Note |
|---|---|---|
| Coarse recall | top-8, recall 0.92 | Vector recall from the rule base |
| Rerank | Precision-ranked to top-3 | Enters the window after relevance improves |
| Faithfulness | 0.95 | Unsupported assertions blocked at the generation layer |
| Citation accuracy | 0.99 | Citation numbers verified programmatically |

Pipeline configuration (teaching figures):

```yaml
# finbot/rag.yaml — teaching figures
index:
  chunk_size: 512
  overlap: 64
  embed_model: bge-m3        # mixed Chinese-English corpus
  parent_child: true         # parent-child chunking for clause-type documents
  ingest_gate: review        # ingestion review gate, anti-poisoning
retrieve:
  candidates: 20             # coarse recall for coverage
  top_k: 8                   # vector recall window
  metadata_filter:           # pre-retrieval filter, not post-filtering
    - doc_version: current   # old rule versions not recalled
    - acl: tenant_scope      # permissions inside retrieval conditions
rerank:
  model: bge-reranker
  top_n: 3                   # rerank for precision
generate:
  cite_required: true        # no evidence, no answer
  cite_check: code_level     # citation numbers checked in code
eval:
  gold_set: gold_rag.jsonl
  gates: { recall: 0.90, faithfulness: 0.93, cite_acc: 0.97 }
  regress_block: 0.01        # metric drop over 1% blocks release
```

Before and after: before RAG, there was no reliable number for the error rate on "which rule triggers" questions—errors surfaced only through manual complaints. After RAG plus running evaluation, every answer carries citations and every base change runs regression; the very night a rule revision ships, the recall change shows up on the evaluation set. A side benefit on the operations side: complaint triage went from "flipping through documents to cross-check" to "clicking a citation straight to the source."

One detour worth recording: the initial chunk_size was 1,024, with whole clauses per chunk. The retrieval hit rate looked decent, but answers to "exclusions" questions always missed the critical half-sentence—granularity too coarse, noise diluting the signal. After switching to 512 plus parent-child chunking, recall rose from 0.84 to 0.92, with faithfulness rising in step. **Chunking parameters were the highest-return tuning in this system.**

The second detour was in the reranker. Launching in a hurry, the precision model ran on default configuration, and the table-like clauses in the risk-control corpus scored badly across the board—tables were scored as ordinary sentences, generally low, scrambling the recall ordering for "clause citation" questions. The remedy added a table-structuring step at chunking: tables are converted into "field: value" text lines before chunking, and reranker scores returned to normal. The general lesson in one line: **rerankers have blind spots on structured content; handle them before ingestion, not after reranking.**

## Further Reading

- The read-time context paradigm and where RAG's assembly fits: Chapter 4, "Pillar One: Context Engineering"
- Details of memory and the retrieval base converging: Chapter 6, "Pillar Three: Memory Engineering"
- GraphRAG's graph structure and multi-hop reasoning: Chapter 8, "Orchestration: Graph Engineering"
- The trio of golden set, scorer, and regression gate: Chapter 10, "Guardrails: Evaluation Engineering"
- Vector store selection and pipeline-grade hybrid retrieval: Chapter 17, "Protocols and Retrieval Infrastructure"
