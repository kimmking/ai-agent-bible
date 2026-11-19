<!-- translated from manuscript/p5-anatomy/34-OpenCode与六台横比.md on 2026-11-20 -->
# Chapter 34 OpenCode and the Six-Way Comparison

> **How to read this chapter**: When you finish this chapter, you should be able to say clearly why OpenCode is not a "wrapped CLI" — its client/server architecture turns the agent into a callable service, and policies use reverse priority to press organizational constraints over project configuration; you should also be able to take a six-harness, eight-decision-point master table and answer "given my constraints, which one do I pick." This chapter is also the close-out of Part 5's coordinate system.
> **Original lectures**: Part 4-13 (OpenCode supplementary anatomy: the governable open-source harness, and v2 terminology calibration), Part 4-14 (OpenCode internals dissected, and mechanism comparison across six harnesses)
> **Core takeaway**: **The loops are all roughly the same; what differs are the defaults — especially "which layer the permission intercept sits on," "how state survives," and "who extension actually changes."**

## 34.1 The Governance Surface: client/server and policies

First, the verdict: **OpenCode is not "an open-source Claude Code"; it is an engineering specimen that spreads client/server, reverse-priority policies, and four-part plugins out in full — the spreading out is both its value and its bill.**

First, calibrate the terminology. OpenCode's v2 (this lecture is pinned to v2.2.7, snapshot 2026-11-12) was a major, non-backward-compatible refactoring; much of the material online still describes v1, and copying it verbatim will break. Re-verified 2026-11-20: v2.3.2 (2026-11-18) has shipped (GPT-6.2 prompt-caching improvements and more), but this lecture's conclusions are based on behavioral evidence from v2.2.7; v2.3.x has not been re-verified — before citing, self-check against the contract-stability signals of Chapter 32. The fundamentals (Grade A: verified first-hand against official documentation and the GitHub API): MIT license, TypeScript + Bun; 203,642 stars at the 2026-09-04 snapshot, 226,241 stars at the 2026-11-12 snapshot — the two snapshots are 69 days apart; they are records of two points in time, not a growth curve.

Why the same tool appearing twice in this book is not repetition: Part 4's tour in Chapter 25 answers "what it is and which cell it occupies in the Five-Layer Coordinate System," read on one screen without entering the source; this chapter answers "how the kernel splits, how governance presses down, where the versions break," back-filling the coordinate system along the eight decision points of P4-01. The criterion is the level of the question, not the tool's name. This chapter also fills in the cell missing from the five-harness deep dives: **fully open source + enterprise governance** — a quadrant previously empty in Chapter 29's coordinate system.

### 34.1.1 The TUI Is a Client, the Agent Is a Service

The dividing line between OpenCode and a "wrapped CLI" is a single one: **the TUI is only a client; the real agent runs in a resident background server.** This one line determines all the capabilities that follow — multiple clients connecting to the same session, orchestrating the agent as an API, wiring into CI without a terminal:

```text
# The resident server holds session / config / permission / tools
opencode ~/ai                          # enter a project; auto-connects to the user-level shared service

opencode --standalone                  # start a private instance
opencode --server <url>                # connect to a specified instance

opencode run "Explain this repo's module layout"   # run once headless (for CI)

opencode serve --port 4096             # expose OpenAPI 3.1 + SSE
→ http://127.0.0.1:4096/doc            # generate a client in any language
```

(Commands and port are examples; snapshot 2026-11-12, Grade A.)

Three conclusions:

1. **The agent loop is an HTTP-callable service**, not a loop inside a terminal. This is the root cause of why it embeds into DevOps pipelines more easily than a pure CLI.
2. **State lives on the server, not the client**: sessions, configuration, permissions, and tool execution are held in one place; TUI / desktop / web / IDE are just four frontends.
3. State is queryable: `opencode debug paths` gives the on-disk paths for configuration, data, database, and logs, and `sqlite3 "$(opencode debug paths db)"` queries the session database directly — observability was made part of the API, not a log format.

The client/server split brings three concrete capabilities, each mapping to a class of real needs:

**Multiple clients connected to one session.** The same task can run in the terminal during the day, show its progress on the desktop app at noon, and be taken over by a colleague after something breaks — because state lives in no single client. A pure CLI architecture cannot do this: close the terminal and the session is reduced to logs.

**Orchestrate the agent as an API.** After `opencode serve`, any language can generate a client to call the agent. An internal platform does not need to "build another agent"; it only needs to call this service from its pages — the same idea as Chapter 26's durable base: wrap the uncertain executor inside a deterministic service boundary.

**Wire into CI without a terminal.** `opencode run` runs headless, finishes, and exits; paired with a read-only subagent it can go straight into a PR pipeline for code review. CLI-shaped tools get into CI via terminal emulation and clipboard hacks — an order of magnitude less stable.

One easily missed detail: the same project can have multiple agent sessions open at once, and paired with a worktree strategy file conflicts can be isolated. Parallelism is not "opening a few more windows"; the state layer must first support multi-session isolation before clients can go parallel — again decided by "where the state lives."

![Figure 34-1 OpenCode client/server architecture](../../figures-en/fig-34-1.svg)

### 34.1.2 Three Mechanisms, Each Governing One Thing

OpenCode's configuration system splits "personal preferences" from "organizational constraints" into two sets of mechanisms — the segment most worth copying into your governance design (Grade A: official policies documentation; domains redacted):

| Mechanism | Nature | Match order | Purpose |
|---|---|---|---|
| opencode.json(c) | Ordinary settings | Nearest wins (the closer to the current directory, the higher the priority) | Models, agents, MCP, plugins, skill paths |
| permissions | Per-agent tool rules | allow / ask / deny; the last match takes effect | Control what a single agent can do |
| policies | Hard constraints, never a popup | Reverse: the broader, the later evaluated and the higher the priority | Organization-wide bans on providers / tools / MCP / skills / plugins |

A typical policies excerpt — only the company gateway is allowed; all other providers become invisible:

```json
{
  "policies": [
    { "action": "provider.use", "resource": "*",
      "effect": "deny" },
    { "action": "provider.use", "resource": "company-ai",
      "effect": "allow" },
    { "action": "tool.use", "resource": "shell:git push *",
      "effect": "deny" },
    { "action": "tool.use", "resource": "read:*/.ssh/*",
      "effect": "deny" }
  ]
}
```

The key is the direction of priority. **Ordinary settings are nearest-first** (project overrides global); **policies are reverse-priority**, with the evaluation chain from high to low: macOS managed preferences (MDM plist) → `/etc/opencode` → the workspace connected in Console → global `~/.config/opencode` → project root → `.opencode/`. A lower level cannot override a higher one — **an allow written in the repo does not unlock a global deny**.

That sentence directly answers the biggest resistance to AI coding tools entering enterprises: "how do you guarantee 80 people all avoid foreign models and never upload code." For approaches that rely on personal discipline, the answer is "you cannot"; only by putting the broad rule at the far left of the chain and declaring it a hard constraint that never shows a popup does the answer become "by configuration." Bypass prevention is written into the kernel too: built-in plugins such as `opencode.config.policy` cannot be disabled by a repo, otherwise a single `.opencode` directory could strip off the entire governance policy.

It is worth walking through how the three mechanisms cooperate in one operation: the model initiates a `git push`; it first passes through permissions (per-agent rules, last match takes effect; if it hits ask, an approval dialog appears); suppose someone wrote an allow in the project — continue upward, and policies hit the deny for `shell:git push *` at a harder position on the chain — the end state is denial, with no popup that could allow it. Conversely, only if policies do not match and permissions hit ask does the turn pass to a human to decide. **The order is: hard constraints before rules, rules before humans.** Human approval sits last because humans are the most expensive and least stable link in the chain.

The two "last-one-wins" directions are opposite and easy to confuse on first reading: permissions is "the last matching rule takes effect" (narrow rules override broad ones — within-project semantics); policies is "the broader, the later evaluated and the higher the priority" (the left end of the chain overrides the right end — organizational semantics). One runs narrow-to-broad inside a rule array; the other runs hard-to-soft across configuration tiers. When drawing them on the same chain, you must remember: **the left end of the chain is harder than the right end, but within the chain, the narrow overrides the broad.**

The transferable part is the governance model itself: **broad rules evaluate first, narrow rules override later, and the tier order is irreversible.** This model can be applied directly to tiered API access-control whitelists — what migrates is the governance idea, not the tool.

### 34.1.3 v1 → v2: The Terminology Tax

v2's three officially documented breaking changes: any old tutorial copied verbatim will fail (Grade A: the official migrate-v1 documentation, snapshot 2026-11-12):

| V1 form | V2 form | Why it is easy to trip |
|---|---|---|
| permission (an object grouped by tool) | permissions (an ordered array of action / resource / effect) | The semantics change from "switch" to "rule engine" |
| bash / task / write | shell / subagent / edit | v2 merged write + patch |
| agent / mode | agents | Singular/plural renamed en masse (plugin→plugins likewise) |
| mcp.<name> + enabled:true | mcp.servers.<name> + disabled:false | Inverted + pushed down a level; both spots must change |
| prompt / maxSteps / variant:"high" | system / steps / model: provider/model#high | variant folded into the model string |
| CLAUDE.md | AGENTS.md only | v2 no longer reads CLAUDE.md; migrate manually |
| Paths outside the project default to "ask" | Default to allowed | The security posture widens; add explicit ask rules |
| Todos default on | Default off (experimental.todo = true) | The most common reason a feature "disappears" |

The three breaking changes: a brand-new plugin API (v1 plugins do not run on v2); the Server API changed contract (migrated to `@opencode/client`); TUI configuration merged (the layered `tui.json(c)` is deprecated, replaced by a single global `~/.config/opencode/cli.json`, auto-migrated on first launch).

Two "kept but not active" regressions deserve even more vigilance: the `lsp` configuration is kept but not run; `request.body` (temperature and the like) is kept but not sent with requests. Claimed capabilities must be tested item by item — this is the book's consistent stance on closed-source and fast-iterating products (Grade C: behavior as described in the migration docs, pending re-verification in the target environment). Community material is largely stuck at v1; before citing any configuration found online, you must pin the version number and run it yourself once: that is the terminology tax, and this chapter pins everything to v2.2.7.

Paying the terminology tax can be standardized into three steps, written into the team's onboarding spec: **step one, pin the version** — every configuration appearing in materials is annotated "verified on vX.Y.Z"; **step two, run the minimal verification** — new configurations first run through a minimal loop in a throwaway directory, not straight into the project repo; **step three, record the divergences** — any behavior that contradicts the documentation goes into the internal known-issues table, with the version number attached. These three steps cost about an hour, while skipping them costs at least a day per incident — and in most cases a production outage on top.

### 34.1.4 The Cost Model: Don't Conflate the Three-Piece Set

"Open source, free" only covers CLI / Desktop / SDK; the model channel is two separate accounts (prices are an official-page snapshot 2026-11-12; re-verify before citing):

| Item | Price | What it is | Required |
|---|---|---|---|
| CLI / Desktop / SDK | $0 | MIT open source; BYOK to 75+ providers | Yes |
| OpenCode Go | $10 / month | 31 curated models, rate-limited by a USD monthly quota (5-hour window = 20% of the monthly quota) | Optional |
| Go Plus / Go Teams | $40 / month · $20 / person-month | Higher quota / an independent quota per person | Optional |
| Zen gateway | Metered, from $0.05 / 1M input | 50+ curated models, pay-as-you-go | Optional |

The officially listed "bring-your-own free models" are explicitly annotated with regional restrictions (including Hong Kong SAR and Macao SAR, China); the paid Go / Zen and enterprise BYOK paths carry no such restriction statement (Grade C: verify against the target environment). Whenever you make training or rollout commitments, do not write "bring-your-own free models" into them; use in mainland China should have domestic providers or an intranet gateway preset as the fallback.

Where the three-piece set gets conflated: the "channel" and the "tool" accounts are often reported merged. The $0 on the tool side makes people think the whole thing is free, while the model channel's metered billing becomes the dominant cost once the team scales. The correct unit of accounting is the "person-month": tool subscriptions times headcount, plus channel usage times call volume — the two curves have different slopes, the former linear, the latter superlinear in task volume (long contexts, retries, multi-agent amplification; echoing the hidden costs of Chapter 12).

The risk list, grouped by "will it wreck a delivery," into three groups: **terminology risk (high)** — version confusion and feature regressions; mitigation is pinning v2.2.x and testing item by item. **Security risk (medium)** — `/share` generates a public link that requires an active unshare, permissions rely on approval rather than process isolation, `external_directory` defaults to allowed; mitigation is setting `share: disabled`, adding ask rules, and never pointing it at unreviewed production repos. **Delivery risk (medium-low)** — inference endpoints route abroad and iteration is extremely fast (about 100 releases in 15 days, 4,246 open issues, snapshot 2026-11-12); mitigation is an intranet gateway fallback plus version pinning — stability comes from freezing the version, not chasing the new.

## 34.2 Runtime Mechanics

First, the verdict: **the pipeline of one prompt is nearly identical everywhere; the forks are at step 2 (where capabilities come from) and step 4 (who has the right to say no) — those two steps are design; the rest is engineering.**

### 34.2.1 The Six Steps of One Prompt

OpenCode's handling of one request, taken apart (Grade B: an execution model generalized from official documentation and observed behavior, not a line-by-line source comparison):

1. **Service discovery**: automatically start or connect to the resident server.
2. **Configuration and registration**: the six configuration layers converge; providers / tools / skills / MCP enter.
3. **Model call**: messages plus tool declarations; tool_calls come back.
4. **Permission decision**: permissions last-match → policies hard constraints → if ask is hit, an approval dialog appears.
5. **Execution and write-back**: shell / edit / read execute; results truncated, diagnostics fed back.
6. **Loop or wrap-up**: stop when there is no tool_call or steps run out; pushed over SSE, persisted to disk.

Against the loop's four beats in Chapter 3, steps 3, 5, and 6 are the engineered versions of perception, action, and observation; what genuinely differs across implementations is only step 2 (what capabilities get registered) and step 4 (which layer the permission intercept sits on). When writing a self-built kernel, these two positions correspond to the `tools` and `permission` slots in Chapter 32's skeleton.

Each of the six steps hides half a pitfall, worth calling out one by one: step 1's pitfall is assuming the server follows the terminal — it is actually user-level resident, and killing the terminal does not kill it; step 2's pitfall is the merge direction of the six configuration layers — ordinary settings are nearest-first, so when debugging, temporarily empty the project-root configuration first and confirm the problem is not in the configuration layer before digging deeper; step 3's pitfall is tool declarations inconsistent with actual capabilities — a tool declared but not registered gets rejected at step 4; step 4's pitfall was already covered — ordinary settings and hard constraints run in opposite directions; step 5's pitfall is write-back without truncation, stdout flooding straight back into the window; step 6's pitfall is a wrap-up condition that only checks "no tool_call," forgetting the two hard exits of step limit and budget limit (corresponding to Chapter 3's triple termination).

### 34.2.2 LSP Diagnostic Write-Back: The Hardest Differentiator, and the Easiest One to Get Wrong

v1's native LSP integration was its hardest differentiator against pure-grep approaches: it auto-detects the project language, spins up tsserver / gopls / rust-analyzer, and after every file write feeds **real compile diagnostics (line + column) back to the model**, closing the loop of "edit → compile → diagnose → edit again." It turns "the model guesses where the compile error is" into "the tool returns the real diagnostic."

v2 is currently in a regressed state: the migration documentation states explicitly that the `lsp` configuration is "kept but not run" — no LSP tool, no diagnostic write-back (Grade C: verify against the installed version). Online sources contradict each other exactly here, and the root cause is the version. The substitute: wire the project's own lint / typecheck commands into the loop — diagnostics come back as a tool return instead of the model's self-assessment, and the output must be truncated or summarized to avoid flooding the context.

The teaching value: **the same field name is two different things in two versions.** Nowhere better shows that "feature lists" cannot be trusted — another instance of Part 5's insistence that "defaults are more reliable than feature checklists."

Placed inside Chapter 31's tool-surface cross-cut, the LSP write-back's position becomes clearer: diagnostic write-back is essentially turning the "compiler" into an implicit tool — it takes no slot in the tool list, yet auto-triggers after every write operation and returns a structured result. This is isomorphic to Chapter 31's judgment: **failure decidability determines retry strategy** — with a diagnostic carrying real line numbers, "edit it again" has a clear target; without one, the model can only reread the file and guess, and retry becomes a lottery. So when wiring lint / typecheck yourself, the critical part is not hooking up the command but guaranteeing the return value contains three fields: line number, column number, and error category.

### 34.2.3 Code Mode: What Changes Is Tool Discovery

With 10+ MCP servers attached, tool descriptions reside in every turn. Code Mode folds the "flat tool list" into a namespace the model calls on demand (Grade A: official mechanism; Grade B: the budget classification is pedagogical calibration, not measured values):

| Cost item | Grows with | Cost of the default approach | OpenCode's containment |
|---|---|---|---|
| Tool descriptions | Tool count × description length | Every MCP tool laid flat into provider tools | The tools.<server>.<tool>() namespace |
| Skill metadata | Skill count | name / description resident in the prompt | autoinvoke: false hides them; still explicitly loadable |
| Session history | Turns × return length | Full messages recomputed every turn | subagent independent context + compression |
| Tool results | stdout length | Full output fed straight back | Result truncation / summary |

The transferable conclusion in one sentence: **split the "capability inventory" from the "capability call" — what should be resident is the entry point, not the full schema.** This holds for any harness with multiple MCP servers attached, and is the direct application of Chapter 4's context budget to the tool surface.

Why are tool descriptions the most expensive item? Because they carry a "paid every turn" property: skill metadata and session history each have their own compression moments, but as long as a tool stays attached to the provider, its description sits in the window every turn. The compounding of this account is scary: one 300-token tool description over a 20-turn task is a fixed outlay of 6,000 tokens — not counting the attention dilution caused by it crowding the slot (Chapter 4 position sensitivity). So reclaiming the tool surface is always the first priority of context optimization — compute the "fixed per-turn outlay" first, then talk about "per-turn peaks."

### 34.2.4 Where Capabilities Come From: The Six-Step Loading Order

Within the same harness, six classes of capabilities enter in a fixed order; understanding the order is what explains "why an allow written in the repo does not unlock a global deny":

1. **Built-in plugins load first**: `opencode.config.policy` and `opencode.provider.opencode` cannot be disabled by a repo — the governance base precedes all configuration.
2. **The configuration chain converges across six layers**: ordinary settings are nearest-first, policies reverse-priority; the two chains run in opposite directions.
3. **Agent definitions enter**: the frontmatter of `.opencode/agents/*.md` decides model, mode, permissions, and steps; primary (build / plan) and subagent (general / explore) are tiered, and a subagent cannot spawn grandchild agents.
4. **Skills discovery**: beyond the native directory, compatible with `~/.claude/skills` and `.agents/skills`, plus support for an HTTP skill directory (an `index.json` manifest) to distribute skills to the team in one place.
5. **MCP servers register**: two classes, local (stdio) and remote (HTTP + OAuth PKCE); tool names normalize to `<server>_<tool>`, and prompts become slash commands.
6. **Plugins last**: `.ts` / `.js` under `.opencode/plugins/` load automatically, the four-part form extending server / TUI / GUI / RPC at once; the `-` prefix disable has no effect on built-in governance plugins.

Judged against Chapter 32's five tiers, OpenCode has fully covered tiers 2 through 5, and each tier has a clear on-disk location and can be policed by policy — this is what makes it more worth copying than "having more features." The most reusable item: symlink your existing skill directory to `~/.claude/skills` and the same source works across OpenCode, Claude Code, and Codex — **capability assets are not bound to a single vendor**.

The strategic meaning of three-way same-source exceeds convenience itself. Skill assets (team conventions, checklists, operating criteria) are the hardest sediment to rebuild — text accumulated over hundreds of deliveries — while tools are replaceable. Once the skill format is jointly read by multiple hosts (`SKILL.md` plus optional `scripts/` and `references/` is becoming the de facto convention), the largest chunk of migration cost in switching tools disappears. Conversely, this is the extra return on treating `SKILL.md` as the "tier-② interface": Chapter 32 says it is highly compatible; here is the organizational consequence of that compatibility — **the more universal the interface, the more the asset holds its value**.

The HTTP skill directory (the `index.json` manifest) deserves a sentence of its own: it means skill distribution now has the form of "one intranet URL distributing skills uniformly," and updating team conventions changes from "everyone pulls their own repo" to "edit one manifest." This does not contradict Section 33.4's "do not build your own skill marketplace" — marketplace governance goes to the host; you maintain only the manifest and content.

## 34.3 Six Harnesses Compared on Eight Decision Points

First, the verdict: **feature checklists lie — all six can read files, edit files, run commands, attach MCP, and spin up subagents; listing features only yields six identical tables. The defaults are the design.**

A real meeting-room scene: a team ran a six-tool selection and produced a 40-row feature comparison table, with a checkmark each for "supports MCP," "supports subagent," "supports streaming." Nobody at the meeting could answer one question: "for the same deny operation, on which layer does it happen in each of the six?" — and the answer to that question is what decides whether unattended CI is dareable, whether an incident can be intercepted, and whether audit can replay. A checkbox table measures "whether it exists"; fork analysis measures "what happens when things break." What selection is really buying is the latter.

The right way to compare is Chapter 29's eight decision points: each cell only records "what default it chose," never good-or-bad. The two tables below are Grade B pedagogical calibration for building intuition; for details, always go back to the Grade A evidence in Chapter 30 and Section 34.1.

**The first four decision points (tools / editing / permissions / context):**

| Decision point | OpenCode | Codex | Claude Code | WorkBuddy | Pi | DSH |
|---|---|---|---|---|---|---|
| Tool surface | shell / edit / read + LSP (v2 regression) | apply_patch + exec | Read / Edit / Bash + hook | skills + MCP surface | 4 tools | ctx.* capability surface |
| Editing primitive | edit (v2 merge) | Structured patch | Unique-string replacement | Product-grade wrapping | Whole-file write | Provided by plugins |
| Permission boundary | Rules + hard policy | Approval → rules → OS sandbox | hooks priority chain | Product policy / approval | Unguarded | Plugin sandbox |
| Context | subagent + Code Mode | Compression | memory + skills | Directory tree (inferred) | Session tree | Append-only ledger |

**The last four decision points (state / extension / observability / distribution):**

| Decision point | OpenCode | Codex | Claude Code | WorkBuddy | Pi | DSH |
|---|---|---|---|---|---|---|
| State recovery | server + SQLite | rollout / approval storage | JSONL sessions | Directory tree + traces | JSONL session tree | Revocable mounts |
| Extension mechanism | All five tiers open | Rules + MCP | hooks / skills / subagent | skills / plugins / MCP | Same-process TS | ctx.* extension points |
| Observability | OpenAPI + SSE + debug paths | Statically auditable rules | hooks events + transcript | traces / audit-log | Readable session tree | Trajectory |
| Distribution trust | MIT · no process sandbox | Partially open source · OS sandbox | Closed source · open-source SDK | Closed source · account governance | Open-source minimal · unguarded | Open source · uninstall-rollback |

![Figure 34-2 Six harnesses × eight decision points master table](../../figures-en/fig-34-2.svg)

The two tables compress into three groups of key forks — they decide whether, when something breaks, you can intercept it, trace it, and change it:

**Which layer the permission intercept sits on.** Kernel level: Codex (OS sandbox); callback level: Claude Code (hooks); policy level: OpenCode (policies), WorkBuddy (product policy); plugin level: DSH (backend); no intercept: Pi. This column has the widest span — of Chapter 31's five boundary models, the six vendors occupy nearly one each. The closer the intercept layer is to the kernel, the more it can actually block; the further out it sits, the more it can only leave evidence.

**How state survives.** Service-held: OpenCode (SQLite + server); file ledgers: Claude Code / Pi (JSONL), DSH (log); directory tree: WorkBuddy; rollout: Codex. Two questions are shared: can it resume after a break, and can a change be revoked.

**Who extension actually changes.** Changing rules: Codex (rules are data); changing lifecycle: Claude Code (hooks); changing capability registration: OpenCode and DSH; changing same-process code: Pi. The deeper the object an extension changes, the more rollback depends on the host's symmetric design (the conclusion of Chapter 32's five tiers).

The landing point of the comparison is not a ranking — it is constraints. Three typical constraints map to three routes:

**Constraint A: model neutrality / code stays in-domain.** Pick OpenCode: BYOK to 75+ providers, can point at an intranet gateway, policies as a provider whitelist. The full cost of this route was already listed in Section 34.1 — configuration, models, permission boundaries, and version terminology are all carried by you. It fits organizations that treat "code stays in-domain" as a hard constraint and have a platform team to absorb the configuration burden.

**Constraint B: out-of-the-box code quality.** Pick Claude Code / CodeBuddy: model and harness co-tuned, mature ecosystem, low onboarding cost. The cost is model and account lock-in — once the vendor adjusts pricing or policy, switching cost suddenly materializes. The mitigation is precisely a side product of Constraint A's route: skill assets are same-source across three edges; you can lock the tool, but not the accumulation.

**Constraint C: a minimal auditable kernel.** Pick Pi or Chapter 32's self-built minimal kernel: four tools plus a thousand-token prompt, all behavior readable, every line explicable. The cost is that governance, observability, and recovery must all be built by you — it suits scenarios where "explicability" is the first constraint (regulatory review, safety-critical), not daily development.

There is no fourth route of "a bit of everything" — the essence of a constraint is giving something up. Teams that hesitate among the three for more than two weeks usually mistake the three constraints for three preferences; return to Section 33.1, write the hard constraint as one sentence, and the decision usually comes immediately.

The red line, repeated: **do not turn selection into a benchmark; do not settle the tool list before the editing primitive is decided.**

## 34.4 Lessons from a "Governable Open-Source Harness"

First, the verdict: **OpenCode proves that open source and governance are not opposites — governance can be made into configuration, and configuration can be made into hard constraints.**

An implicit assumption of the past: only closed-source products carry enterprise-grade governance; open-source products can only rely on convention. OpenCode took that assumption apart: agent definitions are Markdown, policies are JSON, the loop is an HTTP-callable service. Governance strength depends on design (reverse priority, a bypass-proof kernel, never a popup), not on whether the source is public.

Its shortcoming comes from the same place: **spread open means the responsibility is yours.** Configuration, model choice, permission boundaries — you set them all, and the v1 / v2 fault line collects an extra terminology tax. So: "copy three things, refuse three things." Copy the policies reverse priority (into any tiered access-control whitelist), copy the skill-directory compatibility (one skill, same source on three edges), copy headless + OpenAPI (`opencode run` into PR pipelines, with a read-only reviewer subagent for code review). Do not copy v1 configurations from the internet (three breaking changes plus eight renamed fields), do not write "bring-your-own free models" into commitments (regional restrictions must be tested), and do not point it at production repos without a review mechanism (no process sandbox; approval is not isolation).

Usage judgment: as a teaching specimen and the control group for "model neutrality / cost control," its value is high; as a daily primary tool, mature closed-source products still have steadier code quality and ecosystem. Its cells in the selection matrix are Chapter 33's "multi-model / cost control" and "offline intranet" rows — what OpenCode fills in is the "model neutrality / code stays in-domain" column.

For teams planning to build their own (the readers of Chapter 32), this lecture carries one more layer: a self-built kernel need not invent the governance surface from scratch. Reverse priority, a bypass-proof kernel, never-a-popup hard constraints, headless service form — all four are public specimens whose designs can be copied, and their implementation scale is not large: policies is essentially an ordered set of action / resource / effect triples plus one evaluation order; a few hundred lines finishes it. **The difficulty of building your own was never the mechanism — it is the defaults and the order. That loops right back to the sentence at the top of this chapter: the loops are all roughly the same; what differs are the defaults.**

## Chapter Summary

- OpenCode's architectural root cause is client/server: the agent is an HTTP-callable service, state lives on the server not the client, and observability is an API, not a log format.
- Governance rests on two mechanisms running in opposite directions: ordinary settings are nearest-first, policies are reverse-priority and never a popup — a repo allow does not unlock a global deny, and bypass prevention is written into the kernel.
- The six-way comparison forks in three places: which layer the permission intercept sits on, how state survives, and who extension actually changes; only by reading these three can you avoid being led around by feature checklists.
- **One sentence to remember**: the loops are all roughly the same; what differs are the defaults.

## FinBot in Practice

The FinBot team did not switch its primary tool, but moved three things from OpenCode into its own harness — all three are governance-idea migrations; no new tool is introduced:

**First: policies' reverse priority.** FinBot's original permissions were "project configuration nearest-first"; each business line's configuration could override the head-office baseline. After refactoring per Section 34.1.2, baseline rules (no write operations, no reading production credential paths) sit at the far left of the chain and never show a popup; business lines may only tighten below them, never loosen. Post-refactoring retest: all configurations loosened by business lines became inert, and `deny_rate` dropped 1.3 percentage points (previously mis-allowed `read:*` calls were intercepted again).

**Second: separating the capability inventory from the capability call.** FinBot's rule-base retrieval tool originally kept the schemas of all 27 rule domains resident in the prompt; after switching to "one resident entry point + on-demand loading of domain schemas," context usage per investigation dropped about 18% (42,000 → 34,500 tokens, internal snapshot 2026-11), with `avg_turns` unchanged — exactly the application of Code Mode's transferable conclusion.

**Third: skill-directory same-source across three edges.** After the 14 rule-criteria `SKILL.md` files were symlinked into the compatible directory, the risk-control rule assets could be loaded by two hosts within the team simultaneously, and rule changes are made in one place. A side benefit: audit criteria became unified — skill assets have their own version control and review records, no longer scattered across each host's private directories.

One lesson also comes from this chapter: the team once configured a v1-style `permission` object in a pilot environment based on online material; under v2.2.7 it silently did not take effect — recovery came only after migrating item by item against Section 34.1.3's field mapping table. The incident was written into the first rule of the team's onboarding spec: **before citing any external configuration, pin the version first, test it yourself first.**

## Further Reading

- The definition of the eight-decision-point coordinate system and the boundary-strength spectrum: Chapter 29, "The Eight Decision Points Coordinate System"
- Source-level deep dives of the five harnesses (Codex's three-layer defense, Claude hooks, DSH's reversible mounts): Chapter 30, "Deep Anatomy of Five Harnesses"
- The five boundary models and the four context strategies: Chapter 31, "Three Cross-Cuts: Tools, Permissions, Context"
- The selection matrix and the three-phase adoption: Chapter 33, "Selection Matrix and Team Adoption"
- The five extension tiers and the minimal kernel: Chapter 32, "Extension Points and the Self-Built Kernel"
