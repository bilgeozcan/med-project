"""Datasheets-for-Datasets style report rendering for MedCall-TR."""

from __future__ import annotations

import logging
from collections.abc import Mapping
from pathlib import Path
from typing import Any

import yaml

logger = logging.getLogger(__name__)


def _project_root() -> Path:
    """Return the repository root inferred from this module location."""

    return Path(__file__).resolve().parents[3]


def _load_dataset_config() -> Mapping[str, Any]:
    """Load the dataset configuration when available."""

    config_path = _project_root() / "configs" / "dataset.yaml"
    if not config_path.exists():
        return {}
    loaded = yaml.safe_load(config_path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, Mapping) else {}


def build_datasheet(manifest: Mapping[str, Any], out_path: str | Path) -> Path:
    """Write a datasheets-for-datasets style markdown document.

    Args:
        manifest: Export manifest for the processed dataset.
        out_path: Destination markdown file.

    Returns:
        The path to the rendered datasheet.
    """

    output_path = Path(out_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    config_data = _load_dataset_config()
    split_counts = manifest.get("split_counts", {})
    source_names = [
        str(source.get("name"))
        for source in config_data.get("sources", {}).values()
        if isinstance(source, Mapping) and source.get("name")
    ]

    body = f"""# Datasheet for MedCall-TR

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
- Schema version: {manifest.get("schema_version", "unknown")}
- Generated at: {manifest.get("generated_at", "unknown")}
- Git SHA: {manifest.get("git_sha", "unknown")}
- Row count: {manifest.get("row_count", 0)}
- Train split: {split_counts.get("train", 0)}
- Validation split: {split_counts.get("validation", 0)}
- Test split: {split_counts.get("test", 0)}

## Maintenance
The dataset is maintained as a reproducible build artifact. Regenerate it from the repository source of truth rather than editing the exported files by hand.

## Source Datasets
{chr(10).join(f"- {name}" for name in source_names) if source_names else "- See `configs/dataset.yaml` for the configured source list."}

## Notes
The dataset is not intended for diagnosis or treatment decisions, and the complaint rows should always be treated as synthetic or weak-labeled benchmark data.
"""

    output_path.write_text(body, encoding="utf-8")
    logger.info("Datasheet written to %s", output_path)
    return output_path


__all__ = ["build_datasheet"]
