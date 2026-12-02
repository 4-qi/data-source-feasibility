# Independent Pretrained Multi-label Aspect Classification Feasibility

## Decision

Retain the calibrated whole-review DeBERTa V1 as the prototype. This
review found independent multi-label heads with publicly documented
architectures, but no verified checkpoint that is both locally usable
and directly compatible with the frozen 12-category taxonomy. Do not
download unrelated heads for a comparison that cannot answer the
project question. No model was downloaded, loaded, trained or run.

The [alternative detection study](APPLE_ABSA_ALTERNATIVE_ASPECT_DETECTION_STUDY.md)
retains the reference Development results: aspect micro-F1 50.9%,
precision 58.3%, supported macro-F1 57.4%, zero-aspect F1 56.4% and
joint category-sentiment F1 45.9%. Model and tokenizer revision
`613e8c52c33e2bc0677ada4ad760f693e5e0f581`, original hypotheses,
aspect threshold 0.35 and guarded sentiment threshold 0.95 are
unchanged. The local model/tokenizer files and the historical V1,
calibration and alternative Development outputs matched their
recorded SHA-256 hashes. This study used only existing aggregates;
it decoded no real review or prediction and did not access the hold-out.

## Architecture Qualification

A reusable independent head encodes a review once and produces a vector
of learned label logits for that review, normally trained using a
multi-hot target and binary cross-entropy. Independent decisions, such
as sigmoid scores followed by thresholds, permit both multiple labels
and the empty set. "Independent" describes the output decisions, not
an assumption that the categories are statistically uncorrelated.
The checkpoint must include both the encoder and the trained head,
a verified output-label map and documented intended use. An arbitrary
sigmoid attached to an encoder without learned weights is not ready.

The local DeBERTa configuration is a sequence classifier with
`entailment` and `not_entailment` logits for a sentence pair. V1
can output a multi-label *result*, but each category needs a separate
review-hypothesis pair. Batching them is not a single review encoding
with twelve learned project outputs. Pooled NLI, prompted generative
lists, a one-of-N softmax, token taggers and unrelated binary classifiers
are not substitutes for the requested head.

## Local Resources and Public Artifacts

The checked project model store contains the frozen DeBERTa weights
and tokenizer. The default Hugging Face cache contains references for
Qwen3-8B, Whisper, Docling and MinerU families. Relevant cache configuration
references were not readable as local checkpoint files, and no checked
cache exposed a verified app-aspect head. No custom Hugging Face cache
environment override was set; the usual local Ollama, Torch Hub and
ModelScope cache directories were absent. This inventory is bounded to
the project store and checked local caches, not a claim about all models.

The pinned inference environment has Python 3.10.20, PyTorch 2.9.0,
Transformers 4.57.6, tokenizers 0.22.2, safetensors 0.7.0,
SentencePiece 0.2.1 and ONNX Runtime 1.23.2. It does not have
scikit-learn, sentence-transformers or SetFit installed. Package
availability does not imply that task weights are present.

The following findings are based on public model cards, configurations,
weight-file listings and the cited research paper. Sizes are for one
listed weight file, not total repository size or runtime memory.

| Model or research artifact | Architecture and output | Weights / license and availability | Compatibility and cost |
| --- | --- | --- | --- |
| [MoritzLaurer DeBERTa v3 base zero-shot all-33](https://huggingface.co/MoritzLaurer/deberta-v3-base-zeroshot-v1.1-all-33) | English binary NLI, **not** an independent project head | 368.9 MB local safetensors, MIT tag; tokenizer and weights verified against frozen manifest | The existing zero-shot path supports all 12 hypotheses. Local PyTorch/Transformers. 12 pairs/review; prior batched detection ran at 21.7 ms/review on the study GPU. |
| [Cardiff TweetTopic](https://huggingface.co/cardiffnlp/tweet-topic-21-multi) | Shared English RoBERTa and learned independent topic outputs. The [checkpoint config](https://huggingface.co/cardiffnlp/tweet-topic-21-multi/blob/main/config.json) enumerates 19 outputs despite the repository name. **Qualifies architecturally.** | [499 MB PyTorch file](https://huggingface.co/cardiffnlp/tweet-topic-21-multi/tree/main), MIT tag, not verified present locally | One encoding/review with Transformers. Tweet topics are not app aspects; no direct label. Do not download. |
| [SamLowe GoEmotions](https://huggingface.co/SamLowe/roberta-base-go_emotions) | Shared English RoBERTa, 28 learned emotion outputs, [multi-label config](https://huggingface.co/SamLowe/roberta-base-go_emotions/raw/main/config.json). **Qualifies architecturally.** | [499 MB safetensors](https://huggingface.co/SamLowe/roberta-base-go_emotions/tree/main), MIT, not verified present locally | One encoding/review with Transformers. Emotion labels, including its neutral label, identify neither aspects nor their conditional sentiment. Do not download. |
| [Hospitality Aspect-Sentiment BERT](https://huggingface.co/Amey9766/Hospitality-Aspect-Sentiment-BERT) | Author documents an English BERT sentence encoder and three aspect logits with BCE and sigmoid. **Qualifies as described**, not verified as a plug-in checkpoint. | Public [aspect-model file metadata](https://huggingface.co/api/models/Amey9766/Hospitality-Aspect-Sentiment-BERT/tree/main/aspect_model), 438.0 MB safetensors, repository MIT tag, not verified present locally | Exported [config](https://huggingface.co/Amey9766/Hospitality-Aspect-Sentiment-BERT/resolve/8bd813b/aspect_model/config.json) declares `BertForMaskedLM` and no label map. Loading the custom head would need an audited constructor, label order and tokenizer. One encoding/sentence, not measured. Hotel semantics and zero-aspect supervision do not match V1. Do not download. |
| [Jain and Anish app-review classifier study](https://aclanthology.org/2026.aacl-long.230/) | Paper describes learned independent outputs, includes BERT-large and distinguishes prompted models. **The trained classifier design qualifies**; a reproducible released head was not verified in the paper or linked material. | No verified task checkpoint size or weight license; not runnable from the inspected artifacts | Closest domain evidence, but uses a hierarchical feedback taxonomy rather than the project's review-level software/service split. Cost and dependencies for a released checkpoint are unmeasured. |
| [DistilBERT base uncased](https://huggingface.co/distilbert/distilbert-base-uncased) | English masked-language encoder, **not** a trained multi-label head. Suitable as a future frozen backbone only. | [268 MB safetensors](https://huggingface.co/distilbert/distilbert-base-uncased/tree/main), Apache-2.0, not verified present locally | A future trained 12-logit head could share one encoder pass per review in Transformers. Needs separately scoped labeled data; no checkpoint acquisition justified now. |

Only V1 inference cost was measured in the earlier study. One encoding
per input does not establish wall-clock savings across different
encoder sizes, token lengths, devices or sentence counts. Repository
license tags are model-source metadata; publication and source dataset
terms are separate. No unrelated model or external API was invoked.

## Taxonomy Mapping

Direct means the same decision boundary at the same input granularity.
Partial means a narrower source label or one whose decision depends on
extra context; it cannot be scored as a drop-in project label. Combined
means one source label covers multiple project concepts that cannot be
disentangled from its score alone. Unmapped remains unsupported, not a
negative prediction and not an automatic `other` or `unclear`.
No verified foreign head provides a direct map for the whole taxonomy.

| Frozen category | Closest inspected external signal | Feasibility |
| --- | --- | --- |
| functionality | App-study feature-request group | Partial: asks for a change; misses existing capabilities and realized benefits. |
| usability | App-study usability under bug reports or requests | Partial: topic corresponds, but stage-specific intent omits other interface evaluation. |
| reliability | App-study performance/stability and sync/compatibility | Combined: timing, failure and compatibility signals do not isolate incorrect operation. |
| performance | App-study performance/stability | Combined with reliability; no timing-only output. |
| pricing | No compatible output in inspected aspect heads | Unmapped. |
| customer_support | Hotel `STAFF`; app-study supportability | Hotel staff combines support and routine behavior. Supportability is partial: tools or help requests do not establish service response. |
| quality | Hotel `FOOD` and `MAINTENANCE`; TweetTopic learning | Hotel labels are partial/domain-bound; learning-topic mention is not content quality. No direct mapping. |
| fulfillment | Hotel `STAFF` or generic service | Unmapped: contact or conduct does not establish execution of a delivery, booking or refund. |
| personnel_service | Hotel `STAFF` | Partial and combined with support; does not cover ride environment or marketplace conduct reliably. |
| privacy | App-study privacy/security | Partial: includes broad security and is conditioned on feedback intent, not the frozen personal-data boundary. |
| other | App-study residual labels | Unmapped: residuals are defined relative to another vocabulary. |
| unclear | No verified output with this meaning | Unmapped: an unknown or absent label is not an identifiable ambiguous aspect. |

The tweet topic and emotion heads qualify technically but do not supply
an acceptable mapping for any project category. A future partial-label
diagnostic must explicitly list supported categories and must not
compete as a full 12-class replacement. Do not use a model-specific
zero-output case as evidence that a review has no project aspects.

## Data and Calibration Feasibility

Gold v1 contains 80 reviews, 64 aspect-bearing reviews and 97
target-level entries. The existing 61 English Development reviews
provide 62 review/category positives and 12 zero-aspect reviews after
projection. The prior evaluated 16-review hold-out was not inspected.
Fold counts below come from the published study's bound Development
metrics, without loading individual examples.

| Category | Development positive reviews | Positive reviews per existing validation fold |
| --- | ---: | ---: |
| functionality | 11 | 1–3 |
| usability | 8 | 0–2 |
| reliability | 6 | 0–3 |
| performance | 2 | 0–2 |
| pricing | 4 | 0–1 |
| customer_support | 3 | 0–1 |
| quality | 12 | 1–4 |
| fulfillment | 7 | 0–3 |
| personnel_service | 8 | 0–3 |
| privacy | 1 | 0–1 |
| other | 0 | 0 |
| unclear | 0 | 0 |

A compatible pretrained head would need no project training for an
initial transfer check, but no inspected head meets that condition.
An encoder by itself cannot assign the project categories zero-shot
with a learned fixed head. Training a new head is technically possible
as a narrow exploratory prototype, but this sample does not support
a defensible full-taxonomy adaptation claim: zero-support categories
cannot learn positive decisions, and some training folds have zero
privacy or performance positives. Only functionality and quality have
positive examples in every validation fold. One reviewer and repeated
use of the same development set further limit claims.

The 61 reviews can diagnose coverage and roughly probe a single shared
threshold for a compatible model; they do not justify twelve operating
thresholds or probability calibration. Report review-level results with
per-category denominators, abstention and zero-aspect behavior. If a
new head is the chosen route, use a separately scoped, authorized
training corpus with the frozen distinctions, positives for sparse
categories, true zero-aspect examples, and varied applications.
Reserve separate independent evaluation before fitting, and determine
required volume from a per-category learning curve rather than a fixed
annotation quota. Do not expand this Gold set as part of feasibility.

## Recommendation and Stop Point

**No replacement or weight download now.** If independent detection
becomes a separate approved study, first seek a documented compatible
app-review head. If none exists and supervised data are available,
the concrete low-complexity comparison is a frozen English DistilBERT
encoder plus one trained 12-logit sigmoid head, with a shared threshold
initially and the calibrated V1 sentiment head unchanged. That requires
a separate training corpus and evaluation protocol, not a training run
on these 61 reviews. Existing V1 remains the operational prototype.

No suitable local checkpoint was available for a synthetic forward
pass, so no adapter, prediction or performance check was added. A future
contract-only check should use synthetic reviews with multiple labels,
zero labels, contrasting opinions and software/service boundaries.
