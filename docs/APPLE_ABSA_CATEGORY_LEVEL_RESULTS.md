# Apple ABSA Category-Level V1 Results

## Implementation and Scope

V1 implements the [approved architecture](APPLE_ABSA_CATEGORY_LEVEL_ARCHITECTURE.md)
in [the offline category module](../src/feasibility/apple_ingestion/absa_category_v1.py).
The validated `apple-absa-category-prediction/v1` envelope binds source
application, source review, exact internal review/version and run ID.
It stores unique categories and explicit classified/abstained
sentiment sets. It requires no target, domain, evidence or overall
review sentiment. A detected aspect with no sentiment remains detected.
Failed and out-of-scope records are distinct from completed empty outputs.

The unchanged 64-review development partition contains 61 scored English
reviews; three out-of-scope records remain in the private coverage ledger.
The 70 target-level entries project to 62 review/category instances and
65 unique review/category/sentiment pairs, including 33 positive, 28
negative and four neutral pairs. Five duplicate pairs collapse, but
opposing labels on the same category remain separate. Reference support
includes 12 zero-aspect, 11 multi-category and five heterogeneous-sentiment
reviews, two of the latter with positive and negative in the same category.
No hold-out review or prediction was decoded or evaluated. Shared frozen
arrays were read locally only for checksum/structural selection and
decoding the selected development records. There is no hold-out mode.

## Model and Selection Rule

- **Lexical:** use the original category regex anchors. Use existing
  polarity and short-range negation cues only in single-category clauses,
  then accumulate sentiments per category. An unscored category
  abstains. No source target is extracted or used.
- **DeBERTa:** reuse the original local category hypothesis detector at
  its frozen development threshold of 0.35. The new sentiment queries
  use the whole review and one category definition, with separate
  positive, negative, neutral and explicitly indeterminate hypotheses.
  No Gold target, domain, evidence, rationale or polarity enters inference.
  Scores below threshold abstain unless another label is supported.
  Suppress `unclear` if a concrete sentiment also passes. No model
  branch predicts `mixed` from opposing polarity scores.

The rule encoded before inference was to maximize B's Gold-supported
macro-F1 over 0.35, 0.50, 0.65, 0.80 and 0.90, breaking ties by B's
exact-set accuracy and then higher threshold. Resulting macro-F1 values
were 56.6%, 56.6%, 58.1%, 58.1% and 58.6%; 0.90 won on this task's
own development criteria. Its numerical agreement with the old target
threshold is coincidental. Joint metrics were not used to select it.
Task C uses the same head but only on the predicted categories.

## A. Aspect Detection

PRF columns show precision / recall / F1 in percent. Macro uses
Gold-supported categories. Counts are pooled by review, not independent
target-level rows.

| Method | Micro PRF | Macro PRF | Exact sets | Zero-aspect PRF | Zero-aspect TP / FP / FN |
| --- | --- | --- | ---: | --- | --- |
| Lexical | 64.3 / 14.5 / 23.7 | 43.3 / 26.5 / 28.6 | 16/61 | 24.5 / 100.0 / 39.3 | 12 / 37 / 0 |
| DeBERTa | 58.3 / 45.2 / 50.9 | 73.0 / 53.8 / 57.4 | 27/61 | 40.7 / 91.7 / 56.4 | 11 / 16 / 1 |

These aggregate detection counts reproduce the original development
baseline. Both methods produce too many empty category sets; high
zero-aspect recall should not be read as good zero-aspect discrimination.

## B. Oracle Category Sentiment

| Method | Micro PRF | Supported macro-F1 | Exact sets | Abstained |
| --- | --- | ---: | ---: | ---: |
| Lexical | 100.0 / 6.2 / 11.6 | 7.2% | 4/62 | 58/62 |
| DeBERTa | 75.3 / 84.6 / 79.7 | 58.6% | 39/62 | 6/62 |

| Sentiment (Gold support) | Lexical PRF | DeBERTa PRF |
| --- | --- | --- |
| Positive (33) | 100.0 / 12.1 / 21.6 | 88.2 / 90.9 / 89.6 |
| Negative (28) | NA / 0.0 / 0.0 | 83.3 / 89.3 / 86.2 |
| Neutral (4) | NA / 0.0 / 0.0 | 0.0 / 0.0 / 0.0 |
| Mixed (0) | NA / NA / NA | NA / NA / NA |
| Unclear (0) | NA / NA / NA | NA / NA / NA |

DeBERTa's singleton exact-set result is 39/59; the lexical result is
4/59. For the three multi-sentiment categories (six reference labels),
DeBERTa recovered four labels, with one extra label, while lexical
recovered none. Neither method got a complete set on this slice.
DeBERTa produced nine false-positive neutral predictions and found
none of the four Gold neutral labels. No mixed support exists and the
current head cannot identify same-target mixed sentiment.

The [older target-informed development oracle](APPLE_ABSA_BASELINE_RESULTS.md)
reported 59.4% macro-F1 for DeBERTa and 6.7% for lexical. The new 58.6%
and 7.2% are directionally similar, but the denominators and label
aggregation differ (review/category sets versus 70 target entries).
This is not a controlled estimate of the effect of removing the target.
The earlier 85.7% hold-out score is not a V1 result.

## C. Joint Category-Sentiment

| Method | Pair micro PRF | Pair TP / FP / FN | Pair exact sets | Abstained detected categories |
| --- | --- | --- | ---: | ---: |
| Lexical | 100.0 / 6.2 / 11.6 | 4 / 0 / 61 | 13/61 | 10/14 |
| DeBERTa | 40.0 / 43.1 / 41.5 | 28 / 42 / 37 | 21/61 | 0/48 |

| Review slice | Reviews / reference pairs | Lexical pair F1 | DeBERTa pair F1 |
| --- | --- | ---: | ---: |
| Multiple categories | 11 / 25 | 21.4% | 43.1% |
| Heterogeneous sentiment | 5 / 13 | 14.3% | 36.4% |
| Opposing sentiments within a category | 2 / 7 | 25.0% | 53.3% |

Neither method exactly matched the full pair set for any review in
those slices. Zero-aspect assessment remains Task A's: 10 lexical
detected categories abstained and did not earn zero-aspect credit.
The earlier 2.6% DeBERTa strict target-tuple development F1 answered
a harder, different question; 41.5% is not an improvement in target
extraction and does not overwrite historical metrics.

## Error Attribution

| Count | Lexical | DeBERTa |
| --- | ---: | ---: |
| Missing categories | 53 | 34 |
| Extra categories | 5 | 20 |
| Missed pairs from missing categories | 56 | 35 |
| Extra pairs from extra categories | 0 | 28 |
| Missed sentiments on detected Gold categories | 5 | 2 |
| Extra sentiments on detected Gold categories | 0 | 14 |
| Detected Gold categories with abstained sentiment | 5 | 0 |

For DeBERTa, 35/37 missed pairs came from missing categories. The most
frequent category misses were functionality (9), personnel service (6)
and fulfillment (5). Quality (6) and functionality (5) led extra
categories. Given a detected Gold category, excess labels are a larger
problem than misses in this run, including four extra usability/neutral
pairs. These are disagreements with the single-reviewer reference, not
independent semantic adjudications.

## Reproducibility

Two independent inference passes produced identical rounded score maps
and serialized predictions. Each pass evaluated 732 category scores and
328 category/sentiment scores locally. Gold, split, original source,
frozen dependencies and code digests are in the private run manifest.
The model and tokenizer revision is
`613e8c52c33e2bc0677ada4ad760f693e5e0f581`. The verified setting is
Python 3.10.20, PyTorch 2.9.0+cu128, CUDA 12.8, Transformers 4.57.6,
float32 on an RTX 5070 Ti, TF32 disabled and deterministic algorithms
enabled. See the [baseline methodology](APPLE_ABSA_BASELINE_METHODOLOGY.md)
for the remaining pinned dependency and artifact details.

| Private artifact | SHA-256 |
| --- | --- |
| Gold annotations | `4f8f49f121ac01d4ec6e4884cc39597117ee4f0081334f5c56de1ff6e3c1b841` |
| Frozen split | `8ee5778efdd14ad11ff8e08b62b471567f68c4d6bd476a82776f7bebf78688be` |
| Run manifest | `cd06eba9d23fe5a5c7cb485eef275f7d62b1ee4d224a672bc005240c80d38e9a` |
| Lexical joint predictions | `3eaf780cd9ac1271dc28254825dbf7dd31581bd5956110fdebe420833f019bf1` |
| DeBERTa joint predictions | `e593d295e87df0bbc44d6ae4f8c3fdbb98324891501372041ec13767c6e66b4e` |
| Oracle decisions | `603557752f5f2bb6f980088fb0c23a874d73e682c86c3e9209d62b51c8495988` |
| Metrics | `2feaecdf5c80d62539b329052b41ea0f6ffa8d1405fca4be80fdd0d4e34930fb` |

```sh
PYTHONPATH=src python -B -m feasibility.apple_ingestion.absa_category_v1 \
  --private-root "$PRIVATE_ABSA_SAMPLE_DIR" --model-dir "$LOCAL_ABSA_MODEL_DIR" \
  --device cuda
```

Use an authorized private copy and the pinned local inference runtime.
The runner refuses to overwrite the finished output directory. It does
not access a database, fetch reviews or use an external inference API.
Only aggregate statistics are reported here.

## Recommendation

Retain category-level V1 as the next baseline. On development, improve
category coverage and calibrate when to suppress unsupported extra
sentiments, especially neutral, before reintegrating target extraction
or evidence localization. A high oracle result does not establish
multi-opinion reliability, and development-selected scores are not
independent test results. No further annotation is justified by this run
alone; keep the already evaluated hold-out locked.

[Development-only detection and sentiment calibration study](APPLE_ABSA_DETECTION_SENTIMENT_CALIBRATION_STUDY.md)

[Development-only alternative aspect detection study](APPLE_ABSA_ALTERNATIVE_ASPECT_DETECTION_STUDY.md)
