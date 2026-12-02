# Initial Apple Review ABSA Baseline Methodology

## Data boundary and locked split

The reference is [`apple-absa-gold/v1`](APPLE_ABSA_GOLD_DATASET_REPORT.md).
The current project instruction authorizes bounded local inference and
evaluation, not fine-tuning, production use, external inference or
publication of row-level data. The
[Phase E record](archive/PHASE_E_ACCESS_RETENTION.md) remains historical.

The private `absa-baseline-split-v1.json` records the stable review key,
exact version, language eligibility and partition. It binds to Gold
annotation SHA-256
`4f8f49f121ac01d4ec6e4884cc39597117ee4f0081334f5c56de1ff6e3c1b841`.
Its own SHA-256 is
`8ee5778efdd14ad11ff8e08b62b471567f68c4d6bd476a82776f7bebf78688be`.

Within each application's ten reviews, rank by SHA-256 of compact UTF-8
JSON `[seed, source, source_application_id, source_review_id]` and break
ties by the stable identity tuple. Use seed `apple-absa-baseline-split/v1`.
The first two per application are hold-out. The other eight are development.
The split is independent of labels, ratings, text and version IDs. Duplicate
stable identities are rejected. All aspects of a review stay together.

| Allocation | Reviews | English eligible | Language out of scope |
| --- | ---: | ---: | ---: |
| Development | 64 | 61 | 3 |
| Locked hold-out | 16 | 16 | 0 |

Preserve zero-aspect reviews. Preserve the out-of-scope records in the
manifest without running English inference on them. The original sample
informed the taxonomy and adjudication. This is an internal locked
hold-out, not an independent benchmark. Do not open hold-out examples to
tune thresholds, hypotheses, rules or parameters. Do not redraw to balance
unsupported labels.

## Local methods

The pretrained comparison uses
[DeBERTa v3 base zero-shot v1.1 all-33](https://huggingface.co/MoritzLaurer/deberta-v3-base-zeroshot-v1.1-all-33).
Its model card marks the model MIT and notes that fine-tuning datasets
have diverse licenses. This is an English binary entailment model,
not a native ABSA classifier. Its documented training includes app-review
and product sentiment data, so pretraining overlap with the pilot is
unverified. Model and tokenizer use revision
`613e8c52c33e2bc0677ada4ad760f693e5e0f581`.

The lexical reference extracts literal source phrases using fixed
category/domain patterns. It scores nearby evaluative words in clauses
containing the target, with limited negation handling. Unevaluated requests
can be neutral; unresolved polarity yields unclear. DeBERTa expresses each category in the
[frozen taxonomy](APPLE_ABSA_ANNOTATION_GUIDELINES.md) as a separate
positive hypothesis about the title and body. Score independently so more
than one category or none can pass. For target-conditioned polarity, use
separate hypotheses for positive and negative evaluations of the named
target; both passing indicates mixed only for that same target. A separate
neutral hypothesis distinguishes descriptive evaluation from unsupported
polarity, which abstains as unclear. These outputs use hypothesis mappings,
not pretrained ABSA labels. Both methods share a literal phrase and domain
extractor for Task C. The NLI variant retains extracted targets only when
their categories passed Task A, then applies target-conditioned polarity.

Hypotheses and extraction rules were specified from the frozen guidelines;
only thresholds were selected empirically. The development grid is 0.35,
0.50, 0.65, 0.80 and 0.90. Choose the category cutoff by micro-F1 and the
polarity cutoff by supported-class macro-F1; ties prefer higher cutoffs.
The selected category cutoff was 0.35; the polarity cutoff was 0.90.
Join the original title and body with a newline. Limit NLI input pairs to
256 tokens by truncating the review side. Use CPU float32, four threads,
batch size 16, deterministic algorithms, evaluation mode and seed 0.
Round entailment probabilities to six decimals before comparison.
The second development pass must reproduce scores, predictions and metrics
before configuration freeze. The hold-out runner checks artifact,
dependency, code and development-output bindings and creates an exclusive
attempt marker before prediction. Save row-level outputs privately.

The verified runtime was Python 3.10.20 with PyTorch 2.9.0 (CUDA 12.8
build, CPU inference), Transformers 4.57.6, tokenizers 0.22.2, safetensors
0.7.0, SentencePiece 0.2.1, NumPy 2.2.5 and Hugging Face Hub 0.36.2.
The weights SHA-256 is
`931a5ebdd83b51e917047911b75ce3b6fe4af3ec2be0feab56d6515c5177f3c5`;
the tokenizer JSON SHA-256 is
`05402ffae6dd382a8491b1d29bfc139bec5d332662e86a026f433ce54c25c202`.
The private configuration also binds the auxiliary model and tokenizer files.

## Scoring

- **A, aspect identification.** Input is original title and body. Score one
  set of categories per review. Report micro and supported-class macro
  precision, recall and F1, review exact match, and zero-aspect PRF.
  Report class support and false positives even when Gold support is zero.
- **B, oracle sentiment.** Input is original title/body plus Gold category
  and target for each entry. Do not provide Gold evidence, rationale or
  sentiment. Score one of positive, negative, neutral, mixed or unclear per
  entry; report per-class and supported-class macro PRF. The full reference
  has four neutral and no mixed or unclear entries.
- **C, end-to-end ABSA.** Input is title/body only. Within each review match
  by exact category, exact target domain and target text after NFC, casefold
  and whitespace collapse. Match one-to-one, reject duplicate normalized
  targets, and require exact polarity for tuple credit. A wrong polarity on
  a matched target is one tuple FP and one FN. Report missing targets,
  extra targets and polarity disagreements separately. A synonym or
  paraphrase can fail strict matching without being a semantic error.

Undefined per-class ratios are reported as unavailable. Macro averages
exclude classes with zero Gold support and use zero for supported classes
with no predictions. Compare counts by review for uncertainty; aspect
entries within a review are not independent.

The model input never includes star ratings or version metadata. Text and
evidence come from the exact frozen version; [retrieval](APPLE_REVIEW_RETRIEVAL_CONTRACT.md)
and [processing](APPLE_ABSA_PROCESSING_CONTRACT.md) remain unchanged.

## Reproduction Commands

```sh
PYTHONPATH=src:tests python3 -B -m unittest test_apple_absa_baseline
```

Use the verified local Python environment and owner-only input directory:

```sh
PYTHONPATH=src python -B -m feasibility.apple_ingestion.absa_baseline_run development \
  --private-root "$PRIVATE_ABSA_SAMPLE_DIR" --model-dir "$LOCAL_ABSA_MODEL_DIR"
PYTHONPATH=src python -B -m feasibility.apple_ingestion.absa_baseline_run holdout \
  --private-root "$PRIVATE_ABSA_SAMPLE_DIR" --model-dir "$LOCAL_ABSA_MODEL_DIR"
```

The commands are for a new authorized run only. Verify the saved outputs
instead of rerunning the completed hold-out.

`absa_baseline.split_reviews` regenerates the identity allocation without
text or labels. Sort entries by stable identity and serialize the private
manifest as UTF-8 with sorted keys, two-space indentation, unescaped
Unicode and one terminal newline. The top-level keys are `split_version`,
`gold_annotations_sha256` and `entries`; each entry contains the three
stable key fields, `review_id`, `version_id`, `partition` and
`english_eligible`.

[Baseline results](APPLE_ABSA_BASELINE_RESULTS.md)
