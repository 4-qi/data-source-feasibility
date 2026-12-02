# Apple ABSA Baseline: Final Research Report

## Executive Summary

Category-Level V1 identifies the product or service aspects discussed in an Apple
App Store review and classifies sentiment separately for each detected aspect.
It uses a local, zero-shot DeBERTa v3 model and retains a deterministic lexical
reference. V1 does not require the model to extract or name the exact target.
This choice separates category and sentiment performance from a target-matching
problem that the earlier studies did not resolve.

On 61 English development reviews, the selected prototype reached 50.9%
aspect micro-F1, 58.3% Oracle category-sentiment macro-F1 and 45.9% joint
category-sentiment micro-F1. Sentiment calibration reduced false positives,
but missed aspects remain the main source of joint errors. Sentence, clause
and hybrid detectors did not qualify to replace whole-review scoring. These
are internal research results, not a production or external benchmark claim.

## Dataset and Annotation

[Gold v1](APPLE_ABSA_GOLD_DATASET_REPORT.md) contains 80 reviews drawn by
deterministic SHA-256 ranking, ten per application across eight applications.
The rating-blind human workflow yielded 64 aspect-bearing reviews, 97
target-level aspect entries and 100 original-text evidence spans. Nineteen
flagged reviews went through human-directed adjudication; the 61 unflagged
annotations stayed unchanged. The frozen versions are `apple-absa-gold/v1`,
`apple-absa-guidelines/v1` and `apple-absa-annotation/v1`. Exact review/version
references and original Unicode code-point spans are retained in the private
data. The single-reviewer process does not establish inter-reviewer agreement.

The original 64/16 split was preserved. Three non-English development
reviews are out of scope, leaving 61 English reviews, including 12 zero-aspect
and 11 multi-category reviews. Collapsing exact duplicates during projection
yields 62 distinct review/category instances and 65 distinct
review/category/sentiment pairs (33 positive, 28 negative, four neutral).
These instances and pairs are not independent reviews.

## Selected V1 Configuration

| Component | Configuration |
| --- | --- |
| Model | Local `MoritzLaurer/deberta-v3-base-zeroshot-v1.1-all-33`, model/tokenizer revision `613e8c52c33e2bc0677ada4ad760f693e5e0f581` |
| Aspect detection | Original title and body as one review; original whole-review hypotheses for the frozen 12 categories; shared threshold 0.35 |
| Category sentiment | Same checkpoint and review text, conditioned on a detected or supplied category; original sentiment hypotheses; threshold 0.95 |
| Neutral decision | Suppress neutral if positive or negative also passes; permit standalone neutral |
| Abstention and multiple sentiments | Explicit classified or abstained status; positive and negative may coexist as separate decisions and do not automatically become `mixed` |
| Output | `apple-absa-category-prediction/v1`: zero or more unique categories with sentiment decisions, exact source review/version references and an inference-run reference |

No star rating, Gold target, evidence or rationale is a joint inference input.
An empty category list means zero aspects; an empty sentiment set alone does
not. Target extraction, canonical target mapping and evidence localization
are outside V1. See the [architecture](APPLE_ABSA_CATEGORY_LEVEL_ARCHITECTURE.md)
and [implementation](../src/feasibility/apple_ingestion/absa_category_v1.py).

## Internal Development Results

The [calibration study](APPLE_ABSA_DETECTION_SENTIMENT_CALIBRATION_STUDY.md)
selected settings using five review-level folds balanced by application
(13/12/12/12/12 reviews). The table reports pooled out-of-fold results.
Task A scores detected categories. Task B supplies the Gold category, but
not the target, evidence or sentiment. Task C scores jointly predicted
category-sentiment pairs.

| Metric | Lexical | Original DeBERTa | Selected DeBERTa |
| --- | ---: | ---: | ---: |
| A: Aspect micro-F1 | 23.7% | 50.9% | 50.9% |
| A: Aspect supported macro-F1 | 28.6% | 57.4% | 57.4% |
| B: Oracle category-sentiment supported macro-F1 | 7.2% | 58.6% | 58.3% |
| C: Joint category-sentiment micro-F1 | 11.6% | 41.5% | 45.9% |

Selected aspect precision/recall were 58.3%/45.2%; exact sets matched in
27/61 reviews. Zero-aspect precision/recall/F1 were 40.7%/91.7%/56.4%
(11 true positives, 16 false positives, one false negative). Selected joint
precision/recall were 49.1%/43.1%; exact pair sets matched in 24/61 reviews.
The [original V1 results](APPLE_ABSA_CATEGORY_LEVEL_RESULTS.md) are
preserved separately.

## Error Analysis

- **Missed aspects dominate.** The detector missed 34 categories and added
  20 extras. Missed categories caused 35 of 37 missed joint pairs. The
  largest recall deficits were functionality (nine misses), personnel
  service (six) and fulfillment (five). Quality (six extras) and functionality
  (five) accounted for the most extra categories. Distinguishing software
  behavior from service delivery is still important.
- **Calibration raised joint precision, not recall.** Joint false positives
  fell from 42 to 29; 28 true positives and 37 false negatives were unchanged.
  On the 11 multi-category reviews, joint F1 rose from 43.1% to 48.9%, but
  only one review had an exact pair set under the selected configuration.
- **Neutral is not validated.** Oracle neutral false positives fell from nine
  to zero, but neither configuration recovered any of the four Gold neutral
  pairs. Oracle abstentions increased from 6 to 10 of 62 instances.
  There is no mixed or unclear sentiment support in this evaluation.
- **Results vary markedly by fold.** Selected joint F1 ranged from 9.5% to
  75.9%. Low-support categories and reference ambiguity limit conclusions
  about individual labels. Error counts measure disagreement with this
  reference; they do not independently establish which interpretation is right.

## Alternatives and Earlier Target Research

The [alternative detection study](APPLE_ABSA_ALTERNATIVE_ASPECT_DETECTION_STUDY.md)
kept sentiment decisions fixed and compared the following detection methods
on the same development folds:

| Aspect scoring unit | Aspect micro-F1 | Zero-aspect F1 | Joint micro-F1 |
| --- | ---: | ---: | ---: |
| Whole review | 50.9% | 56.4% | 45.9% |
| Sentence maximum | 40.8% | 46.8% | 37.5% |
| Clause maximum | 41.6% | 46.8% | 38.2% |
| Clause consensus | 14.1% | 36.4% | 13.2% |
| Review and clause blend | 50.4% | 59.5% | 45.7% |

The blend improved zero-aspect F1, but added four aspect false positives
and did not improve joint F1; no alternative met the promotion criteria.
The [independent multi-label feasibility review](APPLE_ABSA_MULTILABEL_MODEL_FEASIBILITY.md)
found no verified, locally available head compatible with the 12-category
taxonomy. Available architectures for other label sets did not establish
that compatibility. Development support is sparse (one privacy, two
performance and no other or unclear category instances), so the study did
not train or benchmark a new detector.

The earlier [target extraction](APPLE_ABSA_TARGET_EXTRACTION_STUDY.md) and
[localization and mapping](APPLE_ABSA_TARGET_LOCALIZATION_MAPPING_STUDY.md)
studies separated source-span localization from canonical target naming.
The extraction study's raw pools matched only 3/70 Gold targets exactly.
Context ranking reached 44/70 one-to-one evidence overlaps on development;
that does not establish target equivalence, and conservative canonical
mapping abstained throughout. The [initial target-level baseline](APPLE_ABSA_BASELINE_RESULTS.md)
reported 85.7% supported-macro Oracle sentiment F1 on the 16-review locked
partition with Gold targets supplied and only positive/negative support.
That is not a category-only V1 score. No V1 locked-partition result is reported.

## Reproducibility and Next Steps

The published [methodology](APPLE_ABSA_BASELINE_METHODOLOGY.md) and study
reports record split rules, versioned settings, artifact SHA-256 digests and
local execution procedures. The original run records pin model/tokenizer
revision, dependencies and inference environment. Two historical calibration
passes reproduced rounded scores and final predictions. The
[calibration runner](../src/feasibility/apple_ingestion/absa_calibration_study.py)
and [alternative detector runner](../src/feasibility/apple_ingestion/absa_alternative_detection.py)
are public. Metric reproduction requires authorized local copies of the
frozen data, split and study artifacts, and the pinned model files. Review
text, evidence, individual labels and predictions are not published.

The release passed 31 focused synthetic tests and the 831-test repository
suite using a disposable PostgreSQL instance. The focused tests can be run
without the private data or model weights:

```sh
PYTHONPATH=src:tests python -m unittest discover -s tests -p 'test_apple_absa_*.py'
```

Keep the selected whole-review configuration as the internal reference.
Do not use its results to estimate population-level performance or continue
tuning on the same 61 reviews. A future modeling milestone should first
define a separately authorized corpus and independent evaluation protocol,
with enough examples of rare categories, neutral sentiment and software versus
service distinctions. It can then compare a separately trained multi-label head
and document the data and compute costs. Treat target localization as a
separate research question rather than a requirement for this prototype.
