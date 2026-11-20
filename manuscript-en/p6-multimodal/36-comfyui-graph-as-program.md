<!-- translated from manuscript/p6-multimodal/36-ComfyUI图即程序.md on 2026-11-20 -->

# Chapter 36: ComfyUI — Graph-as-Program

> **How to read this chapter**: After finishing this chapter, you should be able to answer three questions: what does ComfyUI's execution engine actually do for one request, why does changing one parameter not require rerunning the whole graph, and what must a canvas gain before it deserves the name "production-grade workflow". This lecture is built on the execution model and source structure — not written as a button manual.
> **Original lectures**: Part 5-04 The ComfyUI mental model / Part 5-05 Production-grade workflows / Part 5-06 Video and scaling
> **Core conclusion**: **ComfyUI is not drawing software; it is a DAG execution engine with a GUI. Nodes are pure functions, edges are tensors, and the workflow JSON is the source code — once you see how a request travels, everything else is parameters.**

## 36.1 The mental model: the node graph is a program

The claim: **look at ComfyUI through the single lens of graph-as-program and three things hold at once: nodes are pure functions, edges are tensors, and saving a workflow equals committing code.**

### 36.1.1 Three equivalences

| View | On the canvas | In a program | Cost of violating it |
|---|---|---|---|
| Node = pure function | A box (e.g. KSampler) | A function producing deterministic output for given input | Hidden state; cache misses, irreproducible results |
| Edge = tensor | A wire (typed) | A strongly typed dataflow variable | Wrong type wired in; blows up at runtime |
| JSON = source | The canvas file | An executable graph description | Treating the canvas as the asset and the JSON as a draft; versioning spirals |

"Pure function" carries one explicit exemption: the sampling node carries randomness, decided by the seed. So the more precise statement is — **deterministic output for given input, except for the seed**. The exemption does not break the model; it reinforces the discipline: the seed must be written explicitly into parameters and output metadata. It is the sole source of randomness and the sole credential of reproducibility (Chapter 35, 35.2.7).

"Edge = tensor" is about types. LATENT, IMAGE, CONDITIONING, and MODEL are four first-class citizens; plugging IMAGE into a port that wants LATENT gets stopped by the front end outright. This is not a convenience feature; it is a type system: **the wire's type is the interface contract** — errors surface at wiring time, not after two hours of video rendering.

Walk the three equivalences through a minimal node graph: Load Checkpoint → CLIP Text Encode → KSampler → VAE Decode → Save Image. As a program it reads as five lines — load weights to get the triple; encode the prompt into conditioning; run iterative sampling with the conditioning and initial noise as inputs; decode latents into pixels; write to disk. The five wires on the graph correspond to five variables; wire types correspond to variable types; "change KSampler's parameters" on the canvas corresponds to "change the arguments of this one function call" in the program — nothing else moves. Understanding these five lines hands you the key to reading any complex workflow: no matter how large the canvas, it is only an expansion and composition of these five actions.

![Figure 36-1 The node graph and the dataflow program, side by side](../../figures-en/fig-36-1.svg)

The most notable line in Figure 36-1 is the choice of the primary data type: **LATENT never materializes into pixels before VAE Decode.** That sentence is the material foundation of the whole system, and it pays three dividends:

First, **non-destructiveness comes free**. img2img merely swaps the source node of the LATENT; inpainting merely freezes the latents outside the mask; neither needs a separate pipeline — because pixels never materialize, all editing happens in latent space (the decode-once dividend of Chapter 35, 35.3.1).

Second, **compute is saved at the source**. Pixel-level operations are deferred to the last moment, and every intermediate node handles data at latent-space magnitude.

Third, **inpainting holds by nature**. Leave everything outside the mask untouched and resample inside it — in LATENT semantics this is simply "copy part of the tensor, recompute the rest" — the foundation beneath every editing technique in Chapter 37.

### 36.1.2 The complete lifecycle of one request

From submission to retrieving the output, a request passes through five steps:

```text
1  POST /prompt        submit the API JSON
2  PromptQueue         enqueue and assign a sequence number
3  DynamicPrompt       expand dynamic graphs (nodes may generate subgraphs at runtime)
4  ExecutionList       topological sort, then execute (only the changed subgraph)
5  /ws and /history    push progress; GET /view fetches outputs by filename
```

The front-end node panel is not hand-drawn either: the front end renders node UI automatically from `GET /object_info`. **The node registry itself is the interface contract** — which is why custom nodes are recognized the moment they are installed, with no front-end changes. Read that sentence thoroughly and you understand why the ComfyUI ecosystem could grow thousands of custom nodes: the registry drives everything.

Now step through what each of the five does, because when debugging you will locate failures by step:

**Step 1, POST /prompt.** The server accepts only API JSON. The most common error at this step is submitting a workflow JSON with UI coordinates — at best rejected by validation, at worst fields silently ignored and the run produces unexpected results. The receipt for a successful submission is a `prompt_id`, the primary key of every subsequent query: progress, history, outputs, audit logs — all strung together by it.

**Step 2, enqueue.** PromptQueue numbers requests and queues them. The queue is the first bottleneck to surface when "several people share one card": with no priorities, long tasks hog the card and interactive requests sit behind a dozen batch jobs (Section 36.3.6 gives the queue-design conventions).

**Step 3, expand the dynamic graph.** DynamicPrompt lets nodes generate subgraphs at runtime. This is the only stage where "the graph you see on the canvas" and "the graph actually executed" can diverge — if you use custom dynamic nodes, confirm what the expanded graph looks like before anything else when debugging.

**Step 4, topological sort + execution.** ExecutionList executes in dependency order and, paired with input-fingerprint caching, runs only the changed subgraph. This step answers every "why was it so fast this time" question: the model did not get faster; most nodes hit the cache.

**Step 5, retrieve the output.** Progress arrives over `/ws`, results land in `/history`, and files are fetched via `/view` by filename. Note that what you fetch is only a file reference; metadata (seed, model hashes, parameters) must be written into PNG info chunks by output-layer nodes at save time — the physical carrier of the 36.2.3 versioning spec.

### 36.1.3 A walk through the source structure: which part owns what

Based on the repository's current structure (evidence taken 2026-11-11 on the ComfyUI v0.44.x line; re-verified 2026-11-20, latest is v0.44.1, and the files and HTTP endpoints involved in this section are unchanged), the key files and their responsibilities:

| File / directory | Responsibility | Key point |
|---|---|---|
| `main.py` | Registers nodes, starts PromptServer | Entry point |
| `server.py` | aiohttp + PromptQueue | `/prompt` `/object_info` `/ws` `/view` |
| `execution.py` | PromptExecutor / DynamicPrompt | Graph parsing and expansion |
| `comfy_execution/` | TopologicalSort + ExecutionList | Execution and caching; `caching.py` uses input fingerprints as cache keys |
| `nodes.py` | NODE_CLASS_MAPPINGS registry | Registry-driven UI |
| `comfy/` | sd.py loading, model_patcher, model_management | Model loading and VRAM management |
| `comfy/sample.py` | Noise → sampler → step-by-step denoising | Where Chapter 35's theory lands |

Three-line summary: **execution and loading are separated** (the execution layer handles only the graph, the comfy/ layer only the models; changing one leaves the other untouched); **caching uses input fingerprints** (same node, unchanged inputs, reuse the last output); **the registry drives the UI** (extensions need no front-end changes).

### 36.1.4 Four cache tiers: why changing one parameter does not rerun the whole graph

The execution engine decides the recomputation scope by "which nodes' inputs changed", judged by the **input fingerprint**: each node's inputs are hashed into a fingerprint; unchanged fingerprint, reuse the last output. Four cache tiers, each covering one scenario:

| Cache | Strategy | Use for | Key point |
|---|---|---|---|
| NullCache | No caching | Debugging / forced rerun | Slowest but cleanest |
| LRUCache | Evict least-recently-used | General | Hits depend on input fingerprints |
| HierarchicalCache | Layered reuse | Large-model multi-node graphs | Reduces repeated loading |
| RAMPressureCache | Evict by memory pressure | Tight VRAM / RAM | Pairs with offload |

There is also a patch layer called `IS_CHANGED`: a node can declare itself "dirty", covering the case "input fingerprint unchanged but an external resource changed" — typically a random seed or an external file update. Without this layer, changing an external config file would leave the engine falsely concluding "nothing needs rerunning".

This mechanism explains the most frictionless experience in daily use: change only the prompt and the model-loading nodes hit cache directly; change only the seed and everything upstream is reused, with only sampling and downstream rerun. **"Run only the changed subgraph" is not a product feature; it is the direct corollary of input-fingerprint caching.**

A complete example is worth walking through, because it demonstrates three caching properties at once. Suppose a canvas has five nodes: load base, encode positive, encode negative, sample, decode-and-save. Run one executes everything and caches the outputs. Run two changes only the seed: the base loader's inputs (model file + hash) are unchanged, same fingerprint, hit; the two encoders' inputs (text + encoder) are unchanged, hit; the sampler's inputs include the seed, which changed — different fingerprint, recompute; decode-and-save follows the sampler, recompute.

Run three changes the negative word list: encode-negative recomputes, but note — its only downstream is the sampler, so encode-positive still hits. Run four swaps an external reference-image file while text and parameters stay the same: input fingerprints cannot detect that the file's contents changed, which is exactly why `IS_CHANGED` exists — the node declares "an external resource I depend on was updated", forcing itself and its downstream dirty.

After the four scenarios, the boundary of caching is clear: **fingerprints cover "input values", IS_CHANGED covers "dependencies beyond inputs", NullCache is the fallback for "trust nothing".** If you suspect the cache swallowed a change while debugging, the first move is to switch to NullCache and rerun.

### 36.1.5 Two JSONs: what can be saved is not necessarily what can be served

ComfyUI produces two JSONs, and mixing them up is the pit newcomers fall into most often:

| | workflow JSON | Export (API) JSON |
|---|---|---|
| Contents | Node positions, wires, UI state | Pure nodes + inputs + wires |
| For whom | Humans, for editing | Programs, for execution |
| Into git? | Yes, managed as source | Archived alongside as a build artifact |
| Who consumes it | The canvas | Only `POST /prompt` accepts it |
| Extra fields | Piles of coordinates irrelevant to execution | No UI coordinates |

One concrete scenario to walk through the division of labor. A designer drags out a template on the canvas and hits save, producing a workflow JSON — 37 nodes' coordinates, the collapse states of groups, even a screenshot of the last selected node. That file belongs in git: reopening the canvas restores the layout. To hook the template into a service, export via Export (API), yielding a clean JSON with only node types, input values, and wires; swap the prompt and seed for placeholders, and it becomes the service template. The business side passes parameters, the server fills the placeholders, then POSTs /prompt. Across the whole chain, the workflow JSON never leaves git and the API JSON never leaves the server — each file stays in its own world, with zero chances to mix them and zero chances for accidents.

One sentence to remember: **the workflow JSON is source code; the API JSON is a build artifact.** Production services consume only the latter, pinned to versions and model hashes. POST a coordinate-laden workflow JSON straight to the service and at best it is rejected, at worst it silently produces an output where "you thought you submitted A but B actually ran".

From this, Section 36.2 derives three engineering conventions — put on record here: the workflow JSON goes into git with versions and model hashes in the name; seed and model version go into output metadata; custom nodes are version-pinned and the team shares one whitelist.

### 36.1.6 Custom nodes: the entrance for extension is also the entrance for risk

Custom nodes are the engine of the ComfyUI ecosystem and the largest source of instability in production. The problem is not "can it be installed" but **uncontrolled dependencies and versions**: a node pack may drag in a string of Python dependencies, may break when an upstream library upgrades, may quietly change output semantics in some update.

The team's answer is one word: **whitelist**. Three concrete practices:

First, **test before whitelisting**. A new node is validated in a test workflow — outputs consistent with documentation — before entering production templates. This process mirrors Chapter 22's tool-admission thinking exactly: the more extension points, the harder the admission discipline.

Second, **pin versions**. Node-pack version numbers go into the environment manifest; upgrades go through review. The node registry returned by `/object_info` can be checked against the manifest to verify the live environment — a low-cost environment audit.

Third, **minimal install**. Node packs you do not need are never installed. Installing piles of "might need someday" nodes means burying a batch of unaudited code paths under the execution engine — the same discipline as Chapter 5's least-privilege principle for tool surfaces: **the capability surface equals the risk surface.**

### 36.1.7 Anti-pattern: three canvases, three environments

Naming the most common team anti-pattern: three people each maintain their own canvas, install their own nodes, their own model files, their own sampling parameters. On the surface everyone is "using ComfyUI"; in reality there are three mutually incompatible private environments.

The failure mode is concrete: the same workflow JSON produces three different results on three machines, and nobody can answer "which one is the baseline". Debugging requires aligning three variables at once — node versions, model hashes, driver versions — none of which should have been variables in the first place.

The root of this anti-pattern is not technical; it is a stage mismatch: **the personal-stage habit of "if it runs, ship it" is carried straight into the team stage.** The source's judgment on this problem: "one person's ComfyUI works great; five people have five environments". The fix is not a verbal agreement to "align on something" but making the environment itself a managed asset: a node whitelist, a model repository, a unified image. This layer is developed in the optional platformization topic (38.3), but the discipline must be kept from the very first person.

## 36.2 Production-grade workflows: generating images and going live are two different things

The claim: **one person's canvas only needs to "run"; five people's canvas must answer four questions — will swapping the model blow up, can outputs be reproduced, who retries on failure, how do parameters change.** The difference is not node count; it is layering, a versioning spec, and one API exit.

### 36.2.1 The five-layer split: each layer does one thing

The first principle of a production workflow: cut the graph into five layers by responsibility, connect layers through explicit data types, and no layer swap should ever require touching the other four:

| Layer | Contains | Input → output | Swap impact |
|---|---|---|---|
| ① Model layer | checkpoint / diffusion + CLIP + VAE loaded separately | Model files + hashes → MODEL / CLIP / VAE | Re-validate all downstream |
| ② Conditioning layer | prompt encoding, negative, ControlNet, IPAdapter, mask | Text / reference image / mask → CONDITIONING | Local |
| ③ Sampling layer | sampler × scheduler, steps, cfg, seed, denoise | LATENT + CONDITIONING → LATENT | Local |
| ④ Post-processing layer | upscaling, inpainting, color correction, watermark | IMAGE → IMAGE | Local |
| ⑤ Output layer | saving / naming conventions / PNG metadata / backflow to the asset library | IMAGE + metadata → files / assets | Requires a spec |

![Figure 36-2 ComfyUI's five-layer production architecture](../../figures-en/fig-36-2.svg)

Read this table by its last column: **only the model layer is a global change; every other layer's swap impact is local**. That is the entire point of layering — swapping a LoRA (conditioning layer) does not rerun the post-processing spec, and changing the upscale factor (post-processing layer) does not touch conditioning. Conversely, if changing one parameter requires adjusting three layers at once, the layers were cut in the wrong place.

A few practical notes per layer — one most common mistake each:

**Model layer: load the three model classes separately.** A checkpoint usually bundles three things — the diffusion backbone, CLIP, and the VAE. A production workflow should load them separately and hash-annotate each. The reason is direct: swapping a LoRA touches only the backbone-side patch, and swapping the text encoder touches only the conditioning layer; loading them bundled amplifies the blast radius of "swap one of them" to all downstream — exactly the source of "swap impact: re-validate all downstream" in the table. Load them separately, and the blast radius shrinks to its true extent.

**Conditioning layer: manage negative prompts as conditions, not as parameters.** The negative word list is part of the conditioning and should be versioned together with the positive template, not left in a UI input box for ad-hoc edits. A negative list without a version number is enough to make the same template produce different styles on different dates (Chapter 37 will template prompts as a whole, with the same convention).

**Sampling layer: touch only one of the four at a time.** The single-variable discipline for steps, cfg, sampler, and scheduler was covered in 35.2.7; the workflow-level addition: put the four into a "sampling preset" subgraph, and run comparisons by swapping presets, never by editing nodes one by one. Editing nodes leaves no change record; swapping presets naturally generates a comparison chain.

**Post-processing layer: upscaling is the number-one source of VRAM spikes.** Low-resolution sampling runs flat the whole way; the moment you enter the upscale node, VRAM hits the ceiling — the most common OOM scene on a 24GB card. So the upscale factor must have a written cap in the template, bound to the card's VRAM budget (see the waterfall chart in 36.3.2).

**Output layer: the naming convention is the asset catalog.** Output filenames should carry the template ID, date, and seed so the asset library can be searched coarsely by filename alone. Randomly named outputs are the same as no outputs — anything that cannot be found again produces no reuse value.

### 36.2.2 ModelPatcher: why eight LoRAs can stack

LoRA's engineering value is that it is a **non-destructive patch**: the model file is untouched; a pluggable delta hangs off the weights; multiple patches can stack and be removed individually, without duplicating the base model's VRAM footprint.

```python
# Non-destructive patching (illustrative; equivalent to ComfyUI model_patcher behavior)
model, clip, vae = load_checkpoint(base.safetensors)   # base loaded only once
model = apply_lora(model, char_lora, strength=0.8)     # character patch
model = apply_lora(model, style_lora, strength=0.6)    # style patch
model = apply_controlnet(model, cn, image)             # composition condition
model_management.free_memory_if_needed()               # swap in/out when VRAM runs short
```

Three-line summary: **non-destructiveness equals composability** (patches are deltas that do not copy the whole weights — only then can multiple LoRAs hang at once); **base and patch versions must be bound** (swap the base and patches may all break; the asset library must hard-code the pairing, Chapter 37, 37.2); **VRAM management is its own layer** (model_management swaps in and out under pressure, decoupled from graph execution).

The four conditioning controls get their positions here — all sit in the conditioning or post-processing layers, each governing one kind of "constrain by image, not by words":

| Technique | What it solves | Input | Typical pitfalls |
|---|---|---|---|
| ControlNet | Composition / pose / edges / depth | Reference image + preprocessor | Weight too high crushes the prompt |
| IPAdapter | Style / subject similarity | Reference image | Conflicts with LoRA; face collapse |
| Inpainting | Change one region only | mask + denoise | Edge blending; denoise too high |
| Upscaling | Resolution and detail | Upscaler model / second sampling pass | VRAM spikes; detail repainting drifts |

When to use a reference image instead of words? The source gives one criterion: **a specific brand color, a particular composition, a certain character's face — describing these in language loses information; giving the condition directly as an image is more accurate.** Words give direction, images give constraints; the more constraints, the higher the usable rate — but you may also crush the model's native expressiveness.

One overarching principle governs conflicts when stacking the four: **add one at a time, run an acceptance check after each addition.** ControlNet at 0.8, IPAdapter at 0.9, and a character LoRA at 0.75 all at once — when the image collapses, attribution is impossible. The correct order: introduce one by one from zero, each with a fixed-seed acceptance check. This matches the multi-LoRA stacking discipline (Chapter 37, 37.2 expands it into "lower the weight, add one by one, verify one by one"); in essence both degrade a "combinatorial problem" into a "serialized single-variable problem".

### 36.2.3 The versioning spec: the trio written into output metadata

The dividing line between a production workflow and a toy workflow: can an output be reproduced three months later. Reproduction needs three elements present at once: **workflow version, model hashes, seed**. All three must be written into the output metadata (PNG info chunks) — the cheapest way to get reproduction and auditing, with no extra database.

Why "cheapest"? Because every alternative costs more: a separate reproduction-records table drags in linkage, consistency, and synchronization between the table and output files; stuffing records into filenames soon exceeds filesystem length limits; recording nothing turns reproduction into archaeology. The PNG info chunk is storage that rides along with the file — the recipe follows the artifact wherever it goes, dependent on no external system being online. Remember this design preference: **information that can piggyback on storage should not get its own database.**

Metadata should also carry the operator and the approver. These are not technical fields; they are one of the landing points of Chapter 39's compliance audit trail — when generation records are archived with the deliverable, outputs missing an operator get bounced at the countersigning step. One field laid in advance on the technical side saves the compliance side a round of rework.

```yaml
# Minimal set of output metadata (written into PNG info chunks and asset-library records)
workflow: banner_v3          # workflow JSON version number
models:
  base: sdxl_1.0             # base name + file hash
  lora: [char_lora_v2@0.75, style_lora_v1@0.55]
seed: 1003                   # the sole source of randomness
params: {steps: 24, cfg: 5.5, sampler: dpmpp_2m, scheduler: karras}
operator: zhang              # operator (for compliance audit trail; see Chapter 39)
```

### 36.2.4 One API exit: from workflow to service

The external service exposes exactly one chain with four endpoints:

```text
1  Export (API) JSON     serves as the template, with placeholders at parameter slots
2  POST /prompt          submit, receive a prompt_id
3  GET /ws               live progress (optional); GET /history/{id} polls for completion
4  GET /view             fetch outputs by filename
```

Failure handling — retry factors, timeouts, queue priorities — lives in the client. That sentence looks bland but sits at the crossing point of "experience" and "cost": how long a timeout and how many retries directly set the per-item cost (Chapter 12's cost structure, transposed onto the visual production line), and video is the extreme case (36.3).

Servicing also hides an easily skipped design decision: **should the canvas be exposed to the business side?** The answer is no; the reasoning unfolds in Chapter 38's platformization section. The conclusion here: exposing the node graph turns internal implementation into an external contract, after which every node change requires coordinating all callers. The correct shape is ComfyUI hidden behind a gateway, with the business side seeing only the "generation task" abstraction — submit a template_id and parameters, receive a task_id, wait for output references. Swap models, cards, or nodes internally; as long as template_id stays the same, the business side feels nothing. This descends from the same design thinking as Chapter 5's tool surface: **the smaller the externally exposed surface, the freer the internal evolution.**

This abstraction lands on the Agent side as one callable tool — **here is where Part 6's interface with the book's main line closes** (illustrative DSL, not an existing SDK; the current version's documentation governs):

```yaml
# finbot/visual/tool.yaml — the Agent tool contract for calling the visual production line (illustrative)
tool: generate_risk_card              # the "act" of Chapter 3's six-step ReAct loop
idempotency:
  key: "prompt_id = hash(template_id + vars + seed_policy)"   # same parameters, same output; retries are not billed twice
request:  { template_id, vars, priority }
return:   { task_id, artifact_ref, gate_verdict, seed, model_hash }
timeout:  { image: 120s, retry: 1 }   # images have a low retry factor; video tasks get their own convention (36.3.5)
on_gate_fail: [reprompt, human_signoff]   # below the bar → the Agent re-prompts and reruns; still below → escalate for sign-off (Chapter 15)
on_error: fallback_to_last_approved      # failure → fall back to the last approved output; the reporting pipeline never stalls
```

Each call lands strictly on Chapter 3's six ReAct steps: **perceive** (the user wants a risk illustration) → **reason** (pick a template, fill in vars) → **act** (call `generate_risk_card`) → **observe** — and the observation is not pixels; it is `gate_verdict`: the gate verdict returns to the loop as a structured observation. Below the bar, go back to the reasoning step, reword, and rerun (retry factor in Appendix D F17); repeatedly below the bar, escalate to human sign-off. Passing means the output enters the reporting flow, and `artifact_ref` is archived together with the seed and model hash — Chapter 39's audit trail already begins inside the tool's return value. **Gate verdicts feeding back into the loop is the closing point between Part 6 and the first three parts**: Chapter 38's three-tier metrics produce the verdict for this call, Chapter 39's four-step determination decides whether it can leave the library, and what chains them together is exactly this tool's return value. Part 6's FinBot column follows the same risk card through its full journey — "generation (36) → assets (37) → gating (38) → archive and sign-off (39)".

### 36.2.5 Four preflight questions from canvas to service

Four questions that must be answered before going live; the source text lists them as "the three must-answer questions of this lecture", plus one on reproduction to complete the checklist. Each maps to a mechanism in this chapter — fail to answer and you do not ship:

| Question | Where the answer lives | Cost of not answering |
|---|---|---|
| How do multiple LoRAs + ControlNet avoid blowing VRAM | 36.2.2 layered loading + ModelPatcher non-destructive patches | OOM at launch, or getting by on "luckily installed few" |
| How do the four conditioning controls combine, and which slot does each take | 36.2.2 conditioning-quartet table | Weights fight each other; output quality becomes random |
| How does a workflow become a service | 36.2.4 four-endpoint chain | Front end dials straight into the canvas; every change drags in all callers |
| Can outputs be reproduced three months later | 36.2.3 trio metadata | No auditing possible; compliance checks fail |

The fourth question deserves one more sentence. "Reproduction" differs between visual outputs and text systems: text systems reproduce logs and reasoning paths; visual systems reproduce **pixels** — same seed, same weights, same parameters, and the same image can in theory be regenerated. That is the value of "writing the seed and model hashes into the output": every image carries its own complete recipe. Conversely, an image without metadata is, in audit terms, "of unknown provenance" — Chapter 39's audit-trail requirements will simply refuse such outputs into the library.

One more anti-pattern that must be named: **patching conditioning-layer problems in the post-processing layer.** The telltale symptom: a long tail of retouching nodes at the end of the canvas — color grade, crop, partial repaint, grade again — deployed to mask the congenital defect of "conditions never given correctly". Every link in that chain introduces new error and stacks onto the output irreproducibly; the true lesion (an unclear reference image, distorted ControlNet preprocessing, a missing piece of the five-part prompt) is never repaired.

The criterion comes from Chapter 37's taxonomy: **first decide whether the problem is local or global.** Global problems (wrong composition, wrong style) go back to the conditioning and sampling layers for a rerun; only local problems (one blemish, one misplaced letter) belong to the post-processing layer. Fine-polishing a wrong composition is the most expensive rework in a generation workflow.

### 36.2.6 A launch checklist

The chapter condensed into one checkable page; teams can take it straight as a review sheet:

- [ ] Workflow split into five layers, single responsibility each, layers connected by standard data types
- [ ] workflow JSON is in git, named with version number and model hash
- [ ] API JSON archived as a build artifact, parameter slots use placeholders
- [ ] All custom nodes are whitelisted, versions pinned
- [ ] Output metadata includes: workflow version, model hashes, seed, sampling parameters, operator
- [ ] Client implements timeouts and retry factors, retry costs are budgeted
- [ ] Gates (OCR / safety / human review) hang after the output layer; substandard outputs are not returned
- [ ] The same workflow has been tuned separately on every target card; nothing copied across cards

Of the eight, the first five are "can it be reproduced" and the last three are "does it save money and sanity". Ask in that order during review and you can usually grade a workflow's quality within the first ten minutes.

## 36.3 Video and scaling: the VRAM ledger and three cross-card traps

The claim: **video is not multi-frame images. It has its own constraints (frame count, duration, temporal consistency), its own VRAM ledger, its own failure modes.** This section assumes one machine with one card throughout; dual-card magnitudes serve as reference values.

The image-video difference compresses into one sentence: **an image pays its VRAM bill once; video must fit the model, text encoder, 3D VAE, multi-frame latents, and post-processing into the same VRAM at the same time.** The 3D VAE compresses space and time together — over-compress time and motion turns incoherent; spatiotemporal attention models cross-frame consistency, and compute rises sharply with frame count. These structural costs are non-negotiable; the only room for optimization is "how to balance the ledger on the card you were given".

### 36.3.1 The hardware baseline: pin the card first, then discuss what runs

Every "runs / does not run / how long" depends on the card. Pin the hardware first, or theory talk is empty and video talk is mysticism.

| Card | VRAM | Precision | Role | Explicitly not doing |
|---|---|---|---|---|
| RTX 4090 | 24 GB | FP8 (no FP4) | Production workhorse: image generation, 1080p video, character LoRA training | No forcing full-precision A14B; no 4K finals |
| RTX 5090 | 32 GB | FP8 + FP4 (Blackwell) | Speed tier: full-card A14B, FP4 distillation, 4K segment rendering | No multi-card, no cluster scheduling |

The real gap is not the extra 8GB of VRAM but precision capability: **FP4 is supported only on Blackwell (5090); the 4090 can only run FP8.** This hard dividing line is the first of the three cross-card traps ahead.

The frame-count constraint also deserves its own explanation, because it is the number-one source of video task errors. Frame counts are often restricted to values like 4n+1 / 8n+1 (4× temporal downsampling → 4n+1; 8× → 8n+1, depending on the model's VAE), stemming from the 3D VAE's temporal compression design: encoding downsamples the time axis at a fixed ratio, and decoding must restore it while aligning first and last frames, so legal frame counts land on an arithmetic sequence. This is not an arbitrary front-end validation rule; it is a lower bound imposed by the architecture — enter 120 frames and it errors; change to 121 (or 129) and it passes; that is exactly where this comes from. The cost of a wrong frame count is not "slightly off" — the whole task fails outright, so the frame count in video templates should be a required validated field, not a free number box.

### 36.3.2 The VRAM ledger: five items counted separately

An image workflow pays its VRAM bill once; video must fit the model, text encoder, 3D VAE, multi-frame latents, and post-processing into the same VRAM at once. So VRAM must be counted in five separate items; the vendor's advertised "minimum VRAM" usually counts only the model itself — **in practice add 4–8GB for encoder / VAE / upscaling**.

![Figure 36-3 The VRAM ledger waterfall chart](../../figures-en/fig-36-3.svg)

The source's illustrative magnitudes (not measured commitments; 2026-11-11 baseline): on the 4090, model 11G + encoder 4G + VAE 3G + post-processing and headroom 6G ≈ 24GB at full load; on the 5090, model 14G + encoder 4G + VAE 3G + headroom 11G ≈ 32GB. The reading is not "the 5090 has 8GB more so it is faster" but **headroom decides whether you can run without offload**: on the 4090, A14B often needs GGUF quantization plus blocks_to_swap, saving VRAM at the price of "several times slower"; on the 5090, A14B fits on one card — only then can efficiency enter the conversation.

The offload ledger must be counted from both sides; looking only at "how much VRAM was saved" produces a wrong enablement decision. blocks_to_swap moves some weight blocks between VRAM and system memory: VRAM is saved, but every sampling step pays an extra swap-out cost and runtime multiplies. So enablement is a two-condition judgment — **turn it on only when "it cannot run without offload" or "the throughput gained by offload outweighs the runtime loss"**. The basis for judging can only come from local measurement: same task, same seed, run once on and once off, and record the runtime delta in the baseline table.

### 36.3.3 The magnitude reference table: every number carries its snapshot

| Task | 4090 · 24GB | 5090 · 32GB | Notes |
|---|---|---|---|
| SDXL 1024² / 25 steps / single image | ≈3–5 s | ≈2–3 s | Magnitude reference, not a commitment |
| FLUX family 1024² / FP8 | ≈8–12 s | ≈5–7 s | The text encoder takes a sizable share |
| 5 s 480p (Wan 2.2 TI2V-5B) | ≈3–5 min | ≈2–3 min | Includes VAE decode |
| 5 s 720p (A14B, GGUF + offload) | ≈10–20 min | ≈6–10 min | The 4090 must offload |
| Character LoRA training (20–30 images) | Feasible | More headroom | Image LoRA first; video LoRA discussed separately |

The same workflow runs roughly 1.5–2× faster on the 5090, but parameters must be retuned. Every number carries the snapshot date 2026-11-11, to be backfilled after measurement; do not trust vendor claims.

### 36.3.4 Three traps of cross-card porting

Moving a 5090 workflow to a 4090, there are three traps you will hit, each failing in its own way:

**Trap one, precision.** FP4 / NVFP4 weights have no matching kernels on the 4090; automatic fallback may OOM outright or silently drop precision — the latter is more dangerous: the image blurs without being noticed, and while you think you are testing parameters you are actually testing a degraded model.

**Trap two, offload.** On the 4090, blocks_to_swap must be on; once swap-outs pile up, runtime multiplies. **"Runs" does not equal "usable"** — a 5-second clip going from 6 minutes to 20 halves throughput, then halves it again.

**Trap three, parameters.** Resolution, frame count, and batch size have different ceilings on the two cards; copying the same numbers verbatim means at best slowness, at worst a mid-run OOM losing the entire clip.

### 36.3.5 The per-clip cost formula and four items of scaling

Per-clip cost = **seconds per clip × GPU-hour rate × retry factor**.

The easiest term to ignore is the retry factor, and it is precisely the largest image-video difference — video's usable rate is one to two orders of magnitude lower than images' (Chapter 35, 35.3.4); each clip's failure probability decides how many runs it takes on average to yield one finished piece. A cost estimate that ignores the retry factor underestimates video by an order of magnitude.

The formula has another use: **back out the budget ceiling**. Given a budget and the GPU-hour rate, divide by seconds-per-clip and the retry factor to get this month's deliverable output; divide further by business demand to get the capacity gap. Turning the formula from "accounting after the fact" into "scheduling before the fact" is where it truly pays.

Scaling requires four items computed clearly:

| Item | What to compute | Common mistake | Convention |
|---|---|---|---|
| VRAM ledger | Model + encoder + VAE + post-processing + headroom | Counting only the model itself | Add 4–8GB |
| offload | VRAM saved by blocks_to_swap vs. several-fold slowdown | Looking only at "runs", not runtime | Local measurement |
| Cross-card | FP4 only on the 5090; parameters cannot be copied | Same workflow, straight card swap | Tune separately |
| Per-clip cost | Seconds per clip × GPU-hour rate × retry factor | Ignoring retries and failed samples | Video's retry factor is far above images' |

One discipline closes this section: **every "runs / how long" conclusion must state the card model, precision, offload strategy, and snapshot date; otherwise, six months later, it is an unreproducible rumor.** This discipline and Chapter 35's baseline table are two faces of the same discipline.

### 36.3.6 Queues and failure modes: after scaling, the problems change entirely

One person on one card has no queue problem; five people sharing one card make the queue first-priority infrastructure. The source's three guidelines are directly usable:

**Priority tiers.** Interactive tasks (someone is waiting) rank above batch tasks (nobody is watching). Without this, one batch run pushes interactive requests minutes back, and users will go install their own environments — the team fractures back into 36.1.7's "three canvases" anti-pattern.

**Quotas and isolation.** Partition namespaces by department or project and account GPU-time quotas separately. Video and image conventions differ (a single video is minutes-scale, an image seconds-scale); mixing them in one quota pool makes each crowd out the other — keep separate accounts.

**Count failures into capacity.** Video has one more failure class than images: temporal-consistency collapse and motion collapse. An image failure usually looks like "this one is not pretty"; a video failure can be "great for the first two seconds, flickering from the third" — you learn it is ruined halfway through production, with the GPU time already spent. So video's capacity formula must carry a retry factor, and that factor can only come from local measurement, never guesswork.

This closes the loop on "why gates must come first": **scaling amplifies not just capacity but the defect rate.** A production line with a usable rate of 0.30 (retry factor ≈ 3.3) scaled tenfold also scales its waste tenfold, and every waste piece spent real GPU time and electricity. The economic motivation for Chapter 38's three-tier evaluation gates is written in this section.

## Chapter Summary

- ComfyUI is a DAG execution engine with a GUI: nodes are pure functions, edges are strongly typed tensors, the workflow JSON is source code, the API JSON is a build artifact — production consumes only the latter.
- Beneath "run only the changed subgraph" is input-fingerprint caching: changing one parameter does not rerun the whole graph; IS_CHANGED covers the blind spot of "external resources changed".
- Going live rests on the five-layer split, the versioning trio (workflow version / model hashes / seed), and one API exit; FP4 is the hard cross-card dividing line, and parameters cannot be copied verbatim.
- **One sentence to remember**: write the seed and model hashes into output metadata, and reproduction goes from mysticism to a table lookup.

## FinBot in Practice

FinBot's visual outputs must run through the service chain; this chapter's method lands as a minimal production convention (teaching calibration). Scenario: a risk-control officer clicks "generate illustration" on the report page; the front end never touches the canvas — everything goes through the gateway.

```yaml
# finbot/visual/service.yaml — three conventions turning a canvas into a service
entry: generate_risk_card       # Agent tool contract in 36.2.4; this file is the service pact behind it
template: card_v3_api.json      # API JSON template with placeholders at parameter slots; workflow JSON stays in git
models:
  base: sdxl_1.0                # whitelisted model, hash pinned
  lora: [char_lora_v2@0.75]     # pairing hard-coded; swap the base and it breaks (see Chapter 37)
policy:
  seed: fixed_per_request       # seed injected by the server and written into PNG metadata
  queue: {timeout_s: 120, retry: 1}   # images have a low retry factor; video tasks get their own convention
  gate: ocr_and_safety          # outputs return to the front end only after passing the gate (see Chapter 38)
```

The three conventions map to three sections of this chapter: **template and output separation** (36.1.5 — only the API JSON can enter the service); **the metadata trio** (36.2.3 — workflow version / model hashes / seed land in PNG info chunks, ready for compliance audit trail); **gates up front** (36.3.5 — substandard outputs never return to the front end, keeping defects out of reports). Before versus after launch: previously officers each ran canvases on their own machines, three versions of the same template coexisted, and outputs could not be reproduced; after servicing, every output can be looked up by prompt_id for seed, model hashes, and parameters — rework time shifts from "reroll" to "table lookup and rerun". This risk card starts its journey here, at `generate_risk_card`: Chapter 37 handles its character-asset pairing, Chapter 38 produces its `gate_verdict`, and Chapter 39 decides whether it can be archived and released — the four FinBot columns are four stages of the same card.

Now an explicit account of the savings (teaching calibration, figures illustrative): an officer's image run reruns 3.2 times on average (rerolling), about 4 seconds of GPU time each — seemingly little. But the maintenance cost of self-installed environments — wrong node versions, wrong model files, driver conflicts — consumed on average half a workday per month of debugging time for each of two engineers. After servicing, that debugging drops to zero; the price is one-time template engineering and whitelist upkeep. The benefit structure is "concentrating scattered hidden costs into an explicit one-time cost", matching Chapter 12's thinking on making hidden costs explicit.

## Further Reading

- General principles of Graph Engineering (nodes, edges, state, replay): Chapter 8, "Orchestration: Graph Engineering"
- The cost semantics of queues, timeouts, and retries: Chapter 12, "Cost and Caching", and Chapter 13, "Streaming and Experience"
- The theoretical source of LATENT's non-destructiveness: Chapter 35, "Diffusion Model Principles"
- Outputs enter the asset library only after passing the gates: Chapter 38, "Evaluation Gates and Engineering Platforms"
- Deployment conventions keeping assets inside the intranet: Chapter 39, "Model Selection, Cost, and Financial Compliance"
