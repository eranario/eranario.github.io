---
title: "Open-weight vision-language models remain unreliable for agricultural image understanding across 372 datasets"
layout: single
excerpt_separator: "<!--more-->"
permalink: /publications/Open-Weight-VLMs/
categories:
  - Publications
excerpt: "Eight open-weight VLMs on 372 AgML datasets: none is reliable, open-ended questions expose a 12–28 point gap, and a YOLO11 trained on 10 labels per class beats every VLM."
---

Authors: Earl Ranario, Bharath Sridhar, Jared Smith, Urmil Chandarana, Lars Lundqvist, J. Mason Earles

Vision-language models (VLMs) are increasingly proposed as general-purpose tools for agricultural diagnosis, but their reliability is poorly understood. We benchmark eight open-weight VLMs on 372 agricultural datasets from the AgML collection — covering image classification, object detection, semantic segmentation and visual question answering, or 32,456 items per model — and compare them with a supervised YOLO11 trained on only 10 labelled images per class. No model was reliable. A supervised model trained on a handful of labels outperformed the best VLM on every task it covers, and the way questions are asked changed accuracy by as much as 27.7 points.

<a href="https://github.com/Project-AgML/agml-bench">
  <img src="https://img.shields.io/badge/GitHub-Code%20%26%20Results-181717?style=flat&logo=github" alt="Code and results" height="22.5">
</a>
<a href="https://github.com/Project-AgML/AgML">
  <img src="https://img.shields.io/badge/GitHub-AgML-blue?style=flat&logo=github" alt="AgML Repo" height="22.5">
</a>
<img src="https://img.shields.io/badge/Manuscript-2026-blue" alt="Manuscript" height="22.5">

<!--more-->

### Key Highlights

- **No open-weight VLM is reliable.** The best classification accuracy is 54.9% under multiple choice and 35.6% open-ended. Detection and segmentation top out at 24.7% and 30.6%, and no single model is best at everything.
- **A tiny supervised baseline wins.** A YOLO11 trained on only 10 labelled images per class reaches 77.3% classification, 37.5% detection and 51.4% segmentation — above every VLM on every task it covers.
- **Question format matters.** Open-ended questions lower accuracy by 12.0–27.7 points, and same-dataset distractors lower it by 3.2–7.6 points for seven of eight models. Multiple-choice scores overstate practical performance.
- **Models rarely notice a missing answer.** With plausible options, most models pick a wrong class more often than they answer "None of the above"; implausible options make them reject the list whether or not the answer is in it.
- **Benchmark design is not neutral.** Changing the share of questions with the correct class removed from 30% to 10% or 50% shifts accuracy by up to 7.7 points and reorders the top models. Fuzzy matching scores open-ended answers 4.7–17.4 points higher than an LLM judge.
- **Aggregate scores reproduce; individual answers do not.** Standard deviation is at most 1.1 points across three generation seeds and 0.6 points across five option orders, yet only 27–64% of multiple-choice items receive the same answer in all five orders.

### Benchmark at a glance

| Task | Datasets | Classes | Images | Items | Scored by |
|---|---|---|---|---|---|
| Classification | 220 | 1,832 | 9,161 | 27,483 | option match (MCQA); LLM judge (OEQ) |
| Detection | 105 | 432 | 1,628 | 1,628 | box matching at IoU ≥ 0.5 |
| Segmentation | 34 | 59 | 248 | 248 | box matching at IoU ≥ 0.5 |
| VQA | 13 | — | 3,592 | 3,097 | answer parsing; LLM judge (open-ended) |
| **Total** | **372** | — | **14,629** | **32,456** | |

![Benchmark overview](/assets/open_weight_vlms/overview.png) \
<small><em>Figure 1. Benchmark overview. Each row is one agricultural task, with dataset, class and image counts; example images come from different datasets.</em></small>

Every classification class is assigned to one of four agricultural tasks — disease, pest/damage (including abiotic stress), species identification, or quality/maturity — and the crop is named in the prompt when known, except for species identification, where prompts say "plant" so the crop name cannot reveal the answer.

### Models

We evaluate eight open-weight VLMs: Qwen3.6-35B-A3B, Qwen3.8-27B, Gemma-4-31B (also the LLM judge), Gemma-4-12B, Muse-Glimmer-30B, Nemotron-3.5-Bolt-74B-A9B, MiniCPM-V-4.7-35B-A3B, and Ministral-3-14B. All run zero-shot on a single 48 GB GPU with the same prompts, items and scoring; the only trained model is a YOLO11s baseline, one per task, trained on 10 images per class (5 and 15 images per class are reported in the supplement).

### Prompt formats

Each classification image is asked three ways: multiple choice with distractors from the same dataset (MCQA within), multiple choice with distractors from other datasets with the same agricultural task (MCQA across), and open-ended (OEQ). In 30% of multiple-choice items the true class is withheld and "None of the above" is correct. Detection and segmentation use grounding prompts; VQA uses the datasets' own questions. All templates are fixed across models, with no per-model prompt tuning.

![Prompt formats](/assets/open_weight_vlms/prompts.png) \
<small><em>Figure 2. Prompt formats with real responses from Gemma-4-31B (seed 0). The top row shows one image under MCQA within, MCQA across and OEQ; the bottom row shows a withheld-class item, a detection item, and a numeric VQA question.</em></small>

### Results

#### Overall accuracy

![Accuracy by task](/assets/open_weight_vlms/main_results.png) \
<small><em>Figure 3. Accuracy by task for the eight models, with 95% bootstrap confidence intervals over datasets. The grey hatched bar is YOLO11 trained on 10 images per class.</em></small>

In multiple-choice classification no model exceeds 55%. Under MCQA across, Gemma-4-31B (54.9%), Qwen3.6-35B-A3B (54.7%), Muse-Glimmer-30B (54.4%) and Qwen3.8-27B (52.1%) lead, and none of their six pairwise differences is significant after Holm correction. Under MCQA within, Muse-Glimmer-30B is highest at 49.7%. Open-ended classification is considerably harder: judged OEQ accuracy ranges from 14.4% (Ministral-3-14B) to 35.6% (Muse-Glimmer-30B). Detection and segmentation top out at 24.7% and 30.6%.

The supervised baseline wins everywhere. Trained on 10 images per class, YOLO11 reaches 77.3% top-1 classification accuracy, 37.5% detection and 51.4% segmentation. Its advantage over every VLM is significant on every task (paired bootstrap over datasets, $p_{\text{Holm}} < 0.001$), and it remains ahead with only 5 images per class.

#### Question format

![Accuracy by agricultural task](/assets/open_weight_vlms/agtask.png) \
<small><em>Figure 4. Classification accuracy by agricultural task and question format. Hatched bars show the same open-ended answers scored by fuzzy string matching instead of the LLM judge.</em></small>

Removing the option list has the largest effect: every model loses 12.0 (MiniCPM) to 27.7 (Qwen3.6) points when it must name the class instead of choosing it from a list. MCQA within is harder than MCQA across for seven of eight models, by 3.2 to 7.6 points.

The tasks also reorder by format. Disease is easiest under both multiple-choice formats (52.0% across, 49.0% within) and second easiest under OEQ (30.5%), with pest and damage close behind. Species identification is close to disease under MCQA across (50.0%) but becomes the hardest task under OEQ (14.6%). Quality and maturity shows the opposite pattern: hardest under MCQA across (37.1%), easiest under OEQ (39.5%). The YOLO baseline does not share this pattern — its highest accuracy is on species identification (79.5%), the task VLMs find hardest open-ended — so the difficulty lies in naming classes, not in telling images apart.

#### Missing answers

![Behaviour when the answer is missing](/assets/open_weight_vlms/behaviour.png) \
<small><em>Figure 5. What models do when the correct class is not among the options: NOTA recall versus false NOTA (left), and the share of over-commit, correct NOTA and "I don't know" answers when the true class is withheld (right).</em></small>

Models rarely recognize that the correct answer is missing. When the true class is withheld from plausible options (MCQA within), most models pick a wrong option more often than they answer "None of the above". Implausible options (MCQA across) make models reject the list more often, but they do so whether or not the answer is in it, so they do not help models notice what is missing.

#### Benchmark design and scoring

![LLM judge versus fuzzy matching](/assets/open_weight_vlms/judge_samples.png) \
<small><em>Figure 6. Example LLM-judge verdicts on open-ended answers. A common name (okra) for "Ladies finger" is credited by the judge but missed by fuzzy matching; a different disease of the same crop passes fuzzy matching but is rejected by the judge.</em></small>

Several settings often treated as implementation details changed the conclusions. Moving the share of removed-class questions from the default 30% to 10% or 50% changes a model's accuracy by up to 7.7 points and reorders the top models, even though no model answers differently. Removing the "I don't know" option changes accuracy by up to 2.7 points, and placing NOTA and IDK at random positions instead of last lowers it by up to 3.2 points. Scoring the same open-ended answers by fuzzy matching instead of the judge raises accuracy by 4.7–17.4 points and reorders models.

#### Stability and option order

![Position preference](/assets/open_weight_vlms/position.png) \
<small><em>Figure 7. Position preference under option-order randomization (five orders pooled). Zero means a model chooses a position exactly as often as the correct answer is there; the grey band marks ±2 points.</em></small>

Aggregate scores are reproducible, but individual answers are not. The standard deviation of a model's accuracy is at most 1.1 points across three generation seeds and 0.6 points across five option orders, yet only 27–64% of multiple-choice items receive the same answer in all five option orders. A single diagnosis can therefore change with the seed or the option order, even when the aggregate is stable.

### Discussion

Across 372 datasets, no open-weight VLM reaches an accuracy that would support unsupervised agricultural decisions. The best models answer about half of the multiple-choice questions correctly, name the correct class in at most about a third of open-ended questions, and localize objects poorly. Off-the-shelf VLMs should be treated as assistive tools rather than standalone diagnostic systems unless paired with domain validation and safeguards.

Four points follow. First, open-ended accuracy is the realistic measure: users ask what is wrong with a plant rather than choosing from a list, and the best model names the correct class for at most 35.6% of images. Multiple-choice scores are 12–28 points higher, but that gain comes from the option list, not from better perception. Second, when multiple choice is used, its design must be controlled and reported: distractor source, NOTA rate, abstention option and option order all matter. Third, because a single answer can change with the seed or option order, several samples or orders should be combined before acting on a diagnosis. Fourth, detection, segmentation and numeric VQA are where current models fail most, and dedicated detectors or tools are needed there. A small YOLO11 trained on 10 labels per class already outperforms every VLM on classification, detection and segmentation, so collecting a few labels may be a better investment than prompting a larger VLM.

### Limitations

This study evaluates zero-shot, open-weight VLMs only. It includes no closed-source models, few-shot prompting, or fine-tuned VLMs; the only supervised reference is a YOLO11 trained on a few images per class, so the comparison characterizes off-the-shelf open models rather than the best achievable performance. Each model was run in a single configuration (one quantization, one reasoning-effort level, and its model card's sampling parameters), and Nemotron-3.5-Bolt in particular was run as a heavily quantized 24 GB GGUF.

Datasets were subsampled (up to five images per class for classification), which makes per-dataset estimates noisy. VQA rests on 13 datasets, two of which contribute a single question to a format. The datasets are not uniformly distributed geographically and may not represent global agricultural diversity; all prompts were in English. Detection and segmentation are scored by box matching at a single IoU threshold, and segmentation is reduced to boxes around mask components. The LLM judge was validated only on a small, non-random subsample by a single annotator, and Gemma-4-31B is both an evaluated model and the judge, so its open-ended scores are self-judged. Option-order experiments exclude Nemotron and use a single seed. Finally, batched GPU inference is not bit-reproducible, so exact outputs cannot be regenerated, although aggregate results are stable.

### Citation

If you find this work or the AgML datasets useful, please cite:

```bibtex
@misc{ranario2026openweight,
  title={Open-weight vision-language models remain unreliable for agricultural image understanding across 372 datasets},
  author={Ranario, Earl and Sridhar, Bharath and Smith, Jared and Chandarana, Urmil and Lundqvist, Lars and Earles, J. Mason},
  year={2026},
  howpublished={Manuscript},
  url={https://github.com/Project-AgML/agml-bench}
}
```

Code, prompts and results: [Project-AgML/agml-bench](https://github.com/Project-AgML/agml-bench). Datasets: [Project-AgML/AgML](https://github.com/Project-AgML/AgML).
