<!-- translated from manuscript/p6-multimodal/38-评测门禁与工程化平台.md on 2026-11-20 -->

# Chapter 38: Evaluation Gates and the Engineering Platform

> **Chapter guide**: After this chapter, you should be able to replace "does this one look good" with three measurable numbers (usable rate and Elo go into the SLO; OCR-detection blocking is a hard gate, not in the SLO), hang gates onto the generation pipeline so substandard artifacts never enter the asset library, and — once the team grows past one person — upgrade the canvas into a service: compute, queues, four asset classes, multi-tenancy.
> **Source lectures**: Part 5-11 Evaluation and Quality Gates / Part 5-13 The Engineering Platform (elective)
> **Core takeaway**: **Do not ask "how many points does this one score"; ask "how many images for one usable one." Hard gates intercept individual images automatically; soft metrics are statistics read as trends; anything below the bar never enters the asset library — gates must come before scale.**

## 38.1 Turning "Does It Look Good" into Numbers

The claim: **"Does this one look good" cannot be accepted or rejected, because absolute scoring is unstable — the same person scores differently two weeks later.** The way out is to split subjective judgment into three measurable layers, each answering a different question.

### 38.1.1 Three Layers of Metrics

| Layer | Metric | How it is computed | Gate usage |
|---|---|---|---|
| Output | Usable rate | usable rate = usable count ÷ total count, higher is better | Below the threshold (≥0.25 gate line) triggers stop-and-fix |
| Output | Usable rate / rework rate | One-pass ratio / share needing manual edits | Written into the SLO |
| Preference | Pairwise comparison + Elo | Accumulate win rates over head-to-head pairs; output a ranking | A/B for model / LoRA versions |
| Automated | OCR text check | Whether text in the image matches the target | Fail means no entry to the asset library |
| Automated | Face / hand detection | Structural anomaly detection | Triggers human review |
| Automated | Content safety classification | Political / adult / brand risk | Hard block |

The division of labor across the three layers must be spelled out, because mixing them is the most common evaluation mistake:

**The output layer answers business questions.** Usable rate and rework rate map directly to cost and throughput (the retry coefficient in Chapter 36's per-image cost formula is just the usable rate converted to its reciprocal). Business stakeholders understand these two numbers, and these are the numbers that belong in the SLO.

The statistical definition of the usable rate must be nailed down, or the numbers are incomparable: is the denominator "tasks entering evaluation" or "images generated," and who adjudicates "usable" in the numerator (human review or automated-layer pass) — both must be hard-coded in the evaluation configuration. The source material's definition is "usable count / total count," and the gate process adds the implicit qualifier — **usable means both the automated layer and human review passed.** Once set, the definition does not move; if it must move, go through the suite version-change process.

**The preference layer answers "which is better."** Pairwise comparison asks only "A or B, which is better," never "how many points is A." This is relative judgment substituting for absolute judgment: absolute scores drift with the reviewer's state that day and whatever was just seen; pairwise win rates are far more stable. Elo converts accumulated win rates into a score comparable across time, suited to A/B testing model and LoRA versions — after an upgrade, run the same suite, and Elo's movement against the baseline is the regression verdict.

One anti-pattern: **absolute scoring sheets.** Having reviewers score every image 1–10 and making version decisions on averages fails in a hidden way: the same reviewer scores harshly the first two weeks and leniently the next two; the version curve dips and then rises; the team draws exactly opposite conclusions. Pairwise comparison is not immune to reviewer drift, but a drift between two review sessions hits A and B simultaneously, so the relative conclusion is far more stable — which is exactly why the source material says "pairwise comparison + Elo is far more stable."

**The automated layer answers "can it be used."** OCR, face and hand detection, and safety classification are deterministic programs, ideal for hard gates: one wrong character is wrong — no human scoring required.

![Figure 38-1 The three-layer evaluation gate funnel](../../figures-en/fig-38-1.svg)

### 38.1.2 The Limits of FID and CLIP Score

Where academic metrics sit in business gating must be stated first, or they will be misused:

| Metric | What it measures | Good for | Why it cannot be a gate |
|---|---|---|---|
| FID | Distance between generated and real distributions | Overall quality, mode collapse; suited to model research | Unrelated to any single image's usability |
| CLIP score | Image-text similarity | A rough proxy for prompt adherence | Fooled by "writing the prompt into the image" |

In one line: **they measure distribution similarity, not usability.** FID needs a reference dataset to compute a distribution distance and has no say on whether "this one image can go out in a campaign." CLIP score is more dangerous — draw the prompt's text into the image and the score goes up while usability collapses. Keep both as research references; leave business gating to the output / preference / automated layers.

They are not useless either: FID suits a one-time distribution-level checkup for global changes like "switching base models" (does the new base mode-collapse); CLIP score suits a coarse screen for prompt adherence — a sudden drop suggests something is wrong in the conditioning. Position them as **diagnostic signals**, not **acceptance criteria**, and the two tracks stop fighting.

### 38.1.3 Keep Hard Gates and Soft Metrics Separate

The minimal implementation of the evaluation scale; the YAML given in the source material is directly usable (thresholds are illustrative and must be calibrated to the business):

```yaml
# evals/visual_gate.yaml
# Hard gates (any miss rejects the image)
ocr_text_match: true
safety_class: pass
face_hand_anomaly: false
# Soft metrics (into the SLO; never block a single image)
pick_rate:  ">= 0.25"     # usable-rate threshold (lower bound)
rework_rate: "<= 0.40"    # rework-rate threshold
elo_vs_baseline: "> 0"
# Fixed: seed set / prompt suite / model version
```

Why separate hard gates from soft metrics? Because they are two kinds of judgment. **Safety and text errors block individual images** — a deliverable with a wrong character has no "generally fine" to speak of. **The usable rate is a statistical metric — read the trend, do not block individuals** — a low usable rate on one day might be a prompt problem or just a hard batch; blocking single images is meaningless, watch the weekly trend. The classic incident from mixing them: making the usable rate a per-image gate, so every image needs human review, and evaluation cost eats the gains of automation.

How do you set soft-metric thresholds? The source material's note reads "thresholds are illustrative and must be calibrated to the business" — a sentence worth expanding into a calibration procedure, because off-the-cuff thresholds are either decorative or permanently unreachable.

Calibration has three steps: **measure the status quo first** (run the existing templates and models on the suite for two weeks and record the real distribution of usable and rework rates); **then set tiers** (two or three tiers between the current value and the ideal, each tier a quarterly target rather than one leap); **finally price the cost** (raising the usable-rate threshold to a given tier means a certain number of tasks get rejected and rerun — do the rerun GPU-hours fit the budget?). Thresholds are business decisions, not technical parameters — they bind to rework cost and delivery deadlines; engineering supplies the data, the business side signs the numbers.

One iron rule for suite management: **the suite must be fixed and versioned; changing the suite is changing the ruler, and all historical data is void.** Every discipline of golden-set construction from Chapter 10 (sampling real questions, difficulty stratification, leakage prevention) applies here unchanged — only the samples change, from text Q&A to prompts.

## 38.2 The Quality Gate Pipeline

The claim: **A gate is not a report; it is a valve on the pipeline — four steps chained together (generation, automated evaluation, human review, library admission), and anything below the bar never enters the asset library.**

### 38.2.1 The Four-Step Pipeline

```text
1  Generation     with seed / parameters (reproduction evidence, Chapter 36)
2  Automated      OCR / face-hand detection / safety classification — deterministic checks
3  Human review   pairwise comparison / sign-off — preference and compliance judgments
4  Asset library  admitted only on pass; metadata archived with the artifact
```

The order cannot be swapped. The automated layer sits before humans because it is cheap and deterministic — intercept the certainly-bad first, and humans only see what the automated layer lets through, cutting review workload from "everything" to "the survivors." This triage typically crushes human review volume by an order of magnitude — the highest-leverage decision in the whole design.

On the video side this valve is even more rigid: video's usable rate is one to two orders of magnitude lower than images' (Chapter 35, Section 35.3.4; Chapter 36, Section 36.3); the gate must exist before scaling, or scale multiplies nothing but dead output and GPU-hour costs.

### 38.2.2 The Single-Variable Comparison Protocol

Gates presuppose clean controlled experiments. The single-variable discipline from Chapter 35, Section 35.2.7, and from Chapter 37, is consolidated here into a formal protocol and written into team process:

**Every parameter comparison pins down three things: seed, model version, and the prompt suite; move only one variable.** The most overlooked of the three is the suite — parameters changed, a few cases swapped in on the side, and the conclusion can no longer be compared with history. The protocol lands as a fixed directory: `evals/suites/<suite-version>/`, holding the prompt suite and the fixed seed set; anyone running evaluations must declare which suite version they used.

The layering between automated evaluation and human review:

| Judgment type | Who | Example | Output |
|---|---|---|---|
| Deterministic check | Program | OCR matches or not; deformities present or not | Pass / reject |
| Relative preference | Humans (pairwise) | Which is better, the old or new version | Elo movement |
| Compliance judgment | Humans (sign-off) | Whether it respects the marketing red lines | Pass / reject |

The economics behind this layering are simple: program judgment has zero marginal cost and human judgment is expensive, so queue judgments by "can it be programmed," programs first. **Any judgment that can be written as a rule or a detector should never remain in human eyes** — the evaluation edition of Chapter 1's "whatever can be written as a spec should never remain in the prompt."

A worked example of the protocol running (teaching figures; pedagogical calibration): to answer "does raising cfg from 5.5 to 6.5 make this card template better or worse," the standard moves are — suite `card_suite_v3` untouched, seed set `[1001..1005]` untouched, model and LoRA untouched, change only cfg; run 5 images per arm, filter through the automated layer, then 10 human pairwise comparisons, verdict: "cfg 6.5 wins 7 of 10 pairs, Elo +12, passes the bar." One afternoon in total, and the conclusion goes into the baseline. A comparison that ignores the protocol (three parameters tweaked on the fly, a few cases swapped) produces conclusions that are not merely unusable — they contaminate the team's understanding of the template.

### 38.2.3 Bad-Sample Feedback: The Gate's Second Function

The rejects a gate intercepts are not garbage; they are free training signal. Isomorphic to the "bad-sample feedback" of Chapter 10's text evaluation, feedback on the visual production line runs through three routes:

**Fixable ones go to the edit queue.** Composition and style pass and only local flaws remain → route to inpaint repair (Chapter 37, Section 37.3), then back through the gate.

**Attributable ones go into the parameter baseline.** When the same kind of reject clusters in one parameter range (say, every high-saturation scene overshoots), adjust the defaults in the parameter baseline — this is where the usable-rate metric actually closes its loop.

**Systemic defects go into the suite.** A prompt family that keeps producing rejects joins the suite as a permanent exam question, and it automatically reappears in acceptance the next time you switch models or LoRAs.

The three routes share one rule: **rejects must be processed within the week.** A backlog of rejects is evaluation signal thrown away — Chapter 10's conclusion holds here verbatim: the value of evaluation is not in running scores; it is in conclusions flowing back to correct the base.

### 38.2.4 Evaluation Records Are Compliance Audit Trails

Where evaluation records end up is Chapter 39: **evaluation records are archived with the deliverable and become part of the compliance audit trail.** The complete file for one external deliverable = artifact file + metadata (seed / model hash / parameters) + gate records (OCR, safety) + human review and sign-off records. With all four in place, when a regulator or an internal audit asks "where did this image come from," the answer is a replayable record chain, not somebody's recollection.

The three technical pieces are already laid down in Chapters 36 and 37: artifact metadata (36.2.3), asset version pairing (37.2.5), evaluation records (this section). Compliance is not a layer bolted on at the end; it consumes data the production line was already supposed to produce.

## 38.3 The Engineering Platform (Elective): Turning the Canvas into a Service

The claim: **ComfyUI for one person is a joy; for five people it is five environments.** The solo-phase question is "how do I get an image"; the team phase adds three new questions: whose output can be reused, who is hogging the GPUs, and why does this run differ from the last. The fix is to turn the "canvas" into a "service" and "files" into "assets."

### 38.3.1 The Four-Layer Platform

| Layer | What it solves | Key mechanisms | What the business sees |
|---|---|---|---|
| Compute | How GPUs are divided | Resident vs. elastic GPUs, queues and priorities | "Queued / estimated X seconds" |
| Environment | Where runs actually happen | Node allowlist, model repository, image versions | Build once, run anywhere |
| Assets | Can output be reused | Versions and permissions for the four asset classes | Asset library / search |
| Interface | How the business plugs in | ComfyUI hidden behind a gateway | Only a "generation task" |

A few operational notes on the compute and environment layers, because they decide whether the platform survives.

**The core of the compute layer is queues and priorities.** Resident GPUs run interactive tasks (someone is waiting; second-level response); elastic GPUs run batch tasks (nobody is watching; they can queue overnight). In a queue without priorities, one batch run smothers every interactive request — and the direct consequence of a broken interactive experience is users retreating to local canvases, leaving the platform hollowed out. Queue depth and estimated wait must be exposed to the business ("queued / estimated X seconds"); uncertainty hurts the experience more than waiting does.

**The core of the environment layer is "build once, run anywhere."** Pin down three things — the node allowlist (Chapter 36, Section 36.1.6), the model repository (hash-addressed; no same-name-different-file), and image versions — and any executor machine produces identical results for the same API JSON. Acceptance for the environment layer is refreshingly plain: run the same template on two machines with a fixed seed set; the artifacts must match pixel for pixel.

The key design decision across the four layers is a single one: **the business side should not know ComfyUI is back there.** Exposing the node graph turns internal implementation into an external contract; from then on, every node change requires coordinating with every caller. Everything behind the gateway — GPU selection (4090 / 5090), injecting model hash / seed / allowlist, rendering the API JSON, POST /prompt, passing the gate, archiving the audit trail — is invisible to the business; what the business gets is a task_id and an artifact reference.

```text
# Business-side submission (external interface)
POST /v1/generations { template_id, vars, priority }
# Platform internals (invisible to the business)
→ pick GPU → inject hash/seed/allowlist → render API JSON
→ POST /prompt → gate (OCR / safety / human review)
→ archive to the asset library + audit trail
# Returns: task_id + artifact reference; never the node graph
```

Three pieces of direct evidence support this design: **the gateway is the stable contract** (swap models, GPUs, or nodes internally; as long as template_id is unchanged, the business feels nothing); **the platform injects compliance elements uniformly** (seed, model hash, allowlist, and gates are enforced by the platform, not left to caller discipline); **GPU selection belongs to the platform** (the 4090 / 5090 difference is encapsulated; the business never needs to know whether FP4 is usable).

### 38.3.2 The Four Asset Classes

| Asset | Version elements | Admission | Impact of change |
|---|---|---|---|
| Model / LoRA | Hash + version + license | Allowlist | Changes hit every downstream consumer |
| Workflow | API JSON as the compiled artifact | Parameter slots templated, node versions pinned | Changes require regression runs |
| Artifact | Metadata includes seed / model / approver | Admitted only after passing the gate | Retention period set by compliance |
| Suites / evaluation records | Suites versioned | A new version is a new ruler | Historical data invalidated |

The four asset classes appeared once in 37.2.5, where the point was "hard-wiring the pairings"; here the point is "permissions and admission": not everyone may put things into the asset library — models enter the allowlist only after license review (Chapter 39), workflows go live only after regression, artifacts enter the library only after passing the gate. The value of an asset library is not in "storing"; it is that **admission implies the bar was met.**

"Admission implies passing" has a hidden corollary: everything in the library is trusted by default and directly reusable. That trust was bought by the entire gate system — when a downstream team references a LoRA or a template from the library, they need not re-verify licenses or re-run baselines, because admission already did. In reverse: the moment someone bypasses the gate and slips in a substandard asset, the trust dies permanently and every downstream reference must be re-verified. **An asset library's reputation is a one-shot resource** — make admission hard on day one.

### 38.3.3 Multi-Tenancy: Quotas, Isolation, Billing

| Dimension | Choice | Notes |
|---|---|---|
| Isolation | Department-level namespaces + asset permissions | Prevents cross-department misuse of unlicensed LoRAs |
| Quota | By GPU-hours / per image / per second | Video and image conventions differ; never mix them |
| Priority | Interactive > batch | Linked to Chapter 36's queue retry coefficient |
| Billing | GPU-hours × retry coefficient | Makes failure costs explicit |

One more sentence on the isolation row, the only one of the four touching compliance: unlicensed LoRAs (incomplete training-data credentials) and brand assets that never passed sign-off must never appear in namespaces visible across departments. The multi-tenant permission model must control along two axes, "asset × department" — which also means the library's permissions must be designed in when the library is built; bolting on a permission model afterwards amounts to rebuilding the asset catalog.

The "retry coefficient" in the billing row echoes 36.3: video's retry coefficient is significantly higher than images', and per-image billing hides the video department's real cost on someone else's ledger. **The essence of quotas and billing is not collecting money; it is making costs explicit** — only when a department sees its own GPU-hour bill does it start caring about the usable rate; once the usable rate is in the department's field of view, the three-layer metrics of 38.1 finally get read. Evaluation metrics moving from "the quality team's report" to "a department's business numbers" is the sign that gates have actually taken root in the organization.

### 38.3.4 The Interface to Organizational Rollout

This section is really the visual edition of department-level adoption, sharing the rollout logic of Chapter 20's risk-control graph and Chapter 33's six-scenario matrix: **unify environment and permissions first; talk platform afterwards.** The order cannot be flipped — a platform on top of non-unified environments merely schedules five incompatible environments; multi-tenancy without a permission model means tenants see each other's unlicensed assets.

One more judgment echoing Chapter 33: **do not build shared infrastructure in-house.** For common capabilities like permissions, package distribution, and audit, integrate off-the-shelf components first and spend the budget on business differences — gates, suites, and the asset registry are where the visual production line's real business differences live.

One final platform anti-pattern to close the section: **platform-first.** Two people, one template, a few dozen outputs a week — and the team rushes to build a four-layer platform. A platform's value comes from scale: scheduling and queues earn their value from task volume, the library from asset count, multi-tenancy from tenant count. Below the threshold, a platform just locks two people into ops work, and output falls.

A rule-of-thumb line for timing: **platform investment only turns positive when "environment inconsistency" and "GPU contention" start burning more than half a person-day per week** — the same judgment as the "small team scenario" in Chapter 33's six-scenario matrix; before the platform, bridge with conventions and an allowlist.

One more junction between the gate and the Agent loop deserves to be named: **gate verdicts (pass / rejection reason) are written back to the task record; the Agent side re-prompts or escalates for sign-off accordingly** — the feedback point where the Part 6 pipeline meets the Chapter 3 ReAct loop.

## Chapter Summary

- The three metric layers each own one thing: the output layer (usable rate / rework rate) goes into the SLO, the preference layer (pairwise + Elo) runs version A/Bs, the automated layer (OCR / detection / safety) runs the hard gates; FID and CLIP score never gate.
- The gate is a valve on the pipeline: the automated layer intercepts first and humans see only survivors; hard gates block individual images, soft metrics read trends; suites are versioned — changing the suite is changing the ruler.
- Four platform layers: compute, environment, assets, interface; the business sees only "generation tasks," and the library's value is "admission implies passing."
- **Remember it in one sentence**: nothing below the bar enters the asset library — gates must precede scale, or scale multiplies nothing but dead output and GPU-hours.

## FinBot in Practice

Before FinBot's visual artifacts enter archived reports, they pass a three-layer gate. The `gate_verdict` in Chapter 36's tool contract is produced by exactly this section's three-layer metrics: the gate verdict is written back to the task record, and the Agent re-prompts (`reprompt`) or escalates for sign-off (`human_signoff`) accordingly — the 38.3.4 feedback point lands, on FinBot, on this very card. This chapter's methods land as one gate configuration and one set of operating numbers (teaching figures; pedagogical calibration; thresholds pending business calibration):

```yaml
# finbot/visual/gate.yaml — three-layer gate wired into the pipeline
hard:                      # any miss rejects; the artifact is not returned to the frontend
  ocr_text_match: true     # numbers and copy on the card must match verbatim
  safety_class: pass
  face_hand_anomaly: false
soft:                      # into the SLO, reviewed weekly
  pick_rate: ">= 0.30"     # target: one usable image out of three
  rework_rate: "<= 0.35"
  elo_vs_baseline: "> 0"   # against the sdxl_1.0 baseline suite
protocol:
  suite: card_suite_v3     # suite versioned
  seeds: [1001, 1002, 1003, 1004, 1005]
flow: generation → automated layer → compliance sign-off (external deliverables) → asset library
```

The before/after comparison after three months of operation (illustrative figures, to show how the gate changes the way work happens): before the gate, "usable or not" was judged by whoever generated the image; illustrations with text errors occasionally slipped into reports, and rework happened downstream when a reviewer caught it — expensive, and by then already archived. After launch, text-class rejects are intercepted by OCR within 10 seconds of generation, rework converges back to the generation step, and the usable rate, now counted per template, becomes a standing number in the weekly team meeting.

More important is the **attribution chain**: when the usable rate drops, first check whether the suite version changed, then whether the model or LoRA changed versions (the pairings live in the 37.2.5 registry), and only then touch parameters — for the first time, evaluation data can be attributed, not just felt.

One lesson is also worth recording: in the gate's first week the interception rate was abnormally high (illustration: roughly forty percent of artifacts caught by OCR). The investigation found no model regression — a newly added template made the model draw text, violating the standing discipline from Chapter 35's FinBot section: "text is always typeset in post." The episode ended with one more template-level check in the gate configuration: templates containing text-rendering nodes are barred from the pipeline. It demonstrates the gate's second value: **it does not just intercept rejects; it turns the team's existing discipline into executable checks** — for the first time, a clause in a spec document grew teeth. Cards that pass carry the gate's mark and enter Chapter 39's release determination.

## Further Reading

- Golden-set construction and regression gates, the text-edition prototype: Chapter 10, *Guardrails: Evaluation Engineering*
- The principle behind single-variable comparison: Chapter 35, *Diffusion Model Principles*, Section 35.2.7
- Artifact metadata and the API egress: Chapter 36, *ComfyUI: Graph-as-Program*
- How evaluation records enter the compliance audit trail: Chapter 39, *Selection, Cost, and Financial Compliance*
- The three-phase organizational rollout and shared-infrastructure selection: Chapter 33, *Selection Matrix and Team Adoption*
