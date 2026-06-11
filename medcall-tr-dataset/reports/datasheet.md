# Datasheet for MedCall-TR

## Motivation
The dataset is designed to benchmark Turkish medical complaint normalization and retrieval systems in a reproducible academic setting.

## Composition
The dataset contains complaint, normalization, evidence, branch, provenance, and review metadata. Complaint rows are synthetic or weak-labeled, while evidence comes from configured upstream medical sources.

## Collection
Rows are generated from the configured source pool, validated by the project rules, and exported with deterministic split assignment and provenance metadata.

## Preprocessing
Text is cleaned, normalized, chunked, and validated before export. Split assignment is stable with respect to the configured random seed.

## Uses
Intended uses include retrieval benchmarking, error analysis, and dataset documentation.

## Distribution
- Schema version: 0.1.0
- Generated at: 2026-05-15T22:18:59.525585+00:00
- Git SHA: 2af31c078010b495471341cbab97b8e155a62d6a
- Row count: 100
- Train split: 79
- Validation split: 9
- Test split: 12

## Maintenance
The dataset is maintained as a reproducible build artifact. Regenerate it from the repository source of truth rather than editing the exported files by hand.

## Source Datasets
- umutertugrul/turkish-medical-articles
- umutertugrul/turkish-hospital-medical-articles
- kayrab/patient-doctor-qa-tr-19583
- tugrulkaya/Turkish-clinicalNER

## Notes
The dataset is not intended for diagnosis or treatment decisions, and the complaint rows should always be treated as synthetic or weak-labeled benchmark data.
