# Data Source Feasibility and Apple Review Ingestion

This project evaluates online text sources for consumer-experience analysis and
implements a bounded Apple App Store review-ingestion pilot. The source study,
seven-day live pilot and 80-review human usefulness assessment are complete.

The initial source study identified Apple as the primary source, Google Play
as the backup and Steam as the technical regression baseline. The completed
Apple pilot provides additional evidence about scheduled collection, storage,
coverage and content quality. Intended data use and long-term retention remain
unresolved project-level conditions.

## Final deliverables

Start with the pilot report for ingestion or the ABSA final report for modeling.

| Document | Purpose |
| --- | --- |
| [Apple ingestion pilot report](docs/APPLE_INGESTION_PILOT_REPORT.md) | Objective, methodology, implementation, results, limitations and conclusion |
| [Technical validation](docs/APPLE_INGESTION_TECHNICAL_VALIDATION.md) | Seven-day per-app evidence, failures, coverage, database integrity and backup/restore proof |
| [Review quality assessment](docs/APPLE_REVIEW_QUALITY_ASSESSMENT.md) | Human U0–U3 results, sampling, validation and sample limitations |
| [Duolingo coverage experiment](docs/APPLE_COVERAGE_EXPERIMENT_RESULTS.md) | Completed 72-hour follow-up on depth, frequency, request cost and observed version changes |
| [ABSA baseline final report](docs/APPLE_ABSA_BASELINE_FINAL_REPORT.md) | Category-Level V1, internal evaluation, error analysis and next steps |
| [Supervised aspect classification data feasibility](docs/APPLE_ABSA_SUPERVISED_DATA_FOUNDATION_STUDY.md) | Cross-domain corpus audit, training prerequisites and alternative supervision |
| [Documentation guide](docs/README.md) | Design, implementation, deployment, operations and historical supporting records |

## Completed pilot findings

November 3–9, 2026 produced seven actual daily batches and 56 application runs:
52 successful, one partial and three failed. The pilot recorded 155 requests,
147 committed pages, 7,350 observations and 4,257 first-in-database reviews.
No changed versions were observed. Collection targets and Windows tasks were
disabled after the pilot.

The rating-hidden manual assessment classified **47/80 (58.75%) records as useful**.
The quality sample contains ten reviews per app. Duolingo had
four insufficient-overlap windows, and intermittent Atom responses caused
strict parsing failures. Full coverage and real source-edit behavior remain
unresolved.

## Duolingo coverage follow-up

The subsequent 72-hour Duolingo experiment completed seven observations and
committed 70 pages from 70 requests. Five pages every 12 hours passed all six
overlap comparisons and is preferred for observed continuity at lower cost
within the study. Ten pages every 24 hours also passed all primary comparisons
and reached 250 more distinct IDs. Both options have the same nominal daily
JSON request cost after initialization.
[Coverage experiment results](docs/APPLE_COVERAGE_EXPERIMENT_RESULTS.md)

## Downstream review retrieval

The Python retrieval interface reads current reviews and version history from a
selected PostgreSQL database. The private CSV exporter preserves stored fields
and provenance in one read-only snapshot.
[Retrieval contract and examples](docs/APPLE_REVIEW_RETRIEVAL_CONTRACT.md)

## Downstream ABSA preparation

The offline processing CLI transforms a private current-review CSV export
into a reproducible review-level dataset for aspect-based sentiment analysis.
It adds normalized analysis text and text eligibility while preserving the
original fields, exact version reference and collection provenance.
[Processing contract, CLI examples and Duolingo validation](docs/APPLE_ABSA_PROCESSING_CONTRACT.md)

## ABSA exploration and annotation framework

The [ABSA exploratory findings](docs/APPLE_ABSA_EXPLORATORY_FINDINGS.md),
[annotation guidelines](docs/APPLE_ABSA_ANNOTATION_GUIDELINES.md) and
[annotation schema](docs/APPLE_ABSA_ANNOTATION_SCHEMA.md) document the frozen
v1 framework used for the completed first annotation round.

The [local annotation tool](docs/APPLE_ABSA_ANNOTATION_TOOL.md) provides
rating-blind review, private draft saving and validated JSON export.

The [first annotation results](docs/APPLE_ABSA_ANNOTATION_RESULTS.md) report
80 completed reviews, aspect and sentiment distributions, and an
evidence-quality audit with single-reviewer limitations.

The [focused adjudication workflow](docs/APPLE_ABSA_ADJUDICATION.md)
prepares the nineteen flagged reviews for separate human decisions and a
subsequent provenance-preserving first-round Gold freeze.

The [final Gold Dataset report](docs/APPLE_ABSA_GOLD_DATASET_REPORT.md)
records the completed nineteen-review adjudication and frozen eighty-review
reference dataset, including aggregate results, checksums and limitations.

## Category-Level ABSA baseline

The [baseline final report](docs/APPLE_ABSA_BASELINE_FINAL_REPORT.md) consolidates
the local lexical and DeBERTa comparisons, the selected whole-review prototype,
and the limits of the 61-review internal development evaluation. It links
the historical studies and implementation; row-level data remain private.

The [supervised data feasibility study](docs/APPLE_ABSA_SUPERVISED_DATA_FOUNDATION_STUDY.md)
prioritizes a bounded, rights-gated cross-domain label assessment and
keeps native UX as a separate software-feedback task. No supervised route
is training-ready; the frozen 12-category V1 remains the reference.

## Earlier source-feasibility evidence

| Source | Historical sample | Useful content | Role in the source study |
| --- | --- | --- | --- |
| Apple App Store | 8 apps, 4 categories | 28/40 (70.0%) | Primary candidate |
| Google Play | Same app/category frame | 17/40 (42.5%) | Backup; undocumented transport |
| Steam Reviews | 2 games | 10/27 (37.0%) | Documented API baseline |

The initial source study used AI-assisted inspection; the pilot used manual
U0–U3 assessment. Their percentages are reported separately because the
samples and assessment methods differ. Source and project
decisions are documented in the
[source recommendation](results/source_recommendation.md),
[mobile comparison](results/mobile_review_comparison.md) and
[evidence index](results/README.md). The [research guide](research/README.md)
preserves the study's methodology and historical context. Amazon's separate
[access assessment](results/amazon_acquisition_options.md) and
[engineering decision](results/amazon_decision.md) remain available.

## Design and operation

The [system design](docs/APPLE_INGESTION_SYSTEM_DESIGN.md) defines seven core
tables, complete review versions and the approved reconciliation rules.
The [implementation summary](docs/APPLE_INGESTION_IMPLEMENTATION_SUMMARY.md)
preserves engineering delivery and historical test results.

The [deployment documentation](docs/APPLE_INGESTION_DEPLOYMENT.md)
describes PostgreSQL, private storage, roles and recovery.
The [operations documentation](docs/APPLE_INGESTION_OPERATIONS.md) describes
the completed pilot's Windows/WSL execution and disabled state. Final
retirement evidence is recorded in the
[technical validation](docs/APPLE_INGESTION_TECHNICAL_VALIDATION.md).
Access and retention questions remain in the
[project review memo](docs/archive/PHASE_E_ACCESS_RETENTION.md).
Historical Phase and daily reports are linked as audit records in the
[documentation guide](docs/README.md).

## Project structure

```text
data-source-feasibility/
├── src/feasibility/      # Collection, normalization and reporting
├── probes/              # Bounded feasibility diagnostics
├── migrations/          # Apple PostgreSQL schema migrations
├── docs/                # Final reports, design, operations and engineering history
├── tests/               # Offline and isolated PostgreSQL checks
├── research/            # Methodology and historical context
└── results/             # Preserved feasibility evidence and annotations
```

## Setup and offline validation

Python 3.10+ is required; the project Conda environment uses Python 3.12.

```sh
conda env create -f environment.yml
conda activate data-source-feasibility
python -m pip install -c requirements/project-test.lock -e '.[test,apple-ingestion,annotation]'
python -m pytest -q
```

Activate an existing project environment instead of recreating it. A Python
venv is an alternative. Ordinary tests skip database cases without an explicit
disposable PostgreSQL configuration. The Linux PostgreSQL 16 runner creates
and removes a temporary cluster with TCP disabled.

```sh
conda activate data-source-feasibility
bash scripts/test_apple_ingestion_postgres.sh --full-suite -q
```

Set APPLE_TEST_PG_BIN or APPLE_TEST_PYTHON to select local binaries.
The diagnostics regression before commit 022c70b recorded 676 passing tests.
The [ABSA validation results](docs/APPLE_ABSA_PROCESSING_CONTRACT.md#validation-results)
record the complete regression for the processing milestone.
See the [database validation record](docs/archive/PHASE_A_DATABASE_VALIDATION.md) and
[implementation summary](docs/APPLE_INGESTION_IMPLEMENTATION_SUMMARY.md)
for earlier checkpoints.

## Historical collection tools

Inspect command help without making requests.

```sh
python -m feasibility.cli --help
python probes/mobile_quality.py --help
```

The baseline CLI supports steam, github and hackernews probes and the original
two-round experiment. The
[mobile comparison reproduction record](results/mobile_review_comparison.md#reproduction)
describes its bounded Apple/Google study. Executing collection commands contacts
external services and writes evidence.

Repository reports contain sanitized execution metadata and aggregate results.
Private credentials, PostgreSQL contents, raw review text and human response
files stay outside tracked delivery files.
