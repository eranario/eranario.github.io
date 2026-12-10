---
title: "Why is it called World Models? A from-scratch study"
layout: single
categories:
  - Notes
mathjax: true
toc: true
toc_sticky: true
excerpt: "Reimplementing Ha & Schmidhuber (2018) and DreamerV3 from scratch on CarRacing: methods, results, and the findings that survived debugging."
---

Author: Earl Ranario

The past few months, the term "world models" has been flaunted around different tech spaces such as robotics, 3D modeling and even video games. According to the Nvidia Glossary, World models are "AI tools that understand the dynamics of the real world, including physics and spatial properties" [(Nvidia)](https://www.nvidia.com/en-us/glossary/world-models/). One can argue that popular LLMs are capable of understanding the dynamics of the real world given sufficient memorization. So what would make world models special?

Let's refer to one of the earlier implementations of a world model by David Ha and Jürgen Schmidhuber [(Ha and Schmidhuber, 2018)](https://arxiv.org/pdf/1803.10122). The work is inspired by the notion that humans develop a personal mental model of the world based on their own limited senses. With incoming vast amount of information, the brain compresses spatial and temporal noise into abstract representations. On top of that, we humans are always anticipating. What we perceive at any given moment is also influencing a part of our brain to predict the future. For example, if you are reaching for an object in front of you, what you are perceiving is the space between you and that object and that object's shape. And then, naturally, the motion you make to navigate your hand towards that object, the grip you'll make, and the amount of strength it may require to lift it. In nerdy machine learning terms, a vision model encodes relevant information and an action model predicts what action you take.

Again, the same question may come up: how is this specifically a world model? Can't an LLM "predict" what action can be taken if it is given the relevant information directly? I think it is safe to say that a world model can be an LLM but an LLM can't be a world model. After immersing myself in the work by Ha and Schmidhuber, I found three characteristics that make a world model a world model: it **compresses** observations into a small latent state, it **predicts** how that state evolves under actions, and a policy **acts through** that latent rather than through raw pixels or tokens. The intelligence is supposed to live in the model of the world, not in the controller.

<!--more-->

Over the last few months I have been going deeper than reading: I reimplemented two generations of world models from scratch in PyTorch, trained them on the same environment, and logged the results. This post is a summary of the methods, the numbers, and the findings that survived the debugging.

## The study at a glance

| | Ha & Schmidhuber (2018) | DreamerV3 (Hafner et al., 2023) |
|---|---|---|
| World model | VAE (**V**) + MDN-RNN (**M**) | Recurrent State-Space Model (RSSM) |
| Policy | 867-parameter linear controller (**C**) | Actor–critic trained in imagination |
| Learning signal | CMA-ES in the **real** environment | Bootstrapped λ-returns in the **learned** model |
| Environment | CarRacing-v3 | CarRacing-v3 |
| Data | 10,000 random episodes (10M frames) | Same shared dataset, 64×64 frames |

Both methods share one dataset package (`dataset/`) that collects and serves `[frames, actions, rewards, dones]` episodes, so the comparison is apples-to-apples. The environment is CarRacing-v3: 64×64 RGB frames, 1,000 steps per episode, a three-dimensional action space (steer, gas, brake). Data was collected with a temporally correlated Brownian action policy so the car actually turns and explores instead of driving in a straight line.

## Paper 1 — Ha & Schmidhuber (2018)

The 2018 paper is the cleanest statement of the idea. It splits the agent into three pieces and deliberately puts almost all of the complexity in the first two.

![Ha and Schmidhuber architecture](/assets/world_models/ha2018_architecture.png)

*Figure 1 — The V–M–C decomposition: a vision model compresses each frame, a memory model predicts the next latent, and a tiny controller maps latents to actions.*

### V: a VAE that compresses frames

A variational autoencoder turns each 64×64 frame into a 32-dimensional latent $z_t$. In this implementation the encoder is a Vision Transformer (d_model 256, patch size 8, 4 layers, 8 heads) with a deconvolutional decoder. It is trained with a reconstruction loss plus a KL term, with a KL tolerance so the latent stays informative instead of collapsing to the prior. The VAE is the only piece that ever sees pixels.

### M: an MDN-RNN that predicts the next latent

The memory model is an LSTM that learns a predictive distribution over the *next* latent, not a deterministic point estimate:

$$
p(z_{t+1} \mid a_t, z_t, h_t)
$$

Because environments are stochastic, the output head is a mixture of Gaussians (five components, 256 hidden units, BPTT window of 64). This is the part that makes the model a *world model* rather than an autoencoder: it predicts how the compressed state of the world changes in response to actions. The paper's CarRacing MDN-RNN has 422,368 parameters.

![MDN-RNN](/assets/world_models/ha2018_mdn_rnn.png)

*Figure 2 — The MDN-RNN carries a recurrent hidden state $h_t$ and predicts a mixture distribution over the next latent $z_{t+1}$.*

### C: an 867-parameter controller evolved with CMA-ES

The controller is deliberately almost trivial:

$$
a_t = W_c\,[z_t, h_t] + b_c
$$

That is 867 parameters for CarRacing. It is trained with CMA-ES, a gradient-free evolution strategy, because the objective (cumulative reward from driving) has no useful gradient. Each generation samples 32 candidate controllers, evaluates each on four seeded rollouts, keeps the better half, and adapts the search distribution. Using evolution here is a feature, not a shortcut: V and M are trained by backpropagation, while C is trained by direct interaction with the real environment.

### Results

| Quantity | Paper | This study |
|---|---|---|
| VAE reconstruction (sum/batch) | 9.46 | **9.43** (from ~745 at initialization; 14 epochs) |
| MDN-RNN training loss | — | 27.6 → **24.5** (20 epochs) |
| Controller score | 906 ± 21 over 100 trials | best candidate **928**, population mean **874** at generation 300 |
| Search budget | ~1,800 generations, population 64, 16 rollouts | 300 generations, population 32, 4 rollouts |

![VAE reconstruction curve](/assets/world_models/ha2018_vae_recon.png)

*Figure 3 — Reconstruction loss falls from ~745 to 9.43 per batch, matching the paper's 9.46.*

![CMA-ES reward curve](/assets/world_models/ha2018_cmaes.png)

*Figure 4 — CMA-ES lifts the best controller from a negative starting reward to 928 within 300 generations; the population mean reaches 874.*

Two caveats on the controller numbers. First, 928 and 874 are CMA-ES fitness values averaged over four seeded rollouts, not the paper's official 100-trial protocol; the implementation includes an `--evaluate` mode that runs 100 fresh tracks and reports mean ± std, and a mean ≥ 900 prints "SOLVED". Second, the search budget is roughly one-sixth of the paper's, which makes the result a useful signal about how much compute the method actually needs on this task rather than a strict replication.

### Why this design works

The paper's argument is about credit assignment. Large recurrent networks are expressive enough to model rich spatial and temporal structure, but model-free RL struggles to assign credit through millions of weights. By training the world model with a proper loss and keeping the controller tiny, the expensive learning happens where gradients are available, and the controller only has to solve a small, low-dimensional search problem. The world model does the heavy lifting; the policy stays cheap.

## Paper 2 — DreamerV3

DreamerV3 pushes the same idea much further: the policy never touches the real environment at all. The agent learns a world model, then learns to act entirely inside its own imagination.

### The RSSM

The world model is a Recurrent State-Space Model. It maintains two pieces of state: a deterministic recurrent state $h_t$ and a stochastic latent $z_t$. The encoder compresses each observation into $z_t$, the sequence model predicts the next $h_t$ from past actions, and the pair $(h_t, z_t)$ forms the model state from which the decoder reconstructs observations and the reward/continue heads predict outcomes.

![RSSM](/assets/world_models/dreamerv3_rssm.png)

*Figure 5 — The RSSM: deterministic recurrence plus a stochastic latent, with reconstruction, reward, and continuation heads.*

DreamerV3 uses **discrete** latents: 32 categorical variables with 32 classes each. Sampling is made trainable with a straight-through estimator, and a small uniform mixture (`unimix = 0.01`) keeps every categorical slightly uncertain so the KL term cannot blow up. This is one of the paper's key robustness tricks: a fixed set of hyperparameters has to work across domains with wildly different dynamics.

### Training the world model

The world model is trained with three losses, weighted and summed:

- **Prediction loss** — reconstruct observations with a symlog squared error, predict rewards with cross-entropy over twohot bins, predict episode continuation with logistic regression.
- **Dynamics loss** — KL between the predicted next latent and the posterior, training the sequence model to predict ahead.
- **Representation loss** — KL in the other direction, training the posterior to be predictable, so a factorized dynamics predictor can be used for fast imagination.

The paper's fix for the tension between these terms is **free bits** plus a small representation loss. Complex 3D environments contain details irrelevant for control, so a strong regularizer helps; games where individual pixels matter need a weak one. Free bits let the model choose how much information to keep per latent dimension instead of forcing a single global KL target.

### Learning to act in imagination

The actor and critic learn purely from imagined trajectories:

- The **critic** predicts a *distribution* over returns for each model state, parameterized as a categorical distribution with exponentially spaced bins. It is trained on bootstrapped λ-returns that combine imagined rewards with its own value prediction beyond the $T = 16$ step imagination horizon.
- The **actor** maximizes the critic's advantage with a REINFORCE-style estimator, plus an entropy bonus to keep exploring. Returns are normalized into roughly $[0, 1]$ using a robust 5th–95th percentile range, so a fixed entropy scale works whether rewards are sparse or dense.
- Stability comes from an EMA copy of the critic, zero-initialized output weights, and symlog/twohot transforms that decouple gradient scale from prediction scale.

![DreamerV3 actor-critic training](/assets/world_models/dreamerv3_actor_critic.png)

*Figure 6 — The world model learns to imagine; the actor and critic learn from imagined trajectories, never from the real environment.*

### Results

| Environment steps | 50k | 100k | 150k | 200k |
|---|---|---|---|---|
| Mean eval return | −58.6 ± 3.1 | **−46.5 ± 3.2** | −60.8 ± 6.3 | −61.4 ± 2.6 |
| Solved fraction | 0 | 0 | 0 | 0 |

![DreamerV3 diagnostics](/assets/world_models/dreamerv3_diagnostics.png)

*Figure 7 — Left: eval return never leaves negative territory. Right: the reward head is accurate on real latents but biased on imagined ones, which is the failure mode described below.*

DreamerV3 did **not** solve CarRacing in this study. The best eval return was −46.5 at 100k steps, and the final 200k-step run ended at −61.4. That is a long way from Ha et al.'s 928, and understanding why turned out to be more instructive than the score itself.

### Where it broke

The diagnostic that mattered was a 2×2 comparison between the reward the model predicts and the reward the environment actually gives, on both real and imagined latents. In the run where we first caught it, the reward head was accurate on real latents — predicted ≈ −0.043 against a ground truth of −0.040 — but on imagined latents it drifted to +0.020, a bias of about +0.063.

That small bias is not small in value space. A constant reward stream has value $r/(1-\gamma)$, and with a horizon of 333 the critic multiplies it by roughly 333. A +0.063 reward bias therefore becomes a +21 value error, which is exactly the swing observed in the imagined value estimates (from −9.6 to +14.6). With imagined value (+14.58) and imagined return (+15.01) nearly equal, the advantage collapses to a tiny residual of two large numbers (`adv_scale` only 3.64), the policy gets almost no signal, and it plateaus around −24.

The final 200k-step run shows the same signature in the opposite direction: imagined reward stays more negative than the real reward (about −0.10 vs −0.07), and eval return never turns positive.

The lesson generalizes: **in Dreamer, the critic amplifies world-model reward error by about $1/(1-\gamma)$.** The actor and critic never touch the real environment, so a mediocre world model is not survivable the way it is in Ha et al., where CMA-ES evaluates the controller on the real simulator and the world model only supplies latents.

## Findings

These are the conclusions I would carry into the next iteration.

### 1. Reconstruction is a budget problem before it is an architecture problem

The Ha et al. VAE and the DreamerV3 encoder use the same ViT design. Under a dedicated reconstruction objective, the Ha et al. VAE reached 9.43 sum/batch — essentially the paper's 9.46. Inside Dreamer's joint objective, reconstruction plateaued at about 0.0022 mean-MSE (108–142 sum/batch), 11–15× worse. A reconstruction-only pretraining probe separates the two hypotheses: if the loss drops to ~0.0005–0.0008, capacity was always there and the joint objective was the problem; if it stalls near 0.002, the architecture is the ceiling. The shared ViT reaching paper-level reconstruction is strong evidence for the former.

### 2. The critic is an error amplifier

As above: with $\gamma = 0.997$ and a long horizon, reward errors are multiplied by roughly 333 before they reach the policy. A world model that looks fine on reconstruction can still be unusable for control if its reward head is biased on imagined states. The 2×2 diagnostic (real vs imagined × predicted vs actual reward) is the first thing I would instrument in any Dreamer-style system.

### 3. A mediocre world model is survivable in Ha et al., fatal in Dreamer

In Ha et al., the world model only provides $z_t$ and $h_t$; CMA-ES optimizes the controller against the real environment, so model error can be partially compensated by evolution. In Dreamer, there is no ground-truth correction loop: the policy learns entirely inside the model, so model error is the only thing it can learn. This is the central trade-off between the two designs. Dreamer is more sample-efficient in principle, but it is far more sensitive to world-model fidelity.

### 4. Implementation details dominate early results

A few details were worth more than any architectural change:

- **Imagination start states.** The reference's `imag_last: 0` means $K = T = 64$ start states, i.e. $B \times 64$ imagined rollouts per update (1,024 with a batch of 16). We were generating one start state per batch element. In a follow-up run, fixing this roughly doubled eval return (−58.6 → −25.4 at 50k env steps).
- **Config back-fill.** Old checkpoints lacked newer config keys and were silently resolved to defaults; before the fix, `imag_last` resolved to 0 with no warning, making runs ~18× slower.
- **Shared warmup clock.** The three optimizers share one learning-rate warmup schedule; before the fix it restarted at zero on every resume.
- **Reward bin range.** `bin_max: 4.0` (±54) was too narrow for CarRacing returns; 8.0 works.
- **Resume semantics.** `--steps` is the new total, not additional steps, and the replay buffer is not saved — expect a quiet start.

### 5. Throughput is latency-bound, not compute-bound

A training step is about 79 *sequential* iterations (64 observe steps plus 15 imagination steps), each tiny. Doubling the sequence length doubles wall-clock time exactly (52 ms per iteration, linear); increasing the batch size 8× costs only 2.4×. So the rule is: **raise batch size, never sequence length.** More GPUs do not help much either — DDP splits the batch, but iteration $t+1$ needs iteration $t$, so the time dimension cannot be parallelized. Four GPUs bought roughly 1.5–2× for 4× the hardware. A local RTX 3060 and a cluster GPU ran a gradient step in 1.08 s vs 1.18 s: a faster GPU gave no speedup at all, the signature of launch-bound work. The right fixes are `torch.compile` on the RSSM core or CUDA graphs, not more hardware.

### 6. CMA-ES is a deceptively strong baseline

The 928 from our Ha et al. reimplementation came from CMA-ES optimizing the *real* environment, which is close to ideal for CarRacing: a compact continuous policy and cheap real rollouts. Matching that with Dreamer is much harder than the headline number suggests, because Dreamer has to learn dynamics from 64×64 pixels first and then plan through a critic that amplifies its errors 333×. The comparison is not "linear controller vs deep RL"; it is "search in the real world vs learning a model of the world well enough to replace it."

### 7. A world model can be an LLM; an LLM is not automatically a world model

The defining feature is not the next-token objective but a learned, action-conditioned latent dynamics model that a policy can act through. The V–M–C decomposition makes this concrete: V and M build the model, C is deliberately tiny. An LLM that has memorized physics facts is not the same thing as a model that predicts the next latent state of a specific environment under a specific action.

## Measuring the world model itself

One of the more useful pieces of tooling was a dedicated fidelity check rather than a policy score. `worldcheck.py` reports two things:

1. reconstruction error on the same scale as the Ha et al. VAE, so the two models can be compared directly; and
2. prior-rollout error at horizons 1–15, against two baselines: **static** (repeat the current frame) and **recon floor** (decode the real future frame).

If the imagined rollouts are close to the reconstruction floor, the dynamics are fine and the representation is the ceiling. If they diverge, the model is the problem. The output is a three-row image — real, reconstructed, imagined — which makes the failure mode obvious at a glance.

![World-model fidelity check](/assets/world_models/dreamerv3_worldcheck.png)

*Figure 8 — Real (top), reconstructed (middle), and imagined (bottom) rollouts from the trained world model.*

## What I'd do next

- **Finish the reading list.** IRIS (image tokens + autoregressive transformer) and V-JEPA (joint-embedding prediction) are the natural next two points on the spectrum. V-JEPA is especially interesting here because it drops pixel reconstruction entirely, which is exactly the objective that caused so much trouble in Dreamer.
- **Pretrain the encoder, then train the actor–critic.** The reconstruction probe suggests the encoder can reach paper-level quality under a dedicated objective. Warm-starting it should remove reconstruction from the list of suspects and let the reward-head bias be studied in isolation.
- **Compile the RSSM core.** Throughput is launch-bound; `torch.compile` or CUDA graphs are the highest-leverage optimization, not more GPUs.
- **Bring it back to agriculture.** A world model of crop growth, canopy structure, or field traffic could let a policy plan in simulation before touching a field. The Dreamer result is the caution: if the model's reward or dynamics are biased, a policy trained entirely in imagination will confidently optimize the wrong world. Measuring model fidelity separately from policy return is not optional.

## References

- Ha, D. and Schmidhuber, J. (2018). [World Models](https://arxiv.org/pdf/1803.10122). *arXiv:1803.10122*.
- Hafner, D., Pasukonis, J., Ba, J., and Lillicrap, T. (2023). [Mastering Diverse Domains through World Models](https://arxiv.org/pdf/2301.04104). *arXiv:2301.04104* (DreamerV3).
- Micheli, V., Alonso, E., and Fleuret, F. (2023). [Transformers are Sample-Efficient World Models](https://arxiv.org/abs/2209.00588) (IRIS).
- Bardes, A., Garrido, Q., Ponce, J., Chen, X., Rabbat, M., LeCun, Y., Assran, M., and Ballas, N. (2024). [Revisiting Feature Prediction for Learning Visual Representations from Video](https://arxiv.org/abs/2404.08471) (V-JEPA).
- Nvidia Glossary. [World Models](https://www.nvidia.com/en-us/glossary/world-models/).
- Code and experiment logs live in a local study repository (`world_models_notes`); the figures above are generated directly from its TensorBoard runs.
