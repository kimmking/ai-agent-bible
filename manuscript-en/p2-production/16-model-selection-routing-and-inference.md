<!-- translated from manuscript/p2-production/16-模型选型路由与推理.md on 2026-11-20 -->
# Chapter 16 Model Selection, Routing, and Inference

> **Chapter overview**: After this chapter, you should be able to turn the argument about "which model to use" into three deliverables: a task-tiered selection baseline table, a routing and gating strategy with fallbacks, and an inference budget configuration. Combined, the three form a compute allocation system that keeps tuning across cost, latency, and quality.
> **Original lecture**: Part 2-08 (Model Selection and Fine-tuning), Part 2-09 (Routing and Gating), Part 2-10 (Reasoning Models and Test-Time Compute)
> **Core takeaway**: **Selection is not picking the strongest model; it is sending every request to the tier of compute that is "just enough", while making sure that a wrong delivery can still be caught.**

## 16.1 Task-Tiered Selection

First, the verdict: **the first principle of model selection is not "which one is stronger" but "does this task deserve a flagship call".**

This sounds like a money-saving move, but before saving money it first solves a quality problem. One model for everything steps on three rakes at once: a flagship on simple tasks is waste (expensive and slow), a general flagship on narrow-domain tasks answers inaccurately (no specialization), and a weak model on complex tasks is an incident (wrong answers). The three problems are entangled; any single-point optimization robs one to pay another.

FinBot's early bills show the scale effect. With everything on the flagship, 800,000 calls a day (scaled teaching caliber: a teaching setup, not the same stage as Chapter 1's 1,842 first-month calls — Appendix D F12) produced a $48,000 bill and a P99 latency of 2.1 seconds. The largest share was questions like "what is my account balance" — $0.06 per call, with the answer sitting in a single SQL query. The model was not bad; **the wrong model was being used**.

Selection starts by tiering the tasks, then assigning a model to each tier:

| Tier | Task characteristics | Typical examples | Selection |
|---|---|---|---|
| Simple and high-frequency | Classification, extraction, rewriting, formatting | Intent recognition, field extraction, script rephrasing | Small model (7B class) |
| General mid-level | Summarization, multi-turn Q&A, policy explanation | Fee-rate Q&A, product explanations | Mid-size model, or small model + fine-tuning |
| Complex reasoning | Multi-step, cross-clause, requires calculation | Wealth advice, violation determination, discrepancy reconciliation | Flagship or reasoning model |
| High risk | Involves funds, compliance characterization | Transfer approval, credit-granting advice | Flagship + guardrails + human review |

The key to this table is that the last row is **different in kind** from the rows above: the first three rows are cost—quality trade-offs, while the last row is an admission criterion — high-risk tasks are not "may use a better model" but "must use the best model plus a human", with no room to downgrade.

This distinction sets the right agenda when a team discusses selection. Faced with "should we move up a tier" style questions, ask first: **which tier does the task in question belong to?** If it is the simple high-frequency tier, the discussion should head toward "can we move down a tier"; if it is the high-risk tier, the discussion should head toward "are the guardrails strong enough". The answers to these two kinds of questions do not substitute for each other; mixing them traps the team in an unsolvable loop of "which model is better, really".

One more thing to make explicit: **selection is a joint solve across four constraints, not single-objective optimization.** The four are capability, latency, cost, and compliance. Most teams' predicament is optimizing only the first, then paying for it on the other three:

| Dimension | What to ask | Cost of failing it |
|---|---|---|
| Capability | Is accuracy on the golden set good enough | Wrong answers |
| Latency | Is P95 within what the product accepts | Users won't use it |
| Cost | Is per-call cost × call volume controllable | The business won't approve budget |
| Compliance | Can the model be filed for compliance, does data cross borders | It never ships at all |

The fourth is the one engineering teams most easily overlook, yet in finance it is a one-vote veto. **A model that cannot be filed for compliance does not exist, no matter how capable.** So the practical order of selection is: screen out a batch by compliance first, then screen out a batch by cost, then compare capability and latency among what remains. This funnel appears again in Chapter 39, where the framing is "license → data → cost → quality".

A second class of selection is often missed: **embedding models must be selected separately; they cannot just follow the generation model.** The two are judged by entirely different criteria — generation on expression quality, embeddings on retrieval accuracy. The selection dimensions are mainly language and domain:

| Scenario | Recommended direction | Why |
|---|---|---|
| Mixed Chinese-English corpus | Multilingual embeddings (bge-m3, gte-multilingual and the like) | Cross-language retrieval cannot rely on monolingual models |
| Pure codebase | Code-specific embedding series | Identifiers and structural semantics differ greatly from natural language |
| Dense financial jargon | Continued pretraining on domain corpora | The semantic distance of "proxy payment", "position", "exposure" differs from general corpora |

A verifiable baseline table is more useful than a conclusion. Below is the baseline the book's case uses (2026-11 snapshot, pedagogical calibration, taken from the case setup rather than vendor benchmarks):

| Configuration | Overall accuracy | Per-call cost | Latency |
|---|---|---|---|
| Small model, 7B | 0.91 | $0.002 | 120 ms |
| Small model + LoRA | 0.95 | $0.003 | 140 ms |
| Flagship | 0.98 | $0.060 | 900 ms |

What deserves reading most in this table is not 0.98 but **the distance between the three numbers**: going from 0.91 to 0.95 costs 50% more money; going from 0.95 to 0.98 costs 20 times more. **The art of selection is finding your own inflection point on this curve**, not mindlessly taking the maximum. Most tasks' inflection point sits near "a small model at 95% accuracy" — 3 points below the flagship, but 20 times cheaper and 6 times faster.

> **Reality-tier cross-reference (snapshot 2026-11-20 review)**: The three tiers in the table above are pedagogical calibration; mapped onto the real market as of 2026-11, the tiers correspond roughly to — small-model tier: open-weight models (Qwen, GLM, Kimi K3 and the like); flagship tier: the first line of Claude Fable 5.2, GPT-6.1 Sol, Gemini 4 Carbon; reasoning tier: each vendor's reasoning variants. **Tiers turn over about every half year; the tiering method does not go stale**: cite the tables and flows in this section by tier and do not bind them to specific models; when models change generations, swap only the baseline rows in Appendix D — do not touch the body text.

Here is an account you must compute yourself, or every discussion of "value for money" stays a feeling: **does one year of the price difference fund an improvement project?** At the case's scale — 800,000 calls a day (scaled caliber, Appendix D F12) with a per-call price gap of $0.058 — the daily gap is on the order of $46,000. That number is enough to charter a project at any company, and enough to explain why "selection" deserves a chapter of its own.

Anti-pattern: sending every request to the flagship. The price is thirty times the spend and double the latency, while the quality gain is imperceptible on most tasks — because those tasks' ceiling already sits near 95%, and the remaining 3 points come from annotation noise, not model capability.

One more selection constraint is often ignored: **models within the same tier must be interchangeable.** A production system should not hard-code a specific model name into business code; it should reference a "tier" (small / mid / flagship / reasoning). The reason is practical: model versions get deprecated, prices change, compliance filings change. Keep the tier-to-model mapping in configuration so that swapping a model changes one line — the same discipline as Chapter 32's "eight defaults you must set first".

## 16.2 The Fine-tuning Trio

First, the verdict: **fine-tuning is the tool for "adding specialization", not for "adding capability"; what should be fine-tuned is format and answer conventions, not knowledge and reasoning.**

This distinction decides the fate of the vast majority of fine-tuning projects. The team's usual hope is "fine-tune on domain data so it understands our business better", but for knowledge-type needs fine-tuning usually performs poorly — knowledge updates fast, hallucinations are hard to eliminate, regressions are hard to test. What actually suits fine-tuning are three kinds of needs: **fixed output formats** (structured fields, fixed scripts), **fixed answer conventions** (the same question has exactly one approved answer in this company), **fixed style** (compliance wording, banned terms).

The trio's division of labor:

| Method | What it does | Cost magnitude | Fits |
|---|---|---|---|
| LoRA | Trains adapter layers only, adding domain conventions | Low (hours on one GPU) | High-frequency narrow tasks |
| Distillation | Uses a large model's outputs to train a small model | Medium (requires building data) | Wanting a small model to carry a large model's behavior |
| RFT | Reinforcement fine-tuning with reward signals | High (requires an evaluator) | Clear, machine-decidable right/wrong criteria |

LoRA is the best value tier, because its parameter overhead is tiny. A concrete configuration:

```yaml
# finbot/lora/fee_qa.yaml
base: qwen2.5-7b          # base model
method: lora              # adapter layers only
rank: 16                  # adapter rank
data: fee_qa_2k.jsonl     # 2,000 fee-rate Q&A samples
target: "fee-rate Q&A intent + standard script output"
```

Three judgments here deserve unpacking.

**First, 2,000 samples are enough.** Because what you are adding is "conventions", not "knowledge" — the fee-rate rules themselves belong in the retrieval store (Chapter 9), and fine-tuning only teaches the model "how to organize the answer". If 2,000 samples turn out not to be enough, it usually means you are trying to pump knowledge in through fine-tuning — the wrong direction.

**Second, do not fully fine-tune a flagship for a bit of domain knowledge.** It costs about 50 times more, the gains are marginal, and it brings three new problems: regression is hard (every base-model upgrade forces retraining), forgetting is easy (general capability degrades), and it is unauditable (weight changes cannot be explained). In finance, the last one is fatal — you cannot explain to a regulator "why the model answered this way".

**Third, de-identification and lineage of fine-tuning data are hard requirements.** Once training data contains customer identity or real transaction records, the fine-tuned artifact becomes a new leak surface. The practice: de-identify and debias the corpus first, keep data lineage (which batch of data trained which version), and keep model versions traceable. This is the same discipline as Section 15.5's PII governance.

When should you **not** fine-tune? Four tests; if any one hits, stop:

- Task volume is small (a few hundred calls a day): routing to the flagship is cheaper, and fine-tuning's fixed cost never amortizes.
- No eval set: after training you cannot judge good from bad — tuning parameters with your eyes closed.
- The need is "remember more knowledge": fix retrieval; do not touch weights.
- Compliance does not allow filing multiple models: solve the admission threshold first; optimize later.

Distillation and RFT have narrower fits. Distillation suits "I already have a large model that runs well + a scenario that must use a small model" (on-device, low-latency paths); RFT suits tasks where "right and wrong are machine-decidable" (field-level matching in structured extraction, rule-hit accuracy). Their common prerequisite is **that you first have an evaluator that can score** — without one, neither converges.

Fine-tuning's acceptance criteria must also be set in advance, or after training you can only go by feel. Three minimal acceptance checks:

| Acceptance item | How to test | What to do if it fails |
|---|---|---|
| Gain on the target task | Compare against the base on a narrow-task golden set | Do not ship if the gap is < 3 points |
| General capability not degraded | Regress on a general set | If degradation is obvious, cut rank or epochs |
| Format compliance | Structured-output validation | Add samples for failures; do not add constraint prompts |

The second item is the one most often skipped for LoRA. With no explicit alarm for "catastrophic forgetting", the model can get more accurate on fee-rate Q&A while starting to parrot in multi-turn dialogue. **Fine-tuning acceptance that measures only progress and never regression is like measuring weight without measuring body fat.**

One more process point: **fine-tuning must be rollback-able.** Base-model upgrades, data refreshes, and hyperparameter changes all produce new versions; between versions there must be comparable eval records and a clear switch. Add the compliance constraint that "the model must be fileable", and managing fine-tuned artifacts is in complexity close to a small software release — governing it with a release process is steadier than governing it with experiment notes.

## 16.3 Routing and Gating

First, the verdict: **routing is not an accessory of "model selection"; it is the traffic controller at the system's entrance; and gating is not a switch but a verdict — "good enough to pass, and what happens when not".**

A system without routing shows typical symptoms: expensive models doing trivial work (a cleaver to kill a chicken), specialized agents never receiving what belongs to them (questions misrouted), sensitive questions landing in weak models (compliance risk). Three symptoms map to three missing pieces: no single entrance, no classification, no gating.

![Figure 16-1 Routing and gating traffic split](../../figures-en/fig-16-1.svg)

Routing has three layers, each pointing in a different direction; do not collapse them into one:

| Layer | Decides what | Target |
|---|---|---|
| Intent routing | Which sub-Agent handles it | Wealth / risk control / service / transfer |
| Difficulty routing | Which tier of model | Small / mid / flagship / reasoning model |
| Query routing | Which knowledge source or tool | Rule store / market data / trading API |

Gating is a verdict that cuts across all three layers: **confidence thresholds, fallback branches, loop breaking.** In Figure 16-1, traffic passes a classifier right after the entrance; the classifier outputs the triple "intent + difficulty + confidence", then traffic enters the three model tiers, and any tier's failure drops to the fallback. The point of this figure is not the models — it is that **the fallback cell always exists**.

Where does the classifier come from? Three routes, cost rising in order:

| Approach | Implementation | Coverage | Maintenance cost |
|---|---|---|---|
| Keywords / regex | Hand-written rule tables | Only known phrasings | Low, but decays continuously |
| Small-model classification | Fine-tune a tiny-class classifier | Covers paraphrases | Medium; needs annotation and retraining |
| Model self-labeling | Have the answering model emit an intent label first | Best coverage | High — doubles the cost of every request |

The first tier's problem is the long tail: users will say "why won't my card work", also "so my limit got slashed", and also "it was fine yesterday but not today" — three phrasings of one thing, and no rule table can enumerate them all. The second tier is where most teams land: a few hundred to a few thousand labels, train a tiny classifier, millisecond-level inference. The third tier only pays off at extremely low traffic.

Difficulty signals are harder to obtain than intent signals, because they have no natural labeling source. Three usable proxy metrics:

- **Step count**: how many tool calls are needed to answer. A balance check is 1 step; violation determination usually takes 3 or more.
- **Cross-clause or not**: needing to compare two or more rules at once means cross reasoning.
- **Money characterization involved or not**: once you must "judge whether this money is compliant", slow thinking is mandatory.

All three metrics are **read directly from the request's structure, no model judgment needed**, so they cost nothing. In engineering, prefer such "free signals" — far more pragmatic than training a difficulty classifier.

A minimal working router:

```python
def route(q: str) -> Route:
    intent, conf = classifier.predict(q)      # small-model classification, millisecond-level
    if conf < 0.6:                            # gate: when unsure, hand it to a human
        return HUMAN(reason="low_confidence")
    if intent == "compliance":                # sensitive questions never land in a weak model
        return FLAGSHIP(agent=risk_agent)
    if intent == "transfer":
        return TRANSFER_AGENT(gate="hitl")
    if difficulty(q) == "hard":
        return FLAGSHIP(agent=wealth_agent)   # difficulty escalation
    return SMALL_MODEL(agent=service_agent)   # everything else goes to the small model
```

Five engineering constraints, each mapping to one class of real failure:

**① Routing must be front-loaded and lightweight.** Classification must happen at the entrance, using a millisecond-level small model, never the flagship — routing itself is overhead, and using the flagship to route means paying full price once for every request. `< 10 ms` is a reasonable order-of-magnitude reference; exceeding it means the classifier is too heavy.

**② Low confidence means fallback or escalate to a human.** The threshold lives in policy (0.6 in the case), not hard-coded in code. **When unsure, hand it to a human** — an order of magnitude safer than letting a weak model struggle through sensitive questions (the same design as Section 15.6's HITL thresholds).

**③ Routing must be observable.** Keep three things per routing decision: the classification result, the confidence, and the final destination. Once these three fields enter the trace, "why did this question get a bad answer" can be located directly as "misrouted" or "the model is not good enough" (Chapter 11's four-way error attribution uses its first branch here).

**④ Never let routing loop.** Two hard constraints: a route's target must not point back at itself; set a maximum hop count `max_hop` and cut immediately on detecting A→B→A. A routing loop shows up as "infinite retries + a compute avalanche" and is very hard to attribute after the fact — because every step looks reasonable.

**⑤ Every failure has a default branch.** Three fallbacks: a default Agent (general handling), safe wording (a conservative answer when judgment is impossible), and escalation to a human. **Any routing anomaly lands in the default branch; never throw the error at the user.** This is the same idea as the "default transition" in state-machine design: no state may exist without a transition.

A counterintuitive conclusion: **routing accuracy does not need to reach 0.99.** In the case, 0.96 accuracy, 8 ms latency, and a 5% escalation rate are already enough — because the cost of a misroute is absorbed by the fallback. Pursuing 0.99 usually means a larger classifier and latency up an order of magnitude, while the gain (misroutes from 4% down to 1%) cannot repay the latency loss. **The acceptance criterion for routing is "misroutes can be caught", not "no misroutes".**

One premise of this conclusion must be made explicit: **it holds only when "the downstream of a misroute has a fallback".** If a misroute's consequence is "a sensitive question lands in a weak model and its output goes straight to the customer", then 96% is nowhere near enough — because that 4% causes unacceptable losses. So the right approach is **setting the routing accuracy requirement by consequence tier**: ordinary service questions can live with 0.95; compliance questions must approach 1.0, achieved by "escalating to a human more often than not" — raise the threshold so everything uncertain lands with a human. **On sensitive paths, raising the escalation rate is more reliable than raising accuracy.**

This yields a general principle of routing design: **routing is not one classification; it is risk pricing.** Behind every edge sits an estimate of "how much a misroute costs"; thresholds should be back-derived from that estimate, not from "how good the classifier could get".

Anti-pattern list:

- Using the flagship for routing classification — cost times N, latency doubled.
- Routing by keywords only — the long tail escapes coverage, and two intents in one sentence break it.
- No fallback: a classifier timeout errors out the entire chain.
- Routing sensitive questions to weak models — that is a compliance incident, not a UX problem.

## 16.4 Reasoning Models

First, the verdict: **the reasoning budget is a resource we can allocate, not mysticism the model decides for itself.**

Separate three concepts first: training-time compute (a fait accompli), inference-time compute (the only lever you control), and the reasoning budget (how many reasoning tokens a single request may spend). The third is the engineering interface; the first two are constraints.

What happens inside a reasoning model is worth walking through in five steps, because each step maps to an engineering parameter:

```text
01 Question received         difficulty unknown → an external signal is needed (difficulty routing)
02 Internal long thinking    generates reasoning tokens → must be metered and capped
03 Self-check and correction backtracks and re-derives on contradiction → the main payoff of "thinking longer"
04 Budget exhausted          the budget ceiling is reached → "what to do on exhaustion" must be defined
05 Answer emitted            only the conclusion is emitted, thinking is invisible → audit trail must be stored separately
```

Step 03 is where the paradigm's real value lives: it gives the model a chance to overturn itself internally. Ordinary generation is "shaped in one pass"; a reasoning model "drafts — finds faults — rewrites", hence its clear advantage on multi-step derivation. But for that very reason it has **no advantage on single-step tasks** — nothing there to overturn, so the extra tokens are pure overhead.

Step 05 carries a governance implication that is easy to miss: **the thinking process is invisible but may contain internal rules.** Returning it verbatim to the customer leaks the playbook of "how we judge violations". The correct practice: store the thinking process in the audit log (for replay) and expose only conclusions and citations externally.

Draw a clear line between fits and non-fits:

| Fits slow thinking | Does not fit slow thinking |
|---|---|
| Multi-step reasoning, cross-clause analysis | Single-point retrieval, field fetch, format conversion |
| Requires calculation (amounts, time windows, ratios) | Real-time interaction (interrupted dialogue, streamed narration) |
| The conclusion carries accountability and needs an audit trail | High-concurrency long-tail requests |
| Evidence is retrievable (the clause was already recalled) | Evidence is missing (more thinking just means more confabulating) |

The last cell deserves its own emphasis: **slow thinking cures "insufficient reasoning", not "missing material".** If retrieval never recalled the clause, more budget only gets you confabulation — and more confident confabulation, because long thinking gives the model more room to talk itself into a story. So before raising the reasoning budget, confirm retrieval recall is healthy (Chapter 9, Chapter 17).

The same model, given 200 tokens to think versus 8,000 tokens to think, differs by a tier in quality. But "thinking more" has a cost, and the cost runs in both directions:

- **What should be fast became slow**: a balance check where the reasoning model spent 4,200 tokens, about 8 seconds, and ¥0.42. The answer sits in one query; the thinking was pure waste.
- **What should be slow became fast**: a cross-border proxy payment compliance call where the standard model answered in 0.8 seconds with "probably not a violation", missing the "aggregate within 7 days to the same payee" step — an instant reply with a wrong conclusion.

Four tiers of thinking depth form a cost—accuracy spectrum:

| Tier | Approach | Accuracy | Cost | Latency | Fits |
|---|---|---|---|---|---|
| Direct answer | Standard model | Baseline | Lowest | Sub-second | Balance checks, field fetch, format conversion |
| + CoT | Prompt asks for stepwise work | Slightly higher | Low | Seconds | Policy Q&A, summarization |
| Slow thinking | Reasoning model + internal long thinking | Higher | Mid-high | 5–10 s | Multi-clause cross determination |
| + Voting | Multiple samples, take the consistent answer | High | ×N | 10 s+ | High-risk characterization |

The case's measured results for three configurations (hard-question subset, 2026-11 snapshot, pedagogical calibration):

| Configuration | Accuracy | P95 latency | Cost (per 100 calls) |
|---|---|---|---|
| CoT | 0.61 | 1.2 s | ¥0.9 |
| Reasoning 6,000 | 0.80 | 8.6 s | ¥31 |
| Reasoning 6,000 + vote 3 | 0.86 | 11.4 s | ¥92 |

How to read it: from CoT to slow thinking, accuracy gains 19 points while cost grows 34 times; stacking voting on top gains 6 more points at another 3 times the cost. **Voting's marginal returns clearly diminish, so it belongs only in scenarios where "a wrong answer must be paid for".** That is also the criterion in finance: not "how hard is the question" but "how much does a wrong answer cost".

Budgets must be capped, and capped at three levels:

```yaml
# finbot/budget.yaml
reasoning_budget:
  trivial: 0          # no thinking budget
  normal: 1200
  hard: 6000          # hard per-call ceiling
timeout_ms: 15000     # on timeout, degrade to the CoT tier
per_user_daily: 80000 # per-user daily quota, anti-abuse
on_exceed: degrade_to_cot + alert   # exhausted → emit the current best answer and flag it "reasoning incomplete"
```

The three caps serve different needs: the per-call ceiling stops "one malicious long question thinking for 60 seconds"; the timeout degradation stops "users who cannot wait"; the daily quota stops "one account draining the budget". **Reasoning depth is a resource — and a new attack surface**; an uncapped reasoning budget hands attackers a free compute amplifier.

One detail of verification and voting deserves emphasis: **inconsistency is itself a signal.** Across three samples, two say violation and one says not — consistency 0.67, below the 0.8 threshold. The correct response is not "take the majority and ship it" but **escalating to human review**. Low consistency precisely means "the model has no grip on this question", and those are exactly the questions that most need human eyes. Treating consistency as a proxy for confidence is an extra gift reasoning models give engineering.

Caching is the other half of the cost ledger. In risk control, "the same class of transaction" repeats heavily, so cache keys must be semantic — do not cache the raw question; cache "rule version + transaction feature fingerprint". A 60% hit rate means inference cost is cut in half outright. But caches must carry the rule version: change a clause, and every related cache entry goes invalid. **A cache without version numbers is a classic cause of compliance incidents** — the regulation has updated, and the system still cites last year's conclusion.

Anti-patterns:

- Defaulting the whole site to a reasoning model ("it is more accurate anyway"): the bill grows 20 times, and customers complain about slowness.
- Voting three times on every request: cost times 3, while 90% of questions are right on the first sample.
- No cap: one long question eats a day's quota.
- Returning the internal thinking process verbatim to customers: leaks internal rules and scripts.

## 16.5 Model Composition in Practice

Assembling the previous three sections into a runnable production composition requires answering four questions: **who classifies, who answers, who falls back, who reviews.**

FinBot's answer is a four-layer structure:

| Layer | Role | Model | Trigger |
|---|---|---|---|
| Entrance | Intent + difficulty classification | 7B small model | All requests |
| Main force | Routine answers | 7B + LoRA | Clear intent, confidence ≥ 0.6 |
| Assault | Complex reasoning | Flagship / reasoning model | hard difficulty or sensitive intent |
| Review | High-risk characterization | Reasoning + vote 3 | Violation determination, discrepancy reconciliation |
| Fallback | Degraded continuation | General 7B | Flagship timeout / rate limit / error |

The complete configuration fits in one file:

```yaml
# finbot/models.yaml
classifier:
  model: tiny-bert
  gate: { conf_min: 0.6, on_low: human }
tiers:
  small:   { model: qwen2.5-7b,       cost: 0.002, p95_ms: 120 }
  tuned:   { model: qwen2.5-7b-lora,  cost: 0.003, p95_ms: 140, scope: fee_qa }
  flagship:{ model: flagship-pro,     cost: 0.060, p95_ms: 900 }
  reasoner:{ model: reasoner, budget: 6000, verify: vote@3 }
routing:
  fee_qa:    tuned
  balance:   small
  wealth:    flagship
  compliance: reasoner
fallback:
  chain: [flagship, small]
  on_fail: safe_answer + escalate
thinking:
  trivial: { model: small,  reasoning: off }
  normal:  { model: flagship, cot: true }
  hard:    { model: reasoner, budget: 6000, verify: vote@3 }
```

Four design points in this configuration are worth copying:

1. **The fallback chain is ordered**: flagship failure drops to the small model; small-model failure returns safe wording and escalates. Degradation is not "retry with another model"; it is "continue serving under a different quality bar" — the small model preserves "can answer", the flagship pursues "answers well".
2. **Classifier and answering model are separate**: classification runs on tiny-bert at near-zero cost and 8 ms latency; letting the answering model double as the classifier means paying full price first for every request.

3. **Thinking tiers and routing tiers share one difficulty signal**: "sent to the flagship" and "allowed to think slowly" become the same verdict, so you never see the contradictory combination of "routed to the small model yet asked for deep reasoning".
4. **Every tier carries measured cost and latency values**: numbers in the configuration are what let you reconcile accounts after launch; a configuration that only names models cannot support capacity planning.

Composition results (case framing, 2026-11 snapshot): against "all-flagship", cost drops about 30 times, P95 latency falls from 2.1 seconds to sub-second, and overall accuracy drops from 0.98 to around 0.96 — **trading 2 points of accuracy for 30 times the cost**. Whether that trade is worth it depends on which questions the 2 points fall on: on balance checks, not worth a second thought; on violation determination, absolutely not tradeable. So the first act of composition design is not configuring models — it is **circling out "the questions that must never be traded"** and letting them always take the highest tier.

This composition has three costs you must admit up front, or it will bite back three months after launch:

**First, one more thing to maintain.** Classifiers drift (new business, new phrasings), thresholds need periodic review, model versions upgrade separately. Against "one model for everything", the operations surface roughly doubles. So this composition's premise is **volume large enough to be worth it** — for a team with a few hundred requests a day, a single model plus caching is the better deal.

**Second, the failure surface widened.** With a single model, only one chain can break; after tiering, the classifier, the routing table, the four model tiers, and the fallback chain can each fail. The mitigation is keeping the fallback chain itself simple: allow only the straight line "flagship → small model → safe wording", and never embed routing logic inside the fallback.

**Third, the accounting got complicated.** Cost is no longer one unit price times volume; it accumulates per tier, plus classifier and retry overhead. This demands a cost field per tier in the configuration (like 16.5's `models.yaml`), or month-end reconciliation will not balance. Chapter 12's cost ledger exists precisely for such multi-tier structures.

## Chapter Summary

- Selection's first principle is "does this task deserve the flagship", not "which model is stronger"; the inflection point usually sits near a small model at 95% accuracy.
- Fine-tuning adds conventions and formats, not knowledge and reasoning; routing's acceptance criterion is "misroutes can be caught", not "no misroutes".
- The reasoning budget is an allocatable resource: cap it at three levels (per-call / timeout / daily quota), and send low-consistency cases to humans rather than taking the majority.
- **Remember it in one sentence**: send compute where a wrong answer costs the most; keep everything else simple.

## FinBot in Practice

FinBot's model-layer retrofit landed in three steps, each measuring before tuning (pedagogical calibration; numbers taken from the case setup).

**Step one, map the baseline.** Compare the three tiers horizontally on the golden set, yielding the conclusions of the table in 16.1: small model 0.91 / fine-tuned 0.95 / flagship 0.98. This step writes no routing code; it only answers "how big is the gap, and how much more does it cost".

**Step two, add specialization.** Run LoRA on exactly one high-frequency narrow task, "fee-rate Q&A" (rank 16, 2,000 samples). The reason for choosing it is not that it matters most, but that it has **the most fixed format, the most uniform conventions, and the most expensive errors** (a wrong fee rate triggers complaints directly). The retrofit cost a few hours on one GPU; the payoff was this task rising from 0.91 to 0.95 at only 50% more cost.

**Step three, install routing.** Launch the classifier + gating: confidence < 0.6 escalates to humans, sensitive intents force the flagship, hard difficulty escalates, everything else goes to the small model. Routing accuracy 0.96, latency 8 ms, escalation rate 5%.

The ledger after three steps (same golden set, before versus after):

| Metric | All-flagship | Tiered composition | Change |
|---|---|---|---|
| Overall accuracy | 0.98 | 0.96 | −2 points |
| Average cost per call | $0.060 | about $0.002 | about −30 times |
| P95 latency | 2.1 s | Sub-second | Markedly down |
| Daily bill (800,000 calls, scaled caliber, Appendix D F12) | $48,000 | Sharply down at the same scale | See above |

One more operational lesson worth recording: **the metric to add after the retrofit is the escalation rate, which is more sensitive than accuracy.** A sudden jump from 5% to 15% usually does not mean the model got worse; it means the upstream intent distribution shifted (say, a new product line launched and questions now contain phrasings the classifier has never seen). This signal appears days before accuracy moves, an early warning of classifier drift.

## Further Reading

- A full breakdown of cost structure (caching, prefix reuse, degradation chains): Chapter 12, "Cost and Caching"
- Attributing routing errors and the trace fields: Chapter 11, "Observability"
- Escalation thresholds and the interface design for human review: Chapter 15, "Security, Compliance, and Human-in-the-Loop"
- Driving selection with eval sets: Chapter 10, "Guardrails: Evaluation Engineering"
- The boundary between fine-tuning and retrieval (when to fix RAG instead of touching weights): Chapter 9, "Knowledge: Retrieval-Augmented Generation (RAG)"
