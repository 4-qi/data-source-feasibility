# Initial Apple Review ABSA Baseline Results

Both baselines completed on the frozen Gold v1 partitions. DeBERTa
improved oracle sentiment substantially, but the two methods did not
establish dependable end-to-end target extraction. The hold-out was run
once after the development replay and configuration freeze.

## Evaluation Population

The 64-review development partition contributed 61 English reviews and
70 Gold aspect entries. The 16-review hold-out contributed 16 English
reviews and 27 entries. The three out-of-scope reviews remain in Gold v1
and were not used for English inference. The reference has one reviewer.
The sample informed the taxonomy and adjudication, so this is an
internal hold-out rather than an independent benchmark.

## A. Aspect Identification

Metrics are percentages. PRF columns list precision, recall and F1.
Macro scores include Gold-supported classes only.

| Partition | Method | Micro PRF | Macro PRF | Exact review match | Zero-aspect PRF |
| --- | --- | --- | --- | ---: | --- |
| Development | Lexical | 64.3 / 14.5 / 23.7 | 43.3 / 26.5 / 28.6 | 26.2 | 24.5 / 100.0 / 39.3 |
| Development | DeBERTa | 58.3 / 45.2 / 50.9 | 73.0 / 53.8 / 57.4 | 44.3 | 40.7 / 91.7 / 56.4 |
| Hold-out | Lexical | 100.0 / 40.9 / 58.1 | 50.0 / 29.0 / 36.2 | 37.5 | 12.5 / 100.0 / 22.2 |
| Hold-out | DeBERTa | 62.5 / 45.5 / 52.6 | 75.0 / 47.1 / 53.5 | 25.0 | 14.3 / 100.0 / 25.0 |

On hold-out, lexical matched nine category labels, missed thirteen
and added none. DeBERTa matched ten, missed twelve and added six.
Lexical had higher micro-F1 and exact match on this split. DeBERTa had
higher macro-F1, but missed at least one category in four of five
multi-category reviews, as did lexical. Both correctly left the one
English zero-aspect review empty, but also abstained on seven and six
aspect-bearing reviews respectively. This does not establish reliable
generic-praise or zero-aspect detection.

## B. Oracle Aspect Sentiment

Only the Gold category and target were provided with the review. Gold
evidence, rationale and polarity were withheld. A dash is undefined.

| Partition | Class (Gold support) | Lexical PRF | DeBERTa PRF |
| --- | --- | --- | --- |
| Development | Positive (36) | 100.0 / 11.1 / 20.0 | 91.2 / 86.1 / 88.6 |
| Development | Negative (30) | — / 0.0 / 0.0 | 92.9 / 86.7 / 89.7 |
| Development | Neutral (4) | — / 0.0 / 0.0 | — / 0.0 / 0.0 |
| Development | Mixed (0) | — / — / — | 0.0 / — / 0.0 |
| Development | Unclear (0) | 0.0 / — / 0.0 | 0.0 / — / 0.0 |
| Development | Supported macro | 33.3 / 3.7 / 6.7 | 61.3 / 57.6 / 59.4 |
| Hold-out | Positive (13) | 100.0 / 30.8 / 47.1 | 91.7 / 84.6 / 88.0 |
| Hold-out | Negative (14) | — / 0.0 / 0.0 | 100.0 / 71.4 / 83.3 |
| Hold-out | Neutral (0) | — / — / — | — / — / — |
| Hold-out | Mixed (0) | — / — / — | 0.0 / — / 0.0 |
| Hold-out | Unclear (0) | 0.0 / — / 0.0 | 0.0 / — / 0.0 |
| Hold-out | Supported macro | 50.0 / 15.4 / 23.5 | 95.8 / 78.0 / 85.7 |

The development macro includes neutral; hold-out macro does not, so the
two macro scores are not directly comparable. On hold-out DeBERTa
reversed one negative to positive, predicted mixed once on a negative
entry and abstained on four entries. Three development mixed predictions
also had no corresponding mixed Gold entry. There is no measured mixed
recall, and neither method recovered any of the four development neutral
entries. Lexical abstained on 66/70 development and 23/27 hold-out
entries. Its exact target text was absent for 65 and 22 entries
respectively; all those entries were assigned unclear.

## C. End-to-End Tuples

Exact normalized category/domain/target matching precedes polarity credit.

| Partition | Method | Tuple PRF | Correct tuples | Missing targets | Extra targets | Wrong polarity on matched target |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| Development | Lexical | 13.3 / 2.9 / 4.7 | 2 | 67 | 12 | 1 |
| Development | DeBERTa | 16.7 / 1.4 / 2.6 | 1 | 69 | 5 | 0 |
| Hold-out | Lexical | 18.2 / 7.4 / 10.5 | 2 | 24 | 8 | 1 |
| Hold-out | DeBERTa | 14.3 / 3.7 / 5.9 | 1 | 26 | 6 | 0 |

The shared extractor recovered exactly three Gold target keys in each
partition before DeBERTa category filtering. Thus target representation
and extraction, not just polarity, limit the pipeline. Zero polarity
errors among the few jointly matched DeBERTa targets are not evidence of
general end-to-end sentiment accuracy.

## Error Diagnostics

- **Category overlap.** Development DeBERTa missed usability while
  adding functionality three times. Hold-out had a reliability miss
  alongside a fulfillment false positive and a pricing miss alongside
  a fulfillment false positive. These are co-occurrences within reviews,
  not proof of a direct substitution. Synthetic boundary: an app showing
  an incorrect booking time differs from a driver failing to arrive.
- **Granularity.** A literal phrase can be semantically relevant yet
  fail the strict Gold target check. Synthetic example: extracting
  “menus” does not exactly match “navigation layout.” Separate
  category/target recovery from string mismatch in a later analysis.
- **Polarity attribution.** Synthetic contrast: “The menus are simple,
  but the fare is steep” should not be mixed for either target. The
  lexical clause and negation rule passed synthetic tests, but this
  experiment did not independently measure real negation performance
  or evidence localization.

All counts describe disagreement with one reference reviewer. Strict
target mismatches and ambiguous taxonomy boundaries are not automatically
confirmed semantic errors. No evaluation sample was used to revise the
rules, configuration or Gold.

## Reproducibility and Next Step

The two development passes matched on rounded model scores, predictions
and metrics. The hold-out ran once, with category threshold 0.35 and
polarity threshold 0.90 unchanged. Private artifacts contain exact
input/partition identities and row predictions. Output SHA-256 values:

| Artifact | SHA-256 |
| --- | --- |
| Frozen configuration | `6e59bc8ad21c5672f2a90adb005fcb78b7890ea158c3fc67ac934762352ce087` |
| Development output | `a73401d2b92f8708b03cea606e688630e404e70dcfb3049417ccb6bab2d7984e` |
| Hold-out output | `e3905c5c756fe4f877f7b6eda415eab559abe19b6faf411f4f4405b145f6cf0e` |

Twenty targeted tests passed. No source data were sent to an external
service, no new Apple requests were made, and no model was trained.
The highest-value follow-up is better target extraction and a diagnostic
that distinguishes wrong targets from paraphrases, while preserving
strict scoring for comparison. The present results do not justify
expanding manual annotation before that bottleneck is addressed.

[Evaluation methodology](APPLE_ABSA_BASELINE_METHODOLOGY.md)

[Development-only target extraction follow-up](APPLE_ABSA_TARGET_EXTRACTION_STUDY.md)
