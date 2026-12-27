# Literature Survey: Model Extraction, Detection, and Protection

## 1. Scope

This survey covers black-box model extraction/substitute-model attacks,
query-generation strategies, confidence leakage, query-behaviour detection,
rate limiting, and ownership watermarking. It is intended as a starting point
for the Iris implementation in this repository, not as a systematic review.

## 2. Relevant papers

### [1] Tramèr et al. — prediction-API extraction

**Florian Tramèr, Fan Zhang, Ari Juels, Michael K. Reiter, and Thomas
Ristenpart. “Stealing Machine Learning Models via Prediction APIs.” USENIX
Security Symposium, 2016.**
https://www.usenix.org/system/files/conference/usenixsecurity16/sec16_paper_tramer.pdf

The paper shows that an adversary with black-box API access can duplicate the
functionality of a model without its training data or parameters. It examines
attacks against model classes including linear models, decision trees, and
neural networks, and discusses the effect of returning confidence values. Its
important lesson for this project is that output restriction is not a complete
defense: hard-label extraction can still be useful to an attacker.

### [2] Papernot et al. — substitute models and synthetic queries

**Nicolas Papernot, Patrick McDaniel, Ian Goodfellow, Somesh Jha, Z. Berkay
Celik, and Ananthram Swami. “Practical Black-Box Attacks against Machine
Learning.” IEEE Symposium on Security and Privacy, 2017 (arXiv version 2016).**
https://arxiv.org/abs/1602.02697

This work trains a local substitute model using inputs chosen by the adversary
and labels returned by a remote target. It connects model extraction with the
transfer of adversarial examples. The Iris client in this repository uses the
same basic substitute-model idea, but with a tabular Random Forest and a local
authorized API.

### [3] Juuti et al. — PRADA query-distribution detection

**Mika Juuti, Sebastian Szyller, Samuel Marchal, and N. Asokan. “PRADA:
Protecting against DNN Model Stealing Attacks.” IEEE European Symposium on
Security and Privacy, 2019.**
https://arxiv.org/abs/1805.02628
DOI: https://doi.org/10.1109/EuroSP.2019.00044

PRADA proposes detecting extraction by analysing distributions of consecutive
API queries and raising an alarm when they depart from benign behaviour. It is
a key reference for query-behaviour analysis. The repository's monitor is a
simpler, explainable heuristic implementation; it does not claim to reproduce
PRADA's complete detector or its evaluation.

### [4] Orekondy et al. — Knockoff Nets

**Tribhuvanesh Orekondy, Bernt Schiele, and Mario Fritz. “Knockoff Nets:
Stealing functionality of black-box models.” IEEE/CVF Conference on Computer
Vision and Pattern Recognition, 2019.**
DOI: https://doi.org/10.1109/CVPR.2019.00509

Knockoff Nets uses an iterative extraction strategy and can use public or
natural samples together with model outputs. It is relevant to the research
question of how query selection and auxiliary data affect the quality and query
cost of a substitute model.

### [5] Kariyappa et al. — MAZE data-free extraction

**Sanjay Kariyappa, Atul Prakash, and Moinuddin K. Qureshi. “MAZE: Data-Free
Model Stealing Attack Using Zeroth-Order Gradient Estimation.” IEEE/CVF CVPR,
2021.**
https://openaccess.thecvf.com/content/CVPR2021/html/Kariyappa_MAZE_Data-Free_Model_Stealing_Attack_Using_Zeroth-Order_Gradient_Estimation_CVPR_2021_paper.html

MAZE demonstrates that keeping the target training dataset private is not by
itself sufficient protection: synthetic data and gradient-estimation ideas can
support high-quality clones. This motivates studying adaptive query generation
rather than assuming that random queries are the only attack.

### [6] Li et al. — blind watermarking for ownership

**Zheng Li, Chengyu Hu, Yang Zhang, and Shanqing Guo. “How to Prove Your Model
Belongs to You: A Blind-Watermark based Framework to Protect Intellectual
Property of DNN.” arXiv, 2019.**
https://arxiv.org/abs/1903.01743

This line of work embeds ownership evidence in a model so that a recipient can
be asked to prove possession. It is relevant to fingerprinting/watermarking,
but ownership evidence is different from preventing API queries or guaranteeing
that a surrogate cannot be trained.

### [7] Shafieinejad et al. — watermark robustness

**Masoumeh Shafieinejad, Jiaqi Wang, Nils Lukas, Xinda Li, and Florian
Kerschbaum. “On the Robustness of the Backdoor-based Watermarking in Deep
Neural Networks.” arXiv, 2019.**
https://arxiv.org/abs/1906.07745

The paper studies attacks that remove or detect backdoor-based watermarks,
including black-box settings. It supports the research caution that a
watermark should be evaluated for robustness rather than treated as an
unconditional protection mechanism.

## 3. Comparison of extraction techniques

| Technique | Information used by attacker | Main advantage | Main limitation |
|---|---|---|---|
| Random synthetic queries + substitute model | Hard labels or probabilities from chosen inputs | Simple to implement and understand | May need many queries to cover the input space |
| Confidence/probability exploitation | Full class-probability vector | More training signal per query; can support distillation-like learning | Requires the API to expose probabilities; rounding or restriction reduces information |
| Adaptive/active query generation | Outputs plus a current surrogate's uncertainty | Concentrates queries near useful regions or decision boundaries | Requires repeated surrogate training and careful budget control |
| Public/natural auxiliary data | Outputs plus samples from another distribution | Can reduce reliance on purely synthetic coverage | Auxiliary distribution may not match the target |
| Data-free/generative strategies | Synthetic samples and output feedback | Can avoid access to the target training set | Often assumes model classes, gradients, or generative machinery not available here |

The implemented client compares the first two output regimes while using a
combined random + adaptive strategy. The final surrogate is always trained from
captured pairs, never from the original Iris training labels.

## 4. Comparison of defense mechanisms

| Defense | What it does | Why it is not sufficient alone |
|---|---|---|
| Return labels only | Removes probability/confidence leakage | Hard-label substitute learning remains possible with enough queries |
| Rate limiting | Restricts queries per identity or time window | Adds delay/cost rather than guaranteeing prevention; distributed accounts and patient attackers can evade it |
| Query-behaviour detection | Looks for unusual volume, rate, coverage, density, or consecutive-query patterns | Requires benign baselines and tuning; distributed or adaptive attackers can imitate normal traffic |
| Output sanitization/noise | Perturbs or restricts outputs | Can reduce attack information but may harm legitimate users and still leak useful signal |
| Watermarking/fingerprinting | Provides ownership evidence or a model-specific signature | Does not stop extraction by itself; watermarks can be removed or lose effectiveness after transformation |
| Ensemble/diverse models or misinformation | Changes outputs on suspected suspicious inputs | Depends on reliable suspicion detection and can affect normal service behaviour |

## 5. Limitations of the defense in this repository

The implemented monitor is intentionally small and explainable. Its main
limitations are:

1. **Threshold dependence:** fixed volume and coverage thresholds can produce
   false positives for legitimate burst traffic and false negatives for slow
   attackers.
2. **Distribution shift:** random synthetic queries and real user queries may
   occupy very different parts of the input space.
3. **Distributed extraction:** per-client limits do not automatically aggregate
   identities, IP addresses, or accounts controlled by one attacker.
4. **Adaptive evasion:** an attacker can observe detection behaviour and alter
   its query distribution.
5. **Raw-log privacy:** retaining every raw input may itself create a privacy
   concern; a production system should consider minimization or anonymization.
6. **No prevention guarantee:** detection and rate limiting reduce risk but do
   not prove that a model cannot be extracted.

These limitations are appropriate material for the project's “limitations in
existing defence mechanisms” section.

## 6. Proposed research questions and gaps

- **Distributed query budgets:** how do per-client and network-level controls
  affect extraction when an attacker spreads queries over accounts and time?
- **Adaptive defenders:** can a detector update its benign query model without
  leaking the owner's training distribution?
- **Privacy-preserving detection:** can query profiles be computed without
  retaining raw feature vectors?
- **Watermark survival:** does ownership evidence survive surrogate training,
  distillation, or other model transformations?
- **Tabular models:** how do the findings transfer from DNN-focused papers to
  small Random Forest classifiers such as the Iris teacher?
- **False positives and utility:** what legitimate query patterns must a
  protection framework tolerate without degrading service?
- **Probability calibration:** when does returning probabilities materially
  improve extraction, and when does label-only access remain nearly as useful?

A preliminary evaluation could vary query budget, output mode, query strategy,
rate limit, and attacker distribution while measuring both fidelity and
defense false-positive/false-negative rates.

## 7. Relationship to this implementation

The repository operationalizes a minimal version of the threat model: a private
Iris teacher, a local black-box API, a substitute Random Forest, and a simple
query monitor. It does not implement a full PRADA detector, KnockoffNet,
MAZE, or a production watermarking scheme. Those are identified as future
research work rather than being presented as completed components.
