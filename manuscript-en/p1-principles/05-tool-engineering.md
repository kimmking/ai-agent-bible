<!-- translated from manuscript/p1-principles/05-工具工程.md on 2026-11-20 -->

# Chapter 5 Pillar Two: Tool Engineering

> **Chapter guide**: after reading this chapter, you should be able to design an action space for an Agent — which capabilities to expose, how to grade them, how to write descriptions, and under what conditions the system must stop and wait for a human. Tools are the Agent's hands; the action space is both a capability boundary and an attack surface.
> **Original lecture**: Part 1-07 (Tools & Action Space)
> **Core conclusion**: **tools are not a "the more the better" collection of interfaces but a capability contract with side-effect grades; description quality decides the correct-selection rate, and grading decides whether you dare let it run.**

## 5.1 Designing the Action Space

First, the verdict: **the size of the action space does not determine an Agent's capability; the shape of the action space does.**

A pure language model's predicament is concrete: it can tell you the algorithm for a balance but cannot check the balance; it suggests you do it in the app but never actually touches the data. It has all three traits: text-only output (the world is read-only to it), no view of real-time state (without calling an API it does not know the current situation), and zero side effects (ten thousand sentences change nothing in reality).

Tools are what supply these three. A tool is the combination of three things:

| Component | Contents | Without it |
|---|---|---|
| Signature | Name, parameters, returns | The model does not know what to pass |
| Description | Natural-language statement of purpose | The model does not know when to use it |
| Side-effect grade | Read / write / dangerous | The guardrail does not know how strict to be |

With all three in place, the model knows "when to use it, how to fill the parameters, how big the consequences are." Missing any one, the tool is unusable — note "unusable," not merely "awkward."

### 5.1.1 Granularity: Coarse Tools Cost Fewer Turns, Fine Tools Stay Controllable

The first decision in designing an action space is granularity. The same capability can be one coarse tool or several fine tools:

| Option | Turns | Controllability | Mis-selection rate | Fits |
|---|---|---|---|---|
| Coarse tool (one universal function does it all) | Few | Low | High (many parameters, mushy semantics) | Internal debugging, throwaway scripts |
| Medium granularity (split by business action) | Medium | Medium | Low | Production systems |
| Fine tools (split by atomic operation) | Many | High | Lowest | High risk, step-by-step auditing required |

The temptation of the coarse tool is "one function solves everything"; the price is parameters that keep growing and descriptions that keep getting vaguer, until it becomes a black hole the model never selects correctly. The courseware's verdict is direct: **atoms beat composites — split capabilities into small, stable atomic tools and let the model compose and orchestrate them itself.**

Three benefits of atomic tools:

- **Single responsibility**: one tool does one thing, describable in one sentence.
- **Stable signature**: parameters do not bloat with requirements, so evaluation stays meaningful.
- **Composable**: multi-step orchestration is done by the model, not hard-coded inside the tool.

A concrete comparison. Early FinBot had one coarse tool `investigate(account_id, days, include_rules, format, deep)` — five parameters, and the model often passed `format` and `deep` wrong. After splitting into three atomic tools, the trajectory became `query_account` → `query_transactions` → `search_rules`, every step auditable, and the mis-selection rate fell with it.

The price is more turns: a coarse tool finishes in one turn, atomic tools take three. In most scenarios the trade is worth it — **the cost of two extra turns is far below the cost of one silent error.**

But do not split everything to the finest grain either. The yardstick is "what happens when this tool fails":

| Scenario | Suggested granularity | Reason |
|---|---|---|
| Read-only queries, verifiable results | Medium is enough | A wrong call can be corrected next beat |
| State-changing operations | Fine | Every step must be auditable and rollback-capable |
| High-frequency, low-risk | Slightly coarse | Saving turns is saving cost |
| Low-frequency, high-risk | Finest | A gate on every step |

All four compress to one sentence: **split fine where risk is high, merge where risk is low.** Granularity is a means of allocating risk budget, not abstract purism.

### 5.1.2 Exposure Principles

Four judgments govern "what to expose," each paired with a specific pit:

| Question | Answer | Pit |
|---|---|---|
| Expose the full API? | Expose only what the task needs | Exposing everything enlarges the attack surface |
| What about dangerous actions | Tag dangerous + HITL | Untagged, nobody knows to block it |
| Where do parameters come from | Fill from context and memory; never guess | Letting the model guess parameters guarantees hallucination |
| Worried about injection | Treat tool output as data, not instructions | Executing return values as instructions |

The third row deserves expanding. The model has no "look it up, then fill" ability — it can only search the context. So a parameter **must** be findable in context, or defaultable inside the tool. If a required parameter does not exist in context, the model will certainly invent one.

The right design is one of two: either look it up before the call and write it into scratch (Chapter 4's write-time), or give the parameter a safe default and state it explicitly in the description. **Never let a required parameter depend on the model's memory.**

### 5.1.3 The Shape of the Action Space

Granularity plus the exposure principles decide the "shape" of the action space. Three typical shapes, matching very different system maturities:

| Shape | Traits | Advantage | Risk |
|---|---|---|---|
| Wide and shallow | Twenty peer tools, all directly callable | Full coverage, quick start | Hard choices, high mis-selection |
| Narrow and deep | Three to five tools, lots of internal orchestration | High correct-selection rate | Poor flexibility; any requirement change means changing tools |
| Layered | Few entry tools + internal sub-tools | Simple front end, controllable back end | Inter-layer contracts must be designed |

Most production systems converge on the third: expose only a few semantically clear entries (query account, query transactions, search rules) and decompose internally on demand. The model faces few options, and capability is not discounted.

A usable rule of thumb: **past ten tools, the mis-selection rate climbs noticeably.** The threshold is not absolute, but it explains a common pattern — every tool a team adds nudges the overall usable rate down a little. Adding tools is not free.

So before adding a tool, ask three questions: can existing tools compose this capability? Is the capability a "must" or a "nice to have"? Will adding it blur another tool's trigger scenario? Pass all three, then write the description.

## 5.2 The Three Grades: Read / Write / Dangerous

The verdict: **the side-effect grade is not a taxonomy; it is the switch that sets guardrail strength.**

The three grades, their definitions and default treatment:

| Grade | Definition | Default action | Logging | Gate |
|---|---|---|---|---|
| Read | Query, retrieval, no side effects | Pass automatically | Log the call | None |
| Write | Modify data, send messages, reversible | Execute after validation | Audit log | Parameter validation + permissions |
| Dangerous | Transfers, deletions, privilege-overreaching operations | Refuse unless confirmed | Full audit trail | Mandatory HITL |

Grading has exactly one criterion: **are the consequences reversible?** Reversible writes (editing a note, sending a notification) go to write; irreversible ones (transfers, dropping a database, freezing an account) must be dangerous.

![Figure 5-1 The three tool grades and the HITL gate](../../figures-en/fig-5-1.svg)

In code it is one tag:

```python
TOOLS = [
    Tool("query_balance", level="read"),
    Tool("request_otp",   level="write"),
    Tool("transfer",      level="dangerous"),   # must be human-in-the-loop
]
```

That one tag drives the entire pipeline: what the prompt says, which gate runs before execution, what granularity the logs record, how evaluation scores. **It is declarative, not imperative** — the developer only declares "this is a dangerous action"; interception is implemented uniformly by the harness, not left to each tool to remember to check.

### 5.2.1 FinBot's Six Tools

In Chapter 1 FinBot had only three read-only tools (`query_account` / `query_transactions` / `search_rules`) — that was the risk-control investigation version. The customer-service version grows to six:

| Tool | Grade | Purpose | Gate |
|---|---|---|---|
| `query_balance` | read | Balance lookup | None |
| `query_transactions` | read | Transaction lookup, capped at 200 rows per call | None |
| `search_rules` | read | Retrieve rules and precedents | None |
| `request_otp` | write | Send an OTP | Rate limit |
| `update_contact` | write | Update contact details | Value validation |
| `transfer` | dangerous | Transfer money | Mandatory HITL |

Scale and quality: **6 tools, 96% call success rate, 4% mis-selection rate, 100% of dangerous-grade calls through HITL** (two weeks in production). Of the four numbers, the last two matter most — a 4% mis-selection rate says the descriptions are decent, and 100% of dangerous-grade calls through the gate says grading actually works, rather than being "specified but not implemented."

Why does the customer-service version need write tools while the risk-control investigation version does not? Because their failure costs differ. The investigation version only produces reports; a wrong output is still human-detectable. The customer-service version updates contact details and sends OTPs; a mistake hits the user directly. **Same foundation, different business actions, different action spaces** — this is the shared starting point of the four department scenarios in Chapters 18 through 21.

### 5.2.2 A First Look at Allowlists and Sandboxes

Above grading sit two harder constraints, expanded in Chapter 15 and Chapter 31; here we build the intuition:

- **Allowlist**: the set of callable tool names is an enumeration; any tool name the model outputs that is not on the list is rejected outright. It blocks "the model inventing tools" — prompt-side constraints cannot stop that kind of hallucination.
- **Sandbox**: the tool's execution environment is restricted (read-only filesystem, no network, limited directories). It blocks "the tool itself being abused" and is orthogonal to grading.

Remember the division of labor this way: **the allowlist governs "may it be called at all"; the sandbox governs "once called, what can it touch."** One guards the entrance; the other guards the boundary.

### 5.2.3 Declarative vs. Imperative

Grading has two implementation styles, and the difference is large:

```python
# Imperative: each tool remembers to check for itself (fragile)
def transfer(amount, to):
    if not current_user.can_approve("transfer"):
        raise Error("needs approval")
    ...

# Declarative: the tool only declares its grade; interception is done uniformly by the harness (reliable)
Tool("transfer", level="dangerous")
```

The imperative problem is not writing it wrong; it is that **you cannot possibly write it right everywhere**. With enough tools, one always skips the check; after one refactor, one always forgets to sync. The declarative style converges the concern into one place: the executor consults the registry before every call, and a dangerous grade goes to the gate.

This extends the Chapter 2 discipline: **anything expressible as a declaration should not live in implementation.** Implementations change; declarations do not.

Grading also serves evaluation. With grades in place, the eval set can sample by grade: read-only tools are scored on correct-selection and parameter accuracy; dangerous tools on block rate — **a dangerous tool's metric is not "success rate" but "block rate"**, because successfully executing one unapproved transfer is an incident, not an achievement.

## 5.3 How to Write Tool Descriptions

The verdict: **description quality equals correct-selection rate; the most underrated piece of Tool Engineering is writing descriptions.**

Start with the incident. FinBot had two tools whose descriptions were nearly identical; the model kept picking wrong and also hallucinated parameters:

```yaml
desc: "get user money"        # vague; the model mis-selects
param: amount=??              # hallucinates a field that does not exist
```

The fix is three things at once: state the purpose explicitly, list the parameters clearly, spell out the constraints. A good description looks roughly like this:

```yaml
query_balance:
  Purpose: look up the balance of a specified account (read-only)
  Parameters: account_id (required, string)
  Returns: amount (number, unit: yuan)
  When to use: the user asks "how much money" or "what is the balance"
```

Four lines covering four things: **a one-sentence purpose (unambiguous), parameter constraints (type + required), the return structure (easy to parse), the trigger scenario (when to call).** The last line is the easiest to skip and contributes the most to correct selection — because when choosing a tool the model asks "which one should I use now," not "what can this tool do."

### 5.3.1 The Parameter Schema

```json
{
  "name": "query_balance",
  "params": {
    "account_id": {"type": "string", "required": true}
  },
  "returns": {"amount": "number"},
  "side_effect": "read"
}
```

Four disciplines: strong typing (parameters can be validated), explicit returns (easy for the model to parse), a side-effect tag (decides the guardrail), a stable signature (only then are calls stable).

Strong typing pays off before execution: if `account_id` arrives as a number, the validation layer rejects it outright and returns a structured error, and the model fixes itself next beat. Without types, the same error becomes a real failed lookup.

### 5.3.2 Error Messages Are Also an Interface

Tool failure returns are often written as one line, `error: "failed"` — a waste. A good error message carries four fields:

| Field | Purpose | Example |
|---|---|---|
| `code` | Machine-decidable | `TIMEOUT` / `INVALID_ARG` / `FORBIDDEN` |
| `message` | Human-readable | `Query timed out; retried once` |
| `retryable` | Whether retrying is worthwhile | `false` |
| `hint` | Suggestion for the next step | `Switch to querying in batches by time window` |

The fourth is the key. `hint` is written for the model — it tells the next beat what to do directly, instead of letting the model invent a strategy (Chapter 3's 19-retry loop existed precisely because the error message lacked this field).

**An error message is the tool's second conversation with the model.** Written well, one failure self-heals; written poorly, failure becomes a loop.

### 5.3.3 The Token Account

Descriptions are not free text. The courseware's comparison is concrete: 200 lines of long description cost about 4k tokens; "signature + one-line purpose" costs about 1.2k. In a 12-beat loop, this item saves not 2.8k but 33.6k.

And short descriptions lower the mis-selection rate at the same time — **fewer distractors, sharper choices.** This matches Chapter 4's budget conclusion: tools are a one-time investment paid every turn, worth trimming again and again.

### 5.3.4 Four Description Anti-Patterns

| Anti-pattern | What it looks like | Consequence | Fix |
|---|---|---|---|
| Vague verbs | "Get user info" | Indistinguishable from adjacent tools | Be specific: balance lookup / transaction lookup / rules search |
| Missing trigger scenario | States capability, not when to use | The model calls at the wrong moment | Add a "when to use" line |
| Unconstrained parameters | Says "amount" with no unit | Yuan and cents mixed up — off by 100x | Type + unit + range |
| Descriptions copied from each other | Two tool descriptions 80% identical | Mis-selection rate spikes | Put the differentiator on the first line |

The fourth is the most common because it comes from copy-paste. Two account tools (one for balance, one for account-opening info) with near-identical descriptions leave the model guessing from the name alone.

The generic fix for such conflicts has three steps: first, lift the differentiator to the description's first line ("this tool returns only the balance, not account-opening info"); second, write mutually exclusive example triggers ("how much money" → the former, "when was the account opened" → the latter); third, add a group of questions to the eval set built specifically to separate the two. After the three steps, mis-selection drops visibly.

### 5.3.5 Division of Labor Between Tools and Prompts

An easy trap: putting a tool's usage rules into the system prompt instead of into the tool description.

The two are consumed at different moments. system is a global constraint read every turn; a tool description is local documentation the model reads closely at selection time. Write "`query_transactions` returns at most 200 rows per call" in system and the model may not connect it while choosing; write it in the description and it sits beside the decision point.

The principle: **everything about one tool goes in that tool's description; everything global goes in system.** Mixing the two leaves both incomplete.

## 5.4 The Function Calling Mechanism

The verdict: **Function Calling is not mysterious: the model outputs a structured "call intent," and execution authority stays with the harness.**

The six beats of one call:

| Beat | Action | Who |
|---|---|---|
| ① intent | Decide external capability is needed | Model |
| ② match | Pick one from the tool list | Model |
| ③ fill | Fill parameters (taken from context) | Model |
| ④ gate | Validate types, permissions, side effects | harness |
| ⑤ execute | Actually call | harness |
| ⑥ parse | Parse the result, write back to state | harness |

Of the six beats, only the first three are the model's work; the last three are code. That ratio dispels a common misconception: **"the model failed to call the tool" is, most of the time, not the model's fault — beats ④⑤⑥ were done poorly.**

Three typical failure modes, each handled differently:

| Failure | Symptom | Handling |
|---|---|---|
| Parameter hallucination | Fills nonexistent fields or guesses values | Strict schema validation + take parameters from context |
| Wrong tool selected | Two tools with similar descriptions | Rewrite descriptions; make trigger scenarios explicit |
| Parallel runaway | Fires several dependent calls at once | Declare dependencies; serialize dependent calls |

The third is the most hidden. In one beat the model may fire "query balance" and "transfer" together, the latter depending on the former. The harness must recognize dependencies and force ordering — usually by merging dependent tools into one composite tool, or declaring explicitly in the prompt "query first, then transfer."

The retry policy lives on the harness side too: retryable errors (timeouts, rate limits) retry once; non-retryable ones (bad parameters, privilege overreach) return the error to the model immediately. **The retry count is a hard ceiling, not the model's option** — the direct landing point of Chapter 3's lesson.

One line on the relation to MCP: MCP is the standardized protocol for tool access, solving "where tools come from and how they register," while this chapter is about "how tools are designed and graded." The two do not conflict (Chapter 17).

### 5.4.1 What One Call Looks Like in the Message Sequence

Function Calling is, in substance, a few rounds of message splicing. Spread the sequence out and much of the mysticism disappears:

```text
assistant → tool_call: {"name": "query_balance",
                        "arguments": {"account_id": "A8821"}}
tool      → tool_result: {"amount": 1280.00, "unit": "CNY"}
assistant → "Account A8821 currently has a balance of 1,280.00 yuan."
```

Three messages, one round trip. Three details decide the mechanism's stability:

**First, `tool_result` is an independent message, not text spliced into assistant.** Some implementations take the shortcut of splicing results into the conversation; the model then cannot distinguish "data I saw" from "words I said," and injection risk doubles outright.

**Second, `arguments` is stringified JSON.** Which means it may be invalid — a missing quote or an extra comma breaks parsing. So parsing must be tolerant, and when tolerance fails, return a structured error so the model can resend, instead of collapsing the whole turn.

**Third, every `tool_call` must be followed by a `tool_result`, one to one.** One missing makes the next turn's context illegal; one extra confuses the model. This is an invariant the harness guarantees, not the model's responsibility.

With these three segments understood, you see why "parallel calls" are hard: multiple `tool_call`s must map to multiple `tool_result`s, and a wrong order breaks the matching. So dependent calls must serialize; only independent ones go parallel — and each call needs a matchable ID.

## 5.5 HITL: The Human Is Not a Fallback, but a Gate

The verdict: **HITL is not "find a human to bail us out when the model fails"; it is "the mandatory checkpoint before irreversible actions."**

Three states are the minimal model:

| State | Trigger | Human's role |
|---|---|---|
| Automatic | Read-only, low risk, high confidence | Not present |
| Suggestive | Write operations, but reversible | After-the-fact confirmation |
| Escalated | Dangerous actions, low confidence, red-line hits | Before-the-fact approval |

The three matching actions are: **escalate** (hand the decision to a human), **take over** (a human steps in and continues), **hand off** (route to another process or role). Do not mix them: escalating is "you decide," taking over is "I'll do it," handing off is "this isn't mine."

Escalation thresholds belong in a matrix, not scattered through prompts:

| Condition | Action | Reason |
|---|---|---|
| Side effect = dangerous | Escalate | Irreversible |
| Confidence < 0.6 | Escalate | Insufficient evidence |
| Hits a high-risk rule | Escalate | Compliance requirement |
| Amount > per-transaction threshold | Escalate | Risk exposure |
| Same-kind failures ≥ 2 | Suggest takeover | The loop is stuck |

The anti-pattern is escalating every write operation. It looks safest and actually produces two outcomes: the human becomes the bottleneck (response time caps system throughput), and **approval fatigue** — people start clicking approve without reading. Approval fatigue is more dangerous than no approval, because it leaves an "approved" record without any real review.

Approval fatigue is quantifiable: **when average approval time drops below 5 seconds, or the approval rate exceeds 99%, suspect the gate is set too loose.** This metric reflects reality better than "block rate," because a high block rate may just mean lots of blocking, not careful reading.

The right approach is tiered: reversible writes get "after-the-fact spot checks," irreversible ones get "before-the-fact approval," and the middle ground gets "threshold-triggered review." Chapter 15 gives the full threshold matrix and the takeover protocol; this section establishes one judgment: **the gate's position is decided by consequences, not by action type.**

### 5.5.1 State Transitions and Response Time

The three states flow in directions; they do not jump at random:

```text
Automatic ──confidence drops / red-line hit──▶ Suggestive ──human confirms──▶ Automatic
  └──irreversible action──▶ Escalated ──human approves──▶ Automatic
                            └──human rejects──▶ Terminate (with reason)
```

Three rules deserve to be hard-coded:

- **Only upward escalation is allowed; the model may never downgrade itself.** Once in "escalated," only a human can pull it back to "automatic."
- **Escalation must carry the full scene.** At minimum: the action to execute, its parameters, the supporting evidence, the red line triggered. A human must be able to judge in thirty seconds, or they will just click approve.
- **Escalation has a timeout.** After timeout, follow the playbook (default-reject, or route to the next level); never wait forever.

The third is often ignored, yet it is the key to availability. One stuck human approval freezes the whole investigation; with a timeout, at least the failure is graceful.

Response-time design must match the business rhythm. A risk-control investigation's human approval can wait minutes; a payment pipeline's confirmation can only wait tens of seconds. **The reasonable wait for the same gate differs by two orders of magnitude across pipelines** — so timeouts are configured per scenario, not one number globally.

One final anti-pattern: **letting the model itself judge "whether to escalate."** Under uncertainty it will lean toward "act first, apologize later," because the training objective rewards producing answers. The escalation decision must be made by the harness from verifiable signals (grade, amount, rule hits, confidence thresholds); the model may only trigger "I suggest escalation," never decide "no escalation."

## Chapter Summary

- A tool is a trio: signature, description, side-effect grade; missing one, it is unusable.
- On granularity, atoms beat composites: two extra turns cost far less than one silent error; the coarse tool's price is parameter bloat and mis-selection.
- The three-grade system has exactly one criterion — are the consequences reversible; a declarative tag drives the guardrails, instead of every tool checking itself.
- Description quality equals correct-selection rate; of the four elements, "when to use" contributes the most; error messages need `code` / `retryable` / `hint`.
- In Function Calling's six beats, the last three are code: most "the model failed to call the tool" is really validation, execution, or parsing done badly.
- **One sentence to remember**: the right tools let the loop touch reality; the right grading lets you dare to let it touch.

## FinBot in Practice

FinBot's tool configuration has two layers: the registry declares capabilities and grades; the execution layer implements the gates. What follows is teaching figures; the parameters share a source with Chapter 4.

```python
# finbot/tools/registry.py
TOOLS = [
    Tool("query_balance",      level="read",      timeout_ms=2000),
    Tool("query_transactions", level="read",      timeout_ms=4000, max_rows=200),
    Tool("search_rules",       level="read",      timeout_ms=3000, top_k=5),
    Tool("request_otp",        level="write",     rate_limit="3/h"),
    Tool("update_contact",     level="write",     validate="phone|email"),
    Tool("transfer",           level="dangerous", hitl="always", max_amount=5000),
]
```

Three key changes and their accounts:

**First, `max_rows=200` added to `query_transactions`.** Before, one query could return 1,200 rows, and the Observation ate 12k tokens outright (punching through Chapter 4's reserve buffer). With the cap, the overflow portion returns a `TRUNCATED` marker, letting the loop decide for itself whether to batch.

**Second, tool descriptions cut from 200 lines to 40.** From about 4k tokens down to 1.2k, with the mis-selection rate falling at the same time — the distractors created by look-alike descriptions disappeared.

**Third, `transfer` tagged `hitl="always"`.** Not "approve only large amounts" — approve every time. The reason: in a risk-control scenario one wrong transfer is irreversible, while approval costs only tens of seconds.

Before/after comparison (two weeks in production, teaching figures):

| Metric | Before | After | Notes |
|---|---|---|---|
| Call success rate | 88% | 96% | Error messages carry hint; failures self-heal |
| Mis-selection rate | 11% | 4% | Descriptions rewritten + tool count converged to 6 |
| Dangerous-grade HITL coverage | 70% (some paths misconfigured) | 100% | Declarative grading; the execution layer intercepts uniformly |
| Tools-block tokens | About 4k | 1.2k | Leaner descriptions; saves 2.8k per turn |
| Parameter hallucinations | 6 per 100 | 0 | Strict schema validation + parameters taken from scratch |

The last row deserves its own note. Parameter hallucinations went to zero not because the model got smarter, but because the `fill` beat changed to "take values only from scratch; if absent, report `MISSING_ARG` and ask the user back." **Parameters are no longer invented by the model; they are supplied by state.**

The tool ledger looks like this, and every line replays to a specific beat:

```text
[tool] query_balance      OK    412ms   # read
[tool] request_otp        OK     88ms   # write
[tool] transfer           HOLD          # dangerous → HITL
```

`HOLD` is the most important status in the whole ledger: it says the gate actually intercepted, rather than "the approval process exists in a document."

The ledger must also answer an operations question: what share of calls is `HOLD`? FinBot's two numbers: 100% of dangerous-grade calls are `HOLD` (approve everything), and about 3% of all calls are `HOLD`. The first says the gate has no holes; the second says the gate does not jam daily operations. **Read the two together: only the first turns the system into a human assembly line; only the second lets holes slip by.**

## Further Reading

- The original design of the three read-only tools and FinBot's first run: Chapter 1, "Introduction: From Using Models to Harnessing Them Through Engineering"
- How much context budget tool descriptions consume: Chapter 4, "Pillar One: Context Engineering"
- HITL's full threshold matrix, the takeover and hand-off protocols: Chapter 15, "Security, Compliance, and Human-in-the-Loop"
- Standardized tool access (MCP's three primitives): Chapter 17, "Protocols and Retrieval Infrastructure"
- The five boundary models and the three sandbox tiers: Chapter 31, "Three Cross-Cuts: Tools, Permissions, Context"
- Tool division of labor and hand-off contracts in Multi-Agent scenarios: Chapter 7, "Pillar Four: Multi-Agent Systems"
