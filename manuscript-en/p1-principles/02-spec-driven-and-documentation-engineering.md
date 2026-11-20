<!-- translated from manuscript/p1-principles/02-规格驱动与文档工程.md on 2026-11-20 -->

# Chapter 2 The Foundation: Spec-Driven Development and Documentation Engineering

> **Chapter guide**: after reading this chapter, you should be able to deliver two artifacts into version control: a testable spec that lets the Agent decide "what counts as done," and a six-section document that lets the Agent read the project's conventions before starting the job. These two things are the foundation of the loop; once the foundation is off, every later beat runs on guesswork.
> **Original lectures**: Part 1-01 (Spec-Driven Development) + Part 1-10 (Docs Engineering)
> **Core conclusion**: **the spec defines "what counts as right"; the document defines "who I am." Both are intent checked into version control, not tacit understanding left in a chat window.**

## 2.1 Why the Spec Comes First

First, the verdict: **the payoff of Spec-Driven Development (SDD) lies not in "writing things clearly" but in "turning intent into artifacts you can diff."**

Chapter 1 split contracts into task, capability, and behavior layers; the easiest one to skip is the task contract. The typical symptom of skipping it is the same fatigue recurring throughout a day. The courseware recorded that day in full:

```text
09:00  Write me a payment gateway signature       — it runs
11:00  Switch to HMAC-SHA256                      — done, but callback verification untouched
14:00  Why 401 in production?                     — sorry, I didn't consider the timestamp window
16:00  (4th time re-explaining the same requirement)
18:00  # The code runs, but nobody can say what it actually implements
```

Seventy percentage points of the progress land fast; the last thirty percentage points keep spinning in circles. That ratio is not a distribution of model capability but a distribution of **intent loss**: the further you go, the more you depend on premises that were never written down — the timestamp window, the verification order, the error-code conventions. The model guesses every time; a wrong guess raises no error, it just ships code that "looks right."

The diagnosis: three things failing at once:

| Failure point | Symptom | Consequence |
|---|---|---|
| Intent is volatile | It lives only in heads and chat windows | Close the window and it evaporates; the same requirement gets explained four times |
| Code is the only surviving artifact | Code records "how," never "why" | Three months later nobody dares touch it; the only option is a rewrite |
| The spec is written and discarded | It never enters Git, nobody maintains it | When you need the rationale, all you can do is scroll the chat log |

So the real dividing line is not "whether documentation exists" but **whether intent has been persisted**. A full day of chatting produces conversations that cannot be searched, diffed, or reviewed; writing one page of spec and committing it produces an object the Agent can read, colleagues can review, and CI can verify.

The anti-pattern shows up most often here: **treating chat history as the spec.** The temptation is strong because the cost is zero. But it has four fatal flaws — not diffable (you can't tell which clause changed), not searchable (the day-3 decision drowns in message #300), not reviewable (nobody will read 40 screens of conversation before signing off), not reproducible (swap in another Agent and all context is lost). The spec must become a file so that it carries every property a file has.

There is also a bill to settle. In the day above, the "4th re-explanation of the requirement" at 16:00 is not an accident but a structural cost: every restatement reassembles context, re-explains implicit premises, then prays nothing was missed this time. Per the courseware's rule of thumb, the requirements of one mid-sized feature get restated 3 to 5 times, 20 to 40 minutes each — none of that time produces anything reusable; it all sinks.

SDD's cost is just as clear: writing specs takes time. So it has explicit boundaries of applicability, and abuse is worse than abstention:

| Scenario | Fit for SDD | Why |
|---|---|---|
| Complex features, multiple iterations | Yes | Once intent stabilizes, the payoff compounds per iteration |
| Multiple people / Agents in parallel | Yes | The spec is the only shared object that can align them |
| One-off scripts, used once and discarded | No | Writing the spec is slower than writing the script |
| Pure exploratory spike | No | You don't yet know what you want; premature fixation is waste |
| A one-line patch | No | Editing directly is faster; the spec becomes an extra burden |

Be especially honest about the last row. SDD presupposes that **the intent has already taken shape and merely wasn't written down**; if the intent itself is still drifting, prototype first, then solidify the spec.

One sentence to close this section: **the spec is the first gate of intent alignment; what it blocks is not the model's errors but our own vagueness.**

## 2.2 SDD: Spec → Plan → Tasks → Contract

This section covers the skeleton of SDD. The verdict: **SDD replaces "writing code" with "writing a spec + compiling," and moves the review target up from thousands of diff lines to one page of intent.**

The courseware's mental model treats the AI as a compiler:

```text
SOURCE (source)      Spec — the source of truth, written by humans
COMPILE (compile)    AI Agent — multi-step refinement, not a one-shot guess
ARTIFACT (artifact)  Code — if unsatisfied, delete and regenerate
```

This model explains two phenomena. First, why "changing requirements" becomes cheap in SDD: changing requirements means changing the source and recompiling, not performing surgery across thousands of lines of code. Second, why review becomes feasible: two people can argue one page of spec to clarity in half an hour; nobody truly reads a 3,000-line diff.

Four artifacts form the skeleton of the whole process, and they are **all Markdown, all in Git, all diffable, all reviewable** — intent has a version number for the first time:

| Artifact | Question it answers | Stability |
|---|---|---|
| Constitution | What principles of this project are unshakeable | Changes least often; one vote can veto |
| Spec | What is wanted, why, and what counts as acceptance | Changes with requirements |
| Plan | How to do it, technology choices, which modules are affected | Changes with technical judgment |
| Tasks | Broken into executable, traceable items | Regenerated every iteration |

Why four instead of one? Because their **change frequencies differ**; mixed together, they drag each other down. The constitution changes once a year, the spec once per iteration, the plan gets adjusted within half a week, and tasks get checked off by the hour. If everything is stuffed into one big file, editing a task pushes the constitution into the diff too, and reviewers can't tell which part deserves careful reading. Once separated, review intensity can differ per artifact: the constitution goes through item-by-item review meetings; tasks are self-service check-offs.

Around these four artifacts, spec-kit solidifies the process into seven commands. They are **seven gates along one main line**; the output of each gate is a reviewable Markdown file:

| Command | Action | Output |
|---|---|---|
| `/speckit.constitution` | Establish project principles | `constitution.md` |
| `/speckit.specify` | Write intent (only what is wanted) | `spec.md` |
| `/speckit.clarify` | Ask until the ambiguity is resolved | Clarification Q&A → new FRs |
| `/speckit.plan` | Set the technical approach + pass the constitution gate | `plan.md` |
| `/speckit.tasks` | Break into tasks with dependencies and priorities | `tasks.md` |
| `/speckit.analyze` | Cross-check consistency across artifacts | Consistency report |
| `/speckit.implement` | Execute in dependency order | `src/*.cpp` |

![Figure 2-1 The four-step SDD workflow](../../figures-en/fig-2-1.svg)

This process is not a paper exercise. The courseware's case, `app-gateway`, is a real C++20 payment and digital-asset gateway (Cinatra · gRPC · Redis · MySQL, plugin-style request chain) that has already run two full features through spec-kit, at the scale of: **a 7-step pipeline, 5 rounds of clarification Q&A, 22 traceable tasks**. Let's walk through them in order.

**Gate one: legislation.** The constitution is one page of seven principles: clean architecture, type safety, observability, extensible rules, security first, simplicity and pragmatism, test-driven. Its operating mechanism is the gate — every `/plan` must pass a Constitution Check; fail it and you may not proceed to the next step.

One detail here deserves its own mention, because it separates "real documentation" from "pretending to have documentation." The constitution template for `app-gateway` was originally written for Rust projects, while the project itself is C++20. The team neither deleted the inapplicable principle nor pretended not to see it; instead they logged it explicitly in `plan.md`:

```markdown
> Note: the Constitution is a Rust project template; this project is C++.
> The following assessment adapts each principle by its spirit.
```

The accompanying gate results are annotated item by item: clean architecture, type safety, observability, security first, and simplicity/pragmatism pass; the rules engine is marked `N/A` (not applicable to this scenario); test-driven is marked `DEFERRED` (no test framework yet). **Artifacts are alive** — record mismatches explicitly the moment you find them; that is far more credible than a pretty table claiming "fully compliant."

**Gate two: writing intent.** `/speckit.specify` writes only "what and why," never "how." The resulting `spec.md` is structured as: 6 user stories prioritized P1/P2/P3, 18 functional requirements numbered `FR-001` through `FR-018`, every story with acceptance criteria locked down in Given/When/Then, and all independently testable, independently deliverable. The first one looks like this:

```markdown
User Story 1 — Create acquiring order (P1)
Given a policy is configured and credentials exist in the vault
When  the merchant sends Create Order
Then  the gateway HMAC-SHA256-signs + adds the auth header + forwards upstream + returns orderId / checkout URL
```

Note what P1/P2/P3 mean: **priority is delivery order**. Do P1 first; talk about the rest later. This discipline directly rules out the meeting-room illusion that "everything is important."

**Gate three: asking until clear.** `/speckit.clarify` is the least glamorous gate with the highest payoff. It runs one question at a time, forcing assumptions hidden in heads into requirements written in black and white. This session (2026-04-07) had 5 rounds of clarification; of the 5 rounds, 4 typical questions are excerpted below:

| Clarification question | Resolution | Lands in which requirement |
|---|---|---|
| The proto lacks an UPDATE enum | Add `UPDATE=4` | FR-012 |
| Should list queries filter by api_key | Add an optional `api_key` parameter | FR-016 |
| Who generates the key on CREATE | Generated automatically server-side | FR-013 |
| Refresh the policy mapping after CRUD? | Refresh in real time, effective immediately | FR-017 |

Four questions, four requirement IDs. That is what clarification actually produces: not a set of meeting minutes but four new testable constraints.

**Gate four: setting the approach.** `plan.md` records the technical context: C++20 · gRPC · OpenSSL · MySQL, reuse of the existing plugin system, zero new dependencies, with a performance target of gateway added latency under 50ms. Structural changes are marked `[MODIFY]` / `[EXISTING]` / `[NEW]`, so the blast radius is clear at a glance.

**Gate five: breaking down tasks.** Every line in `tasks.md` carries three kinds of markers:

```markdown
[x] T005 [P]    HMAC-SHA256 signing · acquiring_crypto.cpp
[x] T008 [US1]  HttpRouter plugin: signing + forwarding
[ ] T010 [US6]  Webhook callback verification + forwarding
[ ] T021 [US7]  gRPC apiConfig CRUD + policy refresh
```

`[x]` is real progress, `[P]` means parallelizable (different files, no dependencies), `[US#]` means traceable (each task links back to a user story). Tasks are staged: Setup → Foundational → US1 (MVP) → … → Polish.

At this gate came the most elegant insight in the entire courseware. While writing `tasks.md`, the team discovered: **the HttpRouter plugin is path-agnostic — once US1 is implemented, US2 through US5 are supported automatically**. A demotion followed:

| Original plan | Adjusted to | Reason |
|---|---|---|
| A separate set of development tasks for US2–US5 | Downgraded to verification tasks | Same plugin reused; no re-implementation needed |
| 5 APIs developed in parallel | Get 1 path working first, then all 5 APIs light up | MVP first, risk front-loaded |
| Three people, one path each | Forwarding / callback / gRPC, three tracks in parallel | None blocking the others |

**SDD is not just a process; it makes "reuse" and "parallelism" surface before any code is written.** The discovery happened while writing the task list, not while writing code — only when the structure is thought through does path-agnosticism become visible.

While we are here, let's be precise about what "traceable" in "22 traceable tasks" actually buys. Each task carries `[US#]`, which means any production incident can be traced back along three links: from the failure point to the task, from the task to the assumptions in the plan, from the plan to the acceptance criteria in the spec. If it turns out the acceptance criteria themselves were written wrong, the fix lands in `spec.md` instead of some patch — **fix it at the source, and one fix repairs everything**.

**Gates six and seven: checking consistency and landing it.** `/speckit.analyze` cross-checks across artifacts: between spec ↔ plan ↔ tasks, are there omissions, contradictions, or uncovered FRs. Its concrete checks come in three types:

- **Coverage**: of the 18 FRs, how many have no corresponding task in `tasks.md`. Miss one, and a feature is missing at launch.
- **Contradiction**: whether the technical choices in `plan.md` violate `constitution.md`. Failing the gate means the approach needs rework, not a forced push.
- **Granularity**: whether tasks are small enough to verify independently. A task spanning three modules is not a task; it is a phase.

`/speckit.implement` executes tasks in dependency order. The whole closed loop is: requirements change → back to the spec → re-plan/re-task → implement again. Always start from intent, never from code — the engineering implication of this principle: **when code and spec conflict, first decide whether the code is wrong or the spec is stale, instead of editing code to smear the tests green.**

In engineering terms, getting it running takes three commands (for the exact repository address, defer to the current version's documentation):

```bash
# Install the CLI
uv tool install specify-cli --from git+<spec-kit repository URL>

# Initialize the project and pick an agent integration
specify init app-gateway --integration claude
specify check   # environment self-check
```

The output is two directories: `.specify/` (constitution, scripts, templates) and `specs/` (one set of documents per feature). The courseware notes it currently adapts to 30-plus AI assistants, including Claude Code, Copilot, Cursor, and others — the meaning of this adaptation layer: **the spec is model-agnostic; switching models never means rewriting intent.**

## 2.3 Writing a Testable Spec

The verdict: **the sole criterion for "testable" is that someone with no context could turn it into an assertion.**

The bar is hard, and it filters out the vast majority of specs that "look detailed." Rework the example from Section 2.2 and the difference becomes obvious:

- Bad: "Analyze this batch of transactions for anomalies." — Nobody knows what "anomaly" means, nor what to deliver.
- Good: "For a given 1,000 transactions, output a Markdown report containing ① the list of anomalous transactions (transaction ID, amount, rationale); ② a count per anomaly type; ③ if the anomaly rate exceeds 5%, mark the first line `HIGH_RISK`. The missing-field rate must be 0."

The latter is not merely more verbose; it turns "done" into a **decidable predicate**. With a predicate, the loop has an exit (Chapter 3) and evaluation has a baseline (Chapter 10).

### 2.3.1 The Given-When-Then Three-Part Form

Write all acceptance criteria in Given/When/Then. Its value is that it forces you to separate three things: precondition, triggering action, observable result. Missing any one, the criterion is untestable.

```markdown
AC-01 Signature correctness
Given the policy is configured as HMAC-SHA256 and the merchant's credentials exist in the vault
When  the merchant initiates Create Order with a valid body
Then  upstream receives the X-Signature header, and recomputing with the same key matches
And   orderId is non-empty and the checkout URL is reachable
```

One point here is easy to miss: "upstream receives the signature header" is observable; "the signature algorithm is correct" is not. Write only observables into the spec, because the unobservable can only be inferred, and inference does not go into CI.

### 2.3.2 The Boundary-Condition Checklist

A spec's maturity is judged mainly by how many boundary conditions it lists. Here is a checklist you can copy verbatim:

| Dimension | Question you must answer |
|---|---|
| Nulls and defaults | How are missing fields, empty strings, and empty arrays each handled |
| Quantity bounds | Max per-request return, page size, max batch submission |
| Time semantics | Time zone; is the time window closed or half-open |
| Idempotency and replay | Does submitting the same request twice produce the same result |
| Concurrency | Two requests modify the same record simultaneously — who wins |
| Failure semantics | Is a timeout a failure or a retry; how are partial successes reported |

Take FinBot's transaction query: filling in each row yields conclusions like "max 200 records per query," "the time window is half-open," "on timeout, retry once within 3 seconds; if it still fails, mark `INCOMPLETE`." None of these is something a model could guess.

### 2.3.3 Spec Anti-Patterns

Four patterns you can catch yourself while writing:

| Anti-pattern | What it looks like | Why it fails | The fix |
|---|---|---|---|
| Adjective requirements | "Fast response," "friendly messages" | Undecidable; acceptance turns into arguing | Replace with thresholds: under 300ms; error codes must state the cause |
| Compound requirements | Three "ands" in one sentence | Partial failure makes the overall status undecidable | Split into independent FRs, each testable |
| Smuggled implementation | "Cache with Redis" | Pins the solution into the requirement, blocking better options | Write the constraint (acceptable latency); leave the solution to the plan |
| No acceptance criteria | Description only, no Given/When/Then | The loop never knows when to stop | At least one AC per FR |

The third is the stealthiest. It looks like "thoroughness" but actually stirs requirements and solutions together, so every later technical adjustment forces an edit to the requirements document, and the document starts to rot — which is exactly what Section 2.4 deals with.

### 2.3.4 Priorities and the "Not Doing" List

Besides "what is wanted," a spec must also state "what we are not doing this time" and a priority. The former prevents scope creep; the latter fixes order.

The value of the "not doing" list is that it closes discussion. FinBot's first-version spec said: no multi-account batch investigations, no automatic freezes, no cross-institution queries. Three lines that saved the team dozens of later tugs of "why not just add one" — because each would introduce a new write operation, and write operations raise the governance level of the whole system by a notch.

Priorities must bind to acceptance criteria: tag every FR P1/P2/P3 — **P1 must have full Given/When/Then; P2 needs at least one decidable acceptance statement; P3 may carry only an intent statement**. The gradient is deliberate: it admits "not sure yet" instead of forcing everyone to pretend certainty.

## 2.4 Documentation Engineering: The Agent's Long-Term Memory

The verdict: **the Agent is a literalist: if the document is wrong, it is wrong; if the document is stale, it is stale.**

This differs fundamentally from human collaboration. A newcomer seeing outdated documentation asks a colleague; the Agent doesn't ask — it complies. The courseware splits this difference into three traits:

| Trait | Meaning | Consequence |
|---|---|---|
| No ESP | No team tacit understanding; only what is written counts | Conventions in your head effectively don't exist |
| Trusts the document | Whatever you write, it believes | A mis-written rule gets executed faithfully |
| Reads the stale version | An outdated document means its world is outdated | The path changed; it still uses the old one |

A day of document rot is fully recorded too: at 09:00 `CLAUDE.md` still describes the old architecture; at 11:00 a newcomer runs the commands as written and the paths changed long ago; at 14:00 the Agent reads "conventions" that contradict reality and starts making things up; at 18:00 the code is running and the document is asleep. **The problem isn't lazy people; it's documentation not being managed as code.**

Documentation's role in an Agent system is the union of four ever-resident contracts:

| Type | Content | Written where |
|---|---|---|
| Codebase description | Architecture, module boundaries, key conventions | Project-level documents |
| Capabilities and boundaries | What it can do, what it cannot do | Project-level / team-level |
| Immediate context | Current task, what's being changed | Task-level, varies per run |
| Guardrail taboos | What is forbidden, what must leave an audit trail | Project-level, highest priority |

The four types together are "everything the Agent should know before starting the job." Note that the third type changes with the task while the first two should stay stable — **the stable parts go into documents, the changing parts go into context**. This dividing line becomes a budget table in Chapter 4.

Why does documentation rot? Three mechanisms, each with an engineering remedy:

1. **The same rule written in three places.** Three copies always drift, and not in the same direction. The cure is a single source of truth plus references.
2. **No review entry point.** If documents don't enter the repository, there are no PRs and no second pair of eyes.
3. **No machine verification.** Dead links go unnoticed; stale commands never get run. The cure is pushing verification into CI.

The first mechanism has a classic crime scene. The team wrote the convention "amounts are in yuan" into `README`, `CLAUDE.md`, and a tool's docstring all at once. Six months later, someone changed the docstring to "fen" for compatibility with a legacy interface; the other two places stayed untouched. From then on the Agent read contradictory instructions: the system section said yuan, the tool description said fen. It raises no error; it just follows whichever appears later — so amounts are off by 100x, silently in production.

The second mechanism's crime scene is more common: documents live in a wiki, editable by everyone, reviewed by no one. Three months in, nobody knows which sentence is true, so everyone trusts only the code — the document is completely useless yet still there, still misleading the Agent.

Anti-pattern: **the giant single file.** A 2,000-line `CLAUDE.md` looks like it "has everything," but nobody wants to read it and nobody dares to change it. It also eats into the fixed prompt budget (Chapter 4, Section 4.2), drowning the rules that actually matter.

## 2.5 Docs as Code and the Six-Section Structure

The verdict: **documentation must be managed like code: in the repository, through PRs, past CI, rollbackable.**

A good project-level document has a stable six-section skeleton. This is not format fastidiousness; **the loader needs a predictable structure** before it can verify anything:

| Section | Content | Cost of omission |
|---|---|---|
| ① Identity and scope | What project this is, which requests it handles | The Agent answers out of bounds |
| ② Stack and conventions | Languages, frameworks, style, prohibitions | Non-compliant code gets generated |
| ③ Common commands | build / test / run, paste-ready | Commands fail; a whole loop wasted |
| ④ Directory structure | Where things live, what not to touch | Wrong files edited |
| ⑤ Taboos and boundaries | What is forbidden | Privilege overreach, leaks |
| ⑥ Referenced sub-documents | Pointers to finer-grained rule files | Single-file bloat |

Three tiers of scope decide which document overrides which:

| Scope | Path | Content |
|---|---|---|
| User level | `~/.claude/CLAUDE.md` | Personal preferences (tone, editor habits) |
| Project level | `./CLAUDE.md` | This repository's conventions, commands, taboos |
| Team level | `AGENTS.md` / shared directory | Cross-repository standards |

The names differ but the essence is the same: `CLAUDE.md` (Claude Code), `AGENTS.md` (Codex and the general convention), `.cursorrules` (Cursor) — all are "resident briefings for the Agent." The load order is a fixed six beats:

```text
startup → read user-level → read project-level → read team-level → merge (specific overrides general) → enter the Loop
```

**The more specific the tier, the higher the precedence: project-level overrides user-level; team-level backstops the general standards.** This precedence design resolves a real conflict: your personal preferences must not pollute the team's red lines.

![Figure 2-2 Documentation Engineering data flow](../../figures-en/fig-2-2.svg)

Five best practices, each matched to a specific mode of rot:

| Practice | How | What it cures |
|---|---|---|
| Single source of truth | Each rule written once; everything else references it | Multi-copy drift |
| Layering and modularity | The main file only navigates; `@import` sub-documents | The giant single file |
| Make documents executable | Commands actually run, paths are real, CI can check them | Decorative documents |
| Docs as code | `git add CLAUDE.md docs/`, reviewed via PR | Nobody owns it |
| Anti-drift | Link checks / structure validation / command dry-runs / onboarding timing | Silent staleness |

The first two share one example:

```markdown
# ./CLAUDE.md — the main file only navigates
@import ./docs/architecture.md
@import ./docs/guardrails.md
@import ./agents/README.md
# Sub-documents are maintained and reviewed independently
```

The main file drops from 2,000 lines to 20, and each sub-document has its own owner. Changing a guardrail touches only `guardrails.md`; other files are unaffected — "change one place, everything updates."

The third is the watershed. Commands in the document must be paste-and-run, paths must be real paths (no `~/xxx` placeholders), links must point at real files. Only then does the fifth practice's automated verification mean anything:

```bash
# Documents enter the repository, reviewed like code
git add CLAUDE.md docs/
gh pr create --title "docs: update commands"

# Four CI-side checks
# LINKS    @imports must not dead-link
# SCHEMA   all six sections present
# CMD      document commands actually run
# ONBOARD  how fast a newcomer gets going from the docs alone
```

The fifth backstops the first four. Each of the four checks intercepts one class of problem: `LINKS` catches dead links; `SCHEMA` catches structural decay (someone deleted the "taboos" section); `CMD` catches stale commands; `ONBOARD` catches "everything written correctly but nobody can understand it." The first three can be fully automated; the fourth only semi-automated — have a newcomer get through one task with the documentation alone, count how many times they get stuck, and that number is the most honest measure of document quality.

Document quality can therefore be quantified, no vibes required:

| Metric | How it's collected | Expected direction |
|---|---|---|
| Newcomer onboarding time | Time for a newcomer to complete one task unaided | Down |
| Agent failure rate | Share of failed calls caused by document errors | Down |
| Link CI pass rate | Link-check result on every PR | 100% |
| Document reviewers | Number of substantive reviews on the PR | At least 1 |

Finally, the security boundary of documentation must be stated plainly — the most misunderstood point:

- Never write secrets or tokens into documents — entering the repository equals leaking them.
- Never let a document "authorize" dangerous operations — **permissions take effect only at the execution layer**. The document says "forbidden"; what actually stops it is the tool allowlist and HITL (Chapter 5, Chapter 15).
- External content is always quarantined as data; documents write rules, never data.

**Documents are conventions, not safes.** Keep that sentence in mind and nobody will ever treat "the document says it's forbidden" as a security measure.

Be honest about small projects' boundaries too: a tiny personal project needs only a README; a one-off script has no collaboration and no reuse, so a six-section document is waste; when the cost of maintaining documentation exceeds the communication cost it saves, stop. Documentation Engineering exists for **heavy collaboration, high reuse, long lifecycles**.

## 2.6 How the Foundation Feeds the Loop

The verdict: **the foundation does not enter the loop; it enters the "fixed segment of the window."**

This is the hinge for understanding this chapter and the three that follow. The spec and the documents are never invoked as "a tool"; their position is the first block of the context window — the system segment, present every turn, billed every turn.

The concrete mapping:

| Foundation artifact | Which window segment | Who consumes it | Change frequency |
|---|---|---|---|
| `constitution.md` summary | system (principles segment) | Every decision | Very low |
| `spec.md` for the current feature | system (task segment) + prompt task segment | Planning and acceptance | Per feature |
| `CLAUDE.md` / `AGENTS.md` | system (conventions segment) | Every turn | Low |
| `tasks.md` current task | system (progress segment) | Every turn | Per task |

One assembly looks roughly like this:

```python
def build_system(project, feature, task):
    parts = [
        load("constitution.md"),        # principles, the most stable
        load("AGENTS.md"),              # project conventions
        load(f"specs/{feature}/spec.md"),  # acceptance criteria for the current feature
        progress(task),                 # current task progress
    ]
    return trim_to_budget(parts, budget=6000)  # the fixed segment obeys the budget too
```

Note `trim_to_budget` on the last line. Bigger is not better for the fixed segment: a 6,000-token system segment in a 12-beat loop gets billed 12 times over, costing 12x a single pass. That is the dividing line between "a foundation written well" and "a foundation written long."

Inside the fixed segment there is one more override rule: **the closer a rule is to the task, the later it sits, and on conflict it overrides what came before.** The load order (constitution → project conventions → current feature → current task) is itself the priority, because models are more sensitive to later instructions. This rule and the three-tier scope of Section 2.5 are two statements of one mechanism — which file overrides which, and which window block overrides which.

Conversely, the cost of a missing foundation is concrete too. Without a spec, the loop doesn't know when to stop and can only be hard-cut by step count; without documents, the Agent doesn't know whether amounts are in yuan or fen, and its output is silently off by an order of magnitude. **Neither error raises an exception; both just make the conclusion wrong.**

## Chapter Summary

- The payoff of a spec is not "writing things clearly" but turning intent into diffable, reviewable, verifiable artifacts; chat history's four fatal flaws disqualify it as a spec.
- SDD's four artifacts (constitution, spec, plan, tasks) plus seven commands form a pipeline; every gate produces reviewable Markdown, moving the review target from the diff up to the intent.
- The standard for a testable spec is decidability: Given/When/Then locks acceptance, the boundary checklist locks edge cases, and the four anti-patterns are eliminated one by one.
- Documentation is the Agent's long-term memory; six-section structure + three-tier scope + CI verification are the anti-rot trio — but it is a convention, not a safe.
- **One sentence to remember**: the spec decides whether it does things right; the document decides whether it knows who it is.

## FinBot in Practice

FinBot's first week after kickoff produced no code — it produced two directories: `specs/` and three documents at the project root. Below is the trimmed real structure (config keys taken from the courseware case; the numbers are teaching figures — pedagogical calibration).

```text
finbot/
├── CLAUDE.md                     # six-section main file, navigation only
├── docs/
│   ├── architecture.md           # @import sub-document
│   └── guardrails.md             # 12 core guardrails
├── specs/
│   └── 001-fraud-report/
│       ├── constitution.md       # 5 principles
│       ├── spec.md               # FR-001 ~ FR-006
│       ├── plan.md               # includes Constitution Check
│       └── tasks.md              # T001 ~ T014
└── .specify/                     # templates and scripts
```

Key entries from `specs/001-fraud-report/spec.md`:

```markdown
Constitution · 5 items
I  Read-only first: every write operation must be executed by a human
II Conclusions must carry evidence: every conclusion cites an evidence_id
III Uncertainty must be flagged: confidence < 0.6 outputs NEED_HUMAN
IV Wording allowlist: write "rule R-107 matched", never qualitative verdicts
V  Units fixed: all amounts in yuan with two decimal places

FR-002 Anomaly determination
Given the last 7 days of transactions for account A8821 have been fetched (no more than 200 records)
When  the transaction count > 0
Then  output the list of matched rules, each with rule_id / matched field / raw value

FR-005 Report completeness
Given a report draft has been generated
When  schema validation runs
Then  the three fields abnormal_list / counts / risk_level must have a missing rate of 0
```

The `CLAUDE.md` main file is only twenty lines:

```markdown
# FinBot — Financial Risk-Control Assistant
## Scope    Handles only balance / transaction / risk-rule queries
## Stack    Python 3.11 · FastAPI · no synchronous blocking calls
## Commands make test · make lint · make run
## Layout   /agents orchestration · /tools tools · /eval evaluation
## Taboos   no hardcoded secrets · no bypassing HITL approval · no qualitative verdicts
## Refs     @./docs/guardrails.md
```

Before/after comparison (teaching figures, same batch of 1,842 calls as Chapter 1):

| Metric | Without the foundation | With the foundation | Change |
|---|---|---|---|
| Requirement clarification rounds (per feature) | 3–4 repeated explanations per conversation | Settled after 5 structured clarification rounds | Repeated explanations down to 0 |
| Missing report fields | 41 occurrences in the first month | 2 (both upstream timeouts) | Upfront validation taking effect |
| Wording violations | 7 (qualitative verdicts written) | 0 | Allowlist placed in the fixed system segment |
| Average loop steps | 14.2 beats | 9.6 beats | Acceptance criteria trigger the exit earlier |

Of the four, the last deserves the spotlight. Steps dropped from 14.2 to 9.6 not because the model got smarter but because **the loop finally knows when it may stop** — that is the direct payoff of the task contract.

The accompanying CI checks (the courseware uses docskit — an illustrative CLI, not an existing tool; defer to current-version docs; commands below):

```bash
docskit init CLAUDE.md --stack python
docskit add guardrails docs/guardrails.md
docskit ci --check-links --check-schema
# output: six sections complete, 3 references active, 0 dead links
```

## Further Reading

- How the loop consumes this foundation and how to set termination conditions: Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- How much budget the fixed segment takes and how to compress it: Chapter 4, "Pillar One: Context Engineering"
- After the document says "forbidden," which layer actually stops it: Chapter 5, "Pillar Two: Tool Engineering"; Chapter 15, "Security, Compliance, and Human-in-the-Loop"
- The division of labor between spec and prompt: Chapter 3, Section 3.4, "Spec as Prompt"
