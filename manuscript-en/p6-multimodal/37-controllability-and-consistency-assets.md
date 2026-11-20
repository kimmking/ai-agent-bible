<!-- translated from manuscript/p6-multimodal/37-可控性与一致性资产.md on 2026-11-20 -->

# Chapter 37: Controllability and Consistency Assets

> **Chapter guide**: After this chapter, you should be able to turn "rerolling" into "tuning": use the five-segment structure to break a prompt into a parameter table, use weights and negatives for fine-tuning, use reference images for hard constraints; when the same subject must reappear, use a LoRA and a reference-image system to make it a versioned asset; when a result is imperfect, first judge whether the problem is local or global, then decide between editing and regenerating.
> **Source lectures**: Part 5-07 Prompts and Controllability / Part 5-08 Consistency Assets / Part 5-09 Editing and Compositing
> **Core takeaway**: **The model has no memory across requests. Controllability can only come from structured input (the five-segment structure, weights, reference images); consistency can only come from versioned assets (LoRAs, reference images, color cards).**

## 37.1 Prompts and Controllability: Turning Rerolls into Tuning

The claim: **The same prompt, ten runs, ten different images. The problem is not luck; it is structure — five kinds of information crammed into one sentence, and the model gives you no control over how much weight each segment carries.**

### 37.1.1 The Root of Rerolling: Uncontrollable, Unreproducible, Unreusable

Natural-language prompts knead subject, scene, lighting, camera, and style into one sentence. That costs you three concrete things:

**Uncontrollable.** You want to change the lighting, and the composition changes with it. One sentence is one holistic condition; the model cannot know you meant to touch only one segment — all the words share a single conditioning pass, so pull one thread and the whole picture moves.

**Unreproducible.** No versions, no variable table, no way to trace how an image came about. Three days later, reproducing the same style means rewriting the prompt from memory — and memory never matches the exact wording.

**Unreusable.** Every colleague writes their own phrasing and team experience never accumulates. The best prompt set lives in one person's chat history and vanishes the moment the person or the machine changes.

All three losses point to the same fix: **treat the prompt as structured parameters, not as a sentence.**

One common misattribution while we are here: when an image disappoints, the first instinct is often "switch models." But with a prompt that is missing segments, unversioned, and unvalidated, switching models only amplifies the noise — you cannot even say where the last version fell short. The right order is to structure the input first (five segments + variables + validation), then talk about switching models. The order is isomorphic to the debugging order of Chapter 1: check inputs and specs first, and suspect the model itself only last.

### 37.1.2 The Five-Segment Structure

Split the sentence into five segments, one variable each:

| Segment | What it controls | Example (for teaching) | Side effects of changing it |
|---|---|---|---|
| Subject | Who / what is in the frame | A client manager / a data card | Largest impact; fix it first |
| Scene | Where, what environment | A bright branch hall / a solid-color background | Sets background complexity and compute cost |
| Lighting | Brightness, color temperature, direction | Soft side light / cool-toned top light | Sets the mood; the easiest to damage by accident |
| Camera | Angle, shot size, focal length | Eye-level medium shot / macro close-up | Sets the composition |
| Style | Medium and texture | Flat illustration / photorealistic / 3D render | Decides model and LoRA choice |

![Figure 37-1 The five-segment prompt structure](../../figures-en/fig-37-1.svg)

The value of splitting is not "writing more completely"; it is **isolation**: five segments occupy five variables, so changing one leaves the other four untouched — only then is a single-variable comparison even possible, the prompt-level counterpart of the discipline in Chapter 35, Section 35.2.7. Order matters too: fix the subject first (largest impact), then the style (it decides which model and which LoRA), and fine-tune lighting and camera last.

Why five segments, not three or eight? Granularity is decided by frequency of change. A segment deserves to exist independently if and only if it gets modified on its own: subject, scene, lighting, camera, and style happen to be the five categories most often adjusted separately in practice. Merging segments ("a client manager in a bright branch hall") destroys isolation; splitting into eight (pulling out material, mood, time of day) raises the maintenance cost of the variable table, and those items do not change often enough to justify standalone segments. **Variable granularity follows frequency of change — a universal criterion for all parameterization work.** Context chunking in Chapter 4 and node granularity in Chapter 8's graph orchestration run on the same criterion.

There is also a hidden benefit: the five-segment structure makes **review possible**. A block of free text cannot be reviewed; a five-row parameter table can be walked line by line — is the subject right, is the scene compliant, does the lighting match the brand's mood. Team discussion about prompts moves from "I don't like how it looks" to "try side lighting in segment three," and communication cost drops by an order of magnitude.

The engineering practice is the trio from the source material: **template = variables + validation + version**. On disk:

```yaml
# prompts/campaign_banner.yaml — the prompt goes into version control
template_id: banner_v3
vars:
  subject: "{product_name}"
  scene: "solid gradient background"
  light: "soft side light"
  lens: "eye-level medium shot"
  style: "flat illustration"
negative: ["text", "watermark", "real-person portraits"]
seed: fixed            # fixed seed, consistent with Chapter 35's reproduction conventions
# Validation: required variables / banned words / compliance word list
```

The three checks divide the labor: **required variables** are fool-proofing (a missing segment means do not run — saves the GPU time of one dead image); **banned words** prevent incidents (words like "real-person portraits" should never wait for compliance review to be caught); **the compliance word list** prevents drift in standards (banned phrasing for financial scenarios is maintained centrally — Chapter 39's marketing red lines land here). All three checks cost far less than post-hoc manual inspection.

The negative word list itself needs governance; it is the most rot-prone part of a prompt template. In practice it is maintained incrementally from three sources: incident-driven (after every dead-image post-mortem, add the "explicitly never" items), model-driven (when switching models, re-validate the whole list; on rectified-flow models, first verify that negatives have any effect at all), and expiry retirement (items nobody has run into for three months get removed, keeping the list from bloating until it strangles composition). The list goes into git with a version number and is reviewed together with its template — a negative list without a version can make the same template produce different styles on different dates.

### 37.1.3 Weights, Negatives, and BREAK: Scope and Side Effects of the Three Knobs

Beyond the five segments there are three fine-tuning instruments, each with a clear scope and clear side effects:

| Instrument | Effect | Syntax | Side effect | Use for |
|---|---|---|---|---|
| Weights | Amplify one segment's words | e.g. `(word:1.2)` | Too high drowns out the other segments | Emphasizing the subject |
| Negative prompt | Exclude unwanted elements | A separate input field | Too many entries constrain the composition instead | Removing watermarks / deformities |
| BREAK / chunking | Split the conditioning into chunks | A separator | Support varies by model | Complex multi-subject scenes |

What the three knobs share: **they all operate on the conditioning, not on the generation process.** So they fail the same way, too — overdo it and the conditional distribution gets squeezed narrow, and the images turn stiff.

**Weights** have a genuinely narrow range. Most "I want to emphasize this" needs are solved by writing that segment more concretely; weights are a last resort, not a first move. A weight at the level of `(word:1.4)` is already enough to drown out the other segments' contribution, and the output visibly tilts toward the emphasized word — "emphasize the subject" becomes "nothing in the frame but the subject." Usage rule: start at 1.1, move one word at a time, and fix the seed for the before/after comparison.

**Negative prompts** deserve a special note. Chapter 35, Section 35.2.5 covered the mechanism: negative words replace the unconditional branch in the CFG formula; positive and negative share the same strength $s$ and cannot be tuned separately. On top of that, **negative prompts may not work at all on the newer rectified-flow models** — an architectural conclusion landing directly on day-to-day practice. So the maintenance strategy for negative word lists is "acceptance per model"; one list cannot serve every model. How many entries? Rule of thumb: only items that are "explicitly unwanted and frequently drawn by the model" (watermarks, deformities, text). Generic derogatory words ("low quality," "bad") in quantity strangle the composition — the model starts avoiding a wide swath of the legitimate solution space, and outputs turn mediocre.

**BREAK / chunking** addresses cross-contamination between multiple subjects: two subjects written into the same conditioning block bleed into each other (A's clothing color shows up on B). Chunking cuts the conditioning into independent blocks so each subject stands on its own. The cost is uneven support — whether it works, how it splits, and how many chunks are allowed all differ across models; verify once on your own model before relying on it.

### 37.1.4 When to Use Reference Images: When Words Cannot Say It, Show a Picture

Prompts are the text channel; reference images are the image channel. One clean criterion separates their duties:

| Scenario | Are words enough? | Recommended instrument | Risk |
|---|---|---|---|
| Abstract mood / generic style | Yes | Prompt + style words | Low |
| Brand standard colors / VI | No | Color card + IPAdapter / reference images | Color shift; review required |
| Specific composition / layout | No | ControlNet (edge / depth) | Too much weight crushes the prompt |
| The same character across many images | No | Character LoRA + reference-image system | See 37.2 |

The criterion in one line: **a specific brand color, a particular composition, a given character's face — describing them in language loses information; handing over the condition as an image is more precise.** Words give direction; images give constraints. More constraints means a higher usable rate, but they can also squeeze out the model's native expressiveness — the "freedom vs. determinism" trade-off; there is no controllability for free.

Assembling every instrument from 37.1 into one "controllability ladder," ordered from weak to strong intervention:

| Tier | Instrument | Determinism | Expressiveness lost | When to use |
|---|---|---|---|---|
| 1 | Five segments + style words | Low | None | Exploration |
| 2 | Weights / negatives / chunking | Low-medium | Low | Fine-tuning |
| 3 | Reference images / color cards | Medium | Medium | A clear visual baseline exists |
| 4 | ControlNet / layout skeletons | High | High | The composition must be exact |
| 5 | LoRA | High (for identity) | Depends on training quality | The subject is reused at high frequency |

Operating principle: **start at the low tiers; if it is enough, do not climb.** Every tier up buys determinism and costs expressiveness — the tier-4 ControlNet nails the composition down, and with it nails shut the model's room to improvise. Exploration runs on tiers 1–2; only once the design has settled do you climb to 3–5. Running it backwards (reference images and ControlNet from the very first sketch) is the novice's most common over-constraint: the output is indeed stable — consistently mediocre.

One anti-pattern to close this section: **style-word stuffing.** Appending a string of style adjectives to the end of a prompt ("masterpiece, award-winning, ultra-detailed, 8k") is the most famous ineffective trick. The problem is not that it "does nothing" — these words collectively eat into the conditioning weight of the subject segment, so quality never rises while the subject starts to deform. In the five-segment structure, one accurate medium word in the style segment (flat illustration, photorealistic) beats ten flattering adjectives.

## 37.2 Consistency Assets: Making "the Same One" a Versioned Asset

The claim: **Writing "the same character" ten times achieves nothing — the model has no memory across requests. To make the same subject reappear, you must turn it into model weights or a fixed condition, not rely on description.**

### 37.2.1 Why Prompts Cannot Deliver Consistency

Every generation is an independent sample; a prompt can shape a distribution but cannot lock down an individual. "A client manager in a navy suit" constrains the distribution of a class of people, not one particular person. To make the same face and the same VI recur, there are exactly two routes: bake it into weights (LoRA), or supply a fixed image condition every time (the reference-image system). Each route has its own costs and range of use; this is not either/or, it is layering.

It is worth digging one level deeper, because this explains why every "prompt trick for consistency" fails: the starting point of diffusion sampling, $x_T$, is set by the seed, and the condition merely pushes that starting point toward "the region that matches the description." Within the region matching a given description there are infinitely many individuals; two samples land at different spots in the region — both images "match the description," but they are not the same person. **A prompt's resolution is too coarse to lock one individual out of a distribution.** That is the fundamental reason assets exist: an asset (LoRA weights or a fixed reference image) supplies conditioning bandwidth beyond what text can carry.

One corollary follows: **consistency requirements are, at bottom, individual-level requirements.** Style can be approximated by prompts (style is a property of a distribution); an individual cannot (an individual is a point in the distribution). So the "character consistency" problem has no prompt-level solution, and any method claiming to lock a face with a magic phrase is riding a coincidence of one particular seed and one particular sampler combination.

### 37.2.2 The Minimal LoRA Training Workflow: Four Steps

LoRA (Low-Rank Adaptation) turns "consistency" from a prompt-engineering problem into a small training run. Image LoRAs train on a 24GB consumer GPU; video LoRAs demand more VRAM and more data — a separate discussion.

The four steps, each with its key decision spelled out, because every mistake surfaces at acceptance in a characteristic way:

**1. Data preparation.** The goal is "varied environment, clean subject": 20–30 images covering front, side, multiple angles, and different lighting and backgrounds, with the subject itself clear and consistent. If every image uses the same angle, the model learns "this angle" instead of "this person," and it collapses the moment the angle changes — the most common data-side source of overfitting. Dirty data (watermarks, extra people in frame, a subject too small) makes the model learn the impurities too, and whenever the trigger fires, the watermark appears with it.

**2. Captioning.** The trigger word must be unique and rare. Using a common word like "manager" as the trigger binds specific weights to an everyday concept — every prompt containing that word gets hijacked. The trigger should be a dedicated token string (e.g. `FINBOT_CHAR`), and the rest of the caption should be written as usual, so the model learns "the trigger owns identity; the other words own everything else."

**3. Training.** The consensus on the three hyperparameters — rank, steps, learning rate — is **less rather than more**: undertraining shows up as "not alike enough," fixable by adding data or steps; overtraining shows up as "alike only under this one set of prompts," and rollback is hard. Under beats over: an undertrained model can be extended; an overtrained one can only be retrained.

**4. Acceptance.** The protocol is fixed: one and the same LoRA × 5 different prompt sets, checking whether subject features stay stable. The 5 sets must include scenes and lighting absent from the training data — acceptance exists to measure "invariance across conditions"; validating with training-set conditions validates nothing.

The deliverable of acceptance is not a boolean "pass / fail" but an archivable evidence pack: 5 comparison sets, the fixed seed, and the parameters used at the time. Filed with the asset registry, they serve two purposes: if you later suspect "the LoRA went bad," there is a baseline to compare against; and when the LoRA is upgraded or retrained, the old and new acceptance evidence enable a same-condition version comparison. In asset-audit terms, a LoRA without acceptance evidence is treated exactly like the "missing pairing" of 37.2.5 — not allowed into a production workflow.

| Step | Key decision | Common mistake |
|---|---|---|
| 1. Data preparation | 20–30 images; variety of angles / lighting / backgrounds; clean subject | All one angle → overfitting |
| 2. Captioning | A unique trigger, never a common word | The trigger collides with generic words |
| 3. Training | Rank / steps / learning rate — less rather than more | Overfitting → collapses on any new prompt |
| 4. Acceptance | 5 fresh prompt sets; is it still the same subject? | Accepted only under the original prompt |

The least intuitive of the four steps are the first and the fourth. On the data side, pursuing diversity does not conflict with "clean subject" — diversity means varied environments (angles, lighting, backgrounds); clean means the subject itself is clear and consistent. On the acceptance side, the target is stability across conditions: **alike only under the original prompt is not consistency; that is overfitting, not an asset.** Consistency must be measurable: a fixed-seed group plus a varied-prompt group, compared pairwise by humans (the preference-layer metrics of Chapter 38).

![Figure 37-2 Pairing of LoRA training, asset, and version](../../figures-en/fig-37-2.svg)

### 37.2.3 Three LoRA Types That Must Not Be Mixed

| Type | What it locks | Data requirement | Biggest fear | Companion |
|---|---|---|---|---|
| Character LoRA | Who it is | Front / side / multiple angles | Overfitting | Used with a trigger word |
| Style LoRA | How to draw | Many subjects in one style | Locks the content too | Often stacked with a character LoRA |
| Brand LoRA | Logo / VI / colors | Material licensing must be airtight | Highest compliance risk | See Chapter 39 |

The three asset types fail differently, so they are validated differently: characters are checked for facial stability across prompts; styles for brushwork stability across subject matter; brands for color shift and logo integrity. Merging them into one acceptance standard is measuring three different things with the same ruler.

**One master rule for conflicts: when stacking LoRAs, lower the weights, add them one at a time, and run acceptance after each addition.** Do not stack eight and then guess which one broke it. Chapter 36, Section 36.2.2 covered this at the workflow level; this is the same discipline at the asset level.

The concrete procedure can go finer. When stacking two LoRAs (character + style), start both one notch below their default strength (e.g. 0.6 each) and run acceptance; raise them step by step if it falls short. The reason: LoRA patches are not independent of one another. The character patch changes "what is drawn," the style patch changes "how it is drawn"; they superimpose in weight space, and with both strengths high they overshoot each other — the face is right but the style is pulled away, or the style is right but the face collapses. Adding one at a time and alternating the adjustments is how you find the balance point, which you then write back into the asset registry (37.2.5) for direct reuse next time.

One more acceptance-related discipline: **validate stacked combinations with a fixed seed set.** The interaction of a LoRA combination depends on the sampling start point; random seeds misread "combination mismatch" as "reroll luck." Five fixed seeds covering combination acceptance is the asset-level landing point of Chapter 38's evaluation conventions.

### 37.2.4 The Reference-Image System: A Lighter Consistency Instrument than LoRA

Not every consistency need is worth a LoRA training run. The reference-image system is lighter, faster, and easier to swap — a fit for a brand's early days and for layout-type materials:

| Asset | Contents | Use | Maintenance |
|---|---|---|---|
| Front / side references | Multiple angles of one subject | IPAdapter / reference-only | Add an image whenever a new angle appears |
| Material references | Fabric / metal / paper textures | Lock material rendering | Quarterly updates |
| Color card | Brand standard colors + tolerance | Lock the palette; run color-shift review | Sign-off by legal / brand |
| Layout skeletons | Whitespace / grid / safe margins | ControlNet composition | Updated with material specs |

The selection criterion in one line: **when the same subject must appear ten or more times and the prompts vary widely, train a LoRA; for one or two uses, reference images are the better deal.** The former amortizes its cost across many uses; the latter costs less to maintain and swaps faster.

A full comparison of the two routes, to help you pick a side in a concrete project:

| Dimension | LoRA | Reference-image system |
|---|---|---|
| One-time cost | One training run (data + captioning + GPU time) | Collecting and curating references |
| Marginal cost | Near zero (load and use) | References supplied every time |
| Changing the subject | Retrain | Swap the images |
| Style / version drift | Weights are fixed; no drift | Drifts the moment the wrong reference is picked |
| Compliance | Licensing evidence for training data (Chapter 39) | Provenance evidence for materials |
| Best-fit stage | Subject settled, high-frequency reuse | Brand's early days, fast iteration |

The two usually serve together: LoRA locks identity, reference images lock palette and layout. The character LoRA answers "who is it"; the color card and layout skeleton answer "does it look like something we made" — identity consistency and brand consistency are two different problems; do not expect one instrument to solve both.

### 37.2.5 Asset Versioning: Hard-Wire the Pairings

An asset library must store "pairings," not just files. The four asset classes — models, LoRAs, workflows, artifacts — each carry versions and permissions (the four asset classes at platform level: see 38.3), and the LoRA-to-base-model pairing is the most rigid of them all — **change the base model and it is invalidated.** A patch is an increment trained against one specific base model's weights; once the base changes, the increment is meaningless.

```yaml
# assets/registry.yaml — pairings hard-wired
char_lora_v2:
  base: sdxl_1.0        # invalidated the moment the base model changes
  trigger: "FINBOT_CHAR"
  strength: 0.75
  trained_on: "2026-11-11"
  license: internal materials      # licensing evidence for training data, see Chapter 39
style_lora_v1:
  base: sdxl_1.0
  strength: 0.55        # when stacked with the character LoRA, both weights go down
```

This registry answers three audit questions at once: can this LoRA run on the current production base (pairing), what is the trigger word (reproducibility), and is there licensing evidence for the materials (compliance). Missing any one line, the asset does not enter a production workflow.

Zoom out one more level: a consistency asset is not an isolated file but **a node in a network of four asset classes**. Models / LoRAs / workflows / artifacts each carry versions and permissions, and the references between them run one way — artifacts reference workflows and LoRAs, workflows reference models and node packs, LoRAs reference base models. Any upstream change (a new base, an upgraded node) invalidates every pairing downstream, so change reviews must walk down the reference chain. That is the deeper meaning of "hard-wiring the pairings": **the library stores a reference graph, not files.** The full version-and-permission scheme for the four asset classes is given in the team-platform section (38.3); this section nails down the most rigid edge of all, the "LoRA × base model" edge.

## 37.3 Editing and Compositing: Generation Is the Start; Editing Is the Day Job

The claim: **Generate 100 images and the usable one usually still needs one word changed — regenerating is just rerolling; the right move is to edit.** And the first step of editing is not editing; it is judging.

### 37.3.1 Inpainting: Change 5%, Do Not Reroll 100%

Inpainting confines the change to a mask; latents outside the mask stay untouched — a direct dividend of LATENT never touching pixels (Chapter 36, Section 36.1.1). Outpainting extends the canvas outward while keeping the original composition instead of redrawing it; multi-image fusion handles subject replacement and stitching, all inside the same latent space.

The three editing instruments have different operating points; here they are one by one:

**Inpainting.** The standard flow is four steps: draw the mask (circle only what truly needs changing — better too small than too big) → set denoise (start at 0.3–0.4; raise it only if the change will not take) → run once and inspect the edges → adjust feathering. An oversized mask is the most common mistake: resampling the surrounding 20% of the frame turns a "local problem" into a "local repaint," the transition band between untouched and resampled regions sprouts new flaws — and you end up enlarging the mask, a vicious circle.

**Outpainting.** Essentially "inpaint the blank outside the canvas." The hard part is the transition band: the new region must connect with the original's light direction and vanishing points. The practical trick: keep denoise low while outpainting, and let the mask overlap the original by a thin strip, giving the model a seam that "continues" rather than one that "splices."

**Multi-image fusion.** Subject replacement (putting the person from image A into the scene of image B) and stitching (combining elements from several images) both rely on combining reference-image conditioning with masks. It carries the highest consistency risk — the two images have independent lighting, color temperature, and perspective, and merging them guarantees friction, so after any multi-image fusion you **must** run a full-frame review (color, light direction), not just check the replaced subject.

Three parameters decide inpainting success or failure. Before touching anything, settle these three:

| Parameter | Controls | Too low | Too high |
|---|---|---|---|
| Mask granularity | Boundary of the changed region | Misses what needs changing | Hits what should stay |
| Denoise | Resampling strength inside the region | The change will not take; the original flaw remains | The region clashes with its surroundings |
| Edge feathering | Transition at the mask boundary | Visible seams | Blurry edges, lost detail |

Recommended order: **fix the mask first → then try with a low-to-medium denoise → adjust feathering last.** Change all three at once and a failure cannot be localized. The semantics of denoise were covered in Chapter 35 (which timestep $t$ you start from): low values only repair detail; high values approach regenerating the region. Edge blending is where success or failure lives — a hard mask leaves seams, so feather and dilate the mask slightly.

### 37.3.2 First Classify: Local Problem or Global Problem

This is the most important section of the chapter. Classify before you edit, because the two problem classes take completely different paths, and taking the wrong one is the most expensive rework there is:

| Category | Typical problems | Path | Why |
|---|---|---|---|
| Fixable in latent space | Local text / element swaps, background recoloring, outpainting, minor composition tweaks | Inpaint / outpaint | Fast, controllable, reproducible |
| Needs returning to the conditions / regenerating | Major structural change to the subject, global style shift, redoing light and shadow direction | Rerun from the conditioning layer | Local edits fight the global picture |
| Needs a fresh reroll | Composition unacceptable overall, subject itself drawn wrong, pose / viewpoint must change | Regenerate with a new prompt / new seed | Never polish a wrong image |

The criterion in one line: **decide whether the problem is local or global before you touch anything.** Precision-polishing a wrong composition is the most expensive kind of rework in a generation workflow (the full unfolding of the anti-pattern from Chapter 36, Section 36.2).

A practical aid: ask whether "the flaw drags in the other half of the picture." A wrong character in the text, a watermark in the wrong spot, one color block off — local. A face that does not match, deformed hands running through the subject, the whole image's style drifting — global. When unsure, treat it as global: spend one more reroll rather than pouring polish hours into a dead image.

The same criterion runs in reverse, **before** generation: know in advance which requirements must be locked on the conditioning side and which may be fixed later. Rule of thumb: anything that "touches the skeleton of the picture" (composition, subject identity, layout) must get a hard constraint on the conditioning side — ControlNet, LoRA, mask — because it cannot be fixed after the fact; anything that "touches the surface" (palette tweaks, local text) can wait for the editing stage, because it can be fixed later. Listing the two classes separately before work starts is basic production-line scheduling.

### 37.3.3 Editing on the Video Side: Condition-Driven First

Editing video is far more expensive: changing one frame can wreck temporal consistency, so prefer "condition-driven" methods over frame-by-frame fixes:

| Instrument | Model / nodes | Good for | Risk |
|---|---|---|---|
| First frame / first-and-last frames | I2V model + frame-conditioning nodes | Extending a still into a clip | Mid-clip motion uncontrollable |
| Reference-driven | Reference / pose / depth conditioning | Keeping the subject consistent | Conditioning too strong → stiff motion |
| Local replacement | Video inpaint | Changing local elements | Temporal flicker |
| Audio-driven | Unified audio-video models such as LTX-2 | Lip-sync / rhythm alignment | Requires matching model support |

The pattern matches the image side, only stronger: **the more you supply conditions at the input end, the less you patch frames at the output end.** Frame-by-frame fixing does not exist for images; for video its cost is flicker — temporal consistency is a property of the whole sampling trajectory, not a per-frame quality.

### 37.3.4 The Edit Chain Is the Audit Trail

Save a versioned artifact with its seed / mask / denoise for every edit, and you get a traceable edit chain. This is not just good engineering hygiene; it is precisely where Chapter 39's audit-trail requirements land: the complete history of a deliverable — first draft, the parameters of every edit, approval records — is archived with the deliverable, and any missing link counts as an incomplete audit trail.

Editing and acceptance are two faces of one thing: verify right after each edit, and fall back to the previous version when acceptance fails — one closed loop by design (Chapter 38's gate pipeline is built on this). Three conventions close this section: edit artifacts carry complete parameter metadata; the edit chain is version-managed; a failed acceptance rolls back to the previous version, and no further edits pile onto a failed version.

The third deserves unfolding, because it runs against instinct. The instinct is to "just fix it on the current version," but every step of an edit chain introduces new error; after five stacked edits, no one can say which flaw came from which step — at that point, rolling back to the last "accepted" artifact and starting over is faster. This is the same discipline as "rollback beats patching" in Agent engineering: **a revertible version chain is cheaper than an ever-forward patch chain.** The precondition, of course, is the first two conventions — without parameter metadata and version management, there is no "where to roll back to."

## Chapter Summary

- Controllability comes from structured input: the five-segment structure turns one sentence into a parameter table, weights and negatives fine-tune it (negatives may not work on rectified flow), and what words cannot describe, hand over as images.
- Consistency comes from versioned assets: the four-step LoRA workflow, three asset types trained and validated separately, the reference-image system as the lighter option; pairings are hard-wired — change the base model and it is invalidated.
- Classify before editing: local problems go through inpaint / outpaint; global problems go back to the conditioning layer and rerun; polishing a wrong composition is the most expensive rework.
- **Remember it in one sentence**: the precondition for turning rerolls into tuning is that every input has a name, a version, and a validation.

## FinBot in Practice

One class of FinBot's visual artifacts demands consistency: **the client-manager character illustrations** — the same character must appear across three material sets (report covers, how-to guides, internal training decks). The character asset for this risk card was already pinned with its pairing constraint when Chapter 36 generated it (`char_lora_v2@0.75` in `service.yaml`); this section is the journey's second stop: asset-side discipline. This chapter's methods land as one asset configuration (teaching figures; pedagogical calibration):

```yaml
# finbot/visual/consistency.yaml — consistency asset inventory
assets:
  char_lora_v2:
    kind: character
    base: sdxl_1.0
    trigger: "FINBOT_CHAR"
    strength: 0.75
    trained_on: "2026-11-11"
    dataset: 24 images, front/side/half-body angles, internal illustration material
    acceptance: fixed 5 prompt sets × fixed seed set, face stable across conditions
  ref_pack:
    kind: reference
    items: [front reference, side reference, color card (standard blue #2563EB, ΔE tolerance TBD)]
    use: IPAdapter + color-shift review
policy:
  editing: local flaws go through inpaint (mask + denoise from 0.35); composition problems are always regenerated
  archive: save seed/mask/denoise for every edit; the edit chain is archived with the deliverable
```

Two trade-offs worth recording. First, **we chose a LoRA over a pure reference-image approach**, on the criterion from 37.2.4: the character recurs across three material sets (well beyond ten uses) with different prompts each time, so a LoRA amortizes cost better. Second, **the editing discipline is written as a hard rule**: composition flaws on report covers are always regenerated, never polished — covers go into retained records, and the shorter the polish chain, the easier the audit. After launch, the usable rate went from "unmeasurable" to "measurable per template" (an input to Chapter 38's three-layer metrics), and the average denoise of local inpaints converged to 0.3–0.4 (inferred; to be backfilled after S2 measurements).

One process detail worth writing down: FinBot's trigger word is `FINBOT_CHAR` rather than something more colloquial, and the reason is an incident — an early version used a common word as the trigger, and every legitimate prompt containing that word was hijacked into the same face. The incident also produced two team rules: trigger words must be dedicated token strings; every LoRA runs a "trigger-hijack test" before going live (daily prompts that do not involve the character are used to verify no effect). One incident buying two rules is the most typical knowledge-accumulation path on this kind of production line — and the asset-level counterpart of Chapter 38's "bad-sample feedback" mechanism. From here the card enters Chapter 38's gates — assets being ready is a precondition of the gate.

## Further Reading

- The CFG formula and the mechanism of negative prompts: Chapter 35, *Diffusion Model Principles*, Section 35.2.5
- ModelPatcher and non-destructive LoRA stacking: Chapter 36, *ComfyUI: Graph-as-Program*, Section 36.2.2
- Pairwise comparison and preference-layer metrics: Chapter 38, *Evaluation Gates and the Engineering Platform*
- Training-data licensing and the compliance boundaries for a person's likeness: Chapter 39, *Selection, Cost, and Financial Compliance*
- Prompts as interface contracts, the general principle: Chapter 3, *The Engine: Loop Engineering and Prompt Engineering*
