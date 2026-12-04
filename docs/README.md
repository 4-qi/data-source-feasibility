# Documentation guide

## Main documentation

| Document | Scope |
| --- | --- |
| [System design](APPLE_INGESTION_SYSTEM_DESIGN.md) | Seven-table architecture, full-text history and ingestion semantics |
| [Implementation summary](APPLE_INGESTION_IMPLEMENTATION_SUMMARY.md) | Components, engineering validation and implementation record |
| [Deployment](APPLE_INGESTION_DEPLOYMENT.md) | Persistent PostgreSQL, roles, storage and recovery |
| [Operations](APPLE_INGESTION_OPERATIONS.md) | Collection controls, execution environment and completed pilot state |
| [Pilot report](APPLE_INGESTION_PILOT_REPORT.md) | Objective, methodology, implementation, results and conclusion |
| [Technical validation](APPLE_INGESTION_TECHNICAL_VALIDATION.md) | Per-application results, anomalies, coverage, integrity and backup proof |
| [Review quality assessment](APPLE_REVIEW_QUALITY_ASSESSMENT.md) | Manual assessment method, results and sample limitations |

## Downstream retrieval and ABSA preparation

- [Apple review retrieval contract and examples](APPLE_REVIEW_RETRIEVAL_CONTRACT.md)
- [ABSA processing contract, CLI examples and validation](APPLE_ABSA_PROCESSING_CONTRACT.md)

## ABSA exploration and annotation framework

- [Final Gold Dataset report and verification](APPLE_ABSA_GOLD_DATASET_REPORT.md)
- [ABSA exploratory findings](APPLE_ABSA_EXPLORATORY_FINDINGS.md)
- [ABSA annotation guidelines](APPLE_ABSA_ANNOTATION_GUIDELINES.md)
- [ABSA annotation schema](APPLE_ABSA_ANNOTATION_SCHEMA.md)
- [Local ABSA annotation tool](APPLE_ABSA_ANNOTATION_TOOL.md)
- [First ABSA annotation results and quality audit](APPLE_ABSA_ANNOTATION_RESULTS.md)
- [Focused ABSA adjudication and Gold freeze](APPLE_ABSA_ADJUDICATION.md)

## ABSA baseline research

- [Final baseline report: selected V1, evaluation and recommendations](APPLE_ABSA_BASELINE_FINAL_REPORT.md)
- [Supervised data feasibility: cross-domain corpus audit and alternative supervision](APPLE_ABSA_SUPERVISED_DATA_FOUNDATION_STUDY.md)
- Initial target-level baseline: [methodology](APPLE_ABSA_BASELINE_METHODOLOGY.md) and [results](APPLE_ABSA_BASELINE_RESULTS.md)
- Target research: [extraction](APPLE_ABSA_TARGET_EXTRACTION_STUDY.md) and [localization and mapping](APPLE_ABSA_TARGET_LOCALIZATION_MAPPING_STUDY.md)
- Category-Level V1: [architecture](APPLE_ABSA_CATEGORY_LEVEL_ARCHITECTURE.md) and [original results](APPLE_ABSA_CATEGORY_LEVEL_RESULTS.md)
- Follow-up studies: [detector and sentiment calibration](APPLE_ABSA_DETECTION_SENTIMENT_CALIBRATION_STUDY.md), [alternative aspect detection](APPLE_ABSA_ALTERNATIVE_ASPECT_DETECTION_STUDY.md) and [independent multi-label feasibility](APPLE_ABSA_MULTILABEL_MODEL_FEASIBILITY.md)

## Bounded coverage follow-up

- [Duolingo coverage experiment results](APPLE_COVERAGE_EXPERIMENT_RESULTS.md)
- [High-volume coverage experiment plan](APPLE_HIGH_VOLUME_COVERAGE_EXPERIMENT.md)
- [Pagination feasibility probe](APPLE_PAGINATION_FEASIBILITY_PROBE.md)
- [Coverage experiment readiness](APPLE_COVERAGE_EXPERIMENT_READINESS.md)
- [Runner repair and replacement schedule](APPLE_COVERAGE_EXPERIMENT_REPAIR.md)
- [Original experiment activation](APPLE_COVERAGE_EXPERIMENT_ACTIVATION.md)
- [Clock reliability validation](APPLE_CLOCK_RELIABILITY_VALIDATION.md)
- [Adaptive collection hypotheses](APPLE_ADAPTIVE_COLLECTION_STRATEGY.md)

The follow-up completed seven Duolingo observations from November 13 at 21:00
through November 16 at 21:00 PST. The results report covers this separate study.
The original pilot reports retain the seven-day collection findings.

## Supporting records

The [archive index](archive/README.md) groups historical development records,
deployment and scheduler preparation, daily execution reports and aggregate
audit metadata. Their original filenames are preserved. Historical setup-time
states are distinct from the completed pilot state in the main documentation.

Full daily evidence, review-level human responses and PostgreSQL backups
remain in private project storage.

## Earlier research

- [Source-feasibility evidence index](../results/README.md)
- [Research guide](../research/README.md)
- [Mobile source comparison](../results/mobile_review_comparison.md)
