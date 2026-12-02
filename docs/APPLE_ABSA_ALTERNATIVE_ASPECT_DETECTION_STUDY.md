# Apple ABSA Alternative Aspect Detection Study

## Objective and Frozen Reference

Compare whole-review, sentence and clause-level aspect decisions on the
same 61 English Development reviews, with the [calibrated V1 sentiment
head](APPLE_ABSA_DETECTION_SENTIMENT_CALIBRATION_STUDY.md) fixed. The
primary reference is the original DeBERTa category wording and shared
0.35 threshold, with the 0.95 category-sentiment threshold. Neutral is
suppressed when concrete positive or negative also passes; standalone
neutral is allowed and opposing signals do not become mixed.

The runner verified the calibration manifest and private artifact
checksums, recomputed saved metrics and compared every new reference
decision against its exact stored review/version result. The original
64/16 allocation and the five development folds were verified. Shared
frozen arrays were used for local checksum and structural selection;
only selected English development objects were decoded. No locked
predictions or review text were opened for analysis. The experiment
is internal, not an independent benchmark.

## Baseline Error Audit

The diagnostic columns may overlap one another. Existing lexical
anchors and fixed request/service cues are narrow probes, not labels.
Length means at least 40 whitespace-separated words. The evidence
was consulted after prediction only.

| Missed category | Misses | No same-category lexical anchor in Gold evidence | Positive reference | Multi-category review | Long review | Service/absence cue in evidence |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Functionality | 9 | 8 | 6 | 0 | 2 | 0 |
| Personnel service | 6 | 5 | 5 | 0 | 0 | 1 |
| Fulfillment | 5 | 5 | 0 | 4 | 3 | 2 |

No missed entry in these three categories matched the old explicit
request regex in its Gold evidence. That does not rule out implicit
requests. Favorable experiences frequently went undetected in the
first two categories, without multi-category competition. Context
dilution is more plausible for the fulfillment misses, but length
and co-occurrence alone do not establish causation. Service/absence
cues count explicit words about drivers, sellers, rides, orders,
delivery, refunds, absence or nonoccurrence, not a verified third-party
attribution.

| Extra category | Extras | Same-category lexical anchor anywhere | Positive cue anywhere | Other Gold category present | Gold zero-aspect review |
| --- | ---: | ---: | ---: | ---: | ---: |
| Quality | 6 | 0 | 4 | 5 | 1 |
| Functionality | 5 | 1 | 3 | 5 | 0 |

Neither group matched the old explicit request regex. Many extras
are compatible with cross-category bleed or broad interpretation;
simple incidental lexical mentions do not explain most of them.
The one extra quality in a Gold zero-aspect review is a confirmed
reference mismatch, not automatically a confirmed semantic
hallucination. A synthetic review saying "Great!" has no specific
aspect; "The parcel arrived empty" describes fulfillment, not
application functionality. Single-reviewer ambiguity and causes of
individual NLI decisions were not independently adjudicated.

## Methods and Predeclared Gates

The same 12 frozen hypotheses and exact original version-bound
title/body feed all detectors. No Gold category or evidence is used
for scoring a text unit. Sentence segmentation splits title and body
separately at conservative punctuation/newline boundaries and skips
recognized abbreviations. Clause segmentation then tests semicolons
and explicit contrast conjunctions. It retains conjunction words,
keeps ordinary “and” groups intact, and backs off to the entire
sentence for fragments below four words or anaphoric/dependent
continuations. Negation words are neither stripped nor inverted.
These safeguards do not resolve coreference across sentence boundaries.

| Method | Aggregation |
| --- | --- |
| Whole review | Original whole-review score at 0.35 |
| Sentence max | Highest score among distinct sentence units |
| Clause max | Highest score among distinct clause units |
| Clause consensus | With two or more distinct units, minimum of the highest score and twice the second-highest; otherwise use the sole score |
| Review + clause | Equal-weight mean of whole-review and clause maximum |

The last method tests whole-review context plus local evidence
without independently OR-ing detectors. A missing local unit falls
back to whole-review score. A score below threshold leaves that
category unselected; the empty set is allowed. The experiment
does not implement target or evidence extraction.

Alternative cutoffs were fit over 0.25, 0.35, 0.45, 0.55, 0.70, 0.85
and 0.95 on four folds only. Prefer configurations within two
extra FP and three points of reference aspect precision and
zero-aspect F1; rank by a fixed weighted score (50% micro-F1,
25% supported macro-F1, 15% exact set accuracy, 10% zero-aspect F1).
Break ties by fewer FP and then higher threshold. If none passes
the training guard, keep the best observable operating point
to evaluate the alternative honestly, not as a promotion.

Promotion requires every requested pooled gate plus stability.
Priority improvement is defined as at least two additional TP
across at least two of functionality, personnel service and
fulfillment, if macro-F1 does not increase. Fold improvement
uses aspect micro-F1; stability requires no fold loss over ten
points and a fold range no more than ten points wider than the
reference. The unchanged sentiment head must also improve joint F1.
Validation folds never fit their own cutoffs.

## Independent Multi-Label and Hybrid Scope

The project model store contains the frozen English binary-entailment
DeBERTa checkpoint (MIT-marked local model card). The checked local
Hugging Face cache listed speech, document and Qwen model entries;
the inspected cache configurations were not readable local files.
No runnable English text classifier with an independent, pretrained
multi-label head and verified mapping to these 12 categories was
established. Standard auxiliary local model caches were absent.
No model download or fine-tuning was justified.

Independent multi-label classification here would mean a review
encoder with separately learned category outputs rather than one
NLI evaluation per review/category hypothesis. Pooling NLI scores
does not convert the checkpoint into an independent multi-label
model. Generic labels cannot be silently mapped to service categories;
compatibility, license and performance of a different head remain
unmeasured. Experiment B was therefore not run. Without a second
validated complementary signal, no separate lexical/model hybrid
was fit. The review-plus-clause blend above is the only combined
detector and uses one model.

## Five-Fold Out-of-Fold Results

PRF cells contain precision / recall / F1 in percent. Empty-category
credit is calculated from the detector, not the sentiment pairs.
The same 12 Gold zero-aspect reviews are used for all rows.

| Detector | Aspect micro PRF | Supported macro-F1 | Exact category sets | Category FP/FN | Zero-aspect PRF | Zero TP/FP/FN |
| --- | --- | ---: | ---: | ---: | --- | ---: |
| Whole review | 58.3/45.2/50.9 | 57.4% | 27/61 | 20/34 | 40.7/91.7/56.4 | 11/16/1 |
| Sentence max | 51.2/33.9/40.8 | 43.5% | 20/61 | 20/41 | 31.4/91.7/46.8 | 11/24/1 |
| Clause max | 53.8/33.9/41.6 | 43.8% | 21/61 | 18/41 | 31.4/91.7/46.8 | 11/24/1 |
| Clause consensus | 55.6/8.1/14.1 | 17.2% | 13/61 | 4/57 | 22.2/100.0/36.4 | 12/42/0 |
| Review + clause | 54.7/46.8/50.4 | 53.4% | 27/61 | 24/33 | 44.0/91.7/59.5 | 11/14/1 |

The clause consensus reduced positive predictions largely by
returning empty sets, not by detecting zero-aspect reviews reliably.
The combined review-plus-clause detector uniquely improved zero-aspect
F1 and gained one true aspect, but added four false aspects, lost 3.6
precision points, and did not improve either aggregate F1. The plain
clause maximum removed two false categories relative to the reference
at the cost of seven true ones.

| Category | Gold support | Whole review TP/FP/FN | Sentence max | Clause max | Clause consensus | Review + clause |
| --- | ---: | --- | --- | --- | --- | --- |
| functionality | 11 | 2/5/9 | 2/4/9 | 2/4/9 | 0/2/11 | 2/5/9 |
| usability | 8 | 4/2/4 | 3/2/5 | 3/2/5 | 1/1/7 | 5/3/3 |
| reliability | 6 | 3/1/3 | 1/0/5 | 1/0/5 | 0/0/6 | 4/1/2 |
| performance | 2 | 2/1/0 | 2/1/0 | 2/1/0 | 0/0/2 | 2/2/0 |
| pricing | 4 | 1/0/3 | 1/0/3 | 1/0/3 | 0/0/4 | 1/0/3 |
| customer_support | 3 | 2/1/1 | 1/2/2 | 1/2/2 | 0/0/3 | 2/2/1 |
| quality | 12 | 9/6/3 | 6/5/6 | 6/5/6 | 2/1/10 | 8/6/4 |
| fulfillment | 7 | 2/0/5 | 2/0/5 | 2/0/5 | 1/0/6 | 2/0/5 |
| personnel_service | 8 | 2/1/6 | 2/1/6 | 2/0/6 | 0/0/8 | 2/0/6 |
| privacy | 1 | 1/0/0 | 1/2/0 | 1/2/0 | 1/0/0 | 1/1/0 |
| other | 0 | 0/1/0 | 0/2/0 | 0/2/0 | 0/0/0 | 0/2/0 |
| unclear | 0 | 0/2/0 | 0/1/0 | 0/0/0 | 0/0/0 | 0/2/0 |

Priority recalls remain 18.2%, 25.0% and 28.6% for functionality,
personnel service and fulfillment, respectively, under both pure
max methods and the review-plus-clause blend. Clause max raises
functionality precision from 28.6% to 33.3% and personnel service
precision from 66.7% to 100%, with only two correct predictions
each. Fulfillment precision stays 100% on two predictions.
Sentence and clause max reduce the quality and functionality FP
counts by one each but lose three quality true positives.
None of this establishes accuracy for classes with very low support.

| Fold (reviews) | Whole A F1 | Sentence max | Clause max | Clause consensus | Review + clause |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 (13) | 78.6 | 53.8 | 56.0 | 22.2 | 73.3 |
| 2 (12) | 22.2 | 26.7 | 26.7 | 0.0 | 20.0 |
| 3 (12) | 44.4 | 23.5 | 23.5 | 0.0 | 35.3 |
| 4 (12) | 37.5 | 37.5 | 37.5 | 0.0 | 55.6 |
| 5 (12) | 53.3 | 48.3 | 50.0 | 31.6 | 53.3 |

Threshold sequences by fold were 0.25/0.25/0.25/0.25/0.35 for both
max methods, 0.55/0.35/0.35/0.35/0.35 for consensus and
0.35/0.25/0.35/0.25/0.35 for the blend. No alternative improved
more than one fold. The blend satisfied the stated stability gate;
pure max and consensus failed it. Fold 5 has no Gold zero-aspect
review, and 12 to 13 reviews per fold limit interpretation.

## Downstream Category-Sentiment

The same guarded 0.95 sentiment decisions are used across detectors
for a given review/category. Oracle category-sentiment therefore
remains 58.3% supported macro-F1; this experiment does not recalibrate it.

| Detector | Joint pair PRF | Extra on extra categories / on detected Gold categories | Missed on missing categories / on detected Gold categories | Abstained detected categories | Multi-category F1 | Heterogeneous F1 |
| --- | --- | --- | --- | ---: | ---: | ---: |
| Whole review | 49.1/43.1/45.9 | 24/5 | 35/2 | 0/48 | 48.9% | 42.9% |
| Sentence max | 44.7/32.3/37.5 | 21/5 | 42/2 | 1/41 | 39.0% | 46.2% |
| Clause max | 46.7/32.3/38.2 | 19/5 | 42/2 | 1/39 | 40.0% | 50.0% |
| Clause consensus | 45.5/7.7/13.2 | 4/2 | 60/0 | 0/9 | 20.0% | 14.3% |
| Review + clause | 46.8/44.6/45.7 | 28/5 | 34/2 | 0/53 | 44.4% | 42.9% |

Multi-category contains 11 reviews; heterogeneous contains five.
The small-slice gain for clause max is not an overall improvement:
it misses seven additional joint pairs through missed categories.
Joint exact sets are 24/61 for whole review, 18/61 for sentence max,
19/61 for clause max, 13/61 for consensus, and 25/61 for the blend.
The blend's extra category errors offset the small recall gain.
**All four alternatives fail promotion**, including the downstream
F1 and pooled aspect-F1 improvement gates.

## Runtime, Reproducibility and Recommendation

The fixed model and tokenizer revision was
`613e8c52c33e2bc0677ada4ad760f693e5e0f581`. The runner preserves the
calibration runtime (RTX 5070 Ti, CUDA 12.8, PyTorch 2.9.0+cu128,
float32 and TF32 disabled). No additional dependency was installed.
Measured load was 5.663 s, and peak allocated GPU memory was
1,265.3 MiB for the combined study session, not per-detector memory.
Only five reviews were split further from 198 sentence units to
206 clause units; this bounds the difference between the two max
methods in this experiment.

| Inference stage | Distinct pairs / newly scored with cache | Two pass times s | Second pass average per review |
| --- | ---: | ---: | ---: |
| Whole aspect | 732/732 | 2.707 / 1.322 | 21.7 ms |
| Sentence aspect | 2,352/2,352 | 3.542 / 3.116 | 51.1 ms |
| Clause aspect increment after sentence cache | 2,448/192 | 0.265 / 0.305 | 5.0 ms incremental |
| Shared sentiment grid | 2,928/2,928 | 4.964 / 5.023 | 82.3 ms |

Times are batched averages excluding model load, not interactive
latencies. The study's second-pass clause path cost 56.1 ms per
review including sentence-cache construction; the combined aspect
path cost about 77.8 ms per review including whole-review scoring.
The shared sentiment grid scores all categories for comparison and
does not represent a deploy-time cost for only detected categories.

Both passes produced identical rounded scores and fold predictions.
The private manifest records the code, weights, configuration,
input and fold bindings and output hashes.

| Artifact | SHA-256 |
| --- | --- |
| Gold annotations | `4f8f49f121ac01d4ec6e4884cc39597117ee4f0081334f5c56de1ff6e3c1b841` |
| Frozen split | `8ee5778efdd14ad11ff8e08b62b471567f68c4d6bd476a82776f7bebf78688be` |
| Calibrated reference manifest | `fc0cf57f1c14672f1415972abdd592c1e49056d658ec797fe0c4819695a8bd10` |
| Study manifest | `aba7bbcf34373d22451cdbc8e756d32fbca0ab92c3de055916146af5d84b8028` |
| Metrics | `0c9c2bbd0e098e702f5c46abf3da13a92aabd722a7c313c4190a21cc254d3552` |
| Private out-of-fold predictions | `39fb4ba44824cac71f0873b95d69d13a38ba1d0096cb74a40cc9bdd0e48cc5e5` |

```sh
PYTHONPATH=src python -B -m feasibility.apple_ingestion.absa_alternative_detection \
  --private-root "$PRIVATE_ABSA_SAMPLE_DIR" --model-dir "$LOCAL_ABSA_MODEL_DIR"
```

Use the pinned environment and an authorized private copy. The command
does not overwrite a completed run or access locked predictions.

**Retain the calibrated whole-review detector as V1.** The evidence
rules out adopting these tested variants, not an overall capability
ceiling for whole-review NLI or for trained multi-label models.
Do not expand annotation on this comparison alone. A subsequent
comparison should require a locally usable, compatible independent
head and a separately scoped evaluation rather than more aggregation
and threshold variants on this development sample.

[Independent pretrained multi-label feasibility follow-up](APPLE_ABSA_MULTILABEL_MODEL_FEASIBILITY.md)
