"""Report orchestration for evaluation artifacts and figures."""

from __future__ import annotations

import json
import logging
from collections import Counter
from collections.abc import Mapping, Sequence
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

from medcall_dataset.reporting.dataset_card import build_dataset_card
from medcall_dataset.reporting.datasheet import build_datasheet

logger = logging.getLogger(__name__)


def _load_json(path: Path) -> Mapping[str, Any] | None:
    """Load a JSON file if it exists."""

    if not path.exists():
        return None
    loaded = json.loads(path.read_text(encoding="utf-8"))
    return loaded if isinstance(loaded, Mapping) else None


def _load_jsonl_records(path: Path) -> list[dict[str, Any]]:
    """Load line-delimited JSON records from disk."""

    if not path.exists():
        return []
    records: list[dict[str, Any]] = []
    with path.open("r", encoding="utf-8") as handle:
        for line in handle:
            stripped = line.strip()
            if stripped:
                records.append(json.loads(stripped))
    return records


def _save_bar_chart(path: Path, title: str, labels: Sequence[str], values: Sequence[int]) -> None:
    """Save a bar chart to disk."""

    fig, ax = plt.subplots(figsize=(8, 5))
    if labels and values:
        ax.bar(labels, values, color="#22577a")
        ax.set_ylabel("Count")
        ax.set_title(title)
        ax.tick_params(axis="x", rotation=30)
    else:
        ax.text(0.5, 0.5, "No data available", ha="center", va="center")
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def _save_histogram(path: Path, title: str, values: Sequence[float], xlabel: str) -> None:
    """Save a histogram to disk."""

    fig, ax = plt.subplots(figsize=(8, 5))
    if values:
        ax.hist(values, bins=min(len(values), 20), color="#3a7ca5", edgecolor="white")
        ax.set_ylabel("Count")
        ax.set_xlabel(xlabel)
        ax.set_title(title)
    else:
        ax.text(0.5, 0.5, "No data available", ha="center", va="center")
        ax.set_axis_off()
    fig.tight_layout()
    fig.savefig(path, dpi=160, bbox_inches="tight")
    plt.close(fig)


def _extract_metric_value(metric_value: Any) -> float | None:
    """Flatten nested metric structures for table rendering."""

    if isinstance(metric_value, Mapping):
        for key in ("micro", "macro"):
            nested_value = metric_value.get(key)
            if isinstance(nested_value, (int, float)):
                return float(nested_value)
        return None
    if isinstance(metric_value, (int, float)):
        return float(metric_value)
    return None


def _render_metrics_table(evaluation_results: Mapping[str, Any] | None, out_path: Path) -> None:
    """Write a markdown table of baseline metrics."""

    baselines = evaluation_results.get("baselines", {}) if evaluation_results else {}
    if not isinstance(baselines, Mapping) or not baselines:
        out_path.write_text(
            "# Metrics Table\n\n_evaluation pending — run python -m medcall_dataset evaluate_",
            encoding="utf-8",
        )
        return

    preferred_columns = [
        "exact_match",
        "top_1_accuracy",
        "top_3_accuracy",
        "top_5_accuracy",
        "mean_reciprocal_rank",
        "cosine_similarity_mean",
        "branch_accuracy",
    ]
    extra_columns: list[str] = []
    for metrics in baselines.values():
        if isinstance(metrics, Mapping):
            for key in metrics.keys():
                if key not in preferred_columns and key not in extra_columns:
                    extra_columns.append(key)
    columns = preferred_columns + extra_columns

    lines = ["# Metrics Table", "", "| Baseline | " + " | ".join(columns) + " |"]
    lines.append("|---|" + "|".join("---" for _ in columns) + "|")
    for baseline_name, metrics in baselines.items():
        row_values: list[str] = []
        for column in columns:
            value = metrics.get(column) if isinstance(metrics, Mapping) else None
            flattened = _extract_metric_value(value)
            row_values.append("" if flattened is None else f"{flattened:.4f}")
        lines.append("| " + baseline_name + " | " + " | ".join(row_values) + " |")
    out_path.write_text("\n".join(lines), encoding="utf-8")


def build_report(processed_dir: str | Path, reports_dir: str | Path) -> Path:
    """Render the evaluation report, dataset card, datasheet, tables, and figures.

    Args:
        processed_dir: Directory containing exported dataset artifacts.
        reports_dir: Destination directory for report outputs.

    Returns:
        The path to the generated reports directory.
    """

    processed_path = Path(processed_dir)
    reports_path = Path(reports_dir)
    figures_path = reports_path / "figures"
    tables_path = reports_path / "tables"
    figures_path.mkdir(parents=True, exist_ok=True)
    tables_path.mkdir(parents=True, exist_ok=True)

    manifest = _load_json(processed_path / "manifest.json") or {}
    evaluation_results = _load_json(reports_path / "evaluation_results.json")
    records = _load_jsonl_records(processed_path / "dataset.jsonl")

    branch_counts: Counter[str] = Counter()
    split_counts: Counter[str] = Counter()
    confidence_values: list[float] = []
    complaint_lengths: list[float] = []
    for record in records:
        branch = record.get("branch")
        if branch is not None:
            branch_counts[str(branch)] += 1
        split = record.get("split")
        if split is not None:
            split_counts[str(split)] += 1
        confidence = record.get("confidence")
        if confidence is not None:
            confidence_values.append(float(confidence))
        complaint = record.get("complaint_tr")
        if complaint is not None:
            complaint_lengths.append(float(len(str(complaint).split())))

    if not split_counts and isinstance(manifest.get("split_counts"), Mapping):
        split_counts.update({str(key): int(value) for key, value in manifest["split_counts"].items()})

    _save_bar_chart(
        figures_path / "branch_distribution.png",
        "Branch Distribution",
        list(branch_counts.keys()),
        list(branch_counts.values()),
    )
    _save_histogram(
        figures_path / "confidence_histogram.png",
        "Confidence Histogram",
        confidence_values,
        "Confidence",
    )
    _save_bar_chart(
        figures_path / "split_sizes.png",
        "Split Sizes",
        list(split_counts.keys()),
        list(split_counts.values()),
    )
    _save_histogram(
        figures_path / "complaint_length_hist.png",
        "Complaint Length Histogram",
        complaint_lengths,
        "Complaint length (tokens)",
    )

    _render_metrics_table(evaluation_results, tables_path / "metrics_table.md")
    build_dataset_card(manifest, evaluation_results, reports_path / "dataset_card.md")
    build_datasheet(manifest, reports_path / "datasheet.md")

    logger.info("Report artifacts written to %s", reports_path)
    return reports_path


__all__ = ["build_report"]
