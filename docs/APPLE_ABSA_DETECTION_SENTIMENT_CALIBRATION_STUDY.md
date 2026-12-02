# Apple ABSA Detection and Sentiment Calibration

## Decision and Scope

Retain the original DeBERTa aspect hypotheses and 0.35 shared threshold.
For the next **internal development configuration**, retain the category
sentiment wording, use 0.95, and suppress neutral when a positive or
negative signal also passes. Joint pair F1 rose from 41.5% to 45.9%
out of fold, entirely through fewer false positives. Detection did not
improve, and the variant did not recover any true neutral labels.

The [original V1 results](APPLE_ABSA_CATEGORY_LEVEL_RESULTS.md) remain
unchanged. This study uses only 61 English development reviews, 62
review/category instances and 65 category-sentiment pairs. No locked
review or prediction was decoded, examined or scored. The frozen split
and Gold remain unchanged. This is a five-fold internal diagnostic on
previously studied reviews, not an independent test or production claim.

## Baseline Audit

Both lexical and DeBERTa metrics were recomputed from the private
version-bound predictions after verifying their file hashes. DeBERTa
reference metrics also reproduced with the fixed model. The detector
missed 34 categories and emitted 20 extras. Missing categories explain
35 of the 37 joint missed pairs. Functionality, personnel service and
fulfillment accounted for 9, 6 and 5 category misses; quality (6) and
functionality (5) led the extra categories.

The offline diagnostic used the old cue lexicon and existing Gold spans
only after predictions. Polarity cues occurred in Gold evidence for
5/9 functionality, 1/6 personnel service and 1/5 fulfillment misses.
No matched evidence in these three groups contained the existing
request regex. This provides a limited proxy for indirect phrasing:
absence of the narrow regex does not prove an implicit aspect, and
its presence is not necessary to detect a request. The model also
missed aspects with explicit cue words, so indirect wording is not
a sufficient explanation. Full-review context dilution was not
isolated experimentally.

Same-review miss/extra signals point to possible taxonomy boundaries:
usability missed with functionality extra three times, functionality
missed with usability extra twice, and personnel service missed with
quality extra twice. These are co-occurrences, not validated
substitutions. The clear measurable errors here are missing or extra
labels **against the frozen reference**, not independently adjudicated
semantic mistakes. Scope disagreements remain plausible; e.g. a
synthetic report about the cleanliness of a ride is personnel service,
whereas poor workmanship of a purchased item is product quality.
Whether any individual case is an annotation disagreement or a
boundary ambiguity remains unresolved without independent review.

All nine extra Oracle neutral labels co-occurred with predicted positive
or negative in the same category; eight of those reviews contained a
polarity cue and none matched the request regex. This is consistent
with multi-label overfiring, not evidence that the system necessarily
misread requests or that every factual clause belongs to the same
opinion. Baseline Oracle emitted positive on three negative-only
instances and negative on three positive-only instances. The selected
head reduced those to two each. Multi-label Oracle outputs fell from
14 to six, without automatically translating opposition into mixed.

## Fixed Methods and Selection

The checked [study runner](../src/feasibility/apple_ingestion/absa_calibration_study.py)
uses the same local DeBERTa, tokenizer, inference runtime and frozen
Gold projection. Every NLI input is original title/body and a
category-specific hypothesis, without Gold labels, target names,
evidence, rationales or star ratings. Oracle evaluation indexes scores
by the supplied category after scoring; the joint path does not receive it.

- **A / original:** unchanged detector. **B / explicit:** expand seven
  definitions with customer-experience wording and frozen boundaries.
  **C / experience:** take the maximum entailment for separate favorable,
  adverse and factual/request statements using those descriptions.
  Requests are not equated with complaints. No per-review rules were added.
- Global detector grid: 0.25, 0.35, 0.45, 0.55 and 0.70. Reject settings
  with more than two extra FP over the training-fold reference or
  precision more than five percentage points lower. Rank the remaining
  settings by 50% micro-F1, 25% supported macro-F1, 15% exact-set
  accuracy and 10% zero-aspect F1. Restricted families that cannot
  pass the guard fall back to the original.
- Adaptive threshold exploration requires at least five positive and
  five negative training reviews for a category. It allows a single
  neighboring threshold step only for a category-F1 gain of at least
  eight points with no increase in FP. The overall detector guard
  still applies.
- Sentiment grid: 0.65, 0.80, 0.90 and 0.95. Compare the original head,
  original wording with the conflict guard, and a more specific
  factual-versus-unevaluated-request split with the same guard. A
  standalone supported neutral prediction is always allowed.
  Preserve independent positive and negative decisions; no mixed
  detector is implemented. Choose via 50% joint micro-F1, 35% Oracle
  supported macro-F1 and 15% Oracle exact-set accuracy, with neutral
  FP and abstentions as secondary tie breakers.

Folds hash stable review identities with seed
`apple-absa-calibration-fivefold/v1`, then rotate assignment within
sorted application blocks. Labels do not determine folds, and all
entries from a review stay together. Fit on four folds and score the
fifth; pool out-of-fold predictions by review. Require promotion to
gain at least two joint F1 points, improve at least three folds,
reduce neutral FP, add at most two category FP and lose at most three
points each of aspect precision and zero-aspect F1. Adaptive thresholds
must further beat shared thresholds by two joint F1 points.

## Full-Development Threshold Diagnostics

These tables are sensitivity analyses, not validation scores. The
private metrics artifact stores complete per-category TP/FP/FN and
support per grid point, as well as all per-fold metrics. PRF columns
show percentages, and NA denotes an undefined ratio.

| Detector | Threshold | Micro PRF | Macro-F1 | Exact sets % | Zero-aspect P/R | FP / FN |
| --- | ---: | --- | ---: | ---: | --- | ---: |
| Original | 0.25 | 51.8/46.8/49.2 | 55.9 | 41.0 | 40.0/83.3 | 27/33 |
| Original | 0.35 | 58.3/45.2/50.9 | 57.4 | 44.3 | 40.7/91.7 | 20/34 |
| Original | 0.45 | 58.7/43.5/50.0 | 57.1 | 42.6 | 39.3/91.7 | 19/35 |
| Original | 0.55 | 58.1/40.3/47.6 | 52.9 | 42.6 | 36.7/91.7 | 18/37 |
| Original | 0.70 | 59.0/37.1/45.5 | 50.4 | 39.3 | 33.3/91.7 | 16/39 |
| Explicit | 0.25 | 24.1/77.4/36.8 | 42.7 | 8.2 | 0.0/0.0 | 151/14 |
| Explicit | 0.35 | 24.9/77.4/37.6 | 43.7 | 9.8 | 33.3/8.3 | 145/14 |
| Explicit | 0.45 | 24.4/71.0/36.4 | 42.1 | 11.5 | 33.3/8.3 | 136/18 |
| Explicit | 0.55 | 25.6/69.4/37.4 | 43.2 | 13.1 | 50.0/16.7 | 125/19 |
| Explicit | 0.70 | 26.4/67.7/38.0 | 43.5 | 14.8 | 40.0/16.7 | 117/20 |
| Experience | 0.25 | 16.2/93.5/27.6 | 33.6 | 0.0 | NA/0.0 | 300/4 |
| Experience | 0.35 | 16.9/93.5/28.6 | 34.4 | 0.0 | 0.0/0.0 | 285/4 |
| Experience | 0.45 | 17.8/93.5/30.0 | 36.1 | 0.0 | 0.0/0.0 | 267/4 |
| Experience | 0.55 | 18.1/91.9/30.2 | 36.4 | 0.0 | 0.0/0.0 | 258/5 |
| Experience | 0.70 | 19.3/90.3/31.8 | 37.2 | 0.0 | 0.0/0.0 | 234/6 |

Expanded formulations were too permissive at every tested threshold,
particularly with a max over distinct statements. That demonstrates a
precision failure of these hypotheses, not that original misses are
necessarily caused by narrow descriptions. Reducing the original
threshold to 0.25 retrieved one extra true category at the cost of
seven additional false categories.

| Sentiment head | Threshold | Macro-F1 | Exact % | Abstain % | Positive / Negative F1 | Neutral PRF | Neutral FP |
| --- | ---: | ---: | ---: | ---: | --- | --- | ---: |
| Original | 0.65 | 58.1 | 48.4 | 4.8 | 86.1/88.1 | 0/0/0 | 19 |
| Original | 0.80 | 58.1 | 59.7 | 6.5 | 86.1/88.1 | 0/0/0 | 11 |
| Original | 0.90 | 58.6 | 62.9 | 9.7 | 89.6/86.2 | 0/0/0 | 9 |
| Original | 0.95 | 58.3 | 66.1 | 16.1 | 87.5/87.3 | 0/0/0 | 6 |
| Guarded | 0.65 | 58.1 | 71.0 | 4.8 | 86.1/88.1 | NA/0/0 | 0 |
| Guarded | 0.80 | 58.1 | 71.0 | 6.5 | 86.1/88.1 | NA/0/0 | 0 |
| Guarded | 0.90 | 58.6 | 74.2 | 9.7 | 89.6/86.2 | NA/0/0 | 0 |
| Guarded | 0.95 | 58.3 | 72.6 | 16.1 | 87.5/87.3 | NA/0/0 | 0 |
| Specific | 0.65 | 51.5 | 56.5 | 24.2 | 77.2/77.2 | NA/0/0 | 0 |
| Specific | 0.80 | 51.2 | 58.1 | 24.2 | 76.4/77.2 | NA/0/0 | 0 |
| Specific | 0.90 | 47.8 | 51.6 | 32.3 | 71.7/71.7 | NA/0/0 | 0 |
| Specific | 0.95 | 38.7 | 38.7 | 46.8 | 52.2/64.0 | NA/0/0 | 0 |

## Five-Fold Comparison

| Strategy | A micro / macro F1 | A exact | B macro-F1 | C micro PRF | C exact |
| --- | --- | ---: | ---: | --- | ---: |
| Lexical reference | 23.7 / 28.6 | 16/61 | 7.2% | 100.0/6.2/11.6 | 13/61 |
| Original DeBERTa | 50.9 / 57.4 | 27/61 | 58.6% | 40.0/43.1/41.5 | 21/61 |
| Explicit family with guarded fallback | 50.9 / 57.4 | 27/61 | 58.3% | 49.1/43.1/45.9 | 24/61 |
| Experience family with guarded fallback | 50.9 / 57.4 | 27/61 | 58.3% | 49.1/43.1/45.9 | 24/61 |
| Sentiment-only calibration | 50.9 / 57.4 | 27/61 | 58.3% | 49.1/43.1/45.9 | 24/61 |
| Global detector/head selection | 50.9 / 57.4 | 27/61 | 58.3% | 49.1/43.1/45.9 | 24/61 |
| Adaptive detector/head selection | 50.9 / 57.4 | 27/61 | 58.3% | 49.1/43.1/45.9 | 24/61 |

The restricted detector families fell back in all five folds. Adaptive
selection tried a lower usability threshold in four folds but changed
no out-of-fold category decisions and did not qualify for promotion.
The tied study winner is labeled `explicit` by the fixed family order,
but its actual fitted detector is original at 0.35 with no overrides;
its predictions and settings are identical to sentiment-only
calibration for this run. No expanded hypotheses were promoted.

| Fold | Reviews | Gold categories | Gold B positive / negative / neutral | Zero-aspect support | A F1 unchanged | B macro-F1 original / calibrated | C F1 original / calibrated |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- |
| 1 | 13 | 15 | 7/9/0 | 3 | 78.6% | 93.2/93.2 | 68.8/75.9 |
| 2 | 12 | 10 | 4/5/2 | 4 | 22.2% | 50.9/43.3 | 8.3/9.5 |
| 3 | 12 | 11 | 10/1/0 | 2 | 44.4% | 97.4/97.4 | 42.1/44.4 |
| 4 | 12 | 11 | 4/5/2 | 3 | 37.5% | 61.1/63.6 | 33.3/35.3 |
| 5 | 12 | 15 | 8/8/0 | 0 | 53.3% | 84.9/83.8 | 42.9/48.6 |

The direction of joint improvement is consistent, not the absolute
performance. Neutral appears in only two folds; the fifth fold has no
Gold zero-aspect reviews. Fold B macro scores have different support
and are not averaged to produce the pooled B score.

| Category | Support | Selected TP / FP / FN (unchanged from original) |
| --- | ---: | ---: |
| functionality | 11 | 2/5/9 |
| usability | 8 | 4/2/4 |
| reliability | 6 | 3/1/3 |
| performance | 2 | 2/1/0 |
| pricing | 4 | 1/0/3 |
| customer_support | 3 | 2/1/1 |
| quality | 12 | 9/6/3 |
| fulfillment | 7 | 2/0/5 |
| personnel_service | 8 | 2/1/6 |
| privacy | 1 | 1/0/0 |
| other | 0 | 0/1/0 |
| unclear | 0 | 0/2/0 |

Zero-aspect P/R stays 40.7%/91.7%, at 11 TP, 16 FP and one FN.
Oracle exact sets rise from 39/62 to 45/62; abstentions rise from
6/62 to 10/62. Positive PRF changes from 88.2/90.9/89.6 to
90.3/84.8/87.5; negative PRF from 83.3/89.3/86.2 to 88.9/85.7/87.3.
Neutral recall stays 0/4, with undefined precision after the guard.
Mixed and unclear lack reference support. Singleton Oracle exact sets
rise from 39/59 to 44/59; multi-sentiment exact sets from 0/3 to 1/3.

The joint counts move from 28/42/37 to 28/29/37 (TP/FP/FN):
extra pairs on extra categories fall from 28 to 24, and extra sentiments
on detected Gold categories fall from 14 to five. Missed category pairs
remain 35; missed sentiments on detected Gold categories remain two.
Neither head abstained on a detected category in the joint path.
On the 11 multi-category reviews, pair F1 rises from 43.1% to 48.9%,
with one exact set instead of none. Retaining the detector leaves its
three priority recall deficits and two priority FP counts unresolved.

## Frozen Configuration and Reproduction

The all-development refit yields the same active settings as every
winning fold. Two local inference passes reproduced rounded scores and
final predictions. Each scored 10,248 distinct pairs in 18.42 s and
17.29 s on the pinned V1 RTX 5070 Ti/CUDA runtime, excluding load and
threshold fitting. The private manifest binds model/tokenizer revision
`613e8c52c33e2bc0677ada4ad760f693e5e0f581`, model hashes, platform,
dependencies, code, frozen inputs, fold seed and configuration.

| Artifact | SHA-256 |
| --- | --- |
| Gold annotations | `4f8f49f121ac01d4ec6e4884cc39597117ee4f0081334f5c56de1ff6e3c1b841` |
| Development split | `8ee5778efdd14ad11ff8e08b62b471567f68c4d6bd476a82776f7bebf78688be` |
| Study manifest | `fc0cf57f1c14672f1415972abdd592c1e49056d658ec797fe0c4819695a8bd10` |
| Metrics and grid | `b546d4bc32895319fea0c8ec8bfd4f4f7f9f4b532e46565637f0bf5b779d36e4` |
| Private fold and final predictions | `cf613fd93d3c319bad0b9dd6ba099cdbd12d1485bfff42339baf398219957a59` |

```sh
PYTHONPATH=src python -B -m feasibility.apple_ingestion.absa_calibration_study \
  --private-root "$PRIVATE_ABSA_SAMPLE_DIR" --model-dir "$LOCAL_ABSA_MODEL_DIR"
```

Run in the pinned local environment against an authorized private
copy. The runner refuses to overwrite an earlier study. It opens no
hold-out prediction file, generates no target or evidence and contacts
no external inference endpoint.

## Recommendation

Keep the calibrated sentiment head as a development improvement, not
a validated neutral classifier. Prefer the unchanged shared-threshold
detector to more wording or threshold searches on the same 61 reviews.
The next justified experiment would compare a genuinely different
aspect detector under a predeclared precision and zero-aspect gate.
This run does not justify broad reannotation. Neutral and mixed
performance would require separately scoped support and a genuinely
independent evaluation before making broader claims.
