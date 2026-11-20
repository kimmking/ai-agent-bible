<!-- translated from manuscript/p6-multimodal/39-选型成本与金融合规.md on 2026-11-20 -->

# Chapter 39: Selection, Cost, and Financial Compliance

> **Chapter guide**: After this chapter, you should be able to run generative-model selection in the correct order — "license → data → cost → quality" — read the revenue and MAU thresholds inside license terms without being misled by the phrase "open source means free", and take a 10-item compliance table to legal for item-by-item sign-off — 4 items confirmed, 6 to be confirmed, with the latter never posing as conclusions.
> **Source lectures**: Part 5-10 Model and Ecosystem Selection / Part 5-12 Financial-Scenario Deployment and Compliance
> **Core takeaway**: **License first, then data, then cost, and only last, image quality; draw the red lines before talking efficiency — if any of the first three steps fails, step four is not even worth looking at.**

## 39.1 Model and Ecosystem Selection

The claim: **most teams select in the wrong order — they compare image quality first, then speed, and only at the end discover the license does not allow their use case.** The order should be reversed.

### 39.1.1 Why the Order Cannot Be Reversed

Image quality can be patched later with retouching; speed can be bought with more GPUs. Only the license and the data boundary have no workaround: if the license says no, it means no, and once data crosses the border there is no getting it back. Selection failures for generated materials almost always happen where the first two steps were skipped — the team picks a model on image quality, produces a batch of materials, and during the pre-launch compliance check discovers the license threshold is not met; everything has to be redone.

The complete four-step order and its decision questions:

| Step | Decision question | Consequence of failing |
|---|---|---|
| ① License | Can it be used commercially? Are there revenue / MAU thresholds? Can it be redistributed? | Veto, no workaround |
| ② Data | Can prompts and assets leave the intranet? What standard governs the cross-border determination? | Risk of client asset leakage |
| ③ Cost | Can the unit cost be sustained? Self-hosted compute or pay-per-use? | Capacity is not sustainable |
| ④ Quality | Is prompt adherence, text rendering, hands, long-shot consistency good enough? | More manual retouching |

If any of the first three steps fails, do not even look at step four. The economics behind this order appeared once already in Chapter 12's cost structure (making hidden costs explicit); this is its selection-time edition: **license and data are constraints (feasibility), cost is a trade-off, and quality is the objective — the order of handling constraints, trade-offs, and objectives cannot be inverted.**

One anti-pattern deserves to be named: **selecting by leaderboard.** The team reads a comparison review ("so-and-so ranks first in image quality") and decides on the spot. Three layers of problems: the benchmark's scoring standard has nothing to do with your use case (it measures general aesthetics; you need text rendering and brand colors); the review carries no license information (the model ranked first in image quality may be exactly the one you cannot use commercially); and without a snapshot date the review cannot be re-verified (six months later no one can say "which two versions were compared back then"). Image-quality conclusions always belong to step four — no leaderboard can substitute for the license and data decisions of the first two steps.

On the time axis, this order is also an arrangement **from stable to volatile**: license terms change quarterly, cost structure monthly, quality baselines with model versions. Make the most stable decisions first and leave the volatile ones to the end — the probability of rework is smallest that way.

### 39.1.2 Four License Classes: Do Not Summarize Them as "Community License"

| Class | Typical terms | Commercial use | What to verify |
|---|---|---|---|
| Apache-2.0 / MIT | Permissive: commercial use, modification, redistribution allowed | Yes | Patent clauses, attribution requirements |
| Community license (revenue threshold) | Commercial license required above revenue / MAU thresholds | Conditional | Threshold numbers + trigger determination |
| Research / non-commercial | Research use only | No | Whether derivative models are covered |
| Closed-source API | Terms of service, not a license | Per the terms | Data retention / cross-border transfer / training use |

The red line in one sentence: **"Community license" carries zero information for commercial use.** Write out the thresholds (revenue / MAU), territorial restrictions, and whether redistribution is allowed, and mark each item with a snapshot date.

The verification points for the four classes, expanded one by one. **Permissive licenses (Apache-2.0 / MIT)** are not "nothing to check": patent-retaliation clauses, attribution requirements, and whether the output must declare its use of the model are all obligations that belong in internal standards. **Community licenses** require three checks: the threshold numbers (how much revenue, how many MAU), the determination standard (by group or by entity, by region or globally), and the action after crossing the threshold (prohibited, or licensed retroactively).

**Research / non-commercial licenses** require checking the definition of "derivative model" — many teams wrongly assume "we only fine-tune, we don't redistribute the model" keeps them safe, while a LoRA may well be deemed a derivative, and the authorization chain breaks exactly there (the third of the four questions in Section 39.2). **Closed-source APIs** have no license, only terms, and the verification focus shifts from "rights" to "data": how long it is retained, where it is stored, and whether your assets will enter the vendor's training set — these three decide whether it can enter any workflow involving client assets.

In the checklist for the four classes, the second and fourth are the easiest to misjudge: for a community license, the threshold determination looks at your company's revenue basis (group or subsidiary? by region or globally?), and for a closed-source API you read the terms rather than a license — data retention, cross-border transfer, and whether data is used for training; these three decide whether it can enter an intranet workflow.

### 39.1.3 Open Weights vs Closed-Source API

| Dimension | Open weights (self-hosted) | Closed-source API |
|---|---|---|
| Controllability | High: workflows can be modified / intranet-capable | Low: parameter tuning only |
| Compliance / data | Assets never leave the intranet | Involves cross-border data transfer (see 39.3) |
| Unit cost | GPU-hours + operations + labor | Billed per image / per second |
| Quality ceiling | Depends on the chosen model and tuning | Usually steadier, updates faster |
| Operations | Must manage model repository / nodes / drivers | Almost zero |
| Best for | Compliance requirements / large batches / intranet | Pilots / small batches / fast validation |

This table has no winner; it is a function of the scenario. For financial scenarios the default answer is the first column — "assets never leave the intranet" is a hard requirement in the deployment red lines of 39.3; the closed-source API's place is pilots and small-batch validation, and once materials enter the archival and launch pipeline, you must return to the self-hosted standard.

Between the two routes there is an intermediate pattern worth spelling out: **API pilot first, then self-hosted weights**. During the pilot, use the API to quickly validate "whether this class of materials is worth producing at all", and stand up the templates, the prompt set, and the gate standards first; once validation passes, switch to self-hosted weights — templates and the prompt set carry over as-is, and only the sampling parameters need retuning for the new model. The trap on this route is "forgetting to switch after a successful pilot" — the API's compliance cost (cross-border determination, terms re-review) keeps accumulating with usage: acceptable at pilot volume, unacceptable at production volume. The switch must be written into the roadmap, not left to feel.

One more reminder on cost-side discipline: the "free" of open weights only waives the weights themselves — GPU-hours, operations, and labor are all paid by you; beyond the "pay-per-use" of a closed-source API there are hidden costs (retries, failed samples, compliance-review hours). Chapter 36's per-image cost formula (seconds/image × GPU-hour price × retry factor) and this chapter's unit-cost comparison must use the same accounting standard before any conclusion can be drawn.

### 39.1.4 Four Quality Dimensions and Four-Scenario Decisions

"Does it look good" must be split into measurable items (connecting to Chapter 38's three metric layers): prompt adherence (multi-subject, spatial relations, negation and quantifiers — the biggest driver of the usable rate; test with a fixed prompt set), text rendering (mandatory for posters and data cards; latent-space compression damages it easily; verify with OCR), human bodies and hands (the hard failure of people-focused materials; automatic detection plus two-person review), and long-shot consistency (video-only, an order of magnitude harder than images).

The four dimensions carry different weights in your scenario; rank them by the business when selecting. For data cards and posters, text rendering weighs the most — a model that cannot even pass OCR never enters the whitelist, however good its image quality. For people-focused materials, bodies and hands weigh the most — face and hands are the two places viewers look first. For video, long-shot consistency weighs the most. **"Is quality good enough" must always start with "which dimension of quality is a hard constraint for this scenario"**, then measure all four dimensions on candidate models with a fixed prompt set — not by reading general benchmarks.

The decision table for four typical scenarios:

| Scenario | First choice | Rationale | Avoid |
|---|---|---|---|
| Intranet / data-sensitive | Self-hosted open weights | Assets stay inside, auditable | Public free tiers |
| External commercial launch | Open weights with clear licensing + two-person review | Complete authorization chain, auditable | Research / non-commercial weights |
| High-fidelity key visuals | High-quality base + retouch / upscale | Image quality first, human intervention allowed | Purely distilled 4-step models |
| Large-batch drafts / screening | Distilled models + queues | Cost first, screen then refine | Running the full-size model image by image |

![Figure 39-1 The selection decision funnel: license → data → cost → quality](../../figures-en/fig-39-1.svg)

### 39.1.5 The baseline Table: Write Every Number in Exactly One Place

Selection conclusions for generative models have the shortest half-life — a new model generation every six months, licenses changed on a whim. The countermeasure is the book-wide discipline in its final, selection-time form: **all expiring numbers go into one baseline table, and the body text only references, never restates.**

```text
# baseline/models.md — one entry per line; every line must carry: version / date / source / license threshold
Wan 2.2 A14B         | 27B total / 14B active | Apache-2.0; latest open weights in the Wan family (2.5 is API-only) | snapshot 2026-11-11
HunyuanVideo 1.5     | 8.3B | FP8 + offload ≈14GB; not licensed for EU/UK/Korea ⚠ | snapshot 2026-11-11 · re-verified 2026-11-20
LTX-2 / LTX-2.5      | LTX-2.5 has replaced 2/2.3 (native audio) | Revenue-threshold license | snapshot 2026-11-11 · re-verified 2026-11-20
FLUX family          | FLUX.2 Dev non-commercial / Klein Apache-2.0 / Pro·Flex API-only | snapshot 2026-11-11 · re-verified 2026-11-20
SD3 / SD3.5          | MMDiT + rectified flow | Community license: annual revenue <$1M — free commercial use, registration required | snapshot 2026-11-11 · re-verified 2026-11-20
```

Three maintenance rules: **the body text only says "see the table"** — scattering numbers across the body means hardcoding the same expiring knowledge in multiple places; **licenses get their own table** — when the terms for the same model change, the commercial-use boundary changes with them, and they must be re-verifiable in isolation; **version numbers are the precondition for any conclusion** — writing only "Wan", "Hunyuan", or "FLUX" is forbidden. Re-verify the license terms in the baseline table quarterly; that matters more than "selecting right once".

## 39.2 License Red Lines: One Line at a Time

The claim: **the discipline for reading license terms is "one clause per line, never summarize"** — summaries lose trigger conditions, and trigger conditions are everything in commercial-use compliance.

Read any generative-model license against four questions, clause by clause:

| Question | Clause to look for | Common mistake |
|---|---|---|
| Commercial-use threshold | Revenue / MAU thresholds, plus the judging entity and standard | Reading only the three words "commercial use allowed" without asking who triggers the threshold |
| Territorial restrictions | Any regions or fields where distribution is prohibited | Ignoring "prohibited in specific industries" clauses |
| Redistribution | Whether derivative models and fine-tuned weights can be redistributed | Broken authorization chain when a LoRA is deemed a derivative model |
| Attribution obligations | Attribution, watermark, and disclosure requirements | Forgetting obligations like "generated content must be labeled" |

Beyond the four questions there is one rule of thumb: **licenses look at your company, not your project.** Revenue thresholds are usually judged per legal entity — one department being internally compliant does not mean the whole group is; likewise, MAU thresholds are counted across the product as a whole — low traffic in one sub-product does not mean the threshold is never triggered. This matters especially in financial groups — many business lines, complicated accounting standards — so license reviews must involve legal, not be self-checked and self-cleared by the engineering team.

Turn the four questions into a reusable registration format; fill in one row per model evaluated:

```yaml
# license_review/sdxl_1.0.yaml — one license file per model
model: sdxl_1.0
license_type: open-source license (CreativeML Open RAIL++-M)   # re-verified 2026-11-20: free commercial use allowed, no revenue / MAU thresholds
thresholds:
  revenue: not applicable                      # revenue thresholds belong to SD3 / SD3.5's community license — do not misattribute
  mau: not applicable
  judging_scope: consolidated group basis        # to be confirmed with legal
redistribution: generated content may be used commercially; before publishing a LoRA as a derivative, re-verify the authorization chain under the base model's terms
territory: no territorial restrictions (snapshot 2026-11-11)
obligations: [label generated content, usage statement]
snapshot: "2026-11-11"
review: "verified 2026-11-20: no thresholds; SD3/3.5's $1M threshold registered in a separate file"
reviewer: pending legal sign-off
```

"If unsure, write 'needs verification'" is the first discipline of this file: the most dangerous state of a license review is not failing to find the answer, but writing "assumed terms" into the registry as "confirmed terms", after which every downstream decision rests on an unverified assumption.

Connection to Chapter 38: license status is one of the admission conditions for a model to enter the whitelist (Section 38.3.2). The license fields in the baseline table are maintained in sync with the whitelist; a license-status change is treated as a model change and goes through the same change-review process.

One more word on redistribution, because it ties directly into Chapter 37's asset system. The most common redistribution scenario in the generative ecosystem is handing fine-tuned artifacts (LoRAs, merged weights) to external partners or publishing them to the community — at that point you must judge not only your own license but also **the base license's constraints on derivatives**: if the base forbids redistributing derivatives, your LoRA cannot be published; if the base requires derivatives to carry the same class of terms, your LoRA inherits the same commercial-use thresholds. The license field in the asset registry (Section 37.2.5) should record two conclusions — the base license's and the derivative's; missing either means the authorization chain is incomplete, and external release is prohibited.

## 39.3 Financial-Scenario Compliance: A 10-Item Table

The claim: **once generated materials cross a line, the cost far exceeds the labor saved.** This section provides a 10-item table, each item marked with "my understanding / basis / status" — 4 items confirmed, 6 to be confirmed. This is the classroom deliverable put into practice as-is: **send the table first and have the business side and legal sign off item by item — the engineering team does not draw conclusions on legal's behalf.**

### 39.3.1 Tier the Scenarios First: What Can Be Used and What Must Never Be Touched

| Tier | Scenarios | Risk standard |
|---|---|---|
| Allowed | Internal sketches / mood images, layout references / composition drafts, non-launch materials | Low risk; labeling still recommended |
| High risk | Product promotion / yield claims, character endorsement / photoreal person likenesses, real institution identifiers / branch offices | Two-person review + sign-off |
| Prohibited | Unauthorized portraits of real people, deepfakes, running client assets on public free tiers | Do not generate, do not share externally |

Tiering works better than memorizing statutes item by item: internal sketches carry almost no risk, while every step of externally launched materials needs an audit trail. To judge which tier a material falls into, look at two dimensions — **who sees it** (internal archive or external launch) and **what is in the frame** (people, institution identifiers, yield claims, or none of these).

The two dimensions cross into four combinations, risk from low to high: internal + no sensitive elements (almost no risk; labeling still recommended); internal + sensitive elements present (caution; handle as high risk); external + no sensitive elements (standard gates + dual labeling); external + sensitive elements present (two-person review + compliance sign-off, not a single item skipped). The point of tiering is to turn "checking item by item" into "running the process by combination" — each tier maps to a fixed action sequence, so reviewers do not re-judge risk; they only confirm which tier the material falls into.

### 39.3.2 The Compliance Table (10 Items)

| # | Item | My understanding | Basis | Status |
|---|---|---|---|---|
| 1 | Generated-content labeling | External materials are always dual-labeled: explicit (corner mark / watermark) + implicit (metadata / digital watermark); deletion or tampering prohibited | Measures on Labeling AI-Generated Synthetic Content (effective 2025-09-01) + the accompanying mandatory national standard | ⚠ to be confirmed: whether internal non-public materials also require explicit labeling |
| 2 | Service filing | Filing is required only when offering generative AI services to the domestic public; purely internal use generally does not trigger it | Interim Measures for the Management of Generative AI Services | ⚠ to be confirmed: whether opening up to outsourcing vendors / partners counts as external |
| 3 | Marketing claims | No promised returns, no guaranteed principal or returns, risk warnings mandatory; absolute superlatives banned | Advertising Law / new asset-management rules / consumer-protection measures | Confirmed ("AI-generated illustrative image" is the easiest to miss) |
| 4 | Person likenesses | Unauthorized use of real people's portraits prohibited, including highly similar generated likenesses; deepfakes prohibited | Civil Code Articles 1019 / 1020 + deep synthesis regulations | ⚠ to be confirmed: whether bought-out model photos can enter a LoRA and be used externally |
| 5 | Training assets | No unauthorized copyrighted works, trademarks, or fonts; keep license documentation for LoRA training sets | Copyright Law | ⚠ to be confirmed: the boundary of vicarious liability for base-model training data |
| 6 | Institution identifiers | Do not generate real institution logos / branch offices / employee likenesses for external use | Internal brand and visual identity management measures | Confirmed |
| 7 | Audit trail | Prompts, model versions, parameters, operators, and approvers traceable across the whole chain and archived with the material | Internal audit requirements + supervisory inspection standards | ⚠ to be confirmed: retention period (6 months or 3 years) |
| 8 | Review | External materials get two-person review + compliance sign-off; generation records archived with the material | Internal policies | Confirmed |
| 9 | Deployment | External materials produced only on intranet or whitelist models; running client assets on public free tiers prohibited | Internal policies | Confirmed |
| 10 | Cross-border data transfer | If prompts contain client names / account numbers / amounts, calling an offshore API may constitute cross-border data transfer | Personal Information Protection Law / cross-border data transfer security assessment | ⚠ to be confirmed: determination standard and anonymization requirements |

Tally: **4 items confirmed (#3, #6, #8, #9), 6 items to be confirmed (#1, #2, #4, #5, #7, #10).** This table is a working draft reflecting our understanding, not legal advice; before formal use, legal / risk control must sign off item by item, and the sign-off conclusions are written back into this table and the baseline.

The four "confirmed" items in the table share one trait: **the basis is solid and does not depend on discretion** — marketing claims are covered by written provisions in the Advertising Law and the new asset-management rules, institution identifiers by internal management measures, review and deployment by internal policies. The six "to be confirmed" items are stuck in two places — rules exist but the standard is not yet detailed (#1 labeling scope, #5 vicarious liability, #10 cross-border determination), or the rules are clear but the factual determination is pending (#2 whether outsourcing counts as external, #4 whether bought-out photos can be used, #7 how long to retain). The former wait for a standard, the latter for a determination, and the response in both cases is the same action: sign-off.

Maintain this table the same way as the baseline table: one item per row, a status field, a snapshot date, a review cadence. Each item signed off is one item collected — status changes from ⚠ to "confirmed (basis: XX)" or "corrected", and the table's whole evolution is the sedimentation of the team's compliance standards.

### 39.3.3 The To-Be-Confirmed List: The Minimal Set Handed to Legal

The 6 to-be-confirmed items are the "take-away for sign-off" list, listed one by one; the classroom does not decide on the business side's behalf:

```text
TODO · Legal / risk-control sign-off checklist
# 1 Whether internal non-public materials require explicit labeling
# 2 Whether opening the internal platform to outsourcing vendors counts as an external service
# 4 Whether bought-out model photos can enter a LoRA and be used externally
# 5 The boundary of vicarious liability for base-model training data
# 7 Retention period for generation records (6 months / 3 years)
# 10 Cross-border data transfer determination standard and anonymization requirements
# Output: per item, "confirm / correct / supplement the basis"; after sign-off, write back to baseline and this table
```

One detail of the checklist handoff is worth copying: **what legal receives is not a list of questions but a table complete in three columns — "my understanding + basis + open point"**. Legal's job shifts from "thinking the problem through for you" to "confirming or correcting your understanding", and the number of back-and-forth rounds drops from weeks to days. The engineering side's most common mistake is throwing a bare question directly at legal ("Can we use AI-generated stuff in ads?") — the reply will inevitably be a conservative blanket ban. Only a well-asked question gets a useful answer; this continues the book-wide commitment to "asking the question right" (the scope boundary in the preface).

Writing the uncertainties out explicitly is safer than presenting a seemingly complete but possibly wrong conclusion — that is this table's methodology. Flagging open points is not weakness; it is the responsible practice. **The rules themselves change**: the labeling measures took effect on 2025-09-01, the accompanying standards and enforcement standards are still being detailed, and this table must carry its snapshot date (2026-11-11) and be re-reviewed on a schedule.

### 39.3.4 Three Hard Requirements and Labeling Practices

Beyond the table, implementation rests on three hard requirements:

**Two-person review.** Generator and reviewer are separated; external materials add compliance sign-off. The manual-review stage in Chapter 38's gate pipeline takes on compliance meaning here — the review looks not only at visual quality but also at wording and likeness.

**Whitelist models.** Only models with clear licensing and pinned versions may enter production workflows (the same mechanism as Section 38.3.2).

**Intranet deployment.** Client assets never leave the intranet; public free tiers are banned. This item expands #9 and is the direct reason self-hosted open weights became the default answer in financial scenarios.

How to label, along the explicit and implicit tracks:

| Type | Practice | Where it lands | Watch out |
|---|---|---|---|
| Explicit | Corner text / visible watermark / "AI-generated illustrative image" notice | In the frame / material footer | Must not be cropped, covered, or removed |
| Implicit | PNG metadata / digital watermark / generation record | File header + asset-library record | Archived together with seed, model version, and approver |

The chain is generate → review → sign-off → archive, with the workflow aligned to the audit log; any missing stage means the audit trail is incomplete. Whether internal non-public materials also require explicit labeling is a ⚠ to-be-confirmed item; the materials' stance is worth recording — "lean yes, because the cost is minimal while the cost of a dispute is enormous."

The technical groundwork for the audit trail was laid in Chapters 36, 37, and 38: artifact metadata (Section 36.2.3), edit-chain versioning (Section 37.3.4), and evaluation records (Section 38.2.4). Compliance is not a layer bolted on at the end; it consumes data the production line should be producing anyway.

There is also a craft to checking the audit trail: **sample one material and walk the chain backwards**. Start from the artifact in the archive — does the metadata contain the seed and the model hash? Is there a matching evaluation record? Are there manual-review and sign-off records? Are the operator and approver fields complete? If any link is missing, trace back to the corresponding stage and fix the process, not the records — records filled in after the fact are not an audit trail; they are falsification. Audit-trail completeness is guaranteed by the process, not by backfilling; this matches the design philosophy of traces in Chapter 11: logs are a by-product of the process, not the goal itself.

## 39.4 Deployment Roadmap: Draw the Red Lines First, Talk Efficiency Later

The claim: **for visual production lines in financial scenarios there is exactly one correct order — draw the red lines first, then set the whitelist and deployment, and only then talk usable rate and cost.** Do it in reverse, and all the labor saved will be paid back in a single crossing of the line.

### 39.4.1 The Four-Stage Route

| Stage | What to do | Output |
|---|---|---|
| ① Draw red lines | Send the 39.3 table to legal for sign-off and collect the 6 to-be-confirmed items | A finalized table + prohibited list |
| ② Set the whitelist | Select per the 39.1 order, verify licenses item by item, pin versions | baseline table + model whitelist |
| ③ Build the line | Five-layer workflow + gates + asset registry (Chapters 36–38) | A reproducible generation service |
| ④ Talk efficiency | Usable rate, cost formulas, queues and quotas | SLOs and the cost ledger |

One sentence each on the key action and the stop condition per stage. **Stage ①'s stop condition** is that all 6 to-be-confirmed items have conclusions — items without conclusions are executed conservatively in the meantime (for example, if the labeling question is undecided, apply dual labeling everywhere first), and the production line does not stand still waiting. **Stage ②'s stop condition** is that at least one model in the whitelist has completed the four-step determination and its license file is signed off — note that one is enough; get the line running first, and expanding the whitelist can be done incrementally. **Stage ③'s stop condition** is that the same template produces identical images on two machines (Chapter 38's environment-layer acceptance) plus a full week of the gate pipeline running all green. **Stage ④ has no stop condition** — efficiency is an ongoing operating metric; the usable rate and the cost ledger are reviewed weekly.

The four stages correspond to the order of this part's five chapters: Chapter 35 principles, Chapter 36 the production line, Chapter 37 assets, Chapter 38 gates — this chapter folds them into one governance framework. Note that efficiency comes last — not because it does not matter, but because **it is only meaningful on top of ①②③ holding**: without the red lines, the higher the efficiency, the bigger the risk; without the whitelist, efficiency optimizes the wrong models.

### 39.4.2 Cross-Reference to Chapter 33's Selection Matrix

This chapter selects "generative models"; Chapter 33 selects "harnesses". The two sets of conclusions must agree, especially on two points:

First, the "intranet self-hosting" judgment must corroborate across both chapters — the conclusion for the enterprise-governance scenario in Chapter 33's six-scenario matrix (governance first, adopt ready-made utilities) and this chapter's "self-hosted open weights + public free tiers banned" are the text-side and visual-side statements of the same judgment. If the two conflict, one of them is stale; the one carrying a snapshot date wins, and the other is written back.

Second, "do not self-build utilities" is one of the three "don'ts" in Chapter 33 and was echoed in Section 38.3.4 of this chapter — permissions, package distribution, and auditing adopt ready-made components, and the visual production line's self-build budget is spent only on the three business-differentiating points: gates, the prompt set, and the asset registry.

### 39.4.3 FinBot's Visual Red-Line Checklist

Closing out the part. As a financial risk-control assistant, FinBot's visual outputs must pass four checkpoints — labeling, audit trail, review, whitelist — and not one can be skipped:

- Labeling: dual labeling for external materials; internal materials follow the sign-off conclusion (item #1 to be confirmed; for now, execute as "yes")
- Audit trail: prompts, model versions, parameters, operators, and approvers archived with the material (technical groundwork in Chapters 36–38)
- Review: two-person review + compliance sign-off for external materials; generation records archived with the material
- Whitelist: run only models with clear licensing and pinned versions; client assets never leave the intranet

Efficiency comes after the red lines: however good the usable rate looks, the cost of a single non-compliant material can wipe out a quarter's savings. This sentence closes the part, and it is the multimodal resting place of the book's one criterion — **models are uncertain; the process must be certain.**

## Chapter Summary

- The selection order cannot be reversed: license → data → cost → quality — if any of the first three steps fails, skip step four; "community license" carries zero information for commercial use — verify thresholds, territory, and redistribution.
- The 10-item compliance table: 4 confirmed (marketing claims, institution identifiers, review, deployment) + 6 to be confirmed (labeling scope, filing standard, model photos, training data, retention period, cross-border determination); whatever is uncertain goes to legal for sign-off.
- Deployment order: draw the red lines first, then set the whitelist and deployment, and only then talk usable rate and cost; cross-check against Chapter 33's selection matrix — the conclusions must not conflict.
- **Remember it in one sentence**: draw the red lines first, talk efficiency later; whatever you are unsure about, flag it and hand it to legal.

## FinBot in Practice

This section is the risk card's journey's final stop: the `artifact_ref` generated in Chapter 36 (together with the seed and model hashes) goes through the four-step determination and archive sign-off here, and `on_gate_fail`'s `human_signoff` lands on this section's legal sign-off process. The governance configuration for FinBot's visual production line folds this chapter's entire content into one executable file (teaching figures; pedagogical calibration):

```yaml
# finbot/visual/governance.yaml — draw the red lines first, talk efficiency later
baseline:
  models_file: baseline/models.md     # one entry per line, with snapshot 2026-11-11
  review_cadence: quarterly           # licenses re-verified quarterly
whitelist:
  - sdxl_1.0                          # license verified (no revenue threshold, re-verified 2026-11-20), hash pinned
  - char_lora_v2                      # paired with sdxl_1.0, assets have documentation
compliance:
  table: compliance_gate_v2.yaml      # 10-item table: 4 confirmed / 6 to be confirmed
  pending_legal:                      # in legal sign-off (matches the 39.3.3 checklist)
    - internal_explicit_label         # #1
    - vendor_access_counts_external   # #2
    - bought_model_into_lora          # #4
    - training_data_liability         # #5
    - retention_period                # #7
    - cross_border_export_rule        # #10
  hard_rules:
    - no_real_person_likeness         # no photoreal real-person likenesses
    - no_institution_logo_external    # no real institution identifiers externally
    - no_public_webtier_for_client    # client assets never leave the intranet
    - dual_review_and_signoff         # two-person review + sign-off for external materials
labeling:
  explicit: "AI-generated illustrative image"           # in-frame corner mark, must not be cropped
  implicit: png_metadata + registry   # seed / model hash / approver
```

The before-and-after of launch (teaching figures; pedagogical calibration): before the governance file existed, the visual production line's judgments lived in three people's verbal agreements — "I think we can't do real people's faces", "the API presumably can't take client data"; the governance file turns that into four executable hard rules plus one to-do list — the rules wired into Chapter 38's gates (the automatic layer rejects detected real-person likenesses), the to-dos entering the legal sign-off process. From then on the visual production line has a governance face symmetric with FinBot's text side (the Chapter 1 harness checklist) — **one system, two kinds of outputs, one discipline.** Risk cards are archived by task: the `task_id` in Chapter 36's tool return value is the archive's primary key, `artifact_ref` enters the file together with the seed and model hashes, and the 39.3.4 backward trace can walk the whole chain starting from here.

A real decision scenario to close (teaching figures; pedagogical calibration). The risk-control team wants an illustration to accompany the monthly risk report — a "risk-contagion diagram" needing a few abstract building and arrow elements. Walk this chapter's order once: ① license — sdxl_1.0 is on the whitelist and its license file is verified (no revenue threshold, re-verified 2026-11-20); pass. ② data — the prompt contains no client information ("abstract city skyline + contagion arrows"; no names, accounts, or amounts), so the cross-border determination is not triggered; pass. ③ cost — about 4 seconds of GPU time per image, one image per month, negligible cost; pass. ④ quality — prompt adherence is sufficient and the frame contains no text (all text is typeset in post); pass. All four steps green; the material goes through the standard gates under the "internal + no sensitive elements" tier, with dual labeling added anyway. The whole chain takes 15 minutes — **once governance is in place, efficiency is a natural result, not the sacrificed party.**

## Further Reading

- The six-scenario selection matrix and three deployment routes: Chapter 33, *Selection Matrix and Team Adoption*
- Gate pipelines and asset admission: Chapter 38, *Evaluation Gates and the Engineering Platform*
- The technical groundwork for artifact metadata and audit trails: Chapter 36, *ComfyUI: Graph-as-Program*, Section 36.2.3
- Banned words and compliance vocabularies in prompt templates: Chapter 37, *Controllability and Consistency Assets*, Section 37.1.2
- The general framework for security, compliance, and human-in-the-loop: Chapter 15, *Security, Compliance, and Human-in-the-Loop*
