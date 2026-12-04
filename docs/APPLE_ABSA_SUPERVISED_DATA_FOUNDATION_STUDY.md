# Apple ABSA: Supervised Aspect Classification Data Foundation

## Executive Summary

**Primary direction: test a rights-cleared, mapped subset of human
annotations, starting with e-commerce pricing, item quality, support and
fulfilled or failed transactions.** The new Trustpilot and retail audits
show that credible service and product signals exist outside app-review
corpora. They also show why these files cannot simply be pooled: they
observe different aspects, use different units and lack verified project
negatives. No examined corpus provides ready-to-train coverage of all 12
categories. Native seven-label UX remains a useful separate software
prototype, not the preferred route to improve the project aspect detector.

**Readiness audit: defer supervised training (decision D).** The v1 CSV
has 2,782 aspect-bearing release IDs out of 3,500; excluding 718 all-blank
aspect rows reconciles the row count, not the paper's polarity totals.
No verified category-absence examples or internship training grant were
found. The four-category subset is not trainable as proposed, even with
Retail supplementation. The strongest fallback that preserves the analytical
objective is a local teacher and lightweight student on authorized
in-domain data, contingent on a teacher quality check; direct LLM
inference is a supplementary comparison, not supervised training.

**PU feasibility: decision B, potentially viable but not ready to train.**
The release does not identify which true positives are observed or how
common each project category is in the eligible population. The 718
all-blank records are not verified zero-aspect reviews. PU does not
change the readiness audit's decision to defer training.

The [Category-Level V1 reference](APPLE_ABSA_BASELINE_FINAL_REPORT.md) is
unchanged: local whole-review DeBERTa v3 NLI, original 12 hypotheses, aspect
threshold 0.35, sentiment threshold 0.95, neutral suppressed only when
positive or negative also passes, and no target extraction. The 61-review
development results remain internal: 50.9% aspect micro-F1, 57.4% supported
aspect macro-F1, 58.3% Oracle sentiment macro-F1 and 45.9% joint micro-F1.

## Discovery and Audit Method

We traced the five named corpora to author or publisher records, checked
release metadata and actual file schemas, and screened nearby software
feedback corpora for English user text, human category labels, reusable
identities and documented rights. Generic polarity, rewritten review and
issue-intent datasets were not treated as aspect ground truth. Definitions
were compared with the [frozen annotation guidelines](APPLE_ABSA_ANNOTATION_GUIDELINES.md),
not with the category names alone. This is a bounded feasibility audit, not
a systematic literature review or a new annotation exercise.

The seed was `apple-absa-external-audit/v1`. CSV audits used the first
524,288 bytes of each AWARE review file and the first 262,144 bytes of the
REV4RE portion; incomplete trailing CSV records were excluded. The AWARE
metadata file was read in full. CSV data-record ordinals start at 2
(header first). The UX workbook was the smallest published tabular unit;
the 1,515,056-byte file was parsed in memory, the publisher MD5 matched,
and only aggregate counts and selected rows were retained. No full review
file was persisted. See the source-specific selection rules below.

The private local manifest binds source URLs, observed byte ranges and
digests, exact schema, selection rules, original row identities and mapping
diagnostics. Only aggregate results are included here. These strata are
diagnostic, not prevalence samples; CSV prefixes especially can reflect
publisher ordering. No dataset was used for training.

## Source Comparison

| Source | Scope and actual unit | Annotation and quality evidence | Disposition |
| --- | --- | --- | --- |
| [AWARE deposit](https://zenodo.org/records/5528481), [authors' paper](https://pure.kfupm.edu.sa/en/publications/aware-aspect-based-sentiment-analysis-dataset-of-apps-reviews-for/) and [author thesis](https://eprints.kfupm.edu.sa/id/eprint/141985/1/Nouf_Alturayeif_MS_Thesis.pdf) | 11,323 publisher-reported English sentence instances, not unique reviews; Apple; productivity, social networking and games | Domain-specific aspects, positive/negative pairs, term tags outside games. Expert taxonomy review and crowd quality controls; the reported 98% is term validation, not agreement on categories or offsets. | Apple-domain comparison; partial supervision under project categories |
| [Multi-Domain UX App Review Corpus](https://zenodo.org/records/22370774) | 10,011 English reviews and distinct release IDs; 35 apps, 22 domains; Google Play | Seven review-level binary flags; one review-level sentiment. Two independent annotators and consensus; reported Krippendorff's alpha 0.84 on 500 deliberately difficult cases, not an estimate of agreement with our taxonomy. | First source for the native software-feedback prototype, subject to reuse and label checks |
| [Lu and Liang, EASE 2017](https://doi.org/10.1145/3084226.3084241) | Paper: 4,000 annotated English sentences, 2,000 each from iBooks (Apple) and WhatsApp (Google Play). Later linked workbook: 1,278 labeled rows; unique parent count not verifiable. | Three reviewers independently piloted 200 sentences; two annotated the rest and resolved disputes with the second author. Paper reports 88% raw agreement and splitting 44 multi-type sentences into singly labeled material for experiments. No aspect sentiment. | Partial historical material, without review-level traceability |
| [REV4RE paper](https://doi.org/10.3390/app16167997) and [released portion](https://github.com/waadalhoshan/Req-from-AppReview/tree/main/dataset) | Paper: 84,721 reviews from Apple and Google Play, 20 apps and 13 app categories; inspected release portion is not the documented full filename | One requirements-relevance label per review. Five annotators, independent expert check on 250 sampled reviews, mean kappa 0.74, discussion and further adjudication. | Auxiliary task only, not aspect supervision |
| [SCARE release](https://romanklinger.de/scare/) and [paper](https://aclanthology.org/L16-1178/) | 1,760 German Google Play reviews; 2,487 aspects and 3,959 evaluative spans | Four annotators, Fleiss' kappa 0.72; links aspects and evaluations, not frozen English categories. | Annotation-method reference only |

An additional screen found [Bagies's security-review corpus](https://github.com/tbagies/transformer-security-review-classifier)
([paper](https://doi.org/10.1109/ACCESS.2026.3692620)): 10,916 reported
expert-validated reviews assembled from earlier datasets. The released CSV
header contains a single `label` alongside review/preprocessed text; no
separate privacy output or original app/review identity was found in that
file's header. Broad security is not privacy. [RARE](https://zenodo.org/records/13939427)
is a [review-refinement corpus](https://aclanthology.org/2024.emnlp-industry.44/),
not a release of original human aspect labels. [SURF](https://www.ifi.uzh.ch/en/seal/research/projects/SURF-MobileData.html)
has maintenance topics and intention labels worth tracing if a later
rights-cleared release establishes row-level human labels and provenance.
Neither additional dataset was added to the proposed training pool.

## Actual Annotation Inspection

### AWARE

Inspected the comprehensive file, three domain files and field dictionary.
In the bounded domain files, select nine rows per domain by rotating
lexically sorted categories; rank rows within each category by SHA-256 of
compact JSON containing the seed, filename stem, app, review ID, sentence
ID and record ordinal. Add the three lowest-ranked `N/A` category rows
from the comprehensive prefix: **30 sampled annotations or non-opinion
rows**, with an additional grouping diagnostic. The comprehensive and
domain exports overlap and must not be stacked.

| Inspected prefix | Rows | Distinct review keys | Distinct sentence keys | Reviews with multiple source categories | Positive / negative / N/A rows |
| --- | ---: | ---: | ---: | ---: | ---: |
| Comprehensive, productivity only in this byte window | 529 | 455 | 513 | 44 | 249 / 267 / 13 |
| Productivity opinions | 532 | 456 | 515 | 46 | 255 / 277 / 0 |
| Social Networking opinions | 581 | 483 | 550 | 59 | 178 / 403 / 0 |
| Games opinions | 388 | 255 | 388 | 75 | 192 / 196 / 0 |

Each prefix covered six named apps within its observed domain. The grouping
audit used `(domain, app, review_id)` and added `sentence_id` for sentence
identity. Full title/body were consistent within observed review keys;
multiple rows can describe one sentence, and reviews can contain several
categories. For later use establish canonical app identity and cross-file
deduplication before any split. Preserve multiple term/polarity rows in
provenance, then union only accepted positives at review level. A
`FALSE` `is_opinion` or `N/A` sentence does not make its parent a
zero-aspect review. Twelve groups in the comprehensive prefix had only
non-opinion rows *in that window*; none establishes a project negative.

All 17 explicit terms in the sampled Productivity and Social Networking
rows matched `sentence[from-1:to-1]` exactly as Unicode code-point
slices. None matched the unchanged zero-based half-open slice, and only
four matched the converted slice of the complete review body. Games
omits term/offset columns. The result supports a one-based half-open
sentence convention in this sample only. It is not semantic evidence
validation or a license to use those offsets on a project review body.

### Multi-Domain UX

Inspected 29 rows across 20 apps and 17 domains. Each single flag,
multi-flag, residual-overlap and zero-flag case formed a separate stratum.
Rank by SHA-256 of compact JSON containing the seed, corpus token,
domain, review ID and workbook row; rotate domains within each stratum
in SHA-256 order, then rotate strata. Two deliberately included boundary
rows represent the sole zero-flag and sole residual-with-other case.

The complete workbook has 2,903/10,011 rows (29.0%) with at least two
flags, one all-zero row and 7,107 single-flag rows. There are 10,010
distinct exact review texts before cross-source normalization. The flags
are independent fields and review polarity is a single column (2,434
positive, 5,390 negative, 2,187 mixed); it is not aspect sentiment. The
workbook has no aspect evidence spans or title column and no identifiable
anomaly-flag columns among its 16 fields, despite the deposit description.
The deposit refers to a separate guideline supplement; the workbook does
not contain it. Flag semantics below are therefore evidence from the
published description and observed usage, not confirmed full codebook rules.

Sampled rows support a distinction between software delay and crashes
even when both occur in one review. But observations also included
connectivity failure inside the performance flag, non-software experience
inside enhancement, and monetary and usability dimensions inside the
residual bucket. That bucket is neither a reliable negative class nor
synonymous with `other`.

### REV4RE and Restricted Sources

The documented `rev4re.csv` URL returned 404; the repository instead
listed `dataset portion.csv`. The bounded prefix had 364 distinct IDs
from two apps (175 explicit, 108 implicit, 81 irrelevant). We inspected
seven records per class after SHA-256 ranking by seed, corpus token, ID
and record ordinal. The observed `RivewRelevance` column is single-valued.
The `category` field is app domain; the sentiment fields do not bind
polarity to independent aspects. No columns encode the 14 framework
characteristics as separate row labels. The paper's adjudication and
the sample both show why requirements relevance is orthogonal: interface
or functional issues can coexist with pricing, and an irrelevant review
can still describe a specific app or service experience. Paper prose and
Table 7 do not assign the same shares to implicit and irrelevant; the
bounded audit does not settle full-corpus prevalence.

The [2017 paper's tool link](https://github.com/oklahomaok/AppStoreReview)
returned 404. A [later replication package's source list](https://raw.githubusercontent.com/jsdabrowski/REFSQ-2026/main/dataset/dataset.txt)
points to an accessible archive containing `Classification Results on the Dataset.xlsx`.
The workbook has 1,278 populated rows (1,264 distinct exact sentence strings):
432 usability, 587 reliability, 121 performance, 119 portability and 19
security. The first four counts match the paper, but the workbook adds a
security sheet and lacks the paper's FR and Others groups. No original app
or parent review identity appears in the five sheets. This is not the
canonical 4,000-sentence release. A 20-row audit took the four lowest
SHA-256 ranks per sheet over compact JSON of seed, sheet, row and row ID.
Observed delay and data-loss cases support narrow software mappings,
whereas portability spanned unsupported environments, latency and failures.
Some security rows explicitly concern personal-data control, not all.
SCARE's public download contains annotations only; no password-protected
text was obtained.

## Taxonomy Compatibility

**Partial**: only an explicitly supported subcase transfers. **Combined**:
one source tag blends multiple project decisions and is not automatically
expanded. **Incompatible**: answers a different annotation question.
**Unmapped**: no supported transfer. A direct mapping would require verified
equivalence without reading an individual row to resolve its meaning.
None was released as a blanket rule. Source meanings below are
paraphrases; where a full decision rule was unavailable, wording describes
the documented label scope or observed usage and confidence is limited.

| Source label and scope | Relationship and project category | Evidence and boundary |
| --- | --- | --- |
| AWARE `cost`: expense or value | Partial, `pricing` | Strong for explicit price, fees or monetary value; games usage includes purchase intent without an explicit price judgment. |
| AWARE `reliability`: failures, loss or erroneous operation | Partial, `reliability` | Strong for crashes, data loss and incorrect state. Keep app failure distinct from outside service or network causation. |
| AWARE `usability` / `learnability`: app interaction versus understanding or mastering gameplay/challenges | Partial, `usability` | Strong only for interaction effort or learning the controls. The game label extends to game difficulty, and sampled usage includes a request for a capability; pedagogical quality is different. |
| AWARE `effectiveness`: achieving goals or software functions | Combined, `functionality` / `quality` or unmapped | Named capabilities align; general outcomes or educational effectiveness are not a uniform functionality label. |
| AWARE `compatibility`: integration or interoperability | Combined, `functionality` / `reliability` | Available integration and broken integration differ; an observed app-topic label also encompassed unrelated response context. |
| AWARE `efficiency`: time/resource use or execution | Combined, `performance` / other or unmapped | Software delay aligns, but data consumption, sync errors and crashes do not imply latency. Do not route the remainder to project `other`. |
| AWARE `security` / `safety`: protection or risk | Partial, `privacy` only with personal-data evidence | Low confidence as a source-wide rule. Access and settings failures or a safety topic are not by themselves about control of personal data. |
| AWARE `aesthetics` / `enjoyability`: visuals or enjoyment | Combined or unmapped | Visual appeal, interaction and content are distinct. Only independently supported product/content quality can map to `quality`. |
| AWARE `general` / `N/A`: broad category or missing opinion category | Incompatible with `other`, `unclear` or zero aspects | A residual label can hide a specific feature. An unlabeled sentence is not an exhaustive negative for the review. |
| UX `usability` / `user interface`: interaction and interface | Partial, `usability` | Interaction effort, layout and accessibility align; content, feature availability and cosmetic preference do not automatically align. |
| UX `performance`: software execution behavior | Partial, `performance` | Observed clear loading delays, but also connectivity problems. Require latency or responsiveness, not malfunction. |
| UX `stability & reliability`: software stability and failures | Partial, `reliability` | Strongest software mapping in the workbook when text identifies failure, crash or state error. Keep real-world service separate. |
| UX `Enhancement Requests`: requested changes | Partial, `functionality` | Explicit capability requests qualify; UI changes, bug fixes and service requests cannot be mapped by flag alone. No polarity inference from the request. |
| UX `External Issues`: issues outside the corpus's UX boundary | Combined, no automatic mapping | Can contain support, fulfillment, privacy, personnel, pricing or product signals; the flag does not identify which. |
| UX `not related ux`: out-of-UX residual | Incompatible as an aspect or zero-aspect decision | Observed overlap with a positive flag, and residual text can describe transaction fees or an experience our guidelines include. |
| NFR `usability`, `reliability`, `performance`; paper `FR` | Partial, `usability`, `reliability`, `performance`, `functionality`, respectively | Linked worksheet examples support layouts, data loss and latency, but usability also covers content requests. FR has definition-level support only; no released rows verified. |
| NFR `portability`, `security`; paper `Others` | Combined, partial, incompatible, respectively | Portability cross-cuts integration, delay and failure. Only explicit personal-data control can support `privacy`. Others is not project `other` or a zero-aspect label. |
| REV4RE `explicit`, `implicit`, `irrelevant`; SCARE span relations; Bagies binary security | Incompatible as direct project categories | Intent, text relations and broad security do not amount to exhaustive review-level aspect decisions. |

Two synthetic boundary checks illustrate the policy: "Search works but
takes ten seconds" supports software `performance`; "Search never returns
results" supports `reliability` if the operation fails. "The courier
never arrived and the help desk did not reply" can independently support
`fulfillment` and `customer_support`. It does not justify
`personnel_service` without evidence about conduct or the service
environment.

## Usage Conditions and Provenance

This is a project reuse gate, not a legal determination. Access to an
artifact or a paper's training experiment is not a grant to this project.

| Source | Deposit and annotations | Review text, training and retention | Status |
| --- | --- | --- | --- |
| AWARE | [Zenodo record API](https://zenodo.org/api/records/5528481) reports `cc-by-4.0`; the rendered page did not show a useful license value. [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/legalcode) permits sharing and adaptation of the licensed material with attribution, license reference and change indication when shared. | Apple review text and extraction rights are distinct from the depositor's rights. No separate grant covering embedded third-party text, project training, model retention or release was verified. Ask whether the grant covers annotations and text, with what authority and what restrictions, if any, on noncommercial training and retained/released weights. | `conditional_or_permission_required` |
| UX | Zenodo mixed-rights notice identifies author-owned annotation/derived material, not an unconditional license for that layer. No standard license ID in the record response. | Reviews originate in [Buhai's Play Market corpus](https://www.kaggle.com/datasets/dmytrobuhai/play-market-2025-1m-reviews-500-titles). The depositor reports MIT on Kaggle, but the [original collector's data card](https://huggingface.co/datasets/dmytrobuhai/play_market_2025_1m_reviews_500_titles) states educational/research collection and says not intended for commercial use. Do not choose one statement over the other. Confirm annotation and text licenses, upstream notice and attribution, whether local supervised research training is allowed, and whether weights/predictions may be retained or distributed. | `conditional_or_permission_required` |
| Lu and Liang | No verified license for author annotations or the later linked workbook; the replication software's MIT license is not a grant for linked data. | Apple and Google Play scraping described by the paper; original tool inaccessible. Ask for canonical labeled release, parent identity and annotation/text reuse terms, including training, attribution and artifact retention. | `unclear` |
| REV4RE | [Repository MIT license](https://github.com/waadalhoshan/Req-from-AppReview/blob/main/LICENSE); the paper describes a research training use, not a separate third-party grant. Preserve notice where MIT applies. | Apple and Google Play collection, filtered and deduplicated by authors. Confirm whether the full release and annotations are covered and whether third-party text, private training/retention and model release are allowed. No taxonomy-compatible training recommended even if resolved. | `conditional_or_permission_required` |
| SCARE | Cite the corpus paper as requested. Annotation-only file is public; no blanket training/redistribution grant verified. | Review text acquired from Google Play. Author asks for use description and explicit non-redistribution before access. Training and derivative retention not verified; no request made, German out of scope. | `not_suitable` |

Bagies lists CC BY-NC-ND 4.0 for the repository. Multiple upstream review
sources require separate checks, and the binary supervision does not solve
our privacy category. RARE and SURF were screened out of this training
proposal; no rights clearance is asserted for them.

## Coverage and Integration Feasibility

| Project category or group | Observable external support before rights and quality gates |
| --- | --- |
| `usability` | UX has 3,472 usability and 319 interface flags (overlap possible); AWARE opinion prefixes contain 368 usability/learnability rows. These are counts for the listed flags, not cross-source deduplicated positives. |
| `reliability` | UX 3,850 stability/reliability flags; AWARE opinion prefixes 137 reliability rows. Broken integrations outside those labels need separate checks. |
| `performance` | UX 653 performance flags and AWARE 93 efficiency rows in opinion prefixes; both overcount software latency. |
| `functionality` | UX 643 enhancement flags and AWARE effectiveness/compatibility rows (249 in opinion prefixes) offer context-filtered signals, not complete coverage of available and missing capabilities. |
| `pricing` | AWARE 108 cost rows in the three opinion prefixes, with currency, price or monetary-value evidence needed. UX has no dedicated flag. |
| `privacy`, `quality` | Isolated context-dependent signals; no defensible category-wide count or released mapping verified. |
| `customer_support`, `fulfillment`, `personnel_service`, `other`, `unclear` | No transferable automatic supervision demonstrated; incidental mentions are not labels. |

The most defensible current approval count is **zero training-ready
records**, not zero useful rows. For **triage only**, 6,028/10,011 UX rows
(60.2%) have at least one of the first four software flags. A further
392 (3.9%) have enhancement without any of these; the remaining 3,591
(35.9%) stay unmapped under this screen, including 1,139 with External
Issues and neither type of software flag. These are overlapping label sets
but disjoint row buckets. They do not estimate mapping precision. For
AWARE, 955/1,501 (63.6%) of audited **opinion-prefix rows** carry
usability, learnability, reliability, cost, efficiency, effectiveness or
compatibility; 546/1,501 (36.4%) remain unmapped in the initial screen.
This excludes optional security/content review and is not a full-corpus
estimate. Whole-corpus app count, unique reviews, per-category support and
mapping fractions for AWARE are not inferred from byte prefixes. The
4,000-sentence NFR paper's release counts were 432 Usability, 587
Reliability, 121 Performance, 558 FR, 119 Portability and 2,183 Others;
no verified transferable percentages. REV4RE and SCARE contribute no
automatically mappable project labels in this study.

If cleared, combine AWARE and UX only through a versioned mapping with
explicit observed-positive, observed-negative and unknown states.
Preserve dataset/version, source app identity, original review and
sentence IDs, raw source labels, mapping decision and provenance. Union
positive signals within verified same-review groups; mask missing,
incompatible and unresolved labels. A masked loss with only positives
does not teach a usable negative decision boundary. Use negatives only
from coverage-verified exhaustive labels or a separately approved,
validated supervision method. Do not train away `other`, `unclear` or
true zero-aspect handling through imputed negatives. Normalize text
for fingerprinting only; preserve original text for inference and any
source offsets. Cluster near-duplicates, translated/syndicated copies and
versions before splitting. Measure accepted positives, verified negatives,
app coverage and rejection rates per category first. Plan learning curves
by unique reviews, app diversity and rare-category support, not raw rows.

## Native Taxonomy vs. Custom Taxonomy

**AWARE native.** Its domain-specific labels support analysis of expressed
app opinions, such as workflow friction, failures, cost, and game experience
within the domains where the authors define those labels. It is the closer
platform match and preserves aspect-conditioned positive/negative polarity,
but polarity negatives are not negatives for aspect detection. Across the
bounded opinion files, productivity and social networking use `usability`,
whereas games uses `learnability` and other game concepts. A shared spelling
such as `efficiency` does not establish one stable software-latency label.
The original paper and thesis describe the derivation, but the release
dictionary does not specify exhaustive review-level labeling or cross-domain
negative semantics. Positive category rows can be grouped as observed
review-level positives after identity validation; the resulting union is
partial unless all relevant sentences and aspects were covered. Neither
unobserved categories nor non-opinion sentences supply review-level negatives.
The existing windows and overlap between exports do not justify full-corpus
positive/negative counts. For a native experiment, keep domain identity and
a frozen label inventory per domain. Do not treat a new app outside these
domains as if one of those inventories were already validated for it.

**UX native.** The same seven review-level flags are used across the 22
source domains. That supports routing app feedback about interaction,
interface, slow software, failures and requested changes, with coarse
external/residual context. Constant columns do not establish label consistency
or generalization across domains. The prior audit found a connection failure
tagged as performance and non-software experiences under enhancement or
residual labels. Those are effects of annotation scope or noise that native
training does not remove. The author's reported agreement is for a
deliberately difficult subset, not per-label or cross-domain agreement.
The release has structurally complete flags; it does not by itself confirm
each zero is a deliberate negative. Sentiment is review-level and no
aspect sentiment, project-grade zero-aspect status or evidence span follows
from the UX flags. Original paper definitions, not names or transferred
Gold labels, must govern evaluation.

| Exact UX workbook flag | Observed 1 | Observed 0 |
| --- | ---: | ---: |
| `usability` | 3,472 | 6,539 |
| `performance` | 653 | 9,358 |
| `user interface` | 319 | 9,692 |
| `stability & reliability` | 3,850 | 6,161 |
| `Enhancement Requests` | 643 | 9,368 |
| `External Issues` | 1,869 | 8,142 |
| `not related ux` | 2,452 | 7,559 |

Each row sums to 10,011; columns are not mutually exclusive across labels.
These are release flag counts, not licensed, deduplicated or independently
verified positive and negative training counts. In particular, the single
all-zero row and the single residual co-occurrence require an explicit source
rule or exclusion policy, not a silent rewrite. Overall counts do not prove
support in app-disjoint splits; interface, performance and requests deserve
early per-app support checks. Do not copy `review_score`, source sentiment
or domain into the initial text classifier as proxy labels.

## Initial App-Corpus Strategy Comparison

This comparison records the earlier app-corpus-only assessment. Its
native UX preference applies only to the separate software-feedback task;
the later cross-domain comparison governs the overall recommendation.

| Strategy | Supervision and preparation | Business and comparison trade-off | Decision |
| --- | --- | --- | --- |
| A. Full custom output | Highest mapping and annotation cost; both corpora leave service labels largely unobserved. Verified negatives and inputs covering the full project vocabulary would be needed; masking all missing labels is not enough. | Preserves the most business coverage in principle. Full-taxonomy V1 comparison would be valid only against a new, exhaustive project-taxonomy reference. | Do not pursue for this prototype. |
| B. One native vocabulary | UX already provides review IDs and seven flags. After rights and rule checks, deduplicate, assess support and conflicts, and split by canonical app. AWARE native, separately, would require grouping and domain-specific coverage decisions, including when labels can be negative. | UX prioritizes software triage, not general consumer experience; Google Play to Apple transfer remains untested. Neither native output has a directly comparable historical V1 F1. | Preferred within the separate native software task. Do not merge native corpora. |
| C. Compatible project subset | Start by checking `usability` and `reliability`; neither is yet cleared for automatic training. `performance` mixes with failure; `functionality` is not equivalent to requests and `pricing` has no dedicated UX flag. Fewer mappings reduce scope, but still require trustworthy negatives and boundary checks. | Preserves project semantics and permits a like-for-like projected V1 comparison. Loses service coverage without gaining evidence that the retained labels are ready. | Prefer only for a later, explicitly like-for-like detector study if both positive and negative transfer are validated. |
| D. Hybrid | Native UX output cannot be combined with V1 without translation. Even a project-subset model needs fixed category ownership or a conflict policy, validation of overlapping confidence, and duplicate and disagreement accounting. Errors can propagate through routing and sentiment conditioning. | A combined output could preserve software and service aspects, but consumes two model paths, two calibration/monitoring surfaces and a joint frozen evaluation. More coverage alone is not evidence of a net gain. | Defer until a compatible standalone classifier shows an independent benefit. |

## Business Coverage and Trade-offs

These are application use cases, not an estimate of label prevalence in the
portfolio. As context, the published Gold v1 aggregates contain 43 of 97
aspect entries in functionality, usability, reliability and performance
combined, versus 54 in pricing, support, quality, fulfillment, personnel
service and privacy. The 43 are a broad software group, **not** a coverage
estimate for native UX. Gold is app-balanced, not a population sample.

| Portfolio | What native UX could usefully triage | What remains material but deferred in supervised output |
| --- | --- | --- |
| Todoist and Microsoft To Do | Workflow navigation, confusing controls, slow response, sync or state failures, missing feature requests | Available capabilities are not exhaustively labeled. Subscription value, support escalation and personal-data control need distinct analysis. |
| Duolingo and Khan Academy | Navigation, app stability and responsiveness, exercise-access or feature requests | Teaching quality, course content and learning outcomes are not interface usability. Pricing and support must not disappear into UX residuals. |
| Amazon Shopping and Etsy | Finding listings or orders, checkout and return interface friction, software failures | Product quality and authenticity, price, delivery/refund execution, seller conduct, support and privacy are separate operational questions. |
| Uber and Lyft | Ease of booking, slowness, and incorrect software state | Ride price and corrections, executed or cancelled rides, driver or vehicle experience, support and privacy are not interchangeable with software issues. |

The supervised task can deliver useful software issue and improvement
triage for all eight apps, subject to independent validation. It deliberately
does not answer which marketplace, education or transport services perform
well, which account-data practices are troubling, or what sentiment applies
to each aspect. Keep the frozen V1 available separately for broader research;
do not imply that a missing UX prediction means a customer has no complaint.

## Practical Data Availability

**Verified again from the source records:** the AWARE API declares
`cc-by-4.0` and lists only the five audited CSVs; the UX API lists one
workbook, no standard license ID, and no linked guideline identifier. The
UX deposit describes 17 decision rules and points to a paper supplement;
the full rules could not be verified from that record or the available
author material. The public API's open-access status resolves file
availability, not permission to reuse annotations or underlying text.
No source records were re-sampled for this follow-up.

- **AWARE:** Attribution, a license reference and indication of changes
  when sharing licensed material are ordinary [CC BY conditions](https://creativecommons.org/licenses/by/4.0/legalcode),
  not a research-only restriction. The grant only covers rights the
  licensor can grant. The paper documents supervised research use by its
  authors but does not settle this project's permitted use of embedded
  Apple review text or resulting artifacts. The absence of a separate
  reference to model training is not itself a prohibition; unresolved
  scope and authority are the reason to hold use.
- **UX:** The [original collector's card](https://huggingface.co/datasets/dmytrobuhai/play_market_2025_1m_reviews_500_titles)
  describes educational/research collection and says the data is not
  intended for commercial use. This is a published limitation on intended
  use, not evidence that a particular downstream nonprofit or contractual
  use is cleared, and not by itself an adjudicated license clause.
  The reported Kaggle MIT indication and UX mixed-rights notice do not
  resolve third-party review rights or establish permission for the UX
  annotation layer. Separate private local training and checkpoint retention
  from distribution of weights, predictions or review text. Public artifact
  distribution is not needed for the proposed prototype and stays out of scope.

**UX curator identity, retained for the separate software route.** The
[dataset record](https://zenodo.org/records/22370774) identifies Asmaa
Abdelraheem at Beni-Suef University. The [deposit metadata](https://zenodo.org/api/records/22370774)
links her [ORCID](https://orcid.org/0009-0002-8469-7820); neither the deposit
nor the public ORCID record provides a direct email. The
[university contact office](https://www.bsu.edu.eg/Content.aspx?cat_id=1&lang=en&side_id=68)
is a verified institutional forwarding route, not the curator's inbox.

If the separate UX task is later pursued, the remaining bounded check is to
verify the meaning of zeros and report per-label positive/negative support
on deduplicated, app-disjoint splits. That check can reuse existing source
labels; it does not require a new project annotation round. Treat ambiguous
rows as unknown or excluded only under a documented rule.

## Cross-Domain ABSA Dataset Investigation

The two author-published CSVs were parsed locally in memory to verify the
release and obtain aggregate counts. Only bounded selections and manifests
were retained privately. Sampling ranked rows by SHA-256 with seed
`apple-absa-cross-domain-audit/v1`, source, shop and `Card_id` (Trustpilot)
or country and city (Retail), and CSV record ordinal. Two fixed passes
took one unused nonempty row per native label, with deterministic
fill where needed. This is coverage-oriented inspection, not a random
estimate of mapping precision. No source-site collection was performed.

**Trustpilot e-commerce.** [Davoodi et al., sections 3.1–3.2](https://link.springer.com/article/10.1007/s10660-025-09948-4)
describe five shops, 14 review-level categories, two authors labeling
independently then resolving disagreement and filtering reviews without
usable in-scope opinions. No numerical agreement for that review-level
release was verified. The [Figshare v1 deposit](https://doi.org/10.6084/m9.figshare.24980994.v1)
has one downloadable CSV matching the publisher MD5. We observed 3,500
distinct release `Card_id` values and five `shop` values; the ID is not
verified as a source-platform identifier. There are 2,782 rows with a
nonempty aspect, 718 with none, and 1,737 with multiple. Body-only exact
distinct values number 2,357 including empty bodies, so a count of body
strings is not a count of unique reviews; some usable content is in the
title. The CSV has 3,806 positive and 2,466 negative category assignments,
versus the paper's 3,850 and 2,387. The release totals therefore do not
reproduce the paper's polarity totals. `1.0` and `0.0` encode polarity
on aspect-present rows, not presence and absence. Blanks and the 718
excluded rows are not project negatives. No released evidence offsets
or separate assessment status were found in the CSV.

We inspected **28 rows across all five shops**. Concrete price/value,
item condition, support contact, delivery and refund execution were
represented; annotations sometimes missed a textual dimension or
assigned an unexpected label. `Shipping` covers execution, costs and
tracking information; `Return_process` covers convenience, costs and
execution; `Refund_process` includes handling and speed. A support-contact
failure is not a failed refund. `App_experience` also tagged broad
shopping experience; it is not a software-category inventory. This is
the strongest source to pursue for narrowed commerce signals, not a
verified mapping for every row.

[Figshare API v1](https://api.figshare.com/v2/articles/24980994/versions/1)
returns null license fields. The article's open-access license is not
permission for the CSV's underlying reviews. [Trustpilot consumer terms](https://legal.trustpilot.com/for-reviewers/end-user-terms-and-conditions)
explicitly restrict mining its platform, including AI development,
without express permission. The applicable basis for downstream reuse of
this historical third-party deposit was not verified. Treat annotations,
review text and private checkpoint retention separately; no training use
approved.

**ABSA Retail Corpus.** [Silcenco et al., section 3 and Table 3](https://aclanthology.org/2025.icnlsp-1.19.pdf)
describe authors' manual labeling of Google Maps reviews from physical
retail locations; 10% double-coded and reported Krippendorff alpha 0.71.
The [pinned labeled CSV](https://github.com/Responsible-NLP/ABSA-Retail-Corpus/blob/51d1b17c2e9cd6fb7253db5588d093081eb4863c/data/labeled_dataset_with_all_reviews.csv)
has 10,814 rows, of which 1,513 have `language=en` across nine countries.
Those rows contain 1,390 exact text values, 705 multi-labeled rows and
15 all-empty label rows; neither English validation nor uniqueness is
guaranteed. The release has location, timestamp, text and stars but no
original review or store identifier and no offsets. Populated labels
specify positive, negative or neutral sentiment; native blanks do not
establish project-level absence. The eight source categories are
`product` (assortment, display and item quality), `service` (staff,
assistance and hospitality), `brand` (overall perception), `price`
(cost/promotions), `store` (location and atmosphere), `online`
(online ordering), `return` (return experience) and `general`
(overall feedback without a specific target).

We inspected **26 rows flagged English, from seven countries**. At least
two were clearly not English; an all-empty row expressed both price and
service feedback. `service` groups ordinary staff conduct with help,
return handling and problem resolution. Explicit staff behavior is useful
for `personnel_service`, but label-only transfer would confuse it with
`customer_support`. Physical fashion retail is not transportation or
app-mediated service; different actors, interfaces and operating outcomes
need separate evaluation. No repository dataset license was verified.
The [Google Maps end-user terms](https://www.google.com/intl/en_US/help/terms_maps/)
limit copying and bulk reuse; [Platform terms](https://cloud.google.com/maps-platform/terms)
also restrict training with Platform content. These are different access
regimes, not a determination that a particular provision applied to the
authors' collection. No downstream training grant for this release was verified.

**Bounded secondary screening.** [SemEval 2014](https://aclanthology.org/S14-2004/)
uses laptop/restaurant sentence terms with polarity, but coarse category
detection in restaurants rather than a shared laptop category task.
[SemEval 2015](https://aclanthology.org/S15-2082/) uses entity–attribute
and polarity tuples for restaurant/laptop reviews with sentence-level
annotation; hotel is a separate out-of-domain evaluation, not another
aligned training partition. [SemEval 2016](https://aclanthology.org/S16-1002/)
adds multilingual, multi-domain sentence/review subtasks. Restaurant
`SERVICE#GENERAL` is useful boundary evidence, not proof of a driver
conduct label. Laptop hardware reviews do not establish software latency.
Shared-task access does not resolve this internship's training terms;
these years were screened from the authors' documentation, not pooled
or privately sampled.

[E-ABSA20K](https://aclanthology.org/2026.findings-acl.892/) is not a
20,000-row independently human-labeled corpus. The paper describes a human
seed plus multi-LLM labeling, voting and judge verification across four
Southeast Asian e-commerce product domains; outputs are review-level
target/aspect/opinion/polarity quads grounded in text, not verified
frozen-project categories or exact offsets. The authors report improved
quad extraction using a separate propose-and-verify inference method,
with additional runtime and remaining noise. The paper states research-only
release intent; no usable dataset download or binding reuse terms were
verified. No row inspection or new targeted corpus search was undertaken.

## Complementary Category Coverage

All counts below are source-level **aspect-present** ceilings, not mapped
positives or deduplicated training records. Neither cross-domain source is
cleared for training; AWARE and UX retain their earlier conditions. Verified
negative support under the frozen project definitions is **not established
for any row below**. Trustpilot polarity-negative and retail sentiment-negative
entries are positives for category occurrence.

| Frozen category | Best observed source signal and unit | Relationship, evidence or remaining gap |
| --- | --- | --- |
| `functionality` | UX `Enhancement Requests` 643 reviews; AWARE `effectiveness` / `compatibility`, 249 opinion-prefix annotations combined | Partial/combined. A concrete requested capability can transfer; software faults and retail `App_experience` do not. Available capabilities remain undersupervised. |
| `usability` | UX `usability` 3,472 and `user interface` 319 review flags, with overlap; AWARE 368 usability/learnability prefix rows | Partial. Navigation and interaction effort align; learning outcomes and checkout execution do not. |
| `reliability` | UX `stability & reliability` 3,850 review flags; AWARE `reliability` 137 prefix rows | Partial. Crashes or incorrect state align; delivery and connectivity cause are not automatically software defects. |
| `performance` | UX `performance` 653 review flags; AWARE `efficiency` 93 prefix rows | Partial/combined. Clear software delay transfers; crashes, bandwidth and shipping delays do not. |
| `pricing` | Trustpilot `Pricing` 465 review rows; Retail `price` 266 English-flagged review rows | Partial with the closest definitions. Discount and value feedback transfer; some apparent polarity or context mismatches and charges embedded in `Shipping` remain. |
| `customer_support` | Trustpilot `Customer_service` 649 review rows; Retail `service` 801 English-flagged rows, shared with personnel | Partial/combined. Explicit help, complaint handling or unanswered contact aligns; ordinary employee conduct does not. |
| `quality` | Trustpilot `Item_quality` 745 review rows; Retail `product` 440 English-flagged review rows | Partial/combined. Defect/material evaluations align; assortment is not item quality. Educational content and learning outcomes remain unsupported. |
| `fulfillment` | Trustpilot `Shipping` 1,515, `Refund_process` 278, `Return_process` 201, `Delivered_product_status` 212 review rows, with overlap; Retail `return` 14 English-flagged rows | Combined. Keep explicit delivery, refund or return execution; exclude fees, general policy, interface or support-only feedback. Booking and ride fulfillment not verified. |
| `personnel_service` | Retail `service` 801 English-flagged review rows; SemEval restaurant service as documented | Combined. Conduct and professional care can transfer; support interactions need separate evidence. No reliable ride-specific supervision verified. |
| `privacy` | AWARE `security` / `safety` opinion phrases; UX external review flag | Partial at best when source text explicitly concerns personal data. Trustpilot `Trust` is incompatible; no dependable coverage count. |
| `other` | Residual UX and Retail `general` | Incompatible. Generic praise or an out-of-schema source label does not identify a concrete additional aspect. |
| `unclear` | No equivalent source label verified | Unmapped. An identifiable target with unresolved category is not an empty, rejected or generic review. |

## Cross-Domain Integration Feasibility

Cross-domain human labels are viable **as a conditional source of positive
signals for a subset**, not a unified labeled corpus ready for training.
Start with one release and narrowly defined price, item quality, explicit
support and clear transaction execution. Screen title plus body for
evidence and preserve original label, polarity, source/row, retailer,
mapping version and accept/unknown reason. Do not merge polarity merely
because labels sound alike. Obtain explicit absence semantics or suitable
verified same-category negatives before fitting any classifier. For
commerce, require negatives from comparable commerce text as well as
mixed-content app reviews; otherwise a model can identify source domain
instead of fulfillment. Masking every missing label leaves no learned
negative boundary. Review costs include rights clarification, targeted
rule precision checks, deduplication, and source- and app-held-out support
counts; these are materially higher than using the native UX flags.

Only integrate another source when it adds verified within-domain
contrasts or otherwise missing positives. Retain real review grouping
when collapsing sentence labels and do not conflate an unobserved sentence
with a negative review. Audit exact and near-duplicates across sources on
title plus body where present, include source ID and app aliases, and group
clusters before splitting. This study did not quantify cross-source overlap
or post-mapping yield from the small samples. In any later benchmark use
source-only and leave-source-out checks to detect shortcut learning; do
not treat fashion retail as a validated proxy for ride and delivery apps.

## Local LLM, Weak and Synthetic Supervision

**Direct local inference (F).** [InstructABSA](https://aclanthology.org/2024.naacl-short.63/)
instruction-tunes Tk-Instruct on SemEval tasks; its reported gains are
not evidence for no-training prompting on these 12 labels. A later
development-only test could present exact title/body and frozen rules
with optional permitted development exemplars; return multiple category
and sentiment decisions with evidence or explicit abstention. Keep
contrasting sentiments by target rather than forcing one label or using
stars; true empty aspect sets, uncertain decisions and inference errors
must remain distinct. [Qwen3-8B-GGUF](https://huggingface.co/Qwen/Qwen3-8B-GGUF)
has an Apache-2.0 release and Q4 option; on the [16 GB RTX 5070 Ti](https://www.nvidia.com/en-us/geforce/graphics-cards/50-series/rtx-5070-family/)
quantized weights plus a short context are plausible. Budget KV cache,
runtime buffers and generated tokens; benchmark latency and peak VRAM
instead of assuming throughput. A second verification pass costs an
extra prompt and generation. Pin weight/tokenizer/runtime revisions,
quantization, templates, context cap and decoding, and check run-to-run
variance. [Constrained JSON](https://github.com/ggml-org/llama.cpp/blob/master/grammars/README.md)
can improve syntax, not semantics. Validate each quote against the original
field and exact Unicode code-point slice; reject ambiguous span matches.
No weights were downloaded and no inference was run. This is a useful
comparison and teacher check, not supervised training.

**Teacher–student weak supervision (G).** [Vacareanu et al.](https://aclanthology.org/2024.eacl-long.167/)
pre-adapted a sequence-to-sequence model on noisy ABSA supervision and
reported few-shot task gains, not a guarantee for a local teacher on this
taxonomy. A later pipeline could use authorized current Apple reviews
to preserve in-domain software and service language. Local possession is
not permission to label, train on or retain derivatives. Check the teacher
on permitted development references before any labeling at scale; report
label precision, omissions, abstention, polarity, zero-aspect errors and
boundary confusion by app/category. Keep prompt examples out of the
teacher validation fold. Inspect systematic errors such as refund versus
support, omitted second aspects and guessed privacy, not just aggregate
confidence. Repeated agreement and valid spans do not establish correct
semantics. Filter exact evidence, sample disagreements, cap dominant
classes and keep unpredicted labels unknown rather than negative. Any
future Silver must bind model, rules, source version and rejection reasons
and never be called Gold. A student might reduce latency or variance
but can inherit teacher bias; require separate teacher/student accuracy,
coverage and cost results against independent human references.

**Synthetic supervision (H).** [The low-resource synthetic ABSA study](https://epub.uni-regensburg.de/59433/1/1-s2.0-S0957417424023819-main.pdf)
tested GPT-3.5-turbo/Llama-3-70B generation for aspect category and sentiment
tasks. It motivates a controlled supplement, not a replacement for real
reviews. Entirely invented situations can stress rare labels, zero-aspect
and multi-aspect polarity, and distinguish software fault/latency,
personnel/support and transaction execution. Rewriting another person's
review still depends on that source's reuse terms. Prepare diverse
registers and app contexts, test labels and remove template duplicates,
track generator and output terms, and compare real-only versus augmented
performance on real independent reviews. Synthetic fluency does not
resolve distribution shift, fabricated correlations or review-style bias.
No synthetic corpus or Silver artifacts were generated.

## Comparative Strategy Assessment

| Route | Coverage and supervision | Cost, evaluation and immediate disposition |
| --- | --- | --- |
| A. Map all 12 classes | Preserves analytical intent; neither verified negatives nor adequate human coverage | High rights, mapping and annotation burden; defer. |
| B. Native UX | Human review flags for software, no comparable project service/ABSA output; sentiment is review-level | Lowest mapping cost, distinct evaluation; worth pursuing only as a separate task after rights and codebook checks. |
| C. Compatible project subset | Preserves compared meanings but available software positives and negatives still require checking | Moderate preparation; fair subset comparison against unchanged V1, not a full-taxonomy result. |
| D. Hybrid | Could preserve broader output, but introduces overlapping decisions and confidence mismatch | Two model paths plus joint tests and routing; defer. |
| E. Cross-domain human corpus | Best incremental chance of software plus commerce/product coverage; strongest observed positives for pricing, quality, support and fulfillment; negatives and rights not yet verified | Primary direction as a staged, project-mapped subset; do not pool sources or fit before the data gate. |
| F. Direct local LLM | Broad potential including sentiment/evidence; no training labels | Higher inference cost and structured-output evaluation; supplementary research only. |
| G. Teacher plus student | In-domain Silver may preserve more of the frozen task; teacher uncertainty is not Gold | Higher initial compute and validation, potentially cheaper student inference; strongest fallback after explicit data rights and teacher quality check. |
| H. Synthetic augmentation | Designed rare-label and boundary examples, no measured real-world validity | Moderate generation/validation and licensing checks; supplement only, not a training or independent test substitute. |

## Trustpilot Training Data Readiness Audit

### Exact Release and Count Reconciliation

Rechecked the [Figshare v1 metadata](https://api.figshare.com/v2/articles/24980994/versions/1),
the [paper, sections 3.1 and 3.2](https://link.springer.com/article/10.1007/s10660-025-09948-4)
and the previously inspected sample. The deposit has exactly one file:
`Trustpilot_ABSA_dataset.csv` (982,906 bytes; publisher MD5
`103e3ce55995ba69ab60b3e9364688e4`; SHA-256
`e0aeb4ea4984a7be31a40dfddb0823b2d3ab5a33e08c5b1e8f1995ff4ba57424`).
The existing private audit retained only sample rows and file hashes, so
the release was parsed in memory and checked against those hashes and
rows; no additional full CSV was saved. The paper defines the categories
and reports independent annotation by two authors followed by consensus.
The release does not include a separate codebook, annotations before
consensus, final row list, exclusion-reason column or filter script.

The 25 columns, in order, are:

```text
Card_id,Header,Review,Rating,Location,Date,Total Review,shop,Information,Product_features,Item_quality,App_experience,Pricing,Product_availability,Payment,Packaging,Delivered_product_status,Shipping,Return_process,Refund_process,Customer_service,Trust,General,Year,General_text
```

Each `Card_id` identifies one release row, not a proven upstream review
ID. Each of the 14 native aspect columns can contribute one polarity
entry to that row. `General` and `General_text` are not part of the
14-aspect totals.

| Check | Full v1 CSV | At least one populated aspect | All 14 aspect cells blank |
| --- | ---: | ---: | ---: |
| Release rows / distinct `Card_id` | 3,500 / 3,500 | 2,782 / 2,782 | 718 / 718 |
| Duplicate ID surplus | 0 | 0 | 0 |
| Distinct exact title/body pairs | 3,421 | 2,767 | 655 |
| Exact title/body duplicate groups / surplus rows | 36 / 79 | 9 / 15 | 26 / 63 |
| Distinct normalized title/body pairs | 3,408 | 2,762 | 647 |
| Distinct exact nonblank bodies / duplicate surplus | 2,356 / 2 | 2,159 / 0 | 197 / 2 |
| Blank body, title present | 1,142 | 623 | 519 |
| Blank overall sentiment fields | 341 | 8 | 333 |
| More than one populated aspect | 1,737 | 1,737 | 0 |

Normalization is NFC, case folding and whitespace collapse applied to
each field separately for duplicate detection only. Groups are counted
within each column's population and are not additive across filters.
There were no malformed CSV rows, blank titles or IDs, blank shops,
out-of-range star ratings, invalid date/year pairs, or unexpected native
aspect values. A blank body is not an empty review when the title is
present; 623 such records have aspect labels. Deduplication is a later
split operation, not an explanation of the 718-row difference.

The authors describe excluding non-English and out-of-scope or unusable
reviews. In the CSV the only reproducible count-matching filter is dropping
all 718 all-blank aspect rows. The file cannot separate those exclusions
by language, absent sentiment, or another cause, and the matching count
does not prove the row identities or label values match the final paper
snapshot. The nonempty subset spans all five shops (139 to 974 rows per
shop). Of its 2,782 IDs, 1,045 have one aspect, 765 two, 503 three, 266
four, 135 five, 40 six, 15 seven, and 13 eight: 6,272 aspect assignments,
about 2.25 per retained ID. Neither aspect assignments nor unique text
pairs are interchangeable with release review IDs.

| Aspect sentiment | v1 CSV, aspect-present cells | Paper | CSV minus paper |
| --- | ---: | ---: | ---: |
| Positive (`1.0`) | 3,806 | 3,850 | -44 |
| Negative (`0.0`) | 2,466 | 2,387 | +79 |
| Total | 6,272 | 6,237 | +35 |

The encoding is corroborated by the paper's binary polarity description
and the observed association of `0.0` with negative annotations and
`1.0` with favorable annotations in the sample. `0.0` is **not** an
absence code. The difference is at the aspect-review cell level and is
still a provenance discrepancy: no alternate final artifact or change
record establishes whether it is due to revisions, filtering or reporting.

### Annotation Completeness and Usable Supervision

Represent category occurrence and sentiment separately. An explicitly
supported `positive` presence observation can have either positive or
`negative` sentiment. `absent` requires a documented assessed absence
for the specific project category; `unknown` covers unassessed,
incomplete or unavailable evidence. `unmapped` records a source label
that does not support transfer under the frozen project definition.
Neither is a category negative. The paper describes annotating polarities
for the 14 aspects; it does not establish review-level exhaustiveness,
nor transfer-level exhaustiveness for our categories. The sample includes
expressed support, monetary or transaction dimensions omitted under their
closest source cells. Dropping apparently non-opinion records also
prevents using the all-blank subset as a validated zero-aspect class.

| Source category | Transfer rule and boundary observed in the audit |
| --- | --- |
| `Pricing` | Accept explicit price, fees, discounts or monetary value for occurrence. Do not carry over sentiment where the polarity disagrees with evidence. |
| `Item_quality` | Material, condition or a concrete defect can transfer to `quality`; generic praise, appearance alone and assortment were not counted in the strict support tally. |
| `Customer_service` | Assistance, unanswered contact and problem handling can transfer to `customer_support`. A contacted company without a reported assistance outcome or general praise is not enough for the strict tally; employee conduct in a routine service encounter is a different category. |
| `Shipping` | Count actual delay, delivery, nonarrival or incorrect routing where execution is explicit. Shipping charges are pricing; missing tracking information alone and courier conduct do not prove execution failure. |
| `Refund_process` / `Return_process` | Count actual completed, failed or delayed processing. Policy, caveats, interface friction and support contact alone remain separate. |
| `Delivered_product_status` / `Payment` | Missing items or a documented transaction failure can support execution. Item condition or a charge by itself does not. |
| `App_experience` | 221 populated source cells, but the reviewed label covers broader shopping experiences as well. No validated rule separates functionality, usability, reliability and performance; leave unmapped. |

| Project category | Native-signal release IDs / exact text pairs | Verified presence examples in the existing sample | Verified category negatives | Unknown among 2,782 retained IDs | Audited, not mapped | Ready? |
| --- | ---: | ---: | ---: | ---: | ---: | --- |
| `pricing` | 465 / 465 | 7 | 0 | 2,775 | 0 | No |
| `quality` | 745 / 743 | 2 | 0 | 2,776 | 4 | No |
| `customer_support` | 649 / 644 | 7 | 0 | 2,773 | 2 | No |
| `fulfillment` | 1,817 / 1,809 | 16 | 0 | 2,763 | 3 | No |

The fulfillment ceiling is the union of the five execution-related
source columns above, not the sum of their counts. Each source-signal
pool spans all five shops. Presence examples are bounded checks of
already-labeled source rows against their text, not new annotations,
category precision estimates or permission-cleared labels. The checked
IDs had distinct normalized text pairs within each category. A row may
support more than one category. The four state columns partition the
2,782 retained release IDs separately for each category; the other 718
rows are unverified exclusions, not counted as absent. Unknown includes
uninspected rows and rows without the selected source signal. Unmapped
counts apply only to inspected source signals that did not pass the
strict check. The full number of compatible positives is **not established**;
the number approved for training is zero.

### Usage Conditions and Maintainer Questions

| Layer | Verified or unresolved |
| --- | --- |
| Figshare deposit | Openly downloadable; v1 license fields are null. |
| Human annotations | The authors describe producing the annotations; no separate reuse grant for them was verified. Article CC BY 4.0 is not a dataset grant. |
| Trustpilot review text and original collection | User text and platform rights are distinct. The [current consumer terms, sections 4 and 6–8](https://legal.trustpilot.com/for-reviewers/end-user-terms-and-conditions) restrict platform mining, including AI training, absent express permission. They do not resolve authorization for the authors' historical collection or this project's use of the deposit. No applicable permission or collection agreement was verified. |
| Local training and private checkpoint retention | Both remain unverified for this actual internship project. Private operation does not itself establish permission, and the internship is not presumed noncommercial. |
| Aggregate results versus public distribution | This report contains aggregate observations only. Ask about retention of aggregate experiment results and checkpoints separately from public release of trained weights. No permission for releasing weights or individual data was established or inferred. |

One draft addressed to the [paper's corresponding author](https://link.springer.com/article/10.1007/s10660-025-09948-4#author-information)
was saved privately and **not sent**. It asks for the exact final input
or filters behind 2,782, the polarity-total discrepancy, the meaning
of `0` and blanks, and the original exhaustive-annotation instruction
or codebook. It asks which permissions apply separately to the annotation
and review text for local internship training, private checkpoint and
aggregate result retention, and any separate restrictions on weight
distribution. It explicitly asks whether Trustpilot or another rights
holder must authorize the use. An author response about annotation rights
alone cannot clear third-party text.

### Retail Personnel-Service Supplement

Rechecked the pinned 10,814-row file and reused the prior 26-row sample.
The full release's leading source tags are `de` 3,233, `fr` 2,256,
`en` 1,513, `it` 724, `es` 690, `nl` 621, and 99 missing language
tags. These are not independently established languages. Without model
inference or new manual labeling, a true corpus-wide language distribution
or final English count cannot be established.

A conservative offline screen of the 1,513 tagged English rows required
at least five words and two distinct English indicators, and checked for
non-Latin letters or at least two conflicting language indicators. It
retained 662 rows (659 distinct normalized texts) **for further checking
only**, flagged six conflicts, and left 845 with insufficient signal.
It can miss short English reviews and admit mixed or non-English text.
At least two tagged rows in the original sample were not English. The
per-category counts below are native presence, not project labels.

| Source category | All release-English flagged rows | Screen-pass rows / distinct normalized texts |
| --- | ---: | ---: |
| `store` | 485 | 262 / 262 |
| `service` | 801 | 528 / 528 |
| `product` | 440 | 223 / 223 |
| `return` | 14 | 13 / 13 |
| `brand` | 160 | 82 / 82 |
| `price` | 266 | 118 / 118 |
| `online` | 9 | 8 / 8 |
| `general` | 259 | 41 / 41 |

Among 15 sampled `service` rows, nine distinct English texts gave
defensible personnel-service presence evidence (seven passed the lexical
screen). Routine staff behavior, professionalism and assistance are the
strongest subcases; general praise, after-sales problem resolution and a
return dispute were not transferred just because they used the same
source label. These nine distinct texts are a sample-level lower bound,
not a verified count of upstream review IDs. The release has no upstream
review ID and 528 is only the native `service` pool within the selected
screen, not a personnel-service count or an exhaustive upper bound for all
English material. The audit established no reliable personnel-service
negatives. Physical-store behavior also does not validate driver, courier
or app-mediated behavior. This is a useful supplementary source for
targeted mapping checks, too noisy for direct training and not cleared
for reuse. Do not combine it with Trustpilot now.

## Positive-Unlabeled Learning Feasibility

**Decision B: potentially viable, but the present labeling mechanism and
class priors are not identified.** Positive-unlabeled (PU) learning could
reduce the need to label every negative, but cannot establish that the
current release is a training source. This desk study reused the verified
v1 audit and the existing compatibility observations. No labels, training
inputs, metrics or model outputs were created.

### P/U States and Population

For one project category, let `Y=1` denote true aspect presence and
`S=1` denote an observed, defensibly mapped positive. **P** is the
verified `S=1` subset; a source-positive signal alone does not qualify.
Both `1.0` and `0.0` polarity cells can support `Y=1`; sentiment is
separate. **U** inside a defined eligible population means that presence
was not verified, not that `Y=0`. Quarantine records with unsuitable
text, incompatible scope or unclear release status; don't move them to a
negative set. Incompatible annotations remain unmapped. An otherwise
eligible review with an unmapped label can enter U only after a defined
eligibility check; the unmapped signal itself stays masked. Keep release
identity, original annotation, mapping version and duplicate cluster;
use original title/body, not stars or shop proxies, for prediction.

The 2,782 IDs with at least one populated native aspect are the only
defensible starting **frame for this release**, not a fully vetted U pool.
They are conditioned on observed source annotation, not drawn from
all reviews. Hold the 718 all-blank rows outside that frame: the
count-matching filter does not identify why each was excluded, and none
is an audited zero-aspect review. Neither the selected Trustpilot prior
nor a PU adjustment within this cohort transfers to all Trustpilot
reviews or to Apple reviews. Independent rights-cleared sampling from a
broader and clearly defined population would be needed for those
estimands, including naturally occurring zero-aspect reviews. No pool was
collected here.

### Label Selection: SCAR vs. SAR

The [source paper, sections 3.1–3.2](https://link.springer.com/article/10.1007/s10660-025-09948-4)
reports random selection of review messages before filtering, two
annotators independently assigning polarity by aspect, consensus, and
exclusion of reviews without in-scope opinions. Multiple aspects were
allowed and observed. It does not establish that annotators exhaustively
searched for every applicable aspect or how salience, explicitness or
unresolved judgments were handled. The existing audit identified
text-supported dimensions with no corresponding source cell. Moreover,
requiring clear project-compatible evidence adds another selection step
after the source annotation, so even an unbiased source selection would
not make the mapped P representative automatically.

- **SCAR (Selected Completely At Random): not defensible as a working
  assumption here.** It requires constant selection probability among true
  positives for that category in that population. Human consensus and
  random review sampling do not prove that implicit and explicit
  positives have the same selection probability.
- **SAR (Selected At Random): a more plausible hypothesis, not verified.**
  Explicit evidence, length, language, title/body availability, shop and
  discourse complexity may affect annotation or mapping. Aspect prominence,
  polarity intensity and competing aspects could remain latent; their
  absence from observed metadata makes a restricted propensity model
  especially questionable. Rating and observed label count are neither
  ground truth nor instruments; label counts are downstream of annotation.
  No feature effects were fitted or claimed.

As descriptive checks only, any-aspect retention was 623/1,142 (54.6%)
for title-only rows versus 2,159/2,358 (91.6%) for rows with a nonblank
body. All titles were present. Across shops this rate ranged from
453/747 (60.6%) to 139/160 (86.9%). Different text or true aspect
prevalence, plus filtering or annotation, could explain these differences.
They are **not** category-specific selection probabilities conditional on
true presence, and cannot prove or refute SCAR statistically. See the
[Bekker and Davis survey](https://doi.org/10.1007/s10994-020-05877-5)
and the [instance-dependent PU survey](https://pubmed.ncbi.nlm.nih.gov/40242552/).

### Category-Level Feasibility

Counts below use distinct release IDs. The acceptance fraction is
conditional on the existing purposive inspection of tagged rows, not
precision, true prevalence or a full-corpus acceptance estimate.

| Category | Native signal pool | Confirmed P within audited signal rows | Main selection and mapping risk |
| --- | ---: | ---: | --- |
| `pricing` | 465 `Pricing` rows | 7/7 | Best first category for a future check. Explicit value and fees align; monetary feedback may be coded in `Shipping` or `Payment`, and polarity need not transfer. |
| `quality` | 745 `Item_quality` rows | 2/6 | Clear defects/materials transfer. Generic approval, appearance or product assortment may not. Fashion item positives do not calibrate learning quality. |
| `customer_support` | 649 `Customer_service` rows | 7/9 | Clear contact/assistance transfers. Generic praise and routine personnel behavior do not; omissions may hide support behind refund or delivery complaints. |
| `fulfillment` | 1,817 IDs across the union of five transaction columns | 16/19 | Largest observed pool, but costs, tracking, policy and actual execution are entangled. Five-shop fashion transactions do not establish ride or booking transfer. |

The prior audit leaves respectively 2,775, 2,776, 2,773 and 2,763 retained
IDs unknown for those categories, plus 0, 4, 2 and 3 inspected unmapped
signals. These counts do not tell how many U reviews are truly negative
or whether they are informative contrasts. A defensible U frame can be
specified for each category, but neither its mixture nor the needed
class prior was verified for any of the four. `App_experience` is not
`functionality`, broad service is not automatically personnel service,
and General is not `other`. No full 12-category training corpus results.

### Identifiability and Algorithm Choice

In a fixed population with clean observed positives, the observed fraction
is `Pr(S=1) = Pr(Y=1) * Pr(S=1 | Y=1)`: prevalence and average labeling
propensity are different unknowns. Under SCAR the latter is a constant
`c`; even then a single observed fraction identifies only their product.
Under SAR the observed score satisfies `Pr(S=1 | X) = e(X) * Pr(Y=1 | X)`
with positive-label propensity `e(X)`; many pairs produce the same score.
The broad native-tag counts are not even confirmed observed fractions
under the project taxonomy. Mixture-prior estimators need defensible
conditions such as an irreducibility or anchor assumption and representative
positives, or external prevalence/propensity evidence. No such condition
or data currently identifies a class prior, and no numeric estimate is made.

| Approach | Assumptions and information needed | Suitability here and how to check |
| --- | --- | --- |
| [Elkan–Noto](https://cseweb.ucsd.edu/~elkan/posonly.pdf) | Clean, representative observed P under SCAR and a pooled sample from the same population. Fit the observation score and divide by `c`. Estimating `c` by averaging observation scores on held-out P is an approximation relying on confident positives or external calibration; it is not guaranteed under overlap. No separate prior input if `c` is known. | Simple reference only after selection and calibration are justified. Check on held-out true positive and negative judgments and compare apparent recall on labeled P with true recall. Otherwise the model may learn annotation visibility. |
| [nnPU](https://papers.neurips.cc/paper_files/paper/2017/file/7cce53cf90577442771720a370c3c723-Paper.pdf) | Representative true-positive distribution and a marginal sample from the same target population, plus known or defensibly estimated category prevalence. SCAR is one way to obtain representative P; known-propensity correction needs separate justification. No additional propensity input for truly representative P, and no separability requirement for the risk identity with a known prior. | Best simple **conditional** comparison for pricing if those assumptions are established. Adds positive loss to the non-negative part of marginal negative loss minus the prior-weighted P negative loss. Clamping limits a form of overfitting; it cannot repair biased P or an erroneous prior. Compare sensitivity across externally supported prior intervals and validate against independent labels. |
| [SAR-PU](https://proceedings.mlr.press/v94/bekker18a.html) | A plausible, constrained propensity model with overlap, e.g. observable selection covariates plus an anchor, independent dual review or known propensities. Known propensities can recover prevalence in the chosen frame; joint estimation from P/U alone needs extra identifying assumptions, not just a larger model. | Most relevant model **if** instance-dependent selection is documented and estimable. Otherwise propensity and prevalence remain confounded. Validate by label, shop and text structure, and report where propensity is too low for stable reweighting. |
| [Two-step reliable negatives](https://ijcai.org/proceedings/2003/87) | A score or separation rule must distinguish at least some actual negatives from hidden positives; no explicit numerical prior in many variants. Verified source-compatible positives and independent checks of the selected subset are essential. | Not a shortcut: low similarity to salient P can select implicit positives as negatives. Audit false negatives within flagged groups before any use, never label all U negative or call model-selected negatives verified. |

Here U is a **state** of an unlabeled review. The standard nnPU marginal is
instead a population draw, which can include reviews that would be
observed P. A disjoint pool of only `S=0` rows is generally a different
mixture; do not use it with the same risk formula and unconditional prior
without a sampling correction. A source-aware design could use one
sigmoid head per supported category with a shared encoder and grouped
review splits, category-specific propensity/prior, weighting, masks and
thresholds. One review may be P for pricing and quality but U for support
and fulfillment. Pooling priors across heads, letting abundant labels
dominate, or forcing exactly one label would distort joint predictions.
No head would infer sentiment or guarantee zero-aspect detection.

### Evaluation, Alternatives and Minimum Gate

On held-out P/U only, measure retrieval of verified observed P at a fixed
score or budget, ranking of P against U (annotation retrieval, not true
class ranking), and conditional PU risk/sensitivity under explicit prior
and propensity assumptions. Under defensible SCAR, observed-P recall
can proxy true recall in the same population; under SAR it generally
cannot without valid correction. Plain precision, recall, F1, accuracy
and AUROC treating U as negative are not ground-truth metrics. A model
that predicts everything positive can retrieve all P without learning
specificity. None of these diagnostics establishes Apple transfer.

For any future experiment, separate a small probability-sampled,
deduplicated Trustpilot truth set (including U, sampling by shop and
text format with known weights) for estimating category priors,
checking mapped positives and comparing selection rates among actual
positives. Keep calibration separate from independent scoring. Two
blind reviewers should exhaustively decide presence/absence under the
frozen definitions, log pre-adjudication agreement and preserve
adjudication. For external claims use a separate, fresh Apple set spanning
unseen apps, mixed-aspect and natural zero-aspect reviews. Size by desired
uncertainty and per-class support rather than an arbitrary quota; report
precision, recall, F1, per-label and micro/macro results only on adjudicated
references. Compare identical category projections against unchanged
V1; do not imply full coverage or compare sentiment on PU labels.
Gold v1 is a small, single-reviewer, app-balanced internal reference
already used in development, not independent Trustpilot ground truth.

V1 remains an operational research reference and needs no new training
negatives. Masked supervised loss avoids false negatives but does not
learn a useful negative boundary when all known examples are positive.
Teacher-student can expand project coverage only with authorized source
use and independently tested teacher labels; synthetic contrasts can
cover boundaries but not establish real prevalence or external accuracy.
PU itself addresses missing labels under assumptions, not source rights,
wrong mappings or unsupported classes.

**Minimum future gate:** document permission for the exact release text,
annotations, local training and checkpoint retention; reconcile the
final release/filter and obtain the annotation rules; predefine one
category and eligible population, confirm mapping quality, and establish
representative positives or an estimable selection mechanism and a
defensible prevalence interval with independent review. Freeze grouped
splits and comparison criteria before fitting. If selection, prior
sensitivity or independent validation cannot pass, retain V1 and defer
PU. The current study neither trains nor fits these quantities.

## Independent Evaluation Implications

1. Define and approve the target population and permitted acquisition route.
   Select fresh reviews from apps held out of all supervised inputs,
   mapping audits and development; resolve app aliases across stores.
   Use a frozen time window and store/platform scope. Publicly pretrained
   model exposure cannot be ruled out; the operational target is no
   overlap with project training, mapping, calibration or selection.
2. Draw a representative random review-level sample with documented
   probabilities, and a separately scored challenge set for rare aspects,
   zero-aspect reviews, multi-aspect reviews and service/software boundary
   cases. Seek positive and negative support and include neutral and mixed
   where naturally available. Do not pool challenge cases into population
   estimates. Set sizes from target precision of per-category estimates
   and expected prevalence, adjusted for app clustering and adjudication
   capacity. Do not promise a reliable metric for unsupported classes.
3. Check exact source identity, normalized text hashes, near-duplicate
   clusters and linked versions against all training and development data
   before allocating splits. Keep entire app/review clusters together.
   Freeze a private manifest (rules, hashes, lineage and exclusions) and
   withhold evaluation contents and labels from model developers.
4. Two reviewers independently annotate original text under the
   strategy-specific rules below, blind to stars, source labels and
   predictions. Report pre-adjudication agreement with label support,
   document adjudication and preserve original decisions. Freeze test
   references before training or model selection.
5. Specify metrics, acceptance gates and supports before evaluation.
   Use app-grouped uncertainty estimates, score representative and
   challenge subsets separately, and do not tune from locked errors.

| Evaluation scope | Required reference and comparable outputs |
| --- | --- |
| Native UX | Independently annotate fresh Apple reviews on unseen apps using the verified UX rules. Document shared input fields and use body-only where training lacks titles; do not infer label transfer from Google Play holdouts. Report per-label support and precision/recall/F1, micro/macro F1 and exact match under native rules, with software flags broken out and external/residual/empty cases reported distinctly. Compare only with a baseline emitting the same native labels on the same texts. |
| Native AWARE | Use the original definitions for each domain and explicit annotation units; for review-set scoring ensure the reference is exhaustive under that domain's rules. Report by domain; do not use Gold v1 as native ground truth or compare native F1 with project F1. |
| Compatible subset | Recruit at least two blind reviewers for a genuinely new, rights-cleared Apple sample under the full 12-category guidelines; hide stars, source labels and predictions, and report agreement before adjudication. Bind and group source review identities and duplicate texts before splitting; keep retailer, app and platform separation where possible. Run V1 unchanged, then project its predictions and the references to exactly the supported categories before scoring both detectors on the same reviews. Report covered labels and out-of-subset-only reviews. An empty projected set is not project zero-aspect. Do not claim a full-taxonomy gain. |
| Full custom or hybrid | Use the full project taxonomy on the same locked reviews and include actual zero-aspect metrics. For hybrid, score the merged set and log disagreement, duplicate suppression, route/abstention errors and latency separately. Hold V1 sentiment decisions fixed when isolating the detector's contribution to a joint comparison. |
| Direct LLM or teacher/student | Keep the independent reviews out of prompt design, teacher labeling, student data and calibration. Compare unchanged V1, teacher and student separately against the same human category judgments. For direct ABSA report aspect, Oracle sentiment and joint scores separately, plus schema and exact-evidence validity, abstentions and inference failures. For detector-only comparison keep the V1 sentiment component fixed. |

[Gold v1](APPLE_ABSA_GOLD_DATASET_REPORT.md) is a single-reviewer, 80-review
internal reference already used for taxonomy and development. It cannot
substitute for the new evaluation set. None was collected or annotated
in this study.

## Source Ranking Context

Scores are ordinal: 2 = strong, 1 = limited, 0 = absent or not verified
for the proposed use. Columns score domain fit (D), taxonomy fit (T),
multi-label structure (M), annotation quality evidence (Q), agreement
evidence (A), usable scale/support (S), rights clarity (R), identity and
deduplication (I), text access (X) and independent evaluation suitability
(E). A score cannot override the reuse gate.

| Source | D | T | M | Q | A | S | R | I | X | E | Role |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| AWARE | 2 | 1 | 1 | 2 | 1 | 1 | 1 | 2 | 2 | 0 | Apple-domain comparison; no native merge |
| Multi-Domain UX | 2 | 1 | 2 | 1 | 2 | 1 | 0 | 1 | 2 | 0 | First for the native software prototype |
| Lu and Liang NFR | 1 | 1 | 0 | 1 | 1 | 1 | 0 | 0 | 1 | 0 | Historical partial workbook only |
| REV4RE | 2 | 0 | 0 | 2 | 2 | 1 | 1 | 1 | 1 | 0 | Auxiliary relevance analysis only |
| SCARE | 1 | 0 | 1 | 2 | 2 | 1 | 1 | 1 | 0 | 0 | Methodology only |
| Bagies security reviews | 1 | 0 | 0 | 1 | 0 | 1 | 1 | 0 | 1 | 0 | Exclude as aspect supervision |

## Final Technical Recommendation

Prioritize **E, a bounded cross-domain human-label pathway using a
project-compatible subset**, starting with the four audited e-commerce
dimensions rather than merging files or committing to 12 outputs. It
directly answers the supervised data question while keeping broader customer
feedback in scope. Rights, release reconciliation, usable negatives and
domain transfer still block training. Keep native UX for a separate software
task only. If the human-data route cannot establish suitable supervision,
the preferred subsequent direction is **G**, conditional local teacher
validation before any Silver/student work. This changes the source of
supervision, not the analytical taxonomy. Defer hybrid, full 12-class
training, model-based labeling at scale and standalone synthetic training.

**Supervised data readiness: decision D, defer.** Trustpilot alone (A) has useful
observed positives but no verified category negatives or training grant.
Retail (B) adds personnel signals but not validated negatives, reliable
domain transfer or rights. Broader partial supervision (C) adds mapping
and deduplication cost without resolving the absence of negatives. A
source-aware representation can carry observed presence, verified
absence, unknown and unmapped, masking the last two, but a loss with only
known positives is insufficient to learn the desired decision boundary.

**Final PU decision: B, potentially viable but insufficient evidence for
training with the current release.** Before revisiting PU, verify rights and
the exact release and annotation rules. Define one category and population,
validate label mapping and selection, establish representative positives or
a defensible selection mechanism and an independently supported class-prior
interval, and set up independent evaluation before fitting. Conventional
supervised training would still require verified category absences; adding
Retail does not supply them. Retain Category-Level V1 as the reference.
The current V1 settings and Gold v1 were not changed. No
correspondence, Apple requests, model experiments, new project annotation
or locked-evaluation access took place.
