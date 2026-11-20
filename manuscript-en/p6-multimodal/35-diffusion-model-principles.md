<!-- translated from manuscript/p6-multimodal/35-扩散模型原理.md on 2026-11-20 -->

# Chapter 35: Diffusion Model Principles

> **How to read this chapter**: After finishing this chapter, you should be able to translate every knob on the ComfyUI panel into one sentence: is it changing the forward process, the training objective, or the sampling process? You do not have to derive the variational lower bound, but you must know why 4 steps can produce an image, why turning CFG up does not mean "sharper", and why video's VRAM bill runs a whole layer thicker than images'.
> **Original lectures**: Part 5-01 The intuition of diffusion / Part 5-02 Sampling and guidance / Part 5-03 Architecture evolution
> **Core conclusion**: **Generating an image is not one function call; it is an iterative process with adjustable step counts, schedulable curves, and reproducible results. Without understanding these three things, every parameter is jargon.**

## 35.1 The intuition of diffusion: controllable noising, learnable denoising, necessary iteration

First, the judgment: **a diffusion model does not "paint in one shot"; it "repeatedly wipes away a bit of noise".** Three phrases in that sentence, each mapping to an engineering constraint:

| Claim | What it guarantees | Where it lands in code |
|---|---|---|
| Noising is controllable | The noisy image at any timestep can be computed in closed form | The forward process needs no iteration, which makes training feasible |
| Denoising is learnable | Each step solves only a local, unimodal small problem | The loss function reduces to a single MSE |
| Iteration is necessary | Generation must take multiple steps; steps are cost | The three knobs `steps`, `sampler`, `scheduler` |

All three are indispensable. If noising were not controllable, training could not construct samples; if denoising were not learnable, the model could not be trained; if iteration were not necessary, the word "sampler" would not need to exist. The rest of this section unfolds along these three lines.

![Figure 35-1 The noising-denoising process: from pure noise to a clean image](../../figures-en/fig-35-1.svg)

### 35.1.1 Why painting in one step is necessarily blurry

The most naive approach: hand the model a prompt and let it output a clean image directly. That road does not work — the reason is not model capacity but the **shape of the loss function**.

One prompt corresponds to countless plausible images — "a customer manager in a bright branch lobby" could be male or female, side-facing or frontal, distant or close-up. In probability terms this is a multimodal distribution: the correct answer is not a point but a scattering of peaks.

Now train with squared error. The optimum of squared error is the **conditional mean**: for every pixel, take the average over all possible answers. The average lands in the lowland between peaks — where no real image exists. Visually, the result is blur: detail averaged away, edges smeared flat, colors muddled into one mass.

The source compresses this reasoning into one sentence: **asking a model to predict a clean image directly from noise is equivalent to taking the conditional mean of a multimodal distribution — the result is the average of all possible images.**

So the fix is not "make the model bigger" but "make the problem smaller": do not let it guess the whole image at once; let it guess only the bit of noise added at this step. Given $x_t$, the noise is unimodal, local, with a unique answer — and the optimum of squared error here is no longer blur but that bit of actual noise.

From this comes diffusion's first engineering intuition: **the shape of the error target determines the sharpness of the output.** Get the objective wrong, and no amount of model size will output anything but an average.

This also explains a common misjudgment: early on, some attributed blurry output to insufficient capacity and scaled up the network — only to compute the average a bit more precisely; the image stayed blurry. **Capacity solves the problem of approximating a target; it does not solve the problem of the target itself being wrong.** Telling these two apart is the watershed in reading any generative-model paper — the motivation behind most architecture changes is changing the objective or the parameterization, not merely adding parameters.

### 35.1.2 Splitting "generate an image" into three stages

Take diffusion apart and there are only three stages; the inputs and outputs of each must be stated clearly — otherwise every parameter that follows is jargon.

| Stage | Input | Output | Learnable / fixed | Corresponding parameters |
|---|---|---|---|---|
| Forward noising $q(x_t \mid x_0)$ | Clean image $x_0$ + timestep $t$ | Noisy image $x_t$ | Fixed, predefined noise schedule | Noise schedule / `scheduler` |
| Training | $x_t$ + $t$ + condition (text) | Predicted noise $\hat{\epsilon}$ | Learnable, a neural network | Learning rate / data / training steps |
| Reverse sampling | $x_T$ (pure noise) + condition | $x_0$ (generated image) | Iterating with the trained model | `steps` / `sampler` / `cfg` |

In three sentences: **the forward pass is "how to break the image" (nothing to learn), training is "learning to recognize where it broke", and the reverse pass is "repairing it bit by bit by the learned rules".**

This decomposition has one direct benefit: the responsibility boundaries of the three stages are clear, so debugging stays orderly. Blurry output — first check whether the step count is too low (reverse stage). Output nothing like the prompt — first check condition encoding and CFG (training stage and guidance). Same seed, different results across runs — first check whether the sampler is stochastic (reverse stage).

### 35.1.3 Why the training objective simplifies to a single MSE

DDPM's original derivation starts from the variational lower bound and runs dozens of pages of math. In engineering terms it collapses to one sentence: **given an image with known noise added, have the network predict that noise, and compute the mean squared error.**

Canonical pseudocode (language-agnostic, equivalent to Algorithm 1 / 2 in the paper):

```python
# Training: one forward pass, one backprop
x0  = sample_batch()                       # clean image
t   = uniform(1, T)                        # random timestep; commonly T = 1000
eps = normal(0, 1)                         # known standard-normal noise
xt  = sqrt(a_bar[t]) * x0 + sqrt(1 - a_bar[t]) * eps   # closed-form noising
loss = mse(eps_theta(xt, t, cond), eps)    # regress the noise, not the image

# Sampling: start from pure noise, denoise iteratively
xt = normal(0, 1)                          # this is x_T, decided by the seed
for t in reversed(range(T)):
    xt = denoise_step(xt, eps_theta, t, cfg)  # a little per step, never all at once
return xt                                  # then a VAE decode lands it as pixels
```

Two details are easy to skip here, yet they are the source of all the engineering significance.

**First, reparameterization makes noising computable in closed form.** Note that the `xt` line is computed directly, not by looping the noising $t$ times. If constructing one training sample required $t$ iterations, training cost would be three orders of magnitude higher, and diffusion could never have been trained.

**Second, predict the noise, not the image.** This is the direct corollary of 35.1.1: the target shifts from multimodal regression to unimodal regression, and optimization becomes stable.

**Third, sampling must be iterative.** Training can skip steps (sampling $t$ at random); generation cannot — every step depends on the previous step's result. This constraint governs all later discussion of "step count": steps are not an optional hyperparameter; they are part of the definition of the method.

### 35.1.4 How the model knows which step it is on

A mechanism question that must be answered: the denoising network receives only "the current noisy image" and "the condition text" each time. How does it know whether it is at step 900 (where large structure is the job) or step 5 (where fine texture is)?

The answer is **timestep embedding**. $t$ is first encoded into a vector, then injected inside the network. Early implementations used sinusoidal position encoding; after DiT, adaLN-Zero modulation became standard: the timestep vector is transformed into a set of scale and shift coefficients applied after each layer's normalization. The effect: the same weights exhibit different "scales of attention" under different $t$.

This mechanism explains two everyday phenomena.

**First, why the same model can both compose and refine detail.** Not because it can do two things at once, but because in high-noise regions it is trained to "govern large structure" and in low-noise regions "govern fine texture" — two behaviors sharing weights, switched by $t$.

**Second, why lowering `denoise` "changes only a little".** Because `denoise = 0.4` means starting from the lower segment of $t$, where the model enters its "detail-managing" behavior and large structure is no longer re-decided. This is not parameter magic; it is timestep conditioning at work.

Conversely, this is also where img2img is most fragile: **pick the wrong starting point and the model does the wrong thing at the wrong stage.** Handing it a structurally wrong sketch with `denoise = 0.3` asks the model to "reconstruct structure" in a "detail-only" mode; the result is inevitably exquisite detail with a twisted whole. Chapter 37 returns to this point repeatedly when covering editing.

### 35.1.5 The noise schedule: the curve decided by `scheduler`

The noising strength of the forward process is defined by the curve $\bar{\alpha}_t$: as $t$ runs from 1 to $T$, $\bar{\alpha}_t$ decays smoothly from near 1 to near 0. The curve's **shape** decides "how much changes at each step"; the sampler merely picks discrete points on a given curve.

Different shapes distribute discretization error differently:

| Curve character | Density in high-noise region | Density in low-noise region | Consequence |
|---|---|---|---|
| Near-linear | Uniform | Uniform | Structure forms fast; detail finishing is coarse |
| Denser in high noise | More steps | Fewer steps | Large structure stable; detail easily under-polished |
| Denser in low noise | Fewer steps | More steps | Detail good; structure may be off from the start |

This is why `sampler` and `scheduler` must be examined separately: **the sampler decides "how to extrapolate between given points"; the schedule decides "where the points go".** The same DPM-Solver paired with different schedules yields materially different optimal step counts — the most common reason "someone else's 20 steps are not enough on your setup".

The engineering practice: **swapping samplers can serve as a controlled comparison; swapping schedules requires redoing the baseline.** The former is only a change of solution method; the latter changes the entire discretization structure, so historical parameters cannot be carried over as-is.

### 35.1.6 ε, v, score: three names for the same objective

Reading papers you will meet three prediction targets: predicting $\epsilon$, predicting $v$, predicting the score. They are not three technical routes; they are **different parameterizations of the same objective**.

| Parameterization | Literal meaning | Strong noise region | Commonly seen in |
|---|---|---|---|
| $\epsilon$-prediction | Predict the added noise | Stable in the low-noise region | The classic DDPM formulation |
| $v$-prediction | Predict a mixture of velocity and noise | More stable in the high-noise region | Flow-matching-related models |
| score matching | Learn the gradient of log density $\nabla \log p(x)$ | Continuous-time view | Same lineage as ODE samplers |

Only one criterion transfers: **changing the parameterization is not about changing the algorithm; it is about making optimization more stable at different noise intensities.** When a paper switches targets, first ask "which segment is it trying to stabilize" — the high-noise region (where early structure forms) or the low-noise region (where final detail is finished). The answer usually sits in its ablation experiments, not in the title.

### 35.1.7 Which stage each of the four knobs changes

Theory must end in operable knobs. On ComfyUI's `KSampler` node, four frequently tuned parameters map exactly onto what the first half of this chapter covered:

| Parameter | What it looks like | What it actually changes | Cost of raising it |
|---|---|---|---|
| `steps` | Number of denoising iterations | Number of numerical-solver steps (discretization density) | Runtime rises linearly with diminishing returns |
| `denoise` | Repaint strength / how much original noise to keep | Which $t$ the reverse process starts from | The closer to 1, the farther from the original image |
| `seed` | Random seed | The specific value of $x_T$ | None; affects only diversity and reproducibility |
| `scheduler` | Noise schedule | The curve of $\bar{\alpha}_t$ over time | Affects convergence speed and stability |

This table is the most practical page of the chapter, because it turns "tuning by mysticism" into "tuning with an owner". When someone shares a parameter set, you can immediately tell which stage it touched and why it may not transfer to your setup.

Two common confusions deserve separate mention. `denoise` is not "fineness"; it is "which step the repainting starts from". Lowering it is not "more refined" but "fewer changes", which is why inpainting (Chapter 37) uses it to bound the change magnitude. `scheduler` is not a superior replacement for `sampler`; one decides "how the road is paved", the other "how you drive it". Changing one while leaving the other alone is the norm; changing both wildly makes attribution impossible.

## 35.2 Sampling and guidance: from 1,000 steps to 4

The claim: **4-step generation is not a breakthrough; it is the sum of three trades — the solver saves steps, distillation buys time, and CFG preserves semantics.** Keep the three trades separate, or "model X does it in 4 steps" will lead you in circles.

### 35.2.1 Three generations of solvers and their representative models: the same road, walked differently

Original DDPM sampling needs 1,000 steps. That number is not the model's requirement; it is the requirement of the **numerical method**: with the plainest Euler-style discretization, the step size must be small enough that error does not accumulate enough to ruin the picture.

The progress across three generations of solvers is, in essence, the same diffusion ODE being solved more intelligently:

| Sampler | Nature | Step-count magnitude | What it changed | Cost |
|---|---|---|---|---|
| DDPM | Stochastic, re-adds noise each step | ≈1,000 | Good diversity; the theoretical starting point | Extremely slow |
| DDIM | Deterministic, no re-added noise | 50–100 | Reproducible, invertible | Slightly less diversity |
| DPM-Solver / ++ | Higher-order ODE solver | 10–25 | Large speedup at equal quality | Schedule-sensitive |
| UniPC | Unified predictor-corrector | 10–20 | Stable at low step counts | More parameters |
| LCM / Turbo / Lightning | Distilled models | 2–8 | Seconds per image | Narrowed quality ceiling |

One thing to notice in this table: **the first four rows change the solution method; the fifth row changes the model.** For the first four, you can swap samplers back and forth on the same weights file as a controlled comparison. The fifth requires a different set of weights, so it inherently cannot participate in single-variable comparison with the others — which is exactly where it is most often misused (see 35.2.3).

The DDIM row also hides an engineering dividend: determinism. Determinism means that given the same seed, output is fully reproducible, and the process can be run backward — recovering a noise starting point from an image. Reproducibility is the precondition of evaluation (Chapter 38); invertibility is the mathematical foundation of image editing (Chapter 37).

A common misconception to dismantle here: **1,000 steps is a training-time discretization setting, not a hard requirement at generation time.** During training, continuous time is cut into 1,000 values of $t$, each needing a corresponding noise level, for the model to learn the full denoising capability. At sampling time, however, you may walk only a subset of those $t$ values — as long as the gap between adjacent points stays within what the solver can bear, the result holds. DDPM's 1,000 steps are slow because it moves one grid cell per step and carries a stochastic term; DDIM and higher-order solvers are fast because they allow cross-grid extrapolation.

The distinction has practical value: **seeing "the model was trained with 1,000 steps" does not license the inference "sampling must also take 1,000 steps"** — the two belong to different stages of the three-stage structure (35.1.2). Confusing them means never daring to lower the step count and paying tenfold GPU time for nothing.

Cross-grid extrapolation has a cost too: the larger the step, the larger the extrapolation error, and past some critical point the image collapses suddenly (not a gradual degradation — a cliff). That critical point is jointly determined by solver order, schedule shape, and the model; it can only be measured, never derived.

### 35.2.2 CFG: one direction vector, and the cost of overshooting

CFG (Classifier-Free Guidance) is a standard component of every text-to-image model after 2022. Its recipe fits in one formula:

$$\hat{\epsilon} = \epsilon_{\text{uncond}} + s \cdot (\epsilon_{\text{cond}} - \epsilon_{\text{uncond}})$$

How to read it: compute one prediction "without seeing the prompt", then one "with the prompt"; subtract the two to get a **direction**, then extrapolate $s$ times along that direction. That $s$ is the `cfg` on the panel.

At `s = 1` it degenerates to ordinary conditional generation — the freest; as `s` grows, the model increasingly "obeys the prompt". The common range is $s \approx 3\text{–}7$.

![Figure 35-2 CFG sweep: comparing scale 1 / 3 / 7 / 12 / 20](../../figures-en/fig-35-2.svg)

What happens when you raise it? The source describes it with precision: **not "sharper" but over-extrapolation.** Concretely: oversaturation (colors garish to the point of distortion), excessive contrast (blacks crush, whites blow out), rigid detail (texture turns into stereotyped repeating patterns). The reason: this direction is itself "the difference between conditional and unconditional"; at low multipliers it is a semantic direction, at high multipliers it amplifies noise and artifact directions along with everything else.

This mechanism explains two practical phenomena.

**Phenomenon one: at low step counts you often need to raise cfg slightly.** Fewer steps mean less correction per step and semantics drift easily; raising $s$ amounts to increasing each step's "prompt thrust". But this is compensation, not a free lunch — overcompensate and it collapses.

**Phenomenon two: the optimal cfg range differs across models.** Because the quality of the unconditional prediction differs. A distilled model's unconditional branch is often compressed, shifting the optimal range downward as a whole. So "they use 7, so I use 7" is wrong; the correct move is one sweep on your own model, remembering the inflection point.

### 35.2.3 Distillation: buying time, paying with the ceiling

Distillation works like this: use a multi-step teacher model to generate large numbers of "noise → clean image" pairs, then train a student model to jump straight to the endpoint in one or two steps. LCM, Turbo, and Lightning all belong to this family.

Its bill must be computed precisely, because this is the easiest place in the whole book to mistake "fast" for "good":

| Lever | What you gain | What you lose | Use for |
|---|---|---|---|
| Lower step count | Time, GPU-time cost | Detail stability | Sketches, rerolling, batch screening |
| Add distillation | 2–8 steps, seconds per image | Achievable quality ceiling | Interactive preview, real-time feedback |
| Raise resolution | Detail and usability | VRAM and runtime rise quadratically | Final deliverables |

The key sits in the last column of the second row: **distillation narrows the quality ceiling, not just the runtime.** The student is trained to "mimic ten teacher steps in one"; it learns an approximation along the teacher's trajectory, and the finer solutions the teacher can reach are out of the student's reach. So under the same prompt, the distilled model's "best of the batch" usually loses to the full model's best.

Two engineering conclusions. First, **a distilled model needs its own weights and its own parameter set** — never share workflow parameters with the full model, or evaluation data will cross-contaminate. Second, **distillation fits the first half of the pipeline** — batch screening on it, then rerun finals on the full model. This "screen first, refine later" division of labor reappears in Chapter 38's gate pipeline.

### 35.2.4 The steps-quality-runtime triangle, and the per-image cost formula

Three quantities pull against each other: steps, quality, runtime. You can only ever optimize one while holding the other two fixed. The source phrases it as "for each notch down, what you gain and what you lose"; made into a decision table, that is exactly the last two columns of the 35.2.3 table above.

What you can actually take away is a cost formula:

**Per-image cost ≈ steps × resolution² × model size**

Each term maps to one cost-saving lever: lower the step count (linear savings), lower the resolution (quadratic savings), swap to a smaller model (savings by parameter count). Distillation buys time in the first term; the price is recorded in the quality-ceiling column.

Note that CFG is absent from this formula. CFG's cost is one extra unconditional forward per step (≈2× sampling compute) — manageable, and tuning `s` doesn't change it. This distinction matters, or you will draw the wrong conclusion that "lowering cfg saves money".

### 35.2.5 Negative prompts are a reuse of the same formula

The negative prompt looks like another switch, but it is a free byproduct of CFG. Replace $\epsilon_{\text{uncond}}$ in the formula from "unconditional prediction" with "prediction conditioned on the negative prompt", and you get:

$$\hat{\epsilon} = \epsilon_{\text{neg}} + s \cdot (\epsilon_{\text{pos}} - \epsilon_{\text{neg}})$$

The semantics shift: it used to be "walk a bit farther toward the prompt"; now it is "walk a bit farther toward 'the prompt minus the negative terms'". Implementation-wise, no extra forward pass is needed — the unconditional branch is computed anyway, only with the text condition swapped for the negative terms. So **negative prompts are computationally free**; the cost lies elsewhere.

The cost comes in two places. First, both conditions share the same $s$; you cannot "strengthen the positive a bit, weaken the negative a bit" — making the negative harsher means raising $s$ overall, amplifying both sides together. Second, over-stuffing negative terms locks down composition: packing in "no hands, no text, no watermark, no blur, no low quality" prunes a swath of legitimate solutions out of the distribution, leaving the model a narrow remainder to choose from — the image turns stiff and repetitive.

This also explains why Chapter 37 stresses that "negative prompts may not work on rectified flow models": the formula's structure depends on the "conditional / unconditional" branch pair, and flow-matching models changed how conditioning works, so this difference no longer strictly corresponds to "exclude something".

### 35.2.6 How to choose a sampler: an executable checklist

Condensing the preceding sections into a checklist you can follow directly:

| Goal | First choice | Why | Do not |
|---|---|---|---|
| Everyday generation, unknown model | DPM-Solver++ or UniPC, 20–30 steps | Stable at low step counts, fault-tolerant | Jump straight to 4-step distilled weights |
| Strict reproducibility | DDIM | Deterministic, invertible | Use a stochastic sampler for regression tests |
| Batch-screening sketches | Distilled model, 4–8 steps | Max images per unit time | Treat its output as the final-acceptance benchmark |
| Final deliverables | Full weights + 20 or more steps | Highest quality ceiling | Repeatedly polish a half-finished image |
| Video | The sampler combo recommended by the model vendor | The time dimension is schedule-sensitive | Reuse image-tuned empirical parameters |

The last row deserves expansion. Video sampler choice cannot be extrapolated from image experience: temporal consistency accumulates over the whole sampling trajectory, and a deviation at one step is inherited by every subsequent frame. So vendors usually specify a recommended "sampler × schedule × steps" combination; chasing extreme parameters outside that combo usually buys flicker, not gains.

### 35.2.7 Anti-pattern: changing four parameters at once

This section names an anti-pattern that must be called out — the most expensive habit on a visual production line.

**Anti-pattern: you receive a parameter set that "works great for someone else", replace steps, cfg, sampler, and scheduler in one stroke, then look at the result.** Two outcomes: it improves, but nobody knows why, and it collapses on the next prompt; or it breaks, but nobody knows which item broke, and you can only guess again.

There is exactly one correct practice, and it is the precondition of Chapter 38's evaluation gates: **fix the seed, fix the model version, fix the prompt, and change one variable at a time.** The source's exact words: "every parameter comparison must fix the seed, model version, and prompt; change only one variable".

The discipline sounds fussy, but it solves one very concrete problem: **attribution**. Change four, observe once, and you get a single observation. Change one, observe once, and you get a causal chain. The former is usable once; the latter can be written into team norms.

While we are here, settle the seed's status: **the seed is the sole credential of reproducibility.** It decides only the starting point $x_T$ and touches no parameter semantics. Without it, differences between two runs can never be attributed between "parameter effect" and "starting-point effect" — the root of every invalid A/B test (compare the evaluation discipline of Chapter 10).

## 35.3 Architecture evolution: why every 2026 model shares this shape

The claim: **take any new model apart into its four building blocks — compression, backbone, path, encoder — and you can tell at a glance where it is expensive, where it is strong, and where it will fail.**

The four building blocks: first compress (the VAE latent space), then swap the backbone (UNet → DiT), change the path (flow matching), and pair with a strong text encoder (T5 and the like). SD3, FLUX, Wan, and HunyuanVideo look unrelated; taken apart, each is a different mix of these four. Each generation solves the previous generation's "too expensive" or "misaligned"; no generation is purely more parameters.

![Figure 35-3 Architecture evolution: LDM → DiT → MMDiT → video](../../figures-en/fig-35-3.svg)

### 35.3.1 The latent-space ledger: what 8× compression buys

LDM (Latent Diffusion Model) has exactly one core change: do diffusion not on pixels but on compressed latents.

The arithmetic is easy. Diffusing on 1024 × 1024 pixels versus on 128 × 128 latents differs by roughly 64× in tensor element count. That is why diffusion models needed clusters in 2020 but run on consumer GPUs after 2023 — **the model did not get smaller; the computation moved into a smaller space.**

| Dimension | Pixel space | VAE latent space (8×) | Impact |
|---|---|---|---|
| Tensor size | 1024 × 1024 × 3 | 128 × 128 × 4 (illustrative) | Roughly 48× (8× spatial, channels 3→4; 64× before channels) |
| VRAM footprint | Extremely high | Controllable | The precondition for running on a 24GB card |
| Small text / texture fidelity | Faithful | Fragile | Text rendering needs OCR verification |
| Decode timing | — | Once, after sampling ends | Editing is non-destructive by nature |

The last two rows are this ledger's price, and the price always lands on **high-frequency detail**. 8× compression squeezes 8 × 8 pixels into one latent, and high-frequency information — text, thin lines, texture — is averaged away in the process. This is the same phenomenon as 35.1.1's "averaging means blur", except it happens at the compression stage rather than in the loss function.

The engineering implication is blunt: **any poster with text or data card with numbers must pass OCR verification before entering the asset library.** This is not caution; it is an architectural inevitability — in Chapter 38's three-tier metrics, OCR is a hard gate, and the reason is written right here.

The fourth row, "decode once", is a free dividend worth stating on its own. Because pixels materialize only at the final step, the entire sampling process runs in latent space. That means: img2img merely swaps the source of the LATENT, and inpainting merely freezes the latents outside the mask — neither needs a separate pipeline. This is the material foundation of the "graph-as-program" idea that Chapter 36 develops.

Now a second ledger, on resolution, because it is the most underestimated cost item on a visual production line. Going from 1024² to 2048² quadruples the pixels and likewise the latent space, and attention-layer complexity multiplies on yet another factor — so per-image cost is superlinear in resolution, and the "resolution²" in the 35.2.4 formula is a conservative lower bound. In practice you do not generate 2048² directly; you **lock structure and tone at 1024² first, then let an upscaler (including a second sampling pass) fill in detail**. A second benefit: the upscaling stage handles only detail and never re-decides composition, so controllability actually improves.

The cost exists too. VRAM spikes suddenly during upscaling — it must hold the low-resolution result, the upscaler's intermediate features, and the high-resolution output buffer simultaneously. This is the most common OOM scene on a 24GB card, and the reason the VRAM ledger in Section 36.3 must reserve a "post-processing" line item.

### 35.3.2 UNet → DiT → MMDiT: the backbone changed, and so did condition injection

| Stage | Backbone | Condition injection | Cost / benefit |
|---|---|---|---|
| UNet + cross-attn | Convolutional backbone + down/up-sampling | Text injected via cross-attention | Scaling means stacking channels, diminishing returns |
| DiT | Pure Transformer; patchify cuts latents into tokens | Conditions injected via adaLN-Zero | Scalable; adding parameters yields steady gains |
| MMDiT | Separate weights for text and image; dual streams run in parallel then interact | Joint attention between the two streams | Better alignment, more independent modalities |

DiT's key is not "switching to a Transformer" but **patchify**: cutting the 128 × 128 latents into 2 × 2 patches, each treated as a token. The image thereby becomes a sequence like text, and for the first time Transformer scaling laws (more parameters, more data, steadily falling loss) apply to image generation. Under the UNet era, the returns of stacking parameters saturated quickly.

The change in condition injection matters just as much. In the UNet era, cross-attention tucked text into the convolutional layers — text was an "outside guest". DiT uses adaLN-Zero to modulate with the timestep and condition, making the condition part of the backbone. MMDiT goes further: text and image each run their own stream and interact at every layer — the benefit is that the two modalities' representations never contaminate each other; the cost is rising parameter count and VRAM.

These three generations solve three facets of one problem: **scalability, alignment quality, and modality independence.** To place a new model in a generation, just look at how its text encoder connects to the backbone.

### 35.3.3 Flow matching: straighten the path to take fewer steps

Diffusion sampling solves an ODE: walk from a noise point to a data point. How straight the walk is directly decides how many steps are needed.

DDPM's path is curved — the noise schedule forces detours. Rectified flow / flow matching trains the model to straighten the "noise → data" transport path as much as possible; the straighter the path, the larger a step the numerical solver can take without straying, and step counts drop to the order of 10.

The source also states the price plainly: **the training objective and the sampling schedule must be paired.** This is not a switch you can flip alone — a flow-matching model's sampler, schedule curve, even its effective CFG range all differ from diffusion models'; mixing them yields results that "run but look bad".

This also explains a practical conclusion in Chapter 37: negative prompts may not work on the newer rectified-flow models. The reason: negative prompts depend on the structure of "the difference between the unconditional and conditional branches", and flow-matching models changed how conditioning works, so that difference no longer strictly corresponds to "exclude something".

### 35.3.4 Video: the extra dimension is the most expensive

Video is not "drawing a few more images". It adds a time dimension, and everything on that dimension must be accounted for anew.

Three things change at once:

| Element | What it does | Cost / constraint |
|---|---|---|
| 3D VAE | Compresses space and time simultaneously | Over-compressing time → incoherent motion |
| Spatiotemporal attention | Models cross-frame consistency | Compute rises sharply with frame count |
| Frame-count constraint | Often restricted to values like 4n+1 / 8n+1 | Comes from the 3D VAE's temporal compression design |

The `8n+1` constraint deserves a sentence of explanation, because it answers every "why does 120 frames throw an error". The 3D VAE downsamples along the time dimension: 4× downsampling → 4n+1; 8× → 8n+1 (depends on the model's VAE). Decoding must restore the time axis while aligning first and last frames, so legal frame counts land on an arithmetic sequence. This is not an arbitrary front-end validation rule; it is a lower bound imposed by the architecture.

The second row is the true source of cost: attention must model "space × time" jointly, and complexity does not grow linearly with frame count. So video's VRAM ledger must be computed in five separate items: the model itself, the text encoder, the VAE, post-processing, and system headroom. The source's rule of thumb: the vendor's advertised "minimum VRAM" usually counts only the model itself; in practice add 4–8GB.

Chapter 36 draws this ledger as a waterfall chart (4090 24GB versus 5090 32GB); here, emphasize one line: **video's usable rate is one to two orders of magnitude lower than images'.** The corollary is heavy — gates must come first, or scaling up multiplies nothing but waste and GPU-time cost.

### 35.3.6 The text encoder: the fourth piece, and the most easily overlooked

The easiest building block to miss is the text encoder, yet it directly decides two things: **the ceiling of prompt adherence, and the permanently resident block of the VRAM ledger.**

| Encoder scheme | Characteristics | Engineering impact |
|---|---|---|
| Single CLIP family | Light, small parameter count | VRAM-friendly; weak on long prompts and complex spatial relations |
| CLIP + LLM dual encoders | Strong semantic understanding, supports long descriptions | One VRAM-resident block; high switching cost |
| T5 family (large) | Better at complex spatial relations and multiple subjects | Noticeable resident VRAM; slow to load |

Two practical consequences. First, **swapping the encoder equals swapping the model**: change the text encoder in the same workflow and the prompt's effective range, the optimal CFG, even whether negative prompts work — all change; every historical parameter is void. Second, **the encoder computes nothing during sampling but stays resident in VRAM** — it is called once at the start, then occupies memory waiting for the next call. That is why it is a separate line in the VRAM ledger rather than being folded into the model itself.

On a 24GB card this bites hardest: model 11GB plus encoder 4GB, and 15GB is gone before sampling begins; what remains is the room for the VAE, activations, and post-processing. Chapter 36's VRAM waterfall chart is laid out along exactly these five items.

### 35.3.7 The baseline table: why the main text does not restate numbers

The three theory lectures deliberately bind to no model version. The reason is in the source: **models turn over every six months; scattering numbers across thirteen lectures means hard-coding thirteen spots of expiring knowledge.**

So every model name in this chapter carries its version, every number carries the snapshot date 2026-11-11, and all serve only as "baseline snapshots" — no cross-model comparison:

| Model (version) | Key structure | License / notes | Snapshot |
|---|---|---|---|
| Wan 2.2 | MoE dual experts (high-noise / low-noise), TI2V-5B, A14B | Apache-2.0; A14B 27B total / 14B active; still the latest open weights in the Wan family (Wan 2.5 is API-only) | 2026-11-11 |
| HunyuanVideo 1.5 | 8.3B, FP8 + encoder offload, upscales to 1080p | ≈14GB VRAM figure; ⚠ EU / UK / Korea not within the licensed scope (re-verified 2026-11-20) | 2026-11-11 |
| LTX-2 | Video stream and audio stream share transformer blocks | NVFP4 distillation requires Blackwell; weights open-sourced in 2026-01 (training tools included); **LTX-2.5 has replaced LTX-2 / 2.3** (native audio; revenue-threshold license) — re-verified 2026-11-20 | 2026-11-11 |
| SD3 / SD3.5 | MMDiT + rectified flow | Community license (free commercial use under $1M annual revenue, registration required) | 2026-11-11 |
| FLUX family | Flow matching + strong text encoder (T5) | Verify per version: FLUX.2 [Dev] non-commercial license, [Klein] Apache-2.0 cleared for commercial use, [Pro]/[Flex] API-only — re-verified 2026-11-20 | 2026-11-11 |

Two red lines: **never write just "Wan", "Hunyuan", or "FLUX"** — the version number is the precondition for any conclusion to hold; **this chapter draws no conclusions about licenses** — all of that is left to Chapter 39 and the appendix baseline table for item-by-item verification.

### 35.3.8 Four building blocks plus one: why MoE appears in video models

A new structure appeared in 2026's video models: MoE (mixture of experts) with two experts dividing labor by noise level — one expert for the high-noise segment (fixing large structure and motion), one for the low-noise segment (fixing detail and texture).

It is in fact the extreme solution to the question of 35.1.4. As discussed, the same weights behave differently at different $t$ thanks to timestep embedding; MoE simply makes this **two physically separate models**: route to expert A at high noise, expert B at low noise. The benefit: each segment gets full capacity. The drawback: total parameters split from active parameters — which is why the baseline table writes "27B total / 14B active".

This distinction carries two layers of engineering meaning. **First, size VRAM by active parameters, not total.** Total parameters decide the weight file's size; active parameters decide the compute and VRAM spike of a single forward pass. They are not the same thing, and conflating them yields wrong "can it run" conclusions. **Second, the two experts fail differently.** High-noise expert failures show up as structural collapse (skewed composition, wrong motion direction); low-noise expert failures show up as texture blur (flat detail, soft edges). When debugging, back-infer which expert from "which segment collapsed" — far faster than blindly swapping parameters.

So the four building blocks gain one more: **compression, backbone, path, encoder — plus a "division of labor"**. The labor can be unified (one set of weights covering the whole range) or segmented (MoE, dual towers, cascades). When you see a new model, first ask how it segments.

## 35.4 Isomorphism with the Agent loop: why the two are one skeleton

The claim: **the sampling loop and the Agent loop are the same skeleton — iterate state, do a little per step, stop on convergence.** This is not a rhetorical coincidence; it is the general solution to the family of problems "approximate a target that cannot be solved in one shot with finite compute".

Place the two side by side:

| Dimension | Agent loop (Chapter 3) | Sampling loop (this chapter) |
|---|---|---|
| State | Context + scratchpad | Noisy image $x_t$ |
| Single-step action | One tool call or one answer | One denoising prediction |
| Input at each step | The previous turn's observation | The previous turn's $x_{t-1}$ |
| Convergence criterion | Acceptance criteria met / budget exhausted / needs a human | Steps exhausted / noise level below threshold |
| Cost knobs | Max steps, token budget | `steps`, resolution |
| Failure modes | Circling, error accumulation | Too few steps, error accumulation |

The first four rows are evidence of the isomorphism; the last two are its use: **Agent engineering knowledge you already have transfers directly to the visual production line.**

Take "budget as backstop": an Agent has max steps, sampling has a `steps` cap; both are hard cutoffs, and both get killed right when "almost done". Take "error accumulation": in an Agent, one wrong Observation entering the window pollutes all subsequent reasoning (Chapter 4); in sampling, one step's prediction error gets amplified over subsequent steps. Take "convergence criterion": an Agent's termination condition must be set before writing code, and sampling's step count must be set before running evaluations — tuning after the fact equals rewriting the acceptance criteria after the fact.

But one key difference must be called out: **the sampling loop has no external observation.** An Agent can call tools each step and see what the real world returns; the sampling loop can only see its own previous output, with no external signal for "is this image right". Self-referential loops drift most easily into self-consistent error — the image grows ever more "confident" while drifting ever farther from the prompt.

This is why a visual production line depends on external gates more than a text Agent does: the model has no internal correction loop; only external evaluation (Chapter 38) and compliance review (Chapter 39) can supply it.

### 35.4.1 Three lessons that transfer directly

The value of the isomorphism lies in portability. These three judgments have been carried straight from Agent engineering to the visual production line and validated there:

**First, the budget must be set before work starts, never truncated after the fact.** An Agent's `max_steps` lives in config (Chapter 1's `harness.yaml`); sampling's `steps` must likewise go into the baseline file. "Let it run two more steps and see" destroys reproducibility in both cases — because you changed the trajectory itself.

**Second, convergence is not completion; you need an independent acceptance signal.** In an Agent loop, "the model thinks it is done" and "the acceptance criteria are met" are two different things, hence a third exit. Sampling is the same: `steps` running out only means the budget ran out, not that the image is usable. Usability criteria must come from outside — OCR, face and hand detection, safety classification (Chapter 38).

**Third, isolate error accumulation with "fixed starting point + single variable".** In Agents, attribute with fixed input plus a single tool change; in sampling, attribute with a fixed seed plus a single parameter change. Both fail identically: change many things and observations cannot be attributed, so decisions get made on impressions.

And one lesson that does not transfer: **an Agent can "stop and ask a human"; sampling cannot.** One sampling run is an atomic process with no interface for human intervention midway. So the visual production line's HITL sits only at the two ends — before sampling (set conditions: prompt, reference image, mask) and after (review: gates and countersigning). This structural difference settles the division between Chapter 37 and Chapter 38: the former governs how to constrain inputs, the latter how to block outputs.

## Chapter Summary

- Diffusion's three essentials are noising controllable, denoising learnable, iteration necessary: the forward pass has a closed form, so training is possible; the target becomes noise prediction, so training converges; generation must take multiple steps, so steps are cost.
- 4-step generation is the sum of three trades: the solver saves steps, distillation buys time but narrows the ceiling, and CFG guards semantics but overshoots into collapse. Never conflate the three.
- Architecture evolution is only four building blocks: latent compression buys roughly 48× compute (channel caliber, see 35.3.2), DiT buys scalability, flow matching buys fewer steps, and video's extra time dimension is the most expensive.
- **One sentence to remember**: not painted in one shot, but noise wiped away bit by bit — so every knob must be translatable into "which stage it changes".

## FinBot in Practice

FinBot has exactly one class of visual output: the **risk-alert card** — an illustrative figure placed into client due-diligence reports, containing a title, a risk description, and three numbers. It is never published externally, but it still must pass the gate, because it enters the archived record.

This chapter's method lands on FinBot as a parameter baseline file (teaching calibration, not yet backfilled from measured runs):

```yaml
# finbot/visual/card_baseline.yaml — baseline for risk-alert card generation
model: sdxl_1.0            # version must be pinned; change the base model and redo the baseline
sampler: dpmpp_2m          # higher-order solver: 10–25 step magnitude
scheduler: karras
steps: 24                  # below 20 steps, small text blurs and the OCR gate cannot pass
cfg: 5.5                   # middle of the 3–7 range; above 8, oversaturation and text distortion appear
denoise: 1.0               # text-to-image starts from pure noise
resolution: 1024x1024      # layout requirement; higher means quadratically rising cost
seed_set: [1001, 1002, 1003, 1004, 1005]   # five fixed seeds for comparison
note: "text is always typeset in post; the model never draws text — it renders only the base image and whitespace"
```

Three disciplines come from this chapter and directly changed how FinBot operates:

**First, the model never draws text.** 8× latent compression necessarily damages small text (35.3.1), so titles and numbers on the card are overlaid by the typesetting layer; the model renders only the base image and whitespace. This turns the OCR rework rate from "uncontrollable" into "structurally zero".

**Second, steps never go below 20.** 24 steps is this version's baseline, based on the observation that "below 20 steps, small text and thin lines are unstable" (inference, pending S1 measured verification). Lower step counts are used only for internal sketches, never for archived materials.

**Third, the seed set is fixed.** Five fixed seeds cover the same prompt, and any parameter change runs a single-variable comparison across these five images. That way, changing one cfg value instantly answers "did it get better, or did it just change the starting point".

## Further Reading

- The isomorphism of sampling and Agent loops, and termination-condition design: Chapter 3, "The Engine: Loop Engineering and Prompt Engineering"
- How per-image cost is measured and how to cut it: Chapter 12, "Cost and Caching"
- Turning models into an orchestratable production line: Chapter 36, "ComfyUI: Graph-as-Program"
- Three-tier evaluation metrics and the gate pipeline: Chapter 38, "Evaluation Gates and Engineering Platforms"
- The selection order of license, cost, and quality: Chapter 39, "Model Selection, Cost, and Financial Compliance"
