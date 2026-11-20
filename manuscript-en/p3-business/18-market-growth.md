<!-- translated from manuscript/p3-business/18-市场增长.md on 2026-11-20 -->
# Chapter 18 Market Growth

> **Chapter overview**: Marketing teams do not lack ideas; they lack a pipeline that turns ideas into shippable assets. After this chapter, you should be able to draw the line "canon → generate → adapt → gate → ship → feed back" and say where the guardrail sits in each segment and what metric to watch.
> **Original lecture**: Part 2-13 (Marketing / Growth Agent)
> **Core takeaway**: **A marketing Agent's value is not writing more; it is moving the compliance gate upstream to the generation layer — scaled creativity presupposes controllable compliance.**

## 18.1 Scenario Map

First, the verdict: **The marketing team's bottleneck is not the supply of ideas; it is the serialization of the "idea — compliance — distribution" chain.**

A typical day: on Double 11, 30 investor-education posts are due the same day, written separately per channel; writing runs past midnight, and 3 of them get taken down by the regulator for "exaggerating returns"; budgets are split by gut feel, and by the time the report lands the money is already burned. Three symptoms — capacity depends on headcount, compliance depends on the naked eye, retrospectives come after the fact — point to one root cause: **creation, compliance, and distribution are three disconnected stages, and none of them knows what upstream did.**

Translate the three symptoms into engineering language and you get the marketing Agent's three capability blocks and two gaps:

| Capability block | Input | Output | Guardrail focus | Cost of failure |
|---|---|---|---|---|
| Content generation | Topics, brand canon, channels | Multi-version copy / investor-education material | Return claims, disclaimer wording | Takedown, fines |
| Audience insight | Audience segmentation, past campaign performance | Segment portraits and targeted copy | Personal-information boundary | Data-compliance incident |
| Distribution & A/B | Variants, channels, budget | Split results and conversion data | Consistent attribution rules | Wasted budget, wrong conclusions |
| Campaign automation | Schedules, trigger conditions | Execution and recovery | Frequency capping, rollback | Degraded user experience |

The first two blocks are "production"; the last two are "distribution and recovery". **Compliance belongs to none of the blocks; it cuts across all four** — this is the biggest difference between a marketing Agent and other departments' Agents: every one of its outputs faces customers directly, and customer-facing content in finance is explicitly constrained.

![Figure 18-1 Content production pipeline](../../figures-en/fig-18-1.svg)

### 18.1.1 Three Postures and How to Choose

There are three tiers for the same job; which tier you pick depends on two variables: regulatory intensity and capacity pressure.

| Posture | Form | Compliance | Scale | Fit |
|---|---|---|---|---|
| Low | Template generation | Human review of every item | Low | Small teams, low-frequency notices |
| Mid | Assisted generation + human review | Semi-automatic | Mid | Growth stage, fixed channels |
| High | Multi-Agent closed loop + compliance gate | Automatic gate + human review for major items | High | Production, multi-channel high-frequency |

Finance usually jumps straight to mid or high, and the reason is not technical; it is **audit-trail requirements**: in the low posture, "which copy, reviewed by whom, under which canon" lives in chat logs, and once something goes wrong there is no way to reconstruct it.

### 18.1.2 When Not to Deploy

The judgment in this section matters more than the last one's. In the following four situations, an Agent is negative return:

- One or two ad-hoc notices a week — a template plus one person is enough; pipeline maintenance costs more than it returns.
- Pure internal brainstorming, no external output — there are no compliance constraints, so the whole gate structure is unnecessary.
- No historical campaign data and no eval set — you cannot tell whether generation is good, only gut feel, which is worse than a human writer.
- The regulatory canon itself is still changing and not finalized — ⚠ forcing automation amplifies uncertainty into batch incidents; stay at "assisted generation + item-by-item human review" for now.

## 18.2 Workflow Design (I): The Content Production Line

First, the verdict: **Content production is a five-segment pipeline; each segment's output is the next segment's only input, and no segment may be bypassed.**

The five segments: canon loading → batch generation → per-channel adaptation → compliance gate → distribution and feedback. As Figure 18-1 shows, canon constraints are injected from the top into all four segments, not fed only to the first.

### 18.2.1 Segment 1: Canon Loading

Brand tone cannot be a reminder buried in a prompt. **Reminders drift; assets do not.** The practice: make the canon a file that goes into the version library and inject it as a fixed prefix into the context before every generation:

```
# machine-readable part of brand-book.md
brand_voice = load("brand-book.md")
tone = "专业、克制、可信"          # finance register
forbidden = ["稳赚", "保本", "无风险"]   # banned words; refuse outright
```

The three fields each have a job: `tone` constrains style, `forbidden` is a hard block (a hit means it never ships), and a third is still missing — **must-include items**, the risk disclosures and disclaimer wording every content type must contain. The first two fields govern "what you may not say"; the third governs "what you must say". Without it, copy can pass compliance yet under-disclose — also a problem.

Why does the canon live in the generation layer rather than the review layer? Because **review can only delete, not add**. Asking a reviewer to bolt a risk disclosure onto copy that was already written askew is asking them to rewrite it; write the constraint into the generation-time context, and the model never heads that way in the first place. That is the engineering meaning of this chapter's core takeaway: the earlier the gate, the less rework.

### 18.2.2 Segment 2: Batch Generation

Generating 6 variants in one run (`--variants 6`) is not "write several and hope one lands"; it gives the next segment — per-channel adaptation and A/B — room to choose.

The key discipline of batch generation is that **variant dimensions must be declared explicitly**, otherwise the 6 outputs become six synonymous rewrites of one piece. Three common dimensions:

| Dimension | Values | Purpose |
|---|---|---|
| Angle | return education / risk disclosure / scenario story | Cover different psychological drivers |
| Length | short (≤ 60 chars) / medium (60–150 chars) / long (> 150 chars) | Match different channel capacities |
| Evidence strength | no data / cite regulatory guidance / cite product terms | Sets credibility and compliance risk |

The direct benefit of declaring dimensions is attributability: once A/B returns a result, you can answer "was it the angle or the length that won", not "this version is just better".

### 18.2.3 Segment 3: Per-Channel Adaptation

One piece of content goes to four channels; there are only three adaptation strategies, and picking the wrong one wastes budget:

| Strategy | Practice | Fit | Cost |
|---|---|---|---|
| Generate N variants in one pass | One version per channel, none referencing the others | Channels differ greatly (short video vs SMS) | High token cost; canon drifts easily |
| One draft, many adaptations | Generate one master draft to set the tone, then compress per channel | Channels similar, strict single canon required | Long-channel material runs thin |
| Template filling | Fixed skeleton + variable slots | High-frequency, ultra-stable notices | Almost zero creative room |

For finance, "one draft, many adaptations" is the recommended default: **set the tone first, then adapt**. With parallel multi-version generation, six channels produce six different risk wordings and compliance review volume doubles; with one draft, many adaptations there is only one master, the gate judges the master once, and adaptations need only a consistency comparison.

Channel structure constraints cannot live in the model's memory; write them into configuration. Four common channels as an example:

| Channel | Structural constraint | Pass criterion | Common pitfall |
|---|---|---|---|
| WeChat official-account article | Title + body + risk-disclosure block | Disclosure inside the body, font size no smaller than the body | Disclosure tucked into a collapsed section |
| SMS | Single segment, includes opt-out instructions | Length within the carrier's segmentation limit | Link gets truncated |
| App push | One main line + one sub line | No return figures in the main line | Using return figures as the hook |
| Short-video script | 3–5 spoken lines + visual notes | Spoken script matches subtitles | Subtitles drop the risk disclosure |

⚠ Each channel's character limits and eligibility requirements follow that channel's current specification; this chapter gives no concrete numbers — hard-code a number and it will be wrong three months later.

### 18.2.4 Segment 4: The Compliance Gate

A gate is not "asking the model once more whether it looks fine"; it is three classes of decidable checks:

```yaml
# campaign.yaml — decision structure of the compliance gate
gate: COMP
checks:
  - id: return_claim          # return claims: no promises, no implied principal protection
    type: blocklist
    deny: ["稳赚", "保本", "无风险"]     # "历史业绩" (historical performance) stays off the literal list: the mandatory disclaimer sentence would be a false hit
    semantic_deny:                        # historical-performance claims use combined judgment: block only when co-occurring with return-promise wording
      terms: ["历史业绩"]
      co_occur_with: ["稳赚", "保本", "承诺收益", "预期收益"]
    action: BLOCK
  - id: disclaimer            # disclaimer wording: missing must-include items means no pass
    type: require
    must_include: ["风险提示语", "适当性说明"]
    action: REWRITE
  - id: consistency           # canon consistency: the subject's wording must match before and after adaptation
    type: diff_compare
    baseline: master_version
    action: REWRITE
```

Three check classes map to three actions: `BLOCK` removes it outright, `REWRITE` sends it back for a rewrite, and passing yields `PASS`. The point of this three-way design: **blocking must be tiered; one-size-fits-all fails**. Judge "missing disclaimer" and "promising principal protection" as the same outcome, and the former collapses capacity while the latter waves a real red line through.

The companion discipline is "content that has not passed the gate never ships". It sounds obvious, but it is the precondition for the gate to work at all — if the gate can be "pass this time, fix it next time", it is not a gate; it is a suggestion.

### 18.2.5 Segment 5: Distribution and Feedback

The distribution segment does two things: route PASS variants by channel; collect conversion data keyed by variant ID. **The variant ID is the join key of the whole chain** — without it, you cannot answer "which copy drove which conversion".

**Anti-pattern 1: compliance last.** The team lets the Agent generate freely and a human eyeballs compliance on a final screen. The result: 8 of every 30 items need edits, edits can only delete sentences, deletions break the flow, so they rewrite. Rework on this chain runs more than three times the upstream-gated approach, and no human reviewing 30 items escapes misses.

**Anti-pattern 2: multi-Agent, each writing its own way.** Strategy Agent, creative Agent, distribution Agent each carry their own prompt and their own voice. The result: ten accounts, ten voices; complaints reaching the brand team outnumber conversions. There is only one fix: **all generative Agents share the same canon-loading segment** — make it a shared context module, not a copy pasted into every prompt.

## 18.3 Workflow Design (II): Distribution A/B and Attribution

First, the verdict: **An A/B that never feeds back is money thrown away.**

One experiment has exactly five design elements; miss one and the conclusion is unusable:

| Element | Requirement | Common mistake |
|---|---|---|
| Split unit | User / device / channel, uniform across the experiment | Switching units midway; overlapping samples |
| Sample size | Estimate first, then run — not watch while running | Declaring a winner after two days |
| Primary metric | Exactly one, fixed in advance | Picking a flattering one after results are in |
| Guardrail metrics | Compliance rate, complaint rate, unsubscribe rate | Watching conversion only, never complaints |
| Stop condition | Stop at sample size or guardrail trigger | Running indefinitely; budget out of control |

The guardrail-metrics row is the easiest to drop and the most dangerous. **An experiment where the primary metric rises and the complaint rate rises too is a failed experiment** — in financial marketing the complaint rate carries regulatory meaning; you do not trade it for conversion.

When the Agent generates variants, it must preserve **single-factor differences**. With the 2 control groups and 4 treatment groups of one experiment, if every variant changes angle and length at the same time, then once a winner emerges you do not know which factor to keep. The variant matrix should look like this:

| Variant | Angle | Length | Evidence | Difference vs other groups |
|---|---|---|---|---|
| A (control) | risk disclosure | medium | cite regulatory guidance | baseline |
| B | scenario story | medium | cite regulatory guidance | angle only |
| C | risk disclosure | short | cite regulatory guidance | length only |
| D | risk disclosure | medium | cite product terms | evidence only |

Attribution has three traps that must be defended against:

1. **Channel contamination.** The same person sees A in the official-account article and B in push; whose conversion is it? Fix: split by user ID rather than channel, and record the exposure sequence.
2. **Inconsistent time windows.** Group A runs 7 days, group B runs 3 days, and B catches payday; the conclusion will inevitably favor B. Fix: a uniform observation window plus contemporaneous control.
3. **Survivorship bias.** Counting only the "exposed and clicked" crowd deletes the uninterested from the denominator. Fix: fix the denominator at the split population, not the exposed population.

Statistical significance, noise, and confidence intervals belong to the general methods of online evaluation; see Chapter 14 "Online Evaluation", Section 14.5 — not repeated here.

Feedback has two destinations, opposite directions, same value:

- **Winners go into the asset library**: as positive-example corpus, the retrieval source for the next generation round (this is how a RAG library is fed and grown).
- **Losers go into the counter-example library**: as supplementary samples for gate rules — especially the ones that "weren't blocked but performed badly"; they are often the harbinger of a new red line.

## 18.4 Workflow Design (III): Audience Insight

First, the verdict: **Insight is a retrieval problem, not a generation problem.**

Ask the model to "guess which audience segment converts best" and you get common sense from its training data, not your business facts. The right approach is retrieve-then-write, three steps:

1. **Retrieve**: pull records relevant to the topic from the historical campaign library, the segment-performance library, and the asset vector store.
2. **Augment**: splice those records into the audience-portrait context — not conclusions; raw records and time windows.
3. **Generate**: write segmented copy from the assembled context, every claim carrying its source.

The tool surface needs exactly three tools, all read-only:

| Tool | Type | Description | Limit |
|---|---|---|---|
| `search_campaigns` | read-only | Search historical campaigns and performance data | 50 records per call |
| `query_segment` | read-only | Query segment size and portrait by tag (aggregate values) | Aggregate granularity no finer than 100 people |
| `search_assets` | read-only | Search the historical asset library (incl. compliance verdicts) | top-k 20 |

The constraint "aggregate granularity no finer than 100 people" is a guardrail, not a performance choice: once a segment tag gets fine enough to reach individuals, "insight" becomes "personal-information processing". ⚠ The specific tag definitions, permissible drill-down depth, and authorization scope are judgments to be confirmed and must defer to the data-compliance review's conclusions; this chapter gives no universal answer.

Draw the division of labor with Chapter 21 clearly: **how to fetch data is the data-analysis department's job (NL2SQL); how to use data is marketing's job (insight)**. The marketing Agent should not connect to the warehouse and write SQL itself; it should call the query interfaces the data department exposes — blur this boundary once and the permission model leaks.

**Anti-pattern 3: answering business questions from training memory.** "Which segment converted best last quarter?" The model gives a plausible answer, and the answer comes from industry reports it has read, not from your own data. The danger of such answers is that **they cannot be falsified**: no source, no time window, no sample size; the business side takes it and uses it, and when it is wrong nobody can trace why. The fix is a hard constraint — **no retrieval results, no conclusions**; better to say outright "no supporting historical data found".

## 18.5 Guardrails: The Gate Must Sit Upstream

First, the verdict: **Financial marketing's red lines are legal questions, not taste questions — so guardrails must sit in the generation layer.**

Three explicit requirements (written onto customer-facing content, non-negotiable):

- Do not exaggerate returns, do not imply principal protection, do not promise the future from historical performance.
- All customer-facing content must retain versions, verdicts, and responsible parties, auditable.
- Major canon changes must go through human approval, with traceable versions.

One judgment to be confirmed: ⚠ whether AI-generated marketing content needs prominent labeling, at what granularity, and who is responsible — industry practice is not yet uniform; settle it with legal and the regulator first. Until then, the sensible default is that "traceable + replayable" already meets the minimum bar, but do not actively claim compliance.

Guardrails land in three layers, cheapest earliest:

| Layer | Means | Intercepts | If it leaks |
|---|---|---|---|
| Generation layer | Canon context + banned words + must-include items | Violations never get generated | Everything downstream patched by hand |
| Gate layer | Three check classes + three actions | Violations never ship | Violations go straight live |
| Approval layer | Human final review and sign-off for major items | Canon changes, new channels, new categories | No one answers to the regulator |

Remember the three layers' division of labor this way: **the generation layer owns "don't write it askew", the gate layer owns "it shall not ship", the approval layer owns "who is accountable".**

Daily batches run "Agent generation + automatic gate"; major campaigns run "Agent draft + human final sign-off". The two paths must be configured separately, because their failure costs differ: a routine investor-education post taken down costs time; a compliance incident at a major campaign is a license-level matter.

**Anti-pattern 4: fully automatic launch with no human owner.** This is the one this chapter most warns against. An Agent can carry capacity; it cannot carry a signature — when the regulator asks "who approved this copy", the answer cannot be "the model".

## 18.6 Metrics: Four Numbers and One Gate

First, the verdict: **The compliance rate is a one-vote-veto item; it must never be averaged into ROI.**

| Metric | Definition | Gate | Purpose |
|---|---|---|---|
| Content compliance rate | Gate PASS count / total submissions | ≥ 0.98 | Primary metric of generation quality |
| Distribution ROI | Attributed conversion revenue / distribution cost | Baseline per channel | Basis for budget allocation |
| Conversion lift | Treatment vs control, primary-metric difference | Significantly positive | Judges variant value |
| Regulatory fine count | Takedowns / penalties within the period | = 0 | Reverse red-line indicator |

Three things on this table need explaining.

First, **the compliance rate measures "passes on the first try"**, not "passes after edits". Copy that takes three rounds costs triple the human effort, and every round of edits can introduce new problems. When the first-pass rate falls below 0.9, the problem is almost always in the canon-loading segment, not the model.

Second, **conversion lift must come with a control group**. A "+27%" without control is a time trend, not causality.

Third, **the fine count is a reverse indicator, usable only to falsify**. Zero does not mean compliance is good; it means nothing was caught. So it can only be read alongside the compliance rate, never alone as evidence that "we are doing fine".

How metrics enter the regression gate is covered in Chapter 10 "Guardrails: Evaluation Engineering": every canon change, model swap, or prompt tweak reruns the golden set; if the compliance rate drops below threshold, no release.

## Chapter Summary

- A marketing Agent is three capability blocks plus one gate: generation and insight carry capacity, distribution and feedback carry convergence, and the compliance gate cuts across all of them.
- The canon must be an asset in the version library (tone / forbidden / must-include items), not a reminder inside a prompt — review can only delete, not add.
- An A/B that never feeds back is money thrown away; variants must be single-factor, and guardrail metrics (compliance rate, complaint rate) matter as much as the primary metric.
- **One sentence to remember**: scale the creativity, control the compliance — gate first, then dare to open the throttle.

## FinBot in Practice

Marketing does not need to rebuild a system; what it borrows is FinBot's four foundation blocks: canon documentation engineering swaps `AGENTS.md` for `brand-book.md`, the tool surface swaps in three read-only retrievals — campaign library / customer segments / creative assets, the evidence ID swaps for variant ID + master ID, and the audit trail and tracing take zero changes.

To land it, first derive a `campaign.yaml` from FinBot's harness configuration:

```yaml
# campaign.yaml — derived from finbot/harness.yaml
loop:
  max_steps: 6              # five pipeline segments + one rewrite retry
  max_tool_calls: 4         # 1 canon read + 3 retrievals
  exit:
    - task_done: "all_variants_passed_gate"
    - need_human: "campaign.tier == 'major'"
gate:
  master_version: required  # one draft, many adaptations: the master passes the gate first
  on_block: drop            # out outright; no retry queue
  on_rewrite:
    max_retry: 2            # at most 2 rewrite rounds
audit:
  keep: [variant_id, master_id, gate_result, reviewer]
```

Marketing's differences condense into one configuration card:

| Config-card element | Marketing's value |
|---|---|
| Workflow difference unique to it | Brand-canon loading: `brand-book.md` goes into the version library and is injected as a fixed prefix into the four segments before generation — here the canon is both guardrail and source material for generation, and revisions go through the same review lane as the gate |
| Key guardrail parameters | The "historical performance" combined judgment (18.2.4): BLOCK only when it co-occurs with "guaranteed earnings / principal protection / promised returns / expected returns" — the mandatory "historical performance does not represent future returns" must not be caught by a literal hit |
| Metric caliber | Conversion lift is deduplicated by exposure: the same user reached through multiple channels counts once, and the denominator is fixed at the deduplicated split population (18.3) |

A sample production-line output: compliance rate 0.98, ROI 3.2x, conversion +27% (sample output, not production-measured, snapshot 2026-11) — read conversion under the deduplicated caliber; the first two weeks go to calibrating the denominator, not celebrating.

Marketing should write one discipline into policy: **every brand-book revision gets a three-day staged rollout under the new canon before full release** (pedagogical caliber). Revision week is the window where the first-pass rate is most fragile — must-include phrasing newly required by the canon can collide with literal hits from the banned-word list, and this kind of drift shows no direction within a single day; during the staged rollout, a BLOCK-rate spike sends you first to the canon-loading segment, a sudden drop sends you first to a widened banned-word list.

## Further Reading

- How to design tool-surface granularity and permission tiers: Chapter 5 "Pillar Two: Tool Engineering"
- The full mechanism of compliance, audit trail, and human fallback: Chapter 15 "Security, Compliance, and Human-in-the-Loop"
- Chunking, reranking, and citation traceability for retrieval augmentation: Chapter 9 "Knowledge: Retrieval-Augmented Generation (RAG)"
- Noise handling and significance judgment for A/B: Chapter 14 "Online Evaluation"
- The data-fetching and definition management behind insight: Chapter 21 "Data Analysis"
