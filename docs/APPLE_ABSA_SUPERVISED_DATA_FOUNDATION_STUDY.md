# Supervised ABSA Data Feasibility Study

## 1. Executive Summary

This study assessed whether existing labeled datasets could improve aspect
identification in Category-Level ABSA V1 without another large annotation
round. App-review corpora cover parts of software feedback; e-commerce and
retail corpora cover parts of service and transaction feedback. None provides
training-ready labels across the frozen 12-category taxonomy.

**Do not train on the current Trustpilot release.** It is the most promising
source for a limited set of categories, but label completeness, release
provenance and training rights remain unresolved. Positive-unlabeled (PU)
learning is worth retaining as a future option, not as a basis for training
now. Keep V1 as the reference baseline.

## 2. Existing Dataset Assessment

| Dataset | Domain and annotation structure | What the evidence supports |
| --- | --- | --- |
| [AWARE](https://zenodo.org/records/5528481) | Apple reviews for productivity, social networking and games; domain-specific sentence-level aspects and polarity. | Relevant software feedback, but sentence annotations do not establish exhaustive review-level labels. |
| [Multi-Domain UX](https://zenodo.org/records/22370774) | Google Play; seven binary review-level flags and one overall sentiment label. | A separate native software-feedback prototype, subject to rights and rule checks. It does not cover broader service and transaction aspects or supply aspect-level sentiment. |
| [Trustpilot E-commerce v1](https://api.figshare.com/v2/articles/24980994/versions/1) | Five e-commerce shops; native review-level aspects with binary polarity. The [paper](https://link.springer.com/article/10.1007/s10660-025-09948-4) describes independent labeling by two authors followed by consensus. | Strongest source for pricing, product quality, support and fulfillment; coverage, provenance and reuse conditions limit training readiness. |
| [Retail Corpus](https://aclanthology.org/2025.icnlsp-1.19.pdf) | Physical retail; review-level aspect and polarity annotations. | Some personnel-service examples. Inspected English-tagged rows included non-English text, and the service label combines staff conduct with problem resolution. |
| [REV4RE](https://github.com/waadalhoshan/Req-from-AppReview/tree/main/dataset), [SemEval](https://aclanthology.org/S16-1002/) and [SCARE](https://aclanthology.org/L16-1178/) | Requirements relevance, benchmark aspect annotations, and German app-review aspect/evaluation links, respectively. | Useful for auxiliary tasks or annotation design, not direct supervision for the project categories. |

## 3. Taxonomy Compatibility

The [frozen guidelines](APPLE_ABSA_ANNOTATION_GUIDELINES.md) classify the
experience described, not the closest source label. Transfer requires
text-supported presence; an incompatible source label stays unmapped, and
a blank is not evidence of absence.

| Project coverage | Strongest transferable evidence | Main gap or boundary |
| --- | --- | --- |
| Functionality, usability, reliability, performance | AWARE and UX: explicit capabilities, interaction effort, crashes or incorrect state, and slow response. | Requests are not always functions; delay is not malfunction, and an external service failure is not necessarily an app fault. |
| Pricing and quality | Trustpilot: explicit price or value; concrete item defects or material quality. | Shipping charges are pricing. Fashion-item quality does not establish coverage for learning or content quality. |
| Customer support, fulfillment, personnel service | Assistance or issue handling; actual delivery, refund or return execution; specific staff conduct. | Generic service labels mix these categories. Store or shipping evidence does not establish ride or booking transfer. |
| Privacy and residual categories | No dependable evidence for broad transfer. | Trust and security are not automatically privacy; residual labels are not project `other` or `unclear`. |

## 4. Trustpilot Training Data Readiness

The release contains **3,500 distinct release IDs**: **2,782** have at least
one populated aspect and **718** are blank for every aspect. Dropping the
blank rows reproduces the paper's review count, not the identities or label
values of its final set. The polarity discrepancy remains unresolved.

| Aspect-sentiment assignments | Released CSV | Paper |
| --- | ---: | ---: |
| Positive | 3,806 | 3,850 |
| Negative | 2,466 | 2,387 |
| Total | 6,272 | 6,237 |

`0.0` is negative sentiment toward a present aspect, **not category absence**.
Neither consensus nor a blank cell establishes exhaustive annotation under
our definitions. No project-category absence labels were verified.

| Project category | Release IDs with the relevant source signal | Confirmed presence / inspected signal rows |
| --- | ---: | ---: |
| Pricing | 465 | 7/7 |
| Quality | 745 | 2/6 |
| Customer support | 649 | 7/9 |
| Fulfillment | 1,817 | 16/19 |

The fulfillment pool is the union of five source columns. The last column
describes a bounded, purposive manual inspection, not full-release precision,
positive counts or training approval. Pricing is the clearest first category
to revisit, but seven examples do not establish mapping precision.

Public download does not establish permission to use either the annotations
or the underlying reviews for this internship project. Local training and
private checkpoint retention rights remain unverified. The
[platform terms](https://legal.trustpilot.com/for-reviewers/end-user-terms-and-conditions)
do not resolve rights for this deposit.

## 5. PU Learning Feasibility

**Decision B: PU learning is potentially viable, but the current Trustpilot
data do not provide sufficient evidence for training.**

For a given category, **P** is verified presence and **U** is unlabeled:
presence or absence is unknown. Neither U nor an unmapped label is a verified negative.
The 2,782 retained records are conditioned on at least one observed source
aspect. The 718 all-blank records are not verified zero-aspect reviews.

**SCAR** assumes true positives are equally likely to be labeled. That is
not defensible here as a working assumption: explicit or salient aspects may
be more likely to be annotated and mapped. **SAR**, in which selection
depends on observed features, is more plausible but has not been established.
The observed positive rate alone cannot identify both true category prevalence
and the probability that a true positive is labeled.

| Method | What must be established first |
| --- | --- |
| [Elkan-Noto](https://cseweb.ucsd.edu/~elkan/posonly.pdf) | A defensible constant selection rate and a way to calibrate it. |
| [nnPU](https://papers.neurips.cc/paper_files/paper/2017/file/7cce53cf90577442771720a370c3c723-Paper.pdf) | Representative positives, a sample from the target population and a defensible class prior. |
| [SAR-PU](https://proceedings.mlr.press/v94/bekker18a.html) | An identifiable, validated selection mechanism with adequate coverage. |

None of these methods resolves reuse rights, incorrect mappings or missing
population coverage. Evaluating against U as if it were negative would
measure agreement with the available annotations, not true accuracy.

## 6. Alternative Supervision Approaches

| Approach | Role |
| --- | --- |
| Cross-domain human labels | Validate a narrow, compatible subset rather than merging source taxonomies. |
| Direct local LLM inference | A comparison with V1 on the same independently labeled reviews, not a supervised training corpus. |
| Teacher-student weak supervision | Future fallback that can preserve the project taxonomy. Requires authorized in-domain text and independent validation of teacher outputs before generating training labels. |
| Synthetic augmentation | Supplement for rare boundaries; not a substitute for real training or evaluation evidence. |

## 7. Independent Evaluation

For a future trial, use fresh, rights-cleared Apple reviews from unseen apps.
Check source identities, linked versions and duplicate texts before splitting.
Keep evaluation separate from all project training, mapping, calibration and
model selection. Include naturally occurring zero-aspect and multi-aspect
reviews; report any targeted challenge set separately.

Two reviewers should label independently under the frozen guidelines, blind
to stars and model outputs. Report pre-adjudication agreement and adjudicate
before scoring. Compare against [unchanged Category-Level V1](APPLE_ABSA_BASELINE_FINAL_REPORT.md)
on the same reviews and permitted label scope, with per-category support,
precision, recall and F1. Keep [Gold v1](APPLE_ABSA_GOLD_DATASET_REPORT.md)
as an internal reference, not a new independent benchmark.

## 8. Final Recommendation

Defer supervised training and do not expand manual annotation now. Preserve
Category-Level V1 and Gold v1; retain teacher-student as a future alternative.
Revisit Trustpilot only after verifying rights for the exact data and intended
retention, reconciling the release and annotation rules, and defining one
eligible category and population. Validate mapping and positive-label
selection, obtain an independently supported class-prior interval, and
establish independent evaluation before fitting a PU model.
