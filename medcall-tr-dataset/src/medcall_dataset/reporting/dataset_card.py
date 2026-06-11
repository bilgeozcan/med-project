"""Dataset card rendering for MedCall-TR."""

from __future__ import annotations

import json
import logging
from collections.abc import Mapping
from datetime import datetime
from pathlib import Path
from typing import Any, get_args, get_origin

import yaml

from medcall_dataset.schemas import MedCallExample

logger = logging.getLogger(__name__)


def _project_root() -> Path:
    """Return the repository root inferred from this module location."""

    return Path(__file__).resolve().parents[3]


def _load_source_datasets() -> list[str]:
    """Load configured upstream datasets from the project config."""

    config_path = _project_root() / "configs" / "dataset.yaml"
    if not config_path.exists():
        return []
    config_data = yaml.safe_load(config_path.read_text(encoding="utf-8")) or {}
    sources = config_data.get("sources", {})
    dataset_names: list[str] = []
    for source_config in sources.values():
        name = source_config.get("name") if isinstance(source_config, Mapping) else None
        if name:
            dataset_names.append(str(name))
    return dataset_names


def _annotation_to_text(annotation: Any) -> str:
    """Render a Pydantic field annotation into a compact human-readable label."""

    origin = get_origin(annotation)
    args = get_args(annotation)
    if origin is list and args:
        return f"list[{_annotation_to_text(args[0])}]"
    if origin is tuple and args:
        inner = ", ".join(_annotation_to_text(arg) for arg in args)
        return f"tuple[{inner}]"
    if origin is dict and len(args) == 2:
        return f"dict[{_annotation_to_text(args[0])}, {_annotation_to_text(args[1])}]"
    if origin is not None:
        rendered = ", ".join(_annotation_to_text(arg) for arg in args)
        return f"{getattr(origin, '__name__', str(origin))}[{rendered}]"
    if annotation is Any:
        return "Any"
    if annotation is str:
        return "str"
    if annotation is int:
        return "int"
    if annotation is float:
        return "float"
    if annotation is bool:
        return "bool"
    if annotation is None or annotation is type(None):  # noqa: E721
        return "None"
    return getattr(annotation, "__name__", str(annotation).replace("typing.", ""))


def _format_default(field: Any) -> str:
    """Format a Pydantic field default for table output."""

    if field.is_required():
        return "required"
    if field.default_factory is not None:
        return "factory"
    default = field.default
    if isinstance(default, datetime):
        return default.isoformat()
    if isinstance(default, list):
        return "[]"
    if default is None:
        return "None"
    return json.dumps(default, ensure_ascii=False)


def _render_schema_table() -> str:
    """Render the `MedCallExample` schema as a markdown table."""

    lines = [
        "| Field | Type | Required | Default |",
        "|---|---|---|---|",
    ]
    for field_name, field_info in MedCallExample.model_fields.items():
        lines.append(
            "| {field} | {type_name} | {required} | {default} |".format(
                field=field_name,
                type_name=_annotation_to_text(field_info.annotation),
                required="yes" if field_info.is_required() else "no",
                default=_format_default(field_info),
            )
        )
    return "\n".join(lines)


def _render_source_datasets() -> str:
    """Render the configured upstream datasets as a markdown list."""

    source_datasets = _load_source_datasets()
    if not source_datasets:
        return "The upstream source list is configured in `configs/dataset.yaml`."
    return "\n".join(f"- {dataset}" for dataset in source_datasets)


def _render_metrics(metrics: Mapping[str, Any] | None) -> str:
    """Render evaluation metrics or a pending notice."""

    if not metrics or not metrics.get("baselines"):
        return "_evaluation pending — run python -m medcall_dataset evaluate_"
    return "```json\n" + json.dumps(metrics, ensure_ascii=False, indent=2) + "\n```"


def build_dataset_card(
    manifest: Mapping[str, Any],
    metrics: Mapping[str, Any] | None,
    out_path: str | Path,
) -> Path:
    """Write the Hugging Face-style dataset card for the generated dataset.

    Args:
        manifest: Export manifest for the processed dataset.
        metrics: Evaluation payload loaded from `evaluation_results.json`.
        out_path: Destination markdown file.

    Returns:
        The path to the rendered dataset card.
    """

    output_path = Path(out_path)
    output_path.parent.mkdir(parents=True, exist_ok=True)

    split_counts = manifest.get("split_counts", {})
    source_datasets = _render_source_datasets()
    schema_table = _render_schema_table()
    metrics_block = _render_metrics(metrics)

    front_matter = "\n".join(
        [
            "---",
            "language: tr",
            "task_categories: [text-classification, information-retrieval]",
            "task_ids: [medical-complaint-normalization, symptom-mapping]",
            "tags: [turkish, medical, nlp, synthetic, rag]",
            "license: cc-by-4.0",
            "---",
        ]
    )

    body = f"""# MedCall-TR Dataset

## Dataset Summary
MedCall-TR is a Turkish medical complaint normalization dataset built from configured upstream medical sources and synthetic complaint generation. It is intended for retrieval and normalization benchmarking, not clinical use.

## ⚠️ Synthetic Data Disclosure
The dataset contains synthetic complaint examples and weakly labeled supervision generated by the pipeline. The medical evidence sources are real upstream documents, but the complaint rows themselves are not patient-authored records.

## Supported Tasks
- Medical complaint normalization
- Symptom mapping
- Retrieval evaluation against medical terminology labels

## Source Datasets
{source_datasets}

## Data Fields (full schema table)
{schema_table}

## Data Splits
- Train: {split_counts.get("train", 0)}
- Validation: {split_counts.get("validation", 0)}
- Test: {split_counts.get("test", 0)}

## Generation Method
Synthetic complaints are generated from the upstream evidence pool, validated against the project rules, and assigned deterministic splits by `source_chunk_id`.

## Intended Use
This dataset is intended for academic experimentation on Turkish medical complaint retrieval and normalization.

## Out-of-Scope Use Cases
- Clinical diagnosis
- Treatment recommendation
- Patient triage
- Use as a substitute for medical advice

## Risks and Limitations
- The complaint rows are synthetic or weak-labeled and therefore do not represent direct patient speech.
- Retrieval metrics reflect benchmark performance on this dataset, not clinical correctness.
- The source evidence is limited to the configured upstream datasets.

## Evaluation Results (computed — no hard-coded numbers)
{metrics_block}

## Citation
Please cite the project and its upstream sources according to the repository documentation.
"""

    output_path.write_text(front_matter + "\n\n" + body, encoding="utf-8")
    logger.info("Dataset card written to %s", output_path)
    return output_path


__all__ = ["build_dataset_card"]
