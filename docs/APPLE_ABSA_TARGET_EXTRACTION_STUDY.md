# Apple ABSA Target Extraction Improvement Study

## Objective and Boundary

The [initial experiment](APPLE_ABSA_BASELINE_RESULTS.md) found that stronger
oracle sentiment did not fix end-to-end ABSA. This study isolates the target
stage on the unchanged 64-review development allocation. Inference used
61 English reviews with 70 aspect entries and 73 Gold evidence spans.
Three out-of-scope reviews were not scored. No hold-out text or predictions
were inspected and no hold-out run was performed. This is exploratory work
on an internal development resource, not an independent evaluation.

## Compared Methods

- **Original lexical:** saved keyword targets and clause-local polarity.
- **Original DeBERTa:** saved review-level NLI category gate over the same
  keyword targets, with target-conditioned NLI polarity.
- **Expanded phrases:** original anchors plus compact taxonomy-based phrase
  patterns, bounded modifier expansion, comma and conjunction boundaries,
  and local cues for software failures, speed and fulfillment. It retains
  distinct targets across contrastive clauses and removes contained
  duplicates within category and domain. Per-target sentiment uses the
  original full-review DeBERTa hypotheses, including negative, favorable
  and neutral cues. No new lexical negation rules were fitted.
- **Clause NLI:** the same expanded phrase pool, retaining a target only
  if its proposed category passes NLI on at least one containing clause.
  The pretrained classifier filters proposals; it does not generate targets.

The 0.35 category and 0.90 sentiment cutoffs were carried over unchanged.
A cutoff selected on full reviews need not transfer to clauses. Results
characterize this fixed cutoff, not all clause-level methods. A trained
dependency parser was not installed in the verified inference environment;
bounded phrase rules served as the lightweight alternative. No new model,
dependency, manual label, fine-tuning or generative system was added.

## Strict and Diagnostic Matching

Strict category/domain/target and joint tuple matching are unchanged from
the [baseline methodology](APPLE_ABSA_BASELINE_METHODOLOGY.md). Exact target
metrics ignore sentiment; raw pool recall measures exact Gold keys before
any gate. The diagnostic pass first reserves strict matches, then adds a
normalized match only if a pair is unique in both directions, agrees on
category and domain, and has the same word sequence after tokenization,
leading article removal and a fixed plural-to-singular list. No semantic
model or broad alias list assigns credit. All methods yielded **zero
additional normalized matches**. Free paraphrases and ambiguous matches
remain unresolved, not correct. Diagnostics do not change either F1.

After matching, Gold-span overlap and shared target words provide diagnostic
cues only. Same-source offsets were verified against exact original
Unicode slices. Gold evidence is never passed to a predictor. A structural
omission has no remaining same-category or evidence-overlapping proposal;
an aspect/domain conflict overlaps evidence without a compatible
category/domain proposal. Neither label establishes human semantic
agreement. Extra predictions without a reference counterpart are genuine
unmatched outputs under the reference protocol, not automatically
hallucinated or unjustified targets.

## Development Results

PRF shows precision / recall / F1, in percent. All denominators are the
same 70 Gold targets or tuples. Original joint metrics were recomputed from
the saved development predictions and exactly matched the original report.

| Method | Raw pool exact / 70 | Output exact / predicted | Target PRF | Tuple PRF |
| --- | ---: | ---: | --- | --- |
| Original lexical | 3 / 70 | 3 / 15 | 20.0 / 4.3 / 7.1 | 13.3 / 2.9 / 4.7 |
| Original DeBERTa | 3 / 70 | 1 / 6 | 16.7 / 1.4 / 2.6 | 16.7 / 1.4 / 2.6 |
| Expanded phrases | 3 / 70 | 3 / 22 | 13.6 / 4.3 / 6.5 | 13.6 / 4.3 / 6.5 |
| Clause NLI | 3 / 70 | 0 / 3 | 0.0 / 0.0 / 0.0 | 0.0 / 0.0 / 0.0 |

| Method | Missing targets | Extra targets | Wrong polarities on exact targets | Exact targets in 16 multi-target reviews (37 entries) |
| --- | ---: | ---: | ---: | ---: |
| Original lexical | 67 | 12 | 1 | 2 |
| Original DeBERTa | 69 | 5 | 0 | 1 |
| Expanded phrases | 67 | 19 | 0 | 2 |
| Clause NLI | 70 | 3 | 0 | 0 |

No method completely recovered any of the 16 multi-target reviews.
The expanded pool added seven proposals with no net gain in exact target
recall. Its small joint F1 increase came from one more correct tuple than
the lexical baseline, not a higher count of strict target matches. The
expanded method also changes the sentiment head relative to lexical and
removes the review-level category gate relative to original DeBERTa. The
expanded-vs-clause contrast isolates the effect of adding the clause filter
with the same phrase pool and polarity predictions. The clause filter
removed all three correct expanded targets.

## Error Attribution

| Structural or unresolved event | Original lexical | Original DeBERTa | Expanded phrases | Clause NLI |
| --- | ---: | ---: | ---: | ---: |
| Gold-side structural omission | 59 | 65 | 57 | 66 |
| Gold-side evidence-linked aspect/domain conflict | 3 | 0 | 3 | 0 |
| Gold-side possible granularity difference | 3 | 2 | 4 | 2 |
| Gold-side possible fragmentation or target multiplicity | 0 | 0 | 1 | 0 |
| Gold-side otherwise unresolved meaning | 2 | 2 | 2 | 2 |
| Prediction with no reference counterpart | 5 | 2 | 6 | 0 |
| Unmatched prediction with related reference | 7 | 3 | 13 | 3 |

Gold and prediction rows use different denominators and must not be summed.
The raw original pool had no proposal in the reference category for 60
of 70 entries; expansion reduced that to 58. The original pool overlapped
Gold evidence on nine entries, six with matching category and domain.
Expansion raised these to twelve and nine. That is a modest improvement
in locating relevant evidence, not a verified reduction in semantic errors.
The exact Gold target name was absent from both the original review and its
evidence for 65 entries. A strictly extractive approach therefore cannot
recover most reference target names verbatim, even with perfect span
location. At the same time, low evidence coverage shows that paraphrase
alone does not explain the baseline failures.

Synthetic interpretations (not row-level adjudications):

| Failure or disagreement | Synthetic diagnostic example |
| --- | --- |
| Omission | A statement about lost shared edits yields no target. |
| Wrong target | A complaint about pickup timing yields a target about the driver's conduct. |
| Overgeneralization | A complaint about saved filters yields only "app." A proper word subset in overlapping evidence flagged two original and four expanded **proposal pairs** for inspection, not confirmed overgeneralizations. |
| Overfragmentation | "Order history navigation" appears as separate "order" and "history" predictions. Evidence overlap cannot alone distinguish this from distinct targets. |
| Granularity difference | "Return button" versus "return interface" may legitimately differ in specificity. |
| Paraphrase | "Fare affordability" versus "cost of the ride" stays unresolved without semantic adjudication. |
| Aspect/domain mismatch | "Booking date" receives fulfillment when the source describes an incorrect app state. |
| Multi-target failure | One prediction merges a search complaint and a checkout complaint. |
| Unsupported target | General praise yields an unsupported subscription claim. No-reference counts are not a count of verified unsupported claims. |
| Gold ambiguity | "It never updated" could refer to sync or shipment status. No new human ambiguity label was assigned. |

Wrong referents, unsupported claims, overfragmentation, paraphrases, and
Gold ambiguity require contextual judgment and were not separately counted
as human-confirmed errors. This avoids conflating reference disagreement
with confirmed extraction failure.

Oracle sentiment remained the unchanged control: lexical 6.7% and
DeBERTa 59.4% development Macro-F1 (positive, negative and neutral).
DeBERTa missed all four neutral labels and there are no mixed Gold
examples. Polarity still has limits; at the end-to-end stage only zero to
three targets per method were available for exact polarity scoring.

## Reproducibility and Cost

Implementation `apple-absa-target-study/v1` uses the original pinned model,
tokenizer, dependencies, code checksums and CPU inference settings. See
the [runtime and model details](APPLE_ABSA_BASELINE_METHODOLOGY.md).
There were 92 distinct local NLI pairs per pass. Scoring and proposal
generation took 12.22 s and 12.05 s on this workstation, excluding model
load and the downstream metrics calculation. Both passes had identical
rounded scores and predictions. The private artifact records code,
environment, thresholds and per-review development results.

| Artifact | SHA-256 |
| --- | --- |
| Gold annotations | `4f8f49f121ac01d4ec6e4884cc39597117ee4f0081334f5c56de1ff6e3c1b841` |
| Frozen split | `8ee5778efdd14ad11ff8e08b62b471567f68c4d6bd476a82776f7bebf78688be` |
| Original development predictions | `a73401d2b92f8708b03cea606e688630e404e70dcfb3049417ccb6bab2d7984e` |
| Study configuration | `0a80f3f342f47f34b8a7d5680f9f85923e13166f9445d196cc3f32f2b5f2feda` |
| Study output | `e0eea0a9f1836fdde120e3c7fc24336f12d8992abba4d557ad837f80f2ade51d` |

```sh
PYTHONPATH=src python -B -m feasibility.apple_ingestion.absa_target_study \
  --private-root "$PRIVATE_ABSA_SAMPLE_DIR" --model-dir "$LOCAL_ABSA_MODEL_DIR"
```

Use the pinned inference environment and a private input copy for a fresh
reproduction; the command creates a new output directory and does not
overwrite the completed run. No command in this study evaluates the hold-out.

## Recommendation

Do not promote either variant as a target extraction improvement or
request more labels on this evidence. Next, separate two objectives:
locating source-supported target phrases and mapping them to canonical
concepts. Use existing development evidence for an evidence-overlap
diagnostic and compare a small source-phrase selection method without
Gold evidence at inference time. Keep strict tuple scoring for continuity,
and do not use the already evaluated hold-out for method selection.

[Development-only localization and canonical mapping follow-up](APPLE_ABSA_TARGET_LOCALIZATION_MAPPING_STUDY.md)
