---
title: "Vision-language models see more about agriculture than they report and test-time scaling remains bounded by parametric knowledge"
layout: single
excerpt_separator: "<!--more-->"
permalink: /publications/See-More-VLMs/
categories:
  - Publications
excerpt: "Linear probing shows agricultural classes are separable in the strongest VLM vision towers, but rubric CoT, verifier selection and self-generated skill memory yield only modest, inconsistent gains."
---

Authors: Earl Ranario, Jared Smith, Urmil Chandarana, Lars Lundqvist, Bharath Sridhar, Mason Earles

Vision-language models (VLMs) show promise for agricultural diagnosis but fail unpredictably in zero-shot settings. Is the failure caused by poor visual features, or by an inability to verbalize what the model already perceives? We study this with a benchmark drawn from 118 AgML classification and 54 detection datasets. Linear probing shows agricultural classes are linearly separable in frozen VLM vision-tower features — Gemma-4-31B's encoder reaches F1-macro 0.60–0.78, comparable to the vision-only DINOv3 backbone — so for the strongest encoders much of the zero-shot failure arises downstream of the vision tower. We then test whether test-time strategies can close the gap without updating weights. They cannot: gains are modest and inconsistent, and self-generated in-context knowledge is insufficient to substitute for external, retrievable knowledge.

<img src="https://img.shields.io/badge/WACV-2027%20submission-blue" alt="WACV 2027 submission" height="22.5">
<a href="https://github.com/Project-AgML/AgML">
  <img src="https://img.shields.io/badge/GitHub-AgML-blue?style=flat&logo=github" alt="AgML Repo" height="22.5">
</a>

<!--more-->

### Key Highlights

- **Perception is not always the bottleneck.** Linear probes on six frozen vision backbones show agricultural classes are linearly separable in the strongest VLM towers. Gemma-4-31B reaches F1-macro 0.60–0.78, close to DINOv3 (0.60–0.82); Qwen3.5-9B is far lower (0.09–0.13). For the strongest encoders, the failure is downstream of the vision tower, though the probe does not localize where.
- **Rubric-guided chain-of-thought hurts single-pass prediction.** Manual rubric CoT drops disease accuracy by 6.7 points and pest/damage by 7.4 points versus baseline; a verifier recovers most of that loss but does not exceed the baseline reliably.
- **Self-generated skill memory helps only slightly.** It improves three of four classification tasks — disease 0.297 → 0.302, pest/damage 0.185 → 0.216, quality 0.403 → 0.414 — but regresses on species (0.195 → 0.172).
- **Gains concentrate on classes seen during optimization.** Seen disease classes improve at 42.3% versus 22.4% for unseen classes, and unseen disease classes slightly regress (45 worse vs. 43 improved). The model is refining its use of existing exposure, not acquiring transferable knowledge.
- **Detection barely moves.** Skill memory improves F1 from 0.412 to 0.421; multi-class prompting drops it to 0.400; an oracle sub-class filter reaches only 0.432, bounding what better sub-class selection could recover.
- **The gap points to external knowledge.** Self-generated in-context knowledge is insufficient to close the zero-shot gap, motivating retrieval-and-verification over curated external sources such as taxonomic references, disease/pest ontologies and open-vocabulary detectors.

### Benchmark

The benchmark draws from the AgML collection: 118 image-classification datasets with 962 classes and 54 object-detection datasets with 200 classes. Classification classes are grouped into four agricultural tasks — disease, pest/damage, quality/maturity and species identification.

![Class distribution by task and crop](/assets/see_more_vlms/classes_by_task.png) \
<small><em>Figure 1. Class distribution by crop category for the 962 classes across 118 classification datasets, broken down by task type and crop.</em></small>

![Detection class distribution by crop](/assets/see_more_vlms/detection_classes_by_crop.png) \
<small><em>Figure 2. Class distribution by crop for the 200 classes across 54 object-detection datasets.</em></small>

![Classification prompts](/assets/see_more_vlms/prompts.png) \
<small><em>Figure 3. Classification questions used for each task type, shared across experiments.</em></small>

### Methods

#### Linear probing

To test whether the vision tower is the bottleneck, we freeze each backbone, capture patch-level features at the final vision layer (before the vision-language projector), mean-pool them into one embedding per image, and train a single linear layer on top with cross-entropy (Adam, lr $10^{-3}$, batch 256, 50 epochs). Separability is reported as macro-averaged F1 over 4 seeds. Six VLM vision backbones are compared with two vision-only references, DINOv3 and YOLO11x-cls. The probe is deliberately a single linear layer so that its accuracy reflects the frozen features rather than classifier capacity.

#### Test-time strategies

We evaluate three ways of spending inference-time compute without updating weights:

- **Rubric-guided chain-of-thought.** A manually authored chain of task-specific diagnostic criteria mirrors what an expert would check before a diagnosis. The model answers each criterion in sequence in a single pass.
- **Verifier-based selection.** The model samples $k$ candidate responses at temperature $T = 0.8$ and ranks the pool with one pass of the Probabilistic Pivot Tournament; the top candidate is the prediction.
- **Skill-memory loop.** The model generates its own diagnostic knowledge in context. A held-out lessons set is split 80/20 into lessons and validation. Zero-shot predictions on the lessons set produce a trace per image; each trace is explained with a "what worked" or "what didn't work" prompt depending on correctness; explanations are bucketed by category and trace type; each bucket is summarized, merged into one skill document, and edited against resampled correct/incorrect examples over $R = 10$ rounds. The best-scoring round on validation is injected as a system-prompt addition for later inference. No weights are updated and no external domain knowledge is added.

![Rubric criteria](/assets/see_more_vlms/cot_context.png) \
<small><em>Figure 4. Fixed diagnostic criteria chains used as the shared rubric for structured candidate generation and pairwise verification, for each task type.</em></small>

![Skill-memory pipeline](/assets/see_more_vlms/skill_flowchart.png) \
<small><em>Figure 5. The skill-memory optimization pipeline: zero-shot traces, what-worked/what-didn't explanations, bucketing, map/summary, and iterative edit rounds.</em></small>

#### Detection

Detection is evaluated under six conditions: single-class baseline, baseline plus skill memory, multi-class prompting (all classes in one pass, with a free-text sub-type per instance), multi-class plus oracle sub-class filtering, multi-class plus skill, and multi-class plus skill plus filtering. Predictions are matched to ground truth at IoU ≥ 0.5, and F1 is macro-averaged per image. The oracle filter consults ground truth to pick the best sub-class, so it is an upper bound rather than a deployable method.

### Results

#### Agricultural classes are separable in the strongest VLM vision towers

![Linear probe summary](/assets/see_more_vlms/linear_probe.png) \
<small><em>Figure 6. Linear-probe F1-macro separability by backbone and task category, averaged over 4 seeds with 95% confidence intervals.</em></small>

DINOv3 achieves high separability on every task (disease 0.67, pest/damage 0.60, quality 0.68, species 0.82). Among VLM encoders, Qwen3.5-9B is far lower (0.09–0.13), while Qwen3.8-27B recovers substantially (0.36–0.51). Gemma 4's encoders are strongest: Gemma-4-31B reaches 0.68, 0.60, 0.69 and 0.78, approaching or matching DINOv3, and Gemma 4 E4B is close behind (0.55–0.64). H1 therefore holds for the strongest encoders but not across all VLMs; downstream experiments use Gemma-4-31B, where it holds most clearly.

Because the probe sits before the projector, and closed-set probe F1 and open-ended judge accuracy are not directly comparable, the residual gap is consistent with a loss anywhere downstream — projector, language model, label vocabulary or output selection.

#### Test-time strategies yield limited gains

| Method | Disease | Pest/damage | Quality | Species |
|---|---|---|---|---|
| Baseline | 0.297 | 0.185 | 0.403 | 0.195 |
| Rubric CoT | 0.230 | 0.111 | 0.359 | 0.189 |
| PPT verifier | 0.295 | 0.173 | 0.407 | **0.199** |
| With skill | **0.302** | **0.216** | **0.414** | 0.172 |

*Table 1. AgML classification accuracy by method and task type (Gemma-4-31B-it-FP8). CoT = manual rubric chain-of-thought; PPT verifier = LLM-as-a-verifier with the Probabilistic Pivot Tournament.*

PPT verification produces small, sometimes negative shifts over baseline. Rubric CoT alone drops substantially on disease and pest/damage, indicating that this rubric formulation can hurt single-pass prediction (not that structured reasoning is ineffective in general), though the verifier recovers most of the loss.

![Skill-memory trajectory](/assets/see_more_vlms/skill_trajectory.png) \
<small><em>Figure 7. Judge accuracy across the R = 10 skill-memory optimization rounds, per task and bucket, averaged over held-out validation data. The red star marks the selected round; the dashed line marks round-0 performance.</em></small>

Skill memory is the best of the tested strategies but still modest: it improves disease, pest/damage and quality, and regresses on species. Gains concentrate on classes seen during optimization:

| Task | Subset | Classes | Improved | Worse |
|---|---|---|---|---|
| Disease | Seen | 26 | 11 | 8 |
| Disease | Unseen | 192 | 43 | 45 |
| Pest/damage | Seen | 6 | 3 | 1 |
| Pest/damage | Unseen | 78 | 17 | 10 |

*Table 2. Per-class improvement after skill-memory injection, split by whether the class appeared in the lessons set. Seen disease classes improve at nearly twice the rate of unseen ones, while unseen disease classes slightly regress.*

#### Detection

| Condition | Precision | Recall | F1 |
|---|---|---|---|
| Baseline detection | 0.426 | 0.466 | 0.412 |
| Baseline + skill | 0.446 | **0.473** | 0.421 |
| Multi-class detection | 0.408 | 0.472 | 0.400 |
| Multi-class + filtering (oracle) | 0.541 | 0.424 | **0.432** |
| Multi-class + skill | 0.413 | 0.468 | 0.402 |
| Multi-class + skill + filtering | **0.548** | 0.415 | 0.427 |

*Table 3. Object-detection performance by condition. Multi-class + filtering uses ground-truth-informed sub-class selection and is an oracle upper bound.*

Skill memory alone is the best non-oracle condition, improving F1 by only 0.009 over baseline (0.421 vs. 0.412). Multi-class prompting alone does not help, and adding skill memory to it recovers only part of the gap. The oracle filter reaches 0.432, raising precision from 0.408 to 0.541 at some cost to recall; since no deployable filter can match it, about two F1 points bound what better sub-class selection alone could recover.

![Single-class vs multi-class detection](/assets/see_more_vlms/single_multi_class.png) \
<small><em>Figure 8. Qualitative comparison of single-class (left) and multi-class (right) detection on three example images, showing predicted boxes and labels.</em></small>

### Discussion

The results split the two hypotheses. **H1 is supported for the strongest VLM vision towers but not uniformly across VLMs:** Gemma-4-31B's encoder is close to DINOv3, while Qwen3.5-9B's is far behind. **H2 is not supported:** self-generated skill memory produced small, inconsistent gains concentrated on seen classes, and unseen disease classes slightly regressed. In-context accumulation is bounded by what the base model already knows; it is not a substitute for knowledge the model never had.

The pattern points toward **agentic knowledge access**. Instead of a static, self-generated skill document, a model could consult a standardized external knowledge base — taxonomic references, disease/pest ontologies — or use open-vocabulary detectors to supply grounded candidate labels, shifting from answering from memory toward retrieval-and-verification. Our results motivate but do not test this; comparing self-generated against external, curated knowledge is the natural next experiment.

### Limitations

The LLM judge is not calibrated against human annotations, and its strictness trades off crediting regionally varied terminology against penalizing correct but differently phrased predictions. The same model serves as generator, judge and verifier during skill optimization, so accuracy may be inflated by shared failure modes. Round selection can overfit the validation set, later rounds do not reliably transfer to test, and the per-bucket resample cap was not ablated. We do not ablate which skill-loop component drives seen-class gains, analyze whether the document encodes visual cues or label–description associations, or report compute cost. Detection is scored at a single IoU threshold and reduced to boxes, and distribution shift between the lessons pools and AgML may limit transfer.

### Citation

```bibtex
@misc{ranario2026seemore,
  title={Vision-language models see more about agriculture than they report and test-time scaling remains bounded by parametric knowledge},
  author={Ranario, Earl and Smith, Jared and Chandarana, Urmil and Lundqvist, Lars and Sridhar, Bharath and Earles, Mason},
  year={2026},
  howpublished={WACV 2027 submission}
}
```

Datasets: [Project-AgML/AgML](https://github.com/Project-AgML/AgML).
