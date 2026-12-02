# Apple ABSA Target Localization and Canonical Mapping Study

## Question and Scope

The [target extraction study](APPLE_ABSA_TARGET_EXTRACTION_STUDY.md)
found only three strict target matches in the original phrase pool.
Sixty of 70 Gold entries had no same-category proposal, and 65 Gold
target names did not occur verbatim. Recovering a source phrase and
assigning a reusable name are different tasks. This study measures each
separately and preserves the [historical strict tuple scorer](APPLE_ABSA_BASELINE_METHODOLOGY.md).

The protocol uses the same 61 English development reviews and 70 Gold
entries. Only selected development records are decoded from the shared
frozen arrays. The arrays are read locally for byte-level checksum checks
and structural record boundaries; unselected objects are not decoded or
passed to inference. The runner never opens hold-out predictions and
has no hold-out mode. Gold and both earlier prediction artifacts are
read-only. There was no annotation, training or external inference.

## Methods

The shared pool is a shallow linguistic chunker, not a trained noun-phrase
parser. It uses Unicode word spans, punctuation and contrast boundaries,
function-word and evaluation-word boundaries, and contiguous runs of up
to four content words. NLTK was installed locally, but the checked local
resource directories did not contain a trained English tagger or parser;
no new NLP dependency or model was downloaded.

Three selectors use at most three source spans per review:

1. **Linguistic:** rank longer chunks first, with original source order
   breaking ties.
2. **Context:** rank chunks by distance to a nearby evaluative or request
   cue in the same segment, then length and source order. This uses
   source evidence *cues*, not annotated evidence.
3. **Aspect-conditioned:** limit phrase-context NLI to categories from
   the saved review-level DeBERTa predictions. Keep resolved phrases in
   descending NLI score order. No Gold category is supplied; an empty or
   wrong review-level prediction can suppress useful phrases.

All selectors use the same local DeBERTa phrase-context hypotheses. Omit
the residual categories `other` and `unclear` from hypothesis ranking;
abstain when the top score is below 0.35 or leads the second by less
than 0.05. These cutoffs define this exploratory run, not calibrated
confidence. Assign the domain with category-compatible cues in the source
phrase first and then the surrounding segment; insufficient or conflicting
evidence yields an unclear domain. Functionality and usability have the
software domain by definition in this implementation. Reliability and
performance additionally require software context. No actual cause is inferred.

**Normalization** preserves the source phrase after NFC, case folding and
whitespace collapse. **Scoped mapping** applies the three prespecified
concepts from the research brief: shared-list synchronization, order
history navigation and ride affordability. A proposal must have the
required category and domain, a phrase anchor and all local context cues.
No rule or competing rules produces an abstention. This intentionally small
rule inventory is a proof of behavior, not a learned vocabulary. The
private prediction preserves the source phrase, original offsets, aspect,
domain, normalized form, optional canonical value, qualitative mapping
confidence and rationale. Embedding-based equivalence was not used:
without an agreed vocabulary or validated links, a similarity threshold
would not establish identical target meaning.

The original frozen DeBERTa sentiment head consumes the complete review
and selected **source phrase** at its unchanged 0.90 threshold. This keeps
polarity fixed when the same phrase is compared under the two mapping
strategies. Gold evidence, target names and labels are evaluated only
after prediction.

## Scoring and Limits

Evidence coverage is measured two ways: the union of Gold entries
overlapped by any selected phrase, and maximum one-to-one phrase/entry
coverage that prevents one source span from taking credit twice.
Phrase-side overlap, no-overlap and multiple-entry overlap are separate
counts. A selected phrase is verifiably a source substring, but overlap
does not prove that it names the evaluated object, and no overlap does
not prove it is unsupported. True target-span precision is unavailable
without independent target mentions. Failure to find an overlap is a
proxy miss, not a newly assigned extraction error.

Association checks use only phrases overlapping exactly one Gold entry,
counting correct aspect, domain and both jointly; they include
abstentions in the denominator. This is a phrase-level diagnostic:
several phrases can refer to one Gold entry. Strict evaluation separately
requires exact category, domain and normalized target key per review.
Matching sentiment then earns tuple credit with the unchanged scorer.
Near matches, same-topic phrases and unresolved aliases do not receive
strict or human semantic credit.

For example, in synthetic text "The checkout screen is clear, but my
parcel never arrived," a phrase about the screen and one about the parcel
should not merge. "Parcel" can overlap a Gold evidence span without
matching the canonical name "delivery completion." A discount amount
and a refund that never arrived are different targets despite sharing
transaction vocabulary.

## Development Results

The unfiltered pool contains 653 phrases (10.70 per review). It covers
all 70 Gold entries under the permissive one-to-one evidence-overlap
criterion, but 438 phrases overlap no Gold evidence and eight overlap
more than one entry. This is a coverage ceiling for the pool, not a
useful operating point or a semantic accuracy result.

| Selector | Phrases (per review) | Overlap / no overlap / ambiguous | Evidence coverage: union / one-to-one (of 70) | Complete multi-target reviews (of 16) |
| --- | ---: | ---: | ---: | ---: |
| Linguistic | 166 (2.72) | 56 / 110 / 0 | 39 / 39 | 0 |
| Context | 166 (2.72) | 64 / 102 / 1 | 45 / 44 | 2 |
| Aspect-conditioned | 93 (1.52) | 52 / 41 / 3 | 31 / 31 | 3 |

At the same output count, context ranking covers five more Gold entries
one-to-one than length ranking (44/70 vs. 39/70). It covers 18 of 37
entries in multi-target reviews, versus 14 each for the other selectors.
Aspect conditioning increases phrase-side evidence overlap from 38.6%
to 55.9% relative to context ranking, but omits more Gold entries because
it emits fewer phrases. No-overlap counts are not confirmed false positives.

### Aspect and Domain

| Selector | Single-entry overlaps | Same aspect | Same domain | Both correct | Aspect abstentions |
| --- | ---: | ---: | ---: | ---: | ---: |
| Linguistic | 56 | 19 | 12 | 9 | 20 |
| Context | 63 | 20 | 12 | 7 | 22 |
| Aspect-conditioned | 49 | 31 | 16 | 12 | 0 |

Aspect conditioning gives the strongest combined association on this
subset (12/49), while still losing coverage. In its unambiguous-overlap
subset, reliability was predicted as performance three times and
functionality as usability twice. Personnel service was predicted as
quality twice; fulfillment was predicted as personnel service once.
These are reference-based diagnostic disagreements, not semantic
adjudications. Pricing versus transaction execution and software versus
fulfillment remain necessary synthetic boundary checks; these counts do
not establish performance on either narrow boundary.

### Canonical Mapping and Strict Tuples

| Selector | Normalized-source targets emitted | Correct strict targets | Scoped mappings emitted | Strict tuple F1, normalization / scoped mapping |
| --- | ---: | ---: | ---: | ---: |
| Linguistic | 88 | 0 | 0 | 0.0% / 0.0% |
| Context | 96 | 0 | 0 | 0.0% / 0.0% |
| Aspect-conditioned | 91 | 0 | 0 | 0.0% / 0.0% |

Under normalization, all 70 targets are missed; all emitted targets are
strict extras. The scoped rules abstained on every selected phrase.
For context ranking, 139/166 abstentions came from unresolved category
or domain and 27/166 had no applicable scoped rule. For aspect
conditioning those counts were 48/93 and 45/93. Synthetic tests verify
that a fully supported rule can fire, but this trial supplies no observed
mapping accuracy. No unresolved alias receives credit. There are no
exactly matched targets on which to estimate downstream polarity accuracy.
The earlier oracle polarity result remains the relevant control; this
study does not claim a new sentiment result. The earlier expanded
phrase study reached 6.5% strict tuple F1, so the increased evidence
coverage here did not improve strict end-to-end performance.

## Reproducibility and Cost

Both passes reproduced the full rounded score maps and predictions.
There were 6,470 distinct aspect queries and 567 distinct sentiment
queries per pass. The two passes took 25.45 s and 10.52 s on a local
RTX 5070 Ti, excluding model load and evaluation. The first pass includes
cold-run overhead. The study uses the frozen model and tokenizer with
PyTorch 2.9.0+cu128, CUDA 12.8, float32, TF32 disabled and deterministic
inference. The original CPU experiment was not rerun. The private
configuration binds code, runtime, input and model/tokenizer digests.

| Artifact | SHA-256 |
| --- | --- |
| Gold annotations | `4f8f49f121ac01d4ec6e4884cc39597117ee4f0081334f5c56de1ff6e3c1b841` |
| Frozen split | `8ee5778efdd14ad11ff8e08b62b471567f68c4d6bd476a82776f7bebf78688be` |
| Study configuration | `bb1096e372d880a2dc53cf8a2e2c41ababfc621dbb7dc2c2fea19eb16b5203a1` |
| Study predictions and metrics | `e017ae895932bb06a0e6736b228288c4205632197de7db7005b2b18b6eac34e2` |

```sh
PYTHONPATH=src python -B -m feasibility.apple_ingestion.absa_localization_mapping \
  --private-root "$PRIVATE_ABSA_SAMPLE_DIR" --model-dir "$LOCAL_ABSA_MODEL_DIR" \
  --device cuda
```

Run against an authorized owner-only input copy in the pinned environment.
The command does not overwrite the completed private run. Source text,
spans, mappings and individual predictions are not in this report.

## Recommendation

Use context ranking as the next **diagnostic proposal generator**, not
as a validated target extractor. It gives the best one-to-one evidence
coverage at the tested budget, but there is insufficient evidence to
select a reliable end-to-end approach. The next bounded experiment should
isolate association from canonical mapping: inspect category/domain
conflicts and evaluate a small concept inventory with explicit
abstention, without expanding keyword lists or changing strict scoring.
Do not add annotations now. If an evaluation decision later hinges on
whether a particular span truly names a target, consider a separately
approved, small target-mention annotation set rather than revisiting
all 80 reviews.
