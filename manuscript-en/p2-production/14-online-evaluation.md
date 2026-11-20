<!-- translated from manuscript/p2-production/14-线上评测.md on 2026-11-20 -->
# Chapter 14 Online Evaluation: Going Live Is Not the Finish Line—It Is Where Evaluation Begins

> **Chapter overview**: After this chapter, you should be able to extend Chapter 10's offline evaluation to real traffic: use shadow mode to run the new version on full traffic through a bypass without touching users, use staged rollout (canary) to expose risk gradually, use automatic rollback to cap the harm metrics, and finally route online bad samples back into the Golden Set. This is the last piece of the production loop.
> **Original lecture**: Part 2-04 (Online Evaluation and Shadow Mode)
> **Core takeaway**: **Passing offline only gets you the license; whether you drive steady on the road must be proven by shadow and canary. What you deliver is not a model but a continuously measured production loop.**

## 14.1 Offline Good ≠ Online Good

The verdict: **offline evaluation is necessary but not sufficient — it proves only that you were "once right," not that you are "now right."**

The Golden Set and the regression gate built in Chapter 10 are the admission ticket, but the Golden Set is a fixed sample while real traffic is a moving target. A real-shaped scene: before FinBot's new risk-control policy went live, it passed the offline Golden Set 100% — all green. 30 minutes after launch, complaints flooded in — the false-positive (false-block) rate hit 4.8%, and legitimate transfers were being blocked. The post-mortem found that the offline set had never seen the distribution of this batch of real traffic.

Why does offline hold while online collapses? Three causes, each with its own countermeasure:

| Cause | Mechanism | Countermeasure |
|---|---|---|
| Distribution drift | Real traffic ≠ sampled data | Full-volume shadow-mode comparison (Section 14.2 of this chapter) |
| Long-tail edges | Extreme cases the Golden Set never covered | Bad-sample feedback, growing the set continuously (14.4) |
| Dependency mutation | Upstream APIs and data change quietly | Drift monitoring and alerting (14.4) |

Each of the three deserves a sentence. Distribution drift is most insidious in that it **does no harm to the system itself**: no upstream errors, normal latency, compliant format — what changed is only "what is coming in". The classic long-tail case is the extreme value: the largest transaction in the Golden Set is 50,000, and then real traffic delivers a 5,000,000 transfer — every step of the logic runs as usual; it was simply never validated on this class of input. Dependency mutation is the most unfair kind: not one line of your code changed, but the upstream interface changed a field's semantics — "transaction time" switched from order placement to payment completion, and every judgment built on it silently warped. **What the three causes share: they all strike after you believed "testing is done."**

Note the weight of the first point: **no matter how large the Golden Set, it is only one sampling of the world at training time**. Users rephrase questions, the customer mix shifts, regulatory rules get updated — distribution drift is not an accident; it is the steady state. So the design goal of online evaluation is not "guarantee nothing goes wrong" but **"when something goes wrong, losses have a ceiling, localization has evidence, and lessons accumulate"**. These three correspond in order to canary rollback, shadow comparison, and bad-sample feedback.

One boundary of responsibility to clarify: an online failure does not mean the offline evaluation was done badly. The offline gate answers "did this change regress against known samples"; it cannot answer "will unknown traffic distributions expose new defects" — only real traffic can answer the latter. Treat the two kinds of evaluation as two segments of one defense line, not the same segment done twice: **offline guards the known; online guards the unknown**.

### 14.1.1 Mental Model: From Driving School to the Open Road

Think of going live as driving on the road; the four-tier evaluation maps to four stages. Offline evaluation is the driving-school exam — a fixed question bank, where a perfect score only proves you know the basics. Shadow mode is the instructor in the passenger seat — running on real roads, the instructor only records, never takes over. Staged rollout is the soft opening — let in 1% of real customers, watch closely, then expand. Full launch is opening for business — but the dashboard stays lit.

This model yields the verdict that runs through the whole chapter: **the pass criterion at every stage is real metrics produced by the previous stage, not the urge to ship**.

## 14.2 Shadow Mode

The verdict: **the essence of shadow mode is "run full-volume evaluation on real traffic while making no user bear any risk."**

In the four-tier progression, shadow sits after offline and before canary, and the position has a strict rationale. Offline evaluation's input is a fixed Golden Set that cannot cover the real distribution; canary exposes real users to the new version. Shadow exactly fills the stretch in between: **the input is 100% real traffic (coverage with no discount), and the risk is zero (outputs never take effect)**. The cost is merely doubled compute — that ledger is tallied in Section 14.2.3.

In shadow mode, the new version runs bypass on full traffic: it receives inputs identical to the live version's, fully executes reasoning and judgment, but **results never take effect, never persist, never touch users**. Its output is used only for per-transaction comparison against the version running in production.

The shadow run of FinBot's new risk-control policy V2 produced this method's typical yield: during the shadow phase not one real transaction was blocked, yet the run captured real hit and false-block rates — hit rate 12.3%, essentially flat versus V1's 12.1%; potential false-block rate (shadow-vs-live divergence) 0.02%, far below the 0.5% red line. **These two numbers are something the Golden Set can never produce**: they come from that day's real traffic distribution, not from samples labeled last week.

![Figure 14-1 Shadow mode architecture](../../figures-en/fig-14-1.svg)

Figure 14-1 draws shadow mode as four paths: a splitter feeds the same batch of real traffic simultaneously to the live version V1 (verdicts take effect) and the shadow version V2 (read-only bypass) — path ①, dual running. Both streams of verdicts enter per-transaction comparison, yielding hit rate, false-block rate, and divergent samples — path ②, comparison. Once comparison passes, traffic enters staged rollout; if any harm metric crosses the line during rollout, the circuit-breaker judgment triggers the rollback switch and one click returns to V1 — path ③, rollback. Bad samples captured during comparison and rollout are labeled by root cause and flow back into the offline Golden Set — path ④, the closed-loop interface between Chapter 10 and this chapter.

### 14.2.1 Shadow's Three Hard Constraints

Shadow is not "a side run"; it has its own discipline:

1. **Read-only, no writes**. The shadow version must not trigger any customer-facing side effect — no notifications sent, no charges made, no writes to business databases. FinBot's shadow policy calls only query-type tools, and verdicts are written to a separate comparison store. Chapter 5's tool tiering planted this constraint early: the shadow version's permission surface should be narrower than the live version's, not equal to it.

2. **Same input, same conditions**. Comparison means something only when "inputs match": the shadow and live versions must see the same requests and the same data snapshot. If upstream data shifts between them, the comparison conclusion is waste paper.
3. **Comparison needs a referee**. A per-transaction diff requires defining "who is right": in risk control there are explicit hit labels to check against; in open-domain Q&A use LLM-as-Judge (Chapter 10) plus human spot checks. A comparison without a referee is just two columns of numbers.

The referee's compute must be planned too: judging every transaction means a third model call, which is unsustainable on cost. The realistic division of labor is tiered adjudication — divergent transactions first run through rule-based comparison in full (numeric match, verdict match); only divergences the machine cannot decide go to LLM-as-Judge; low-confidence Judge calls then go to human spot checks. **Down this three-layer funnel, humans see only the last handful** — the same division of labor as Chapter 10's "LLM scoring plus human calibration": machines filter quantity, humans filter quality.

### 14.2.2 Defining the Comparison Criteria

When the shadow run finishes, you hold two columns of verdicts. The comparison criteria should cover at least three layers:

| Criterion | Question | FinBot example |
|---|---|---|
| Hit rate | Does the new version miss anything | 12.3% vs 12.1% |
| Potential false-block rate (shadow-vs-live divergence) | Does the new version over-block | 0.02% vs the 0.5% red line |
| Divergence count | How many transactions the two versions disagree on | Divergent samples go to human review |

Divergence count is the easiest to overlook and often the most informative: where divergences cluster is exactly where the old and new policies differ in understanding and where the Golden Set has no coverage. **Divergent samples are a more precious evaluation asset than "samples the new version got wrong"** — they point straight at the cognitive boundary between the two versions.

### 14.2.3 Shadow's Cost Ledger

Shadow on full traffic means doubled model calls — the most direct objection to shadow mode, and it must be answered head-on. Once the three ledgers are tallied, shadow's cost is usually far smaller than a single production incident:

**Compute.** The shadow version runs a low-spec inference path: it likewise does judgment only, with no need to generate the full user-facing report; judgment-class tasks have short output tokens. In FinBot's accounting, the shadow run adds judgment-call inputs and outputs only, no report generation, so the cost increase is controllable.

**Storage.** Comparison results store verdict summaries and divergence flags, not full outputs; full text is kept on a sample keyed to divergences. This is the same idea as Chapter 11's tail sampling: **compute in full, keep by anomaly**.

**Opportunity.** The alternative to running shadow is "straight to small-traffic canary," but canary has already handed risk to real users; shadow moves the "find the defect" stage wholesale earlier into the zero-harm zone. One full-launch blowup's complaints and brand damage, converted into money, far exceeds the shadow run's compute bill.

## 14.3 Staged Rollout and Rollback

The verdict: **the point of staged rollout is not "shipping slowly"; it is compressing the blast radius from 100% to 1%.**

"Blast radius" deserves a definition first: one defective release — how many real users does it reach, how much irreversible harm does it cause. An Agent's harm profile differs from an ordinary service's — it is not an outage-style failure that everyone can see, but **wrong conclusions delivered in a perfectly normal posture**: blocking a legitimate transaction, quoting a wrong rate, missing a risk signal. Users may not notice, yet the harm really happens. So staged rollout matters more for Agents than for ordinary services: the speed and breadth of wrong conclusions must be hard-suppressed by traffic percentage.

Once shadow comparison passes, enter canary: route 1% of real traffic to the new version and watch the metrics; steady, raise to 5%, then 25%, finally 100%. Leave an observation window between every step. The source material describes the wrong way clearly enough: all-in at 100% in one move, no observation window — when it blows, everything blows.

### 14.3.1 Rollout Cadence and Observation Windows

| Stage | Traffic | What to watch | Pass condition |
|---|---|---|---|
| Shadow | 100% bypass | Hit-rate and potential-false-block-rate (divergence) comparison | Flat against baseline and no red-line breach |
| Canary 1 | 1% | Harm metrics + user feedback | One full business cycle with no anomalies |
| Canary 2 | 5% → 25% | Same, plus long-tail time windows | Metrics steady |
| Full launch | 100% | Continuous monitoring | — |

Two operational details. First, **rollout windows must cover the long tail**: overnight batch jobs, month-end peaks, customer-campaign days — traffic distributions in these windows are entirely different from the everyday; scaling up only in the afternoon equals never having tested midnight. Second, **the rollout percentage is trust earned level by level, not a progress bar** — any anomaly at any level drops you back one level, not into place-and-wait.

### 14.3.2 Automatic Rollback: Harm Metrics as the Switch

The canary gate must be automatic. The reaction speed of humans watching dashboards cannot support incident shapes like "complaints explode within 30 minutes." Hang the rollback switch on **harm metrics**; the three thresholds the source material gives are the standard configuration:

```yaml
# Canary circuit-breaker thresholds: any breach auto-cuts traffic and reverts to the old version
false_kill_rate:    "> 0.5%"   # false-block rate → triggers rollback
hallucination_rate: "> 1.0%"   # hallucination rate → triggers rollback
latency_p99:        "> 800ms"  # tail latency → triggers rollback
```

One counterintuitive discipline comes with it: **cheering metrics going up is not a pass reason**. Rising satisfaction, rising resolution rate — neither offsets a harm metric crossing the line; satisfaction is an average, while a false block lands on a specific person. The rollback plan must also meet one engineering requirement: **triggerable in one click, no waiting for a release**. Rollback goes through a config or traffic switch, not a redeploy of old code — the latter takes ten-plus minutes, and incidents cannot wait.

### 14.3.3 Day-to-Day Maintenance of the Rollback Plan

Rollback plans most often die from "written once, owned by no one." Three maintenance disciplines:

**Drill it**. Trigger the rollback switch for real at least once a quarter — deliberately switch back in the canary environment to verify the switch itself still works. An un-drilled rollback plan, when the incident comes, most likely reveals a switch long dead or pointing at an old version.

**Rollback has a cost — announce it in advance**. Switching back means the data state accumulated during the new version's tenure (the new policy's verdict records, canary users' sessions) must be reconciled with the old version's conventions; a state-incompatible rollback needs compensation logic, which must be thought through at design time, not improvised mid-incident.

**Rollback is not the end**. An automatic rollback firing doubles as an alert (Chapter 11's FATAL level), and a human must be present to attribute: rollback saved the users, but if the root cause goes unrepaired, the next version blows up again in a new shape — this is where Section 14.4's bad-sample feedback loop connects.

## 14.4 Bad-Sample Feedback

The verdict: **online bad samples are the only evaluation asset "bought with real cost"; wasting them equals paying tuition for nothing.**

Section 14.1 already stated the offline Golden Set's ceiling: it is a sampling of the old distribution. The false blocks, thumbs-downs, and anomalies surfaced online are precisely slices of the new distribution. Done well, bad-sample feedback turns the Golden Set from "a one-shot question bank" into "a living question bank that grows with the online distribution" — the direct embodiment of "loop-closable > one-shot" (the last of this part's six principles). The feedback loop has four steps:

1. **Automatic capture**: requests that tripped the circuit breaker, user thumbs-downs, anomalous traces after attribution — bagged automatically, no waiting for manual selection.
2. **Label and store**: classify by root cause (Chapter 11's four-way split) before entering the offline regression set — organize by root cause, not by symptom, or the Golden Set turns into an ever-messier pile.
3. **Gate guard**: any future change clears this batch first. The same bug may not recur in the next version.
4. **Drift monitoring**: input distribution (phrasings, customer mix) and dependencies (upstream APIs, data sources) are compared against baselines continuously; deviation triggers an alert — drift happens while you sleep.

This loop wires Chapter 10 and this chapter into one line: **offline guards regression; online guards harm; online wounds become offline questions**. Chapter 17's retrieval-quality evaluation follows the same pattern: bad retrieval cases from online flow back and drive iteration on chunking and reranking.

### 14.4.1 Quality Check on Feedback: Do Not Pollute the Golden Set

Feedback samples are not accepted as-is. Unchecked feedback imports three kinds of pollution: label errors (the user thumbs-downed but the answer was actually correct — the user misunderstood), duplicate samples (one hundred complaints triggered by the same failure are, in essence, one case), and **sensitive information** (real transactions' account numbers and amounts; putting them straight into the evaluation set equals duplicating a PII risk surface — Chapter 15's governance handles this).

Three gates before storage: human spot checks confirm labels; deduplicate by root cause, one case one record; mask sensitive fields or replace them with synthetic equivalents. The Golden Set's credibility comes from every single sample being trustworthy — **pollute one sample, and the regression gate's credibility takes a broad discount**.

### 14.4.2 Drift Monitoring: Watch Inputs, Not Only Outputs

Output metrics (false-block rate, hallucination rate) are lagging indicators — by the time they cross the line, the harm has already happened. Drift monitoring watches **leading input indicators**: phrasing distribution, customer mix, upstream data interfaces' fields and frequencies. The source material's diagnostic framework gives three signal classes: input drift (phrasings changed), dependency drift (an upstream API quietly changed), and the baseline-deviation alerts that follow.

In engineering terms it is two things: draw baselines for input distributions (weekly phrasing clusters, customer-mix shares) and alert on deviation; run contract checks on key dependencies (Chapter 2's acceptance-criteria idea applied to interfaces) so that when an upstream field changes, the alert fires before traffic comes in. **Drift alerts ringing ahead of harm metrics are what make rollback meaningful.**

## 14.5 A/B and Causality

The verdict: **A/B tests the significance of experience metrics; shadow tests the comparison of correctness metrics — neither substitutes for the other.**

Shadow mode answers "is the new version correct"; A/B experiments answer "which version do users prefer". A/B's difficulty lies not in traffic splitting but in noise handling: Agent experience metrics (session duration, satisfaction, resolution rate) have high variance and clear time-of-day sensitivity; concluding after one day of running is most likely noise. The sources of noise must be countable: session lengths naturally differ, user populations shift by time of day, model-side randomness (at non-zero temperature the same question has many possible answers), and external events (one news story can change that day's phrasing distribution). Two disciplines:

- **Significance first**: no conclusions on insufficient sample size; until metric movement exceeds the confidence interval, keep the experiment running.
- **One variable at a time**: an "A/B" that changes prompt and model tier simultaneously cannot be attributed — the text-side twin of Chapter 38's single-variable rule for image evaluation.

How long should an experiment run? Not by fiat "two weeks," but by **estimating the minimum sample size first**: compute the required sample count from the metric's baseline variance and the expected lift, then convert it into run time — Agent session volume fluctuates by day, and the run must cover a full weekly cycle (weekday and weekend traffic shapes differ). If the math says three weeks, run three weeks; peeking at trends mid-run is fine, but changing traffic or stopping the experiment is not — **mid-run actions destroy randomness, the very foundation of A/B**.

A subtler trap remains: if the two A/B groups share a cache (Chapter 12), one group's hits pollute the other group's comparison. **Cache keys during the experiment must carry the experiment-group label**, or simply turn the semantic cache off for the experiment period — between saving money and measuring true, the experiment period picks the latter. Likewise, when canary and experiments share infrastructure, keep the two straight: canary splits by risk (1% to the new version), experiments split by randomness (50/50) — **canary is not A/B**; using canary data as experiment conclusions is unbiased inference built on a biased sample.

## Chapter Summary

- Offline evaluation is necessary but not sufficient: distribution drift, long-tail edges, and dependency mutation can make an all-green new version crash online; shadow, canary, and feedback each catch one of these three risk classes.
- Shadow mode's essence is full-volume comparison on real traffic without harming users; the three hard constraints are read-only no writes, same input same conditions, and comparison with a referee.
- Staged rollout compresses the blast radius from 100% to 1%; the rollback switch hangs on harm metrics and triggers in one click; cheering metrics going up is not a pass reason.
- **One sentence to remember**: what you deliver is not a model but a continuously measured production loop — offline guards regression, online guards harm, and online wounds become offline questions.

## FinBot in Practice

FinBot's launch-policy configuration lives in one release checklist (pedagogical calibration):

```yaml
# finbot/release.yaml — the four-tier progression and the circuit breaker
shadow:
  enabled: true
  write_side_effects: false        # read-only, no writes — hard constraint
  compare_with: risk_v1            # baseline version for per-transaction comparison
  diff_metrics: [hit_rate, false_kill, divergence_count]
canary:
  steps: [0.01, 0.05, 0.25, 1.0]   # staged rollout, level by level
  window_per_step: "one full business cycle, covering long-tail windows"
rollback:                          # harm metrics as the rollback switch
  false_kill_rate:    "> 0.5%"
  hallucination_rate: "> 1.0%"
  latency_p99:        "> 800ms"
  mechanism: config_switch         # one-click revert, no waiting for a release
feedback:
  capture: [falsely_blocked, user_thumbs_down, anomalous_trace]
  label_by: root_cause             # classified by Chapter 11's four-way split
  target: offline_regression_set   # flows back into Chapter 10's Golden Set
```

The complete trajectory of new risk-control policy V2: offline gate all green (Chapter 10's criteria) → shadow on full traffic bypass: hit rate 12.3% vs V1's 12.1%, potential false-block rate (shadow-vs-live divergence) 0.02%, far below the 0.5% red line, and not one real transaction blocked during comparison → canary 1% → 5% → 25%, harm metrics steady throughout → full launch. Contrast one real incident as a foil: a change that skipped shadow and went straight to full launch pushed the false-block rate to 4.8% within 30 minutes — the very incident that made FinBot turn "shadow comparison" from optional into a gate item.

## Further Reading

- The Golden Set and regression gates: Chapter 10, "Guardrails: Evaluation Engineering"
- Shadow versions' read-only permissions and tool tiering: Chapter 5, "Pillar Two: Tool Engineering"
- How to set circuit-breaker thresholds and alert tiering: Chapter 11, "Observability"
- Single-variable comparison rules (the same principle on the multimodal side): Chapter 38, "Evaluation Gates and Engineering Platforms"
