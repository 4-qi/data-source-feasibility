# Apple ABSA Architecture: Category-Level First

**Status:** The approved V1 design was implemented and validated on
development only. See the [V1 results](APPLE_ABSA_CATEGORY_LEVEL_RESULTS.md)
for the implementation, experiment configuration and aggregate findings.

## Decision

V1 predicts the aspect categories discussed in a review and the sentiments
expressed about each category. A canonical target, target domain, source
mention and evidence span are not prerequisites for a valid V1 prediction.
There is no overall review sentiment. A review can yield zero or several
categories, with different sentiment outcomes.

The [original baseline](APPLE_ABSA_BASELINE_RESULTS.md) reported DeBERTa
aspect-detection hold-out micro-F1 of 52.6%, target-informed oracle
sentiment macro-F1 of 85.7%, and strict target-level joint F1 of 5.9%.
The oracle received both the Gold category and target description, and
its hold-out macro score covered positive and negative only. It does
not measure category-only sentiment or V1 end-to-end performance.
The [target extraction study](APPLE_ABSA_TARGET_EXTRACTION_STUDY.md)
and [localization and mapping study](APPLE_ABSA_TARGET_LOCALIZATION_MAPPING_STUDY.md)
separate coverage from naming: context ranking overlapped evidence for
44/70 development entries under one-to-one matching, yet no output
matched a strict Gold target. These findings support removing a target
requirement from V1, not claiming that target-level ABSA is solved.

## Task Boundaries

| Task | Inference input | Output | Role |
| --- | --- | --- | --- |
| A. Category detection | Original title and body | Zero or more unique frozen category labels | V1 |
| B. Oracle category sentiment | Original title and body, one supplied Gold category | Zero or more sentiment labels for that category, with decision status | V1 diagnostic |
| C. Joint category-sentiment | Original title and body | Detected categories and their sentiment decisions | V1 headline |
| D. Evidence localization | Exact original fields and a predicted category; optional predicted sentiment | Ranked version-bound source spans | Optional V1.1 extension |
| E. Target-level ABSA | Exact original fields | Category, domain, target mention, optional canonical target, target sentiment | Independent V2 extension |

Task C runs A and invokes the same category sentiment component used
in B for every detected category. It never receives Gold category
labels. Tasks B and C do not receive Gold target descriptions, domains,
polarity, rationales, evidence, or target counts. Inference consumes only
the original title/body and, for conditional classification, the category
identifier. Review metadata is used for binding and reporting only.
Star ratings are never model inputs or sentiment labels.

## Versioned Prediction Contract

The proposed derived JSON contract is `apple-absa-category-prediction/v1`.
It is separate from the frozen human annotation schema. The driver joins
the original title (nullable) and body only for inference, retaining their
field boundaries for optional span references. The envelope carries the
stable source key `(source, source_application_id, source_review_id)`
and the exact `review_id`, `version_id`, and `version_number` from the
frozen parent. It also carries a run manifest reference for the model,
configuration and data split. These identifiers are not fed to the model.

Synthetic illustration (no scores are implied):

```json
{
  "schema_version": "apple-absa-category-prediction/v1",
  "source": "apple_app_store",
  "source_application_id": "synthetic-app",
  "source_review_id": "synthetic-review",
  "review_id": "101",
  "version_id": "201",
  "version_number": "1",
  "run_id": "synthetic-run",
  "prediction_status": "completed",
  "aspects": [
    {
      "aspect": "usability",
      "sentiment_status": "classified",
      "sentiments": ["positive"]
    },
    {
      "aspect": "reliability",
      "sentiment_status": "classified",
      "sentiments": ["negative"]
    },
    {
      "aspect": "pricing",
      "sentiment_status": "abstained",
      "sentiments": []
    }
  ]
}
```

- Use the exact 12 identifiers from the [frozen guidelines](APPLE_ABSA_ANNOTATION_GUIDELINES.md).
  Emit one object per detected category, in taxonomy order, and unique
  sentiments in fixed vocabulary order: `positive`, `negative`,
  `neutral`, `mixed`, `unclear`.
- Review statuses are `completed`, `language_out_of_scope` and
  `failed`. A completed empty aspect array means a negative detection
  decision. A failed or out-of-scope record has no classified outputs and
  does not imply zero aspects. A failed run is not silently dropped from
  an evaluation: report failed records and do not present a complete score.
- Category sentiment statuses are `classified` (nonempty set) and
  `abstained` (empty set). An abstention means no decision, not a vote
  for `neutral` or `unclear`. The category remains detected if its
  sentiment classifier abstains. `unclear` is a supported category
  sentiment decision about indeterminate polarity, not low model confidence.
  Aspect `unclear` and sentiment `unclear` are distinct vocabulary labels.
- Optional category and per-sentiment scores carry their method and
  scale in the run manifest. NLI entailment values are not calibrated
  probabilities of correctness. Optional evidence references must point
  to the same exact review version, category and, when present, sentiment.
  Missing evidence must not invalidate a V1 pair.

## Gold Projection and Multiple Opinions

Leave [Gold v1](APPLE_ABSA_GOLD_DATASET_REPORT.md) and its
[annotation schema](APPLE_ABSA_ANNOTATION_SCHEMA.md) unchanged. Build a
derived evaluation view in memory by projecting each eligible entry to
`(aspect, sentiment)`, grouped by exact parent review/version. Collect
the unique categories for A and the unique pairs for C. For B, group
sentiment sets by `(review, aspect)`. Count and report multiplicity
discarded by projection so that target-level entries are not mistaken
for independent reviews or distinct outputs.

For example, favorable passenger comfort and unfavorable driver conduct
within `personnel_service` project to two pairs, positive and negative.
Repeating the same category with the same sentiment yields a single pair.
Do not majority-vote, convert opposing sentiments to `mixed`, or choose
one target as representative. Under the frozen guidelines, `mixed`
means conflicting judgments about the **same** target. Retain an explicit
Gold `mixed` entry as a mixed pair if one exists, even if another target
in the category has a different sentiment. Positive/negative co-activation
at the category level is not sufficient to emit `mixed`. V1 may leave
mixed detection unsupported; report that limitation explicitly rather than
relabeling the reference or silently treating co-activation as a mixed hit.

Eligible English rows with no aspects project to empty sets for A and C.
Retain their original review statuses for error breakdowns, not as
model features. Task B has no oracle case for such a review.
Language-out-of-scope rows stay in the frozen allocation and coverage
ledger but are excluded from English scoring.

## Scoring

- **A:** Compare category sets per review. Report micro and Gold-supported
  macro precision, recall and F1, exact-set match and per-category support.
  Zero-aspect detection treats an empty completed category set as a
  positive detection of no aspect. Report its precision, recall and
  counts separately.
- **B:** One instance per eligible Gold review/category. Use multilabel
  sentiment scoring over the reference sentiment set. Report per-sentiment
  precision, recall and F1, Gold-supported macro-F1, exact-set accuracy,
  abstention rate and support. An abstention misses every Gold label in
  that instance. Report singleton-polarity and multi-polarity slices
  separately; do not treat each set member as an independent review.
- **C:** Match pairs by exact category and exact sentiment **within** a
  review/version. Identical pairs are counted once. Aggregate TP, FP and
  FN across reviews for pair micro precision, recall and F1; report pair
  exact-match ratio and multi-category and heterogeneous-sentiment slices.
  Attribute pair errors first to missing or extra categories, then to
  missed/spurious sentiments or abstentions on detected Gold categories.
  A wrong polarity on an otherwise matching category yields one FP and
  one FN when both sets have one value. Report zero-aspect using A's
  detected categories, not pair emptiness; a detected category with
  abstained sentiment must not earn zero-aspect credit. No target,
  domain, alias or evidence criterion enters pair matching.
- **D:** Score separately on original source fields. Report coverage and
  one-to-one overlap with supporting Gold spans, together with explicit
  semantic-evidence uncertainty. Gold evidence is not an exhaustive
  evidence corpus or independent target-mention ground truth.

Per-label ratios with zero denominators are unavailable. For supported
macro metrics, an unpredicted supported class contributes zero.
Unsupported classes are excluded from the macro denominator, but
false positives and support must still be reported. Gold v1 has 97
target-level entries across 80 reviews: 49 positive, 44 negative,
four neutral, zero mixed and zero unclear. Projected category-level
support must be recalculated, not copied from those entry totals.
Neutral evidence is sparse and mixed recall is unmeasurable. Report
review-level denominators and avoid independent-entry uncertainty estimates.

## Reuse and Design Changes

| Current implementation | V1 disposition |
| --- | --- |
| `LocalNLI.scores`, `aspect_query`, `HYPOTHESES` and `text_parts` in [baseline inference](../src/feasibility/apple_ingestion/absa_baseline_run.py) | Reuse local offline scoring, frozen taxonomy hypotheses, exact original text and deterministic runtime. Carry the detector forward as a reference. |
| `RULES` and the lexical category predictions in the same module | Reuse category anchors as an interpretable reference. Do not require the reference to emit a target string. A future lexical sentiment reference can aggregate clause-local category cues and abstain when unsupported. |
| `sentiment_queries`, `polarity` and `prepare` in the target runner | Keep historical behavior intact. Add a parallel category-only hypothesis builder. Do not reuse target-conditioned inputs or the rule that turns two activated polarity scores into `mixed`. Do not carry over the tuned target-sentiment cutoff as a validated V1 cutoff. |
| `label_scores` and `prf` in [baseline metrics](../src/feasibility/apple_ingestion/absa_baseline.py) | Reuse set counting for A and B. For C, count per-review category/sentiment sets with the same primitive, but compute zero-aspect from A. Keep `target_key` and `tuple_scores` unchanged for E. |
| `development` and `proxy_stats` in [localization study](../src/feasibility/apple_ingestion/absa_localization_mapping.py) | Reuse selected development loading and evidence-overlap diagnostics where suitable. Localization and mapping remain separate from V1. |

For category-only NLI, use the review as premise and independent
hypotheses for favorable evaluation, unfavorable evaluation, factual
mention or unevaluated request, and explicitly indeterminate evaluation
of the specified category. It is technically possible to score these
without a target string; whether category-only context is sufficient
to isolate sentiment is an open empirical question. Compare the NLI
component to a deterministic lexical reference on development only.
Use explicit abstention and preserve positive and negative separately
when both are selected. This design does not establish a same-target
mixed detector. Keep the existing pretrained revision; no new model
or fine-tuning is required to implement the plan.

## Extension Interfaces

- **Source phrase localization:** Exact source fields in, ranked source
  proposals out. Each reference carries `field`, `start`, `end`
  and exact parent version. Offsets are Unicode code points, end exclusive.
- **Evidence extraction:** Exact source plus a predicted category, and
  optionally one predicted sentiment, in; zero or more supporting spans
  out. Context ranking is a source proposal generator, not proof that
  a selected span justifies the category or polarity. It is independently
  versioned and cannot rewrite the V1 decision.
- **Target mention and mapping:** Source proposals and category context
  in; mention-level identity, category, domain, optional canonical target,
  confidence or abstention and rationale out. Preserve distinct mentions
  and map them to a separately versioned concept inventory only when
  supported. Future target-conditioned polarity and historical strict
  tuple scoring stay in this module family, not in the V1 contract.

## Migration-Free Plan

1. Add a new offline category-level module and a Gold projection adapter.
   Validate exact parent identities and frozen enums. Add synthetic tests
   for repeated identical pairs, opposing sentiments within a category,
   explicit mixed, abstention, failed/out-of-scope rows and true empty
   predictions. No database, ingestion, retrieval or processing migration.
2. Reuse the pinned local NLI runtime and lexical reference; keep A, B
   and C separate. Run development only and choose category-sentiment
   thresholds by a predeclared development rule. Save the separate
   category and pair predictions and bind them to model, configuration,
   Gold and split digests in private storage. Verify a deterministic replay.
3. Publish only aggregate development diagnostics and synthetic examples
   after review. Preserve the original 64/16 allocation and all earlier
   artifacts. Do not open, tune against or rerun the evaluated hold-out
   in this task. Any separately authorized future re-scoring of saved
   hold-out predictions must be labeled retrospective, not independent
   validation. In particular, projecting old target-constrained outputs
   would not evaluate the new target-free system.
4. Defer evidence localization to V1.1 and target-level evaluation to V2.
   A more complex multi-target joint model needs a demonstrated use case.
   Do not expand the sample in this phase. Single-reviewer labels and
   prior taxonomy exposure limit generalization claims; a future
   independent evaluation requires a separately scoped dataset.
