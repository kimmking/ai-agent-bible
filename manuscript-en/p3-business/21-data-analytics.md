<!-- translated from manuscript/p3-business/21-数据分析.md on 2026-11-20 -->
# Chapter 21 Data Analysis

> **Chapter overview**: Business curiosity often dies waiting in the scheduling queue. After this chapter, you should be able to build a self-serve analysis pipeline of "ask one question, get one chart and one conclusion": how the NL2SQL generate-validate-execute loop turns, how metric definitions are governed, and how every number gets a source.
> **Original lecture**: Part 2-16 (Data-analysis Agent)
> **Core takeaway**: **Give analysis capability back to the business — but every number must have a source, the source pinned to the conclusion; nobody signs off on black-box numbers.**

## 21.1 The Scenario and NL2SQL's Generate-Validate-Execute Loop

First, the verdict: **The bottleneck of analysis capability is not that nobody can write SQL — it is that the capability is locked inside the data team and the business has to queue.**

Analyst Xiaomei's day: 09:30 she asks in the group chat "conversion rates by channel last quarter, side by side"; 09:31 she anxiously @s the data team; 11:40 the data team replies "the tables are in the warehouse, I will write the SQL"; 15:20 they hand her a CSV and let her draw the chart herself; 17:00 the definitions do not line up, recompute. A whole day passes and one question still has not closed the loop.

The diagnosis has exactly three lines, each with one engineering fix:

| Symptom | Root cause | Fix |
|---|---|---|
| Data-request queues | One ticket per question, delivered two days later | NL2SQL lets the business ask directly |
| SQL barrier too high | The business cannot read SQL and must wait to be fed | Natural language in, charts and conclusions out |
| Everyone has their own definition | Metric definitions scattered across documents and heads | Definitions registered centrally on the Agent side |

The data-analysis Agent's capability has five blocks: NL2SQL, self-serve BI (dimension drill-down), automatic charts, anomaly insight (proactive flags on swings and inflection points), data validation (early warning on bad data). It interlocks with two kinds of infrastructure: upward to the data warehouse for fetching, and alongside a vector store for semantic retrieval — the business meaning of tables and fields, and Q&A over historical definitions, are all retrieval targets.

By degree of automation there are three tiers; which one to pick depends on data-governance maturity and question repeatability:

| Tier | Composition | Validation | Fit |
|---|---|---|---|
| Queued data requests | Human-written SQL, hand-drawn charts | By people | Low frequency, ad hoc |
| NL2SQL self-serve | Single model converts to SQL, fixed questions | Weak | Faster data fetching |
| Analysis Agent | Query + chart + narrative in one | Strong | Business self-serve, production |

The second tier fits repeated fetching where "the question phrasing is fixed and the schema is stable"; for business self-serve to hold, the third tier's validation and definition governance are indispensable — **the asker cannot read SQL, which means nobody would catch the errors either; validation must be supplied by the system**. A higher-spec form is three Agents — fetching, modeling, narrative — dividing the work; it suits teams with heavy reporting volume, its control structure matches this chapter's, and this chapter does not expand on it.

### 21.1.1 The Six-Step Loop: Generate, Validate, Execute

The core workflow is a six-step loop, shown in Figure 21-1. **The key is not generation; it is the three gates after generation** — static validation, sandbox trial execution, quality gate — only when all pass may the result be handed to a human.

![Figure 21-1 The NL2SQL generate-validate-execute loop](../../figures-en/fig-21-1.svg)

The discipline of each of the six steps:

1. **Understand and retrieve**: translate the business question into metrics and dimensions, and retrieve related tables and definition records from the vector store. This step decides all downstream quality — retrieve the wrong table and the SQL is wrong no matter how pretty. The output of translation is a structured query intent (metrics, dimensions, time window, filters), not a jump straight to SQL text: having the business confirm the intent structure's time window and definition first is far cheaper than regenerating after the fact.
2. **Generate SQL**: generate read-only queries only; the time window, dimensions, and filters must appear explicitly in the SQL — implicit defaults are not allowed.

3. **Static validation**: table whitelist, forbidden-column checks, syntax and definition assertions — all decidable rules, no model opinion involved. The validator does not depend on model judgment; it only accepts rules — which guarantees that the same SQL validated at any time yields the same conclusion.
4. **Sandbox trial execution**: read-only credentials, add LIMIT, EXPLAIN first to see the execution plan, timeout circuit-breaker — this protects not only security but the warehouse itself. A full-table scan with no time boundary harms the warehouse no less than a security incident.
5. **Fetch and chart**: first pass the data-quality gate (Section 21.2), then generate charts automatically.
6. **Narrate and conclude**: conclusions phrased in business language, every one carrying its data source.

There is also a failure loop on the ring: if static validation or trial execution fails, **return to the generation step with the error message and retry, at most three times** — the error message (which table it did not recognize, which column does not exist) is the most effective input for fixing the SQL; throwing it away leaves the model guessing blind. After three failures, route to a human to confirm the definitions; no more retries.

One complete run starts from an operator's "conversion rates by channel last quarter, side by side": NL2SQL generates `SELECT channel, conv_rate ...`, static validation hits the authorized datasets, trial execution returns 23 rows, line and bar charts are generated automatically, and the conclusion is "social-media channel +8.2pt quarter over quarter", with the source table name pinned after it. **Question in, conclusion out; the SQL in between is visible, understandable, and checkable by the user.**

### 21.1.2 Generation Is Not Release

The most dangerous one-line summary of NL2SQL is "generated ≠ released". That the model's SQL is syntactically correct and logically smooth does not mean it is entitled to execute:

```python
# sql-guard — after SQL generation, pass the safety gate first (echoes Chapter 15)
allow_tables = ["dwd_channel_uv", "dim_user"]     # table whitelist: authorized datasets
deny_tables  = ["user_pii", "credit_score"]       # table blacklist: sensitive tables, forbidden
deny_columns = ["id_card", "phone", "salary"]     # column blacklist: sensitive fields, forbidden
sql = parse(generated_sql)                        # parse into an AST first; no string matching
assert sql.statement_type == "SELECT"             # statement-type assertion: SELECT only
assert _tables(sql) <= set(allow_tables)          # table whitelist: every table touched sits in the authorized set
assert not (_tables(sql) & set(deny_tables))      # table blacklist: not one may appear
assert not (_columns(sql) & set(deny_columns))    # column blacklist: not one may appear
# Over-privileged queries are intercepted before execution, return "no permission", and are written to the audit log
```

This gate is pure rule judgment: table whitelist, column blacklist, statement-type assertion (SELECT only). **Do not rely on the model's "self-restraint"** — writing "query authorized tables only" in the prompt is not a defense; the defense lives in the validator before execution.

### 21.1.3 When Not to Use It

Four kinds of scenarios should not adopt NL2SQL; the test is "if it goes wrong, would anyone notice":

- Data not yet governed, definitions in conflict with each other — the Agent will only automate the chaos, and every number it outputs is untrustworthy.
- Rigorous statistical testing required (significance, causal inference) — the Agent cannot provide it; this analysis must be human work; see Section 21.5.
- Compliance unapproved, sensitive data must not leave — before the gates are built, do not open it.
- Very-large-scale ad-hoc queries — performance and cost cannot carry it; route to pre-aggregated fixed reports.

## 21.2 Workflow: Self-Serve Analysis

First, the verdict: **The trustworthiness of self-serve analysis is decided by two things — definitions unified on the Agent side, and bad data stopped short of the conclusion.**

### 21.2.1 Self-Serve BI: Drill-Down Runs the Same Loop

Self-serve BI extends NL2SQL: the business clicks a dimension on a chart and drills down (from "channel" to "city distribution of one channel"); every drill-down is in essence a new query — only the question is generated by the click event, and the parameters ride on the current chart state. The engineering meaning: **drill-down needs no second pipeline** — it reuses the same generate-validate-execute loop, and the SQL produced by drill-down passes the same gates and leaves the same audit trail.

This reuse has one governance benefit: every "look one level deeper" by the business is an explicit, recorded query act. Permission is not coarsely controlled by "can you use the tool"; it is audited by what each individual query actually hits.

### 21.2.2 Definition Governance: Register, Do Not Agree Orally

"Conversion rate" may mean different things to marketing, operations, and product: is the denominator impressions or clicks, are new customers included or not. With definitions unaligned, every number self-serve analysis outputs triggers a second round of arguing — precisely what self-serve analysis exists to eliminate.

The fix is registering the definitions into the Agent: one record per metric — name, definition, numerator and denominator, default time window, owner. When retrieving the schema, retrieve the definition records alongside; when generating SQL, write the numerator and denominator per the registered definition. When the business asks for "conversion rate", the Agent answers with the registered definition and proactively shows "which definition I computed"; ⚠ ownership of the definition registry belongs to the data team — the business may propose changes but may not edit directly; this governance rule must precede the tool's launch.

### 21.2.3 The Data-Quality Gate: Garbage In, Charts Explode

Check the data before charting; three checks suffice:

```text
# dq-check — data-quality validation before charting
null_rate > 0.2      → alert: missing too high, no chart
dup_rate > 0.05      → alert: duplication abnormal, no chart
range(conv) not in [0,1] → alert: definition broken, no chart
# If the quality gate fails: no chart, no conclusion
```

These three thresholds are demonstration values; actual values are set per each dataset's historical distribution. The gate's value is not how much bad data it catches; it is **moving the accountability chain for "the numbers look weird" forward**: the chart the business sees either carries a quality-check-passed mark, or explicitly says "this batch has missing data; the conclusions below are for reference only" — never a third state of "looks normal but is rotten underneath".

### 21.2.4 The Disciplines of Charts and Insights

Automatic charting has two disciplines. One is a **unified color convention**: the same metric keeps the same color across all charts, and abnormal series (drops, threshold breaches) always use the alert color — color is not aesthetics; it is cognitive cost, and the business tracks numbers across charts precisely by color consistency. Two is **charts must be self-explanatory**: every chart carries its time window, dimensions, and filters; without these three, the chart is not evidence, it is decoration.

Anomaly insight is self-serve analysis's incremental value: the Agent proactively flags "why did this line rise". But hold the boundary — **flagging anomalies is retrieval and comparison; explaining causes needs business knowledge**. The Agent's output should be factual statements like "+8.2pt quarter over quarter, the change point is date X, campaign Y ran in the same period", not causal assertions like "because the marketing strategy worked".

**Anti-pattern: counting only the exposed audience.** The moment an insight's denominator quietly shifts (from "the split-test audience" to "the audience that clicked"), the trend conclusion loses comparability. The denominator must appear explicitly in the SQL and the chart notes; this is part of definition governance.

## 21.3 Workflow: Automated Reports

First, the verdict: **The value of automated reports is not writing fast; it is that every number can be drilled back to its origin.**

The generation pipeline for weekly and monthly reports: the template defines the section structure → fetch numbers section by section (reusing the execution loop from Section 21.1) → fill and generate the narrative → number-source verification → output. Across the whole pipeline, the model is responsible only for narrative, **not for producing numbers** — all numbers come from the result sets returned by the execution loop; what the model does is organize those numbers into prose.

This division of labor deserves expansion: letting the model "write the report looking at the result set" and letting the model "invent the numbers itself" are two entirely different risks. The former errs in expression (proofreadable); the latter errs in fact (unprovable). So the fetching step of the report pipeline must be structured — each section declares which metrics and which time window it needs; fetched results are injected into the context as tables; during narrative generation the model may only cite numbers from the tables. A narrative validator then runs a number comparison: every number in the report text must be found verbatim in the result set; if not found, that sentence is rewritten.

Number sourcing is the report's hard constraint, isomorphic to the citation tracing of Chapter 9 "Knowledge: Retrieval-Augmented Generation (RAG)":

```text
bot › Social-media channel conversion rate 12.4%  [#dwd_channel_uv]
bot › +8.2pt quarter over quarter                  [#dim_date_2026Q2]
# Click the source to drill back to the raw table and the definition record
```

Every number carries its source table (or metric ID), and clicking drills back to the raw data and the definition record. This discipline turns the report from "a document that must be reviewed" into "a string of verifiable queries" — the reviewer no longer cross-checks number by number; they spot-check by drilling back.

The engineering form of the report template is structured configuration: section → metric ID → narrative requirements. The template goes into version control; template changes go through review — the same discipline as Documentation Engineering in Chapter 2. **Anti-pattern: letting the model improvise the report structure** — a free structure means the same weekly report grows two different shapes two weeks apart, and quarter-over-quarter comparisons lose comparability.

## 21.4 Guardrails: Dataset Authorization, Field Masking, SQL Audit

First, the verdict: **Three layers of guardrails, none can be skipped — dataset authorization governs scope, field masking governs granularity, SQL audit governs traceability.**

Explicit requirements (non-negotiable):

- Never expose the full warehouse; the business queries authorized datasets only, filtered by role and tenant.
- Sensitive fields leave masked — phone numbers return only the tail digits (e.g. *5688); ID numbers and credit scores never leave in detail.
- Every generated SQL is fully audited and retained: who asked what when, and which queries executed.

One judgment to be confirmed: ⚠ which datasets may be authorized for business self-serve querying, and down to what role granularity, must follow the institution's data-classification and authorization review conclusions; the three-layer structure in this section is the common framework — the concrete lists are not.

| Layer | Mechanism | What it stops |
|---|---|---|
| Dataset authorization | Whitelist + role filtering | Walking off with any table |
| Field masking | Mask at the egress, unified templates | Sensitive fields leaking in detail |
| SQL audit | Full audit trail + alerts on abnormal queries | No way to trace afterward |

The order of the three layers expresses defense in depth: the authorization layer stops the vast majority of risk, the masking layer handles datasets that still contain sensitive fields inside the authorized scope, and the audit layer blocks nothing but makes everything traceable. **Anti-pattern: prompt-level constraints only** — writing "do not query user-privacy tables" in the prompt is pierced by one injection; it is the error Chapter 15 hammers on repeatedly, and the data-analysis scenario has the highest relapse rate, because warehouses simply have too many sensitive tables.

The masking implementation location is worth stressing too: **masking must happen at the egress, not via SQL rewriting**. Trying to have the model "generate SQL with masking functions baked in" is unreliable — the model may miss a column, and the cost of a missed column lands directly on the data subject. The right way is a unified masking pipeline at the query egress, with masking policies configured per column; no matter how the SQL is written, it cannot escape that pipeline.

## 21.5 Metrics and Traps: The Hallucinated-Number Defense

First, the verdict: **The data-analysis Agent's most lethal failure is not failing to answer — it is producing a fluent, specific number with no source.**

| Metric | Definition | Gate reference |
|---|---|---|
| Query accuracy | Share of queries whose results are correct | Gold-set regression |
| SQL executability | Share passing static validation and trial execution | Start at ≥ 0.95 |
| Business adoption rate | Share of generated conclusions actually used by the business | Trend monitoring |
| Over-privileged query count | Over-privileged attempts stopped by the gate | Stays at 0; any nonzero triggers review |

How to evaluate query accuracy: the gold set collects "question + correct answer" pairs, with answers precomputed by the data team. Cover three kinds of hard cases — time boundaries (is "last quarter" the calendar quarter or the last 90 days), definition ambiguity (two departments each have their own "conversion rate"), and empty results (when nothing matches, answer "no data" instead of inventing). The third kind is the easiest to miss in evaluation and the most dangerous: **empty results are where hallucinated numbers breed**.

The business adoption rate is the only one of the four metrics that looks at "people": are the generated conclusions actually picked up by the business. It lags and it is noisy, but it exposes two problems pure technical metrics cannot see — one, the questions are poor (the business itself does not know what to ask), two, the conclusions are usable but the wording is not human. When adoption keeps sliding, first find at which step users leave: closing the tab upon seeing SQL means explainability failed; reading the conclusion and asking no follow-ups is true adoption. The fix usually lies not in the model but in the completeness of the definition registry and the templates for conclusion wording.

The defense against hallucinated numbers is a single rule, worth writing as an iron law: **every number must have a source; a number without a source does not enter conclusions.** It lands as a hard constraint on the generation side — every number slot in the narrative template must be bound to a field of the result set returned by the execution loop; unbound, the answer is refused. This iron law and the risk-control chapter's "every conclusion hangs on an evidence ID" (Chapter 20) are the same idea mirrored in two departments: **the evidence chain exists not for formal good looks but so that errors can be localized to one specific query.**

One boundary to state honestly: the Agent cannot do statistical testing. "Channel A is 8.2pt higher than channel B" is a factual statement; "channel A significantly outperforms B" is a statistical conclusion requiring significance testing and sample-size support. In the self-serve analysis Agent's output, the former is automatic, the latter must be handed to an analyst — write this boundary into the product wording and into the evaluation.

## Chapter Summary

- Generated ≠ released: NL2SQL's quality is decided by the three gates after generation — static validation, sandbox trial execution, quality gate; failures loop back with the error message, at most three times.
- Definitions are registered, not agreed orally; every number must have a source — nobody signs off on black-box numbers; only drill-back-able numbers are auditable.
- Three layers of guardrails: dataset authorization governs scope, field masking governs granularity, SQL audit governs traceability — missing one layer is running naked.
- **One sentence to remember**: ask one question, get one chart and one conclusion — the source must be pinned to the back of the conclusion.

## FinBot in Practice

The data-analysis department borrows the FinBot base: what changes is the tool surface, what stays is the discipline. FinBot's three read-only query tools become three authorized-dataset queries; FinBot's "conclusions must carry evidence IDs" becomes "every number must have a source"; FinBot's `need_human` exit becomes "uncertain definitions route to the data team for confirmation". The control flow and audit-trail mechanisms change zero.

```yaml
# dataagent.yaml — derived from finbot/harness.yaml
tools:
  datasets: [dwd_channel_uv, dim_user]   # authorized datasets, whitelist
  mask: pii                              # mask at the egress
loop:
  max_retry: 3                           # upper bound for validation / execution retries
  exit:
    - task_done: "answer.all_number_sourced"
    - need_human: "metric.ambiguous or dataset.unauthorized"
audit:
  sql_log: full                          # full SQL audit trail
```

The data-analysis department's differences condense into one configuration card:

| Config-card element | The data-analysis department's value |
|---|---|
| Workflow difference unique to it | The NL2SQL three-gate chain plus number drill-back (21.1.2 / 21.3): statement-type assertion permitting only SELECT → table whitelist → column blacklist, all judged in the validator before execution, and every number can drill back to its definition record |
| Key guardrail parameters | `deny_columns = ["id_card", "phone", "salary"]` and `allow_tables = ["dwd_channel_uv", "dim_user"]` — the defense line is the validator before execution, not the prompt |
| Metric caliber | SQL executability ≠ conclusion correctness: the former is the share passing validation and trial execution (start at ≥ 0.95), the latter relies on golden-set regression; report the two metrics separately (21.5) |

In the first month after launch, watch three numbers (sample figures, not production-measured, snapshot 2026-11): SQL executability 98%, the data team's ticket volume down an order of magnitude, and the business adoption rate starting to climb once the definition registry was completed.

The most valuable feedback left by that first-month definition dispute: two departments argued over "conversion rate", each opened the metric ID on their conclusion, and found they had been computing two different registered definitions — **the argument converged from "whose number is right" to "which metric ID to use"**, then went through the definition-change review to settle the master definition, rather than each computing their own (pedagogical caliber).

## Further Reading

- The full mechanism of retrieval, chunking, and citation tracing: Chapter 9 "Knowledge: Retrieval-Augmented Generation (RAG)"
- Tool-surface permission tiers and the three sandbox tiers: Chapter 5 "Pillar Two: Tool Engineering"
- Defense in depth against prompt injection and least privilege: Chapter 15 "Security, Compliance, and Human-in-the-Loop"
- Universal methods for attribution, noise, and significance: Chapter 14 "Online Evaluation"
- Disciplines for downstream use of insight conclusions: Chapter 18 "Market Growth"
