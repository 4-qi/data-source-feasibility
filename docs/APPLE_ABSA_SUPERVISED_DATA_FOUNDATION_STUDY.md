# Supervised ABSA: Training Data Feasibility and Recommendations

## 1. Overview

Following the completion of the initial Category-Level ABSA V1, the next objective was to investigate whether existing labeled datasets could support the development of a supervised multi-label aspect classifier.

The goal was to improve aspect identification while preserving the project's broader customer-feedback analysis framework. The existing taxonomy covers both software experiences and other aspects of customer interactions, including pricing, product quality, customer support, fulfillment, personnel service, and privacy.

We examined several publicly available datasets covering app reviews, e-commerce, and retail experiences. Their annotations provide useful signals, but none currently offers sufficiently reliable and authorized training data across the project's 12 categories.

The most promising source for broader customer-feedback coverage is the Trustpilot E-commerce ABSA dataset. However, its annotation completeness, release discrepancies, and data-use conditions remain unresolved. We also investigated whether Positive-Unlabeled (PU) learning could make better use of its existing annotations.

**The current recommendation is to defer supervised training.** PU learning remains a possible future approach, while a local LLM teacher–student pipeline is a potential alternative if suitable in-domain data can be used with appropriate authorization.

The existing [Category-Level ABSA V1](APPLE_ABSA_BASELINE_FINAL_REPORT.md) and [Gold v1](APPLE_ABSA_GOLD_DATASET_REPORT.md) remain unchanged.

## 2. Existing Dataset Assessment

We investigated datasets from several domains to determine whether their annotations could support the project's existing aspect categories.

| Dataset | Domain and annotation structure | Main findings |
| -------------------------- | ------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| [AWARE](https://zenodo.org/records/5528481) | Apple app reviews; sentence-level aspect and sentiment annotations | Relevant to software functionality, usability, reliability, performance, and pricing, but its taxonomy varies across application domains. |
| [Multi-Domain UX](https://zenodo.org/records/22370774) | Google Play reviews; seven review-level UX labels | Provides multi-label software-feedback annotations, but does not cover broader product and service experiences. Sentiment is assigned at the review level rather than separately for each aspect. |
| [Trustpilot E-commerce ABSA](https://api.figshare.com/v2/articles/24980994/versions/1) | E-commerce reviews; 14 review-level aspects with polarity | Offers useful annotations for pricing, item quality, customer service, and transaction fulfillment. It is the strongest source for broader customer-feedback supervision, subject to further validation. |
| [ABSA Retail Corpus](https://aclanthology.org/2025.icnlsp-1.19.pdf) | Physical retail reviews; aspect and sentiment annotations | Provides some evidence about product quality, pricing, and personnel service, but its English-language labels and service categories require careful filtering. |
| [REV4RE](https://github.com/waadalhoshan/Req-from-AppReview/tree/main/dataset), [SemEval](https://aclanthology.org/S16-1002/) and [SCARE](https://aclanthology.org/L16-1178/) | Requirements-related feedback and domain-specific ABSA datasets | Useful for specific classification tasks and annotation design, but not directly compatible with the complete project taxonomy. |

Two important distinctions emerged from this investigation.

First, datasets that share similar category names do not necessarily use the same annotation definitions. For example, a general service label may include both employee behavior and after-sales problem resolution, while our taxonomy treats personnel service and customer support as separate aspects.

Second, annotation granularity matters. A sentence-level aspect annotation cannot automatically be treated as an exhaustive review-level classification. Similarly, an overall review sentiment label cannot replace aspect-level sentiment annotations.

For these reasons, directly combining the datasets would introduce substantial label inconsistency.

## 3. Compatibility with the Existing Taxonomy

The project uses a [frozen 12-category taxonomy](APPLE_ABSA_ANNOTATION_GUIDELINES.md):

- Functionality
- Usability
- Reliability
- Performance
- Pricing
- Customer Support
- Quality
- Fulfillment
- Personnel Service
- Privacy
- Other
- Unclear

The external datasets provide useful coverage of some categories, but the level of compatibility varies.

AWARE and the UX corpus offer the strongest software-related signals. They contain annotations associated with interaction difficulty, software failures, performance, and requested improvements.

Trustpilot provides more relevant coverage of commercial experiences. Explicit price evaluations, item defects, customer assistance, and delivery or refund execution can potentially support several of our existing categories.

The Retail Corpus provides additional examples of employee conduct and in-person service. However, its general service label also includes assistance and return-related problems, so it cannot be transferred directly into either Customer Support or Personnel Service.

Several distinctions must be preserved:

- Shipping charges are primarily a pricing issue, while delayed or failed delivery is a fulfillment issue.
- Customer assistance and problem resolution are different from an employee's conduct during a service interaction.
- Software delays belong to performance, while crashes and incorrect application states are reliability issues.
- Security is not automatically equivalent to privacy.
- Generic or residual source labels cannot automatically become Other or Unclear.

The practical implication is that external annotations can support selected categories, but only where the original text and annotation definition provide sufficient evidence.

A full 12-category supervised classifier would require substantially broader and more consistent supervision than the currently available datasets provide.

## 4. Trustpilot E-commerce Data Assessment

Trustpilot is currently the most promising source for improving supervision of pricing, product quality, customer support, and fulfillment.

The released dataset contains 3,500 distinct release IDs. Of these, 2,782 have at least one populated aspect field, while 718 have all 14 aspect fields blank.

Removing the 718 blank records reproduces the [paper's reported total](https://link.springer.com/article/10.1007/s10660-025-09948-4) of 2,782 retained reviews. However, this does not establish that the remaining records are exactly the same records used in the published analysis.

There is also a discrepancy between the published paper and the released CSV:

| Aspect sentiment | Released CSV | Published paper |
| ---------------- | ------------ | --------------- |
| Positive | 3,806 | 3,850 |
| Negative | 2,466 | 2,387 |
| Total | 6,272 | 6,237 |

The reason for these differences could not be established from the available release.

### Annotation coverage

A focused manual inspection examined records associated with four potentially transferable project categories.

| Project category | Release IDs with relevant source labels | Confirmed presence in inspected examples |
| ---------------- | --------------------------------------- | ---------------------------------------- |
| Pricing | 465 | 7/7 |
| Quality | 745 | 2/6 |
| Customer Support | 649 | 7/9 |
| Fulfillment | 1,817 | 16/19 |

The fulfillment count is the union of five source columns. These inspection results demonstrate that relevant examples exist, but they are not estimates of full-dataset annotation precision or total usable training volume.

The categories also require different levels of filtering. For example, the Shipping label combines delivery execution, tracking information, and shipping costs. Refund and Return annotations may describe processing delays, policy conditions, or support interactions rather than the execution of a transaction itself.

Consequently, the source categories cannot be mapped automatically without examining their definitions and textual evidence.

### Why the existing labels are insufficient for ordinary supervised training

A populated aspect field records both an observed aspect and its sentiment. A blank field does not tell us whether the aspect is absent.

For example, a value of `0.0` represents negative sentiment toward an existing aspect. It does not mean that the aspect is absent from the review.

Likewise, an empty aspect field does not establish that the annotator explicitly checked the review and determined that the aspect was absent.

The paper describes human annotation and consensus between two authors, but the released files do not establish exhaustive annotation across all possible aspects for every review.

This means that an unannotated category cannot safely be treated as a negative training label.

The 718 records with no populated aspect fields also cannot be assumed to represent genuine zero-aspect reviews, because the release does not provide their individual exclusion reasons.

### Data usage conditions

Training permissions also remain unresolved.

The Figshare v1 record does not specify a dataset license covering the released material. The rights associated with the authors' annotations must also be distinguished from the rights associated with the underlying Trustpilot review text.

The [platform's current terms](https://legal.trustpilot.com/for-reviewers/end-user-terms-and-conditions) restrict certain forms of data mining and AI development without express permission, but they do not establish the precise rights applicable to this historical third-party dataset release.

Permission for local training, private checkpoint retention, and distribution of trained weights would need to be considered separately.

At present, there is no verified basis to use the release for the proposed training task.

## 5. Positive-Unlabeled Learning Feasibility

Because the Trustpilot dataset contains useful aspect-present annotations but lacks verified category-absence labels, we investigated whether Positive-Unlabeled (PU) learning could provide an alternative to conventional supervised classification.

PU learning uses two groups:

- **Positive (P):** examples known to contain a particular aspect.
- **Unlabeled (U):** examples whose aspect presence or absence has not been established.

Unlike treating all unmarked categories as negatives in ordinary supervised training, PU learning leaves their status unknown. The initial Trustpilot population is restricted to the 2,782 records with at least one observed aspect; the 718 all-blank records are outside that population.

This makes it potentially relevant to the current dataset. However, its effectiveness depends on how positive examples were originally selected.

### The annotation selection problem

Some PU methods assume that, within the defined population, every true positive for a category has the same probability of being labeled. This is known as Selected Completely At Random (SCAR).

For Trustpilot, this assumption is difficult to justify. Explicit and prominent complaints may be more likely to receive an aspect annotation than subtle or secondary feedback. The likelihood of annotation may also vary with review length, language, shop, and the number of aspects expressed.

Selected At Random (SAR), where annotation probability depends on observable characteristics, is therefore a more plausible hypothesis. However, the available data do not establish a reliable selection mechanism.

We also cannot determine the true prevalence of each project category or the probability that an actual positive example was annotated.

These quantities are important because the observed number of positive annotations is not necessarily the same as the true number of positive reviews.

### Comparison of PU approaches

We considered three established approaches:

| Method | Main requirement | Current limitation |
| ---------- | ------------------------------------------------------------------------------------------------------ | --------------------------------------------------------------------------------------------------- |
| [Elkan–Noto](https://cseweb.ucsd.edu/~elkan/posonly.pdf) | A defensible constant positive-label selection probability | The SCAR assumption is not supported by the current annotation evidence. |
| [nnPU](https://papers.neurips.cc/paper_files/paper/2017/file/7cce53cf90577442771720a370c3c723-Paper.pdf) | Representative positive examples, a sample from the target population, and a defensible category prior | Neither representative positives nor the required category prior has been established. |
| [SAR-PU](https://proceedings.mlr.press/v94/bekker18a.html) | An identifiable and validated instance-dependent annotation mechanism | The available metadata do not establish the selection probabilities needed for reliable correction. |

PU learning could potentially reduce the need for individually annotated negative examples. However, it does not eliminate the need for defensible assumptions about the data-generating and annotation processes.

It also cannot resolve unclear usage permissions, incorrect category mappings, or the lack of a representative zero-aspect population.

**Final assessment: Decision B — PU learning is potentially viable, but the current Trustpilot data do not provide sufficient evidence for training.**

Pricing is the most promising category for a future investigation because all seven inspected Pricing examples were consistent with the project definition. Nevertheless, this small inspection cannot establish the mapping accuracy or representativeness of the full dataset.

A future PU experiment would first require appropriate data-use permissions, the original annotation rules, an independently supported class-prior estimate, and validation of the positive-label selection mechanism.

## 6. Alternative Supervision Approaches

Although conventional supervised training is currently blocked, several alternatives remain worth considering.

### Cross-domain human-labeled data

E-commerce and retail datasets may provide complementary aspect annotations. However, their labels should only be combined when the original definitions and annotation evidence support the same project category.

The current evidence does not justify merging the Trustpilot and Retail datasets into one training corpus.

### Direct local LLM inference

A locally deployed instruction-tuned model could receive a review and the frozen project guidelines, then produce multiple aspect and sentiment decisions with supporting evidence.

This would preserve the broader ABSA objective without requiring a fully compatible external training corpus.

However, direct LLM inference is not supervised classifier training. Its accuracy, consistency, evidence grounding, and computational cost would need to be evaluated against the unchanged V1.

### Teacher–student weak supervision

A more promising longer-term alternative is to use a local LLM as a teacher to generate project-compatible annotations, then train a smaller multi-label classifier as the student.

This could reduce dependence on external datasets with incompatible taxonomies and preserve the original 12-category framework.

Before generating training labels at scale, the teacher would need to be evaluated against permitted human-reviewed references. Its omissions, incorrect categories, sentiment errors, and zero-aspect predictions must be examined separately.

The resulting machine-generated annotations would be weak supervision, not Gold labels. The student would also need independent evaluation against human judgments.

This approach is contingent on confirmation that the underlying Apple review data may be used for the intended labeling and training purposes.

### Synthetic data

Fully synthetic reviews may help supplement rare categories and difficult annotation boundaries. However, synthetic examples cannot replace evaluation on genuine customer feedback, and their effectiveness would need to be demonstrated on an independent real-review dataset.

For now, synthetic data should remain a supplementary option rather than the primary source of training supervision.

## 7. Independent Evaluation Strategy

Any future supervised model must be evaluated on a genuinely independent set of Apple App Store reviews.

The existing Gold v1 contains 80 reviews annotated by a single reviewer. The Gold v1 development partition has already informed model selection and calibration. It therefore remains an internal reference dataset rather than an independent benchmark.

A future evaluation set should:

1. Use new reviews from applications excluded from supervised training and development wherever feasible.
2. Check review identities, versions, and exact or near-duplicate text before allocating the evaluation set.
3. Apply the frozen project annotation guidelines.
4. Include naturally occurring zero-aspect and multi-aspect reviews.
5. Use at least two independent reviewers who are blind to star ratings, source labels, and model predictions.
6. Report inter-annotator agreement before adjudication.
7. Freeze evaluation references before model selection.

The new model should be compared with the unchanged Category-Level ABSA V1 on the same reviews and under the same category definitions.

Compare aspect detection separately. For a full ABSA evaluation, measure aspect-level sentiment and end-to-end performance separately under the same protocol.

## 8. Final Recommendation

The current investigation does not establish a sufficiently reliable or authorized training corpus for supervised multi-label classification.

The immediate recommendation is therefore to:

- Retain Category-Level ABSA V1 as the existing research baseline.
- Preserve Gold v1 and the frozen 12-category taxonomy.
- Defer supervised training on the current Trustpilot release.
- Avoid expanding the manual annotation dataset at this stage.
- Retain PU learning as a potential future method, conditional on resolving its data and statistical assumptions.
- Consider local LLM teacher–student weak supervision as the main alternative for preserving the original ABSA objective.

The Trustpilot dataset should only be reconsidered when the applicable data-use permissions, annotation rules, positive-label selection mechanism, and category-prior requirements can be established.

If those conditions cannot be resolved, the project should not force the dataset into a supervised training pipeline.

**The purpose of this investigation was to establish whether a reliable training foundation exists, not to guarantee that model training can begin. The current findings provide a clear basis for retaining the existing prototype and choosing a more defensible direction for future development.**
