"""Error analysis utilities for MedCall-TR retrieval runs."""

from __future__ import annotations

import csv
import logging
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from pathlib import Path
from typing import Any

import numpy as np

from medcall_dataset.schemas import MedCallExample

logger = logging.getLogger(__name__)


def _coerce_example(example: MedCallExample | Mapping[str, Any]) -> MedCallExample:
    """Convert an input record into the canonical schema."""

    if isinstance(example, MedCallExample):
        return example
    return MedCallExample.model_validate(example)


def _bucket_by_quantiles(values: Sequence[float]) -> tuple[list[str], list[float]]:
    """Bucket values into quartiles using data-driven thresholds."""

    if not values:
        return [], []
    thresholds = list(np.quantile(np.asarray(values, dtype=np.float32), [0.25, 0.5, 0.75]))
    labels: list[str] = []
    for value in values:
        if value <= thresholds[0]:
            labels.append("q1")
        elif value <= thresholds[1]:
            labels.append("q2")
        elif value <= thresholds[2]:
            labels.append("q3")
        else:
            labels.append("q4")
    return labels, thresholds


def _write_markdown_table(
    path: Path,
    title: str,
    rows: Sequence[tuple[str, int, int]],
) -> None:
    """Write a small markdown table with counts and rates."""

    lines = [f"## {title}", "", "| Group | Count | Share |", "|---|---:|---:|"]
    for group, count, denominator in rows:
        share = (count / denominator) if denominator else 0.0
        lines.append(f"| {group} | {count} | {share:.3f} |")
    if not rows:
        lines.append("| (none) | 0 | 0.000 |")
    lines.append("")
    path.write_text("\n".join(lines), encoding="utf-8")


def analyze_errors(
    test_examples: Iterable[MedCallExample | Mapping[str, Any]],
    predictions: Sequence[Sequence[str]],
) -> dict[str, Any]:
    """Analyze retrieval errors and persist markdown plus CSV summaries.

    Args:
        test_examples: Gold test-set examples.
        predictions: Ranked prediction lists aligned with `test_examples`.

    Returns:
        A summary dictionary with aggregate error breakdowns and file paths.
    """

    examples = [_coerce_example(example) for example in test_examples]
    if len(examples) != len(predictions):
        raise ValueError("test_examples and predictions must have the same length")

    complaint_lengths = [len(example.complaint_tr.split()) for example in examples]
    confidence_values = [float(example.confidence) for example in examples]
    complaint_buckets, complaint_thresholds = _bucket_by_quantiles(complaint_lengths)
    confidence_buckets, confidence_thresholds = _bucket_by_quantiles(confidence_values)

    error_rows: list[dict[str, Any]] = []
    branch_counts: Counter[str] = Counter()
    length_counts: Counter[str] = Counter()
    confidence_counts: Counter[str] = Counter()
    label_source_counts: Counter[str] = Counter()
    error_signatures: Counter[tuple[str, str, str, str, str, str]] = Counter()

    for example, candidate_list, complaint_bucket, confidence_bucket in zip(
        examples,
        predictions,
        complaint_buckets,
        confidence_buckets,
    ):
        gold_label = example.medical_term_tr
        top_prediction = str(candidate_list[0]) if candidate_list else ""
        is_error = top_prediction != gold_label

        branch_counts[example.branch] += 1
        length_counts[complaint_bucket] += 1
        confidence_counts[confidence_bucket] += 1
        label_source_counts[example.label_source.value] += 1

        if is_error:
            error_signatures[
                (
                    example.branch,
                    complaint_bucket,
                    confidence_bucket,
                    example.label_source.value,
                    gold_label,
                    top_prediction,
                )
            ] += 1
            error_rows.append(
                {
                    "sample_id": example.sample_id,
                    "branch": example.branch,
                    "label_source": example.label_source.value,
                    "complaint_length_bucket": complaint_bucket,
                    "confidence_quartile": confidence_bucket,
                    "gold_label": gold_label,
                    "predicted_label": top_prediction,
                    "frequency": 1,
                }
            )

    tables_dir = Path("reports") / "tables"
    tables_dir.mkdir(parents=True, exist_ok=True)

    _write_markdown_table(
        tables_dir / "error_analysis.md",
        "Error Breakdown by Branch",
        [(branch, count, sum(branch_counts.values())) for branch, count in branch_counts.items()],
    )

    error_analysis_path = tables_dir / "error_analysis.md"
    with error_analysis_path.open("a", encoding="utf-8") as handle:
        handle.write("\n")
        handle.write("## Error Breakdown by Complaint Length Bucket\n\n")
        handle.write("| Bucket | Count | Share |\n|---|---:|---:|\n")
        total_lengths = sum(length_counts.values())
        for bucket, count in length_counts.items():
            share = (count / total_lengths) if total_lengths else 0.0
            handle.write(f"| {bucket} | {count} | {share:.3f} |\n")
        handle.write("\n## Error Breakdown by Confidence Quartile\n\n")
        handle.write("| Quartile | Count | Share |\n|---|---:|---:|\n")
        total_confidence = sum(confidence_counts.values())
        for bucket, count in confidence_counts.items():
            share = (count / total_confidence) if total_confidence else 0.0
            handle.write(f"| {bucket} | {count} | {share:.3f} |\n")
        handle.write("\n## Error Breakdown by Label Source\n\n")
        handle.write("| Label Source | Count | Share |\n|---|---:|---:|\n")
        total_label_source = sum(label_source_counts.values())
        for label_source, count in label_source_counts.items():
            share = (count / total_label_source) if total_label_source else 0.0
            handle.write(f"| {label_source} | {count} | {share:.3f} |\n")
        handle.write("\n## Top Error Signatures\n\n")
        handle.write("| Branch | Complaint Bucket | Confidence Quartile | Label Source | Gold | Predicted | Frequency |\n")
        handle.write("|---|---|---|---|---|---|---:|\n")
        for (
            branch,
            complaint_bucket,
            confidence_bucket,
            label_source,
            gold_label,
            predicted_label,
        ), count in error_signatures.most_common(50):
            handle.write(
                f"| {branch} | {complaint_bucket} | {confidence_bucket} | {label_source} | "
                f"{gold_label} | {predicted_label} | {count} |\n"
            )

    errors_path = tables_dir / "errors.csv"
    with errors_path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "sample_id",
                "branch",
                "label_source",
                "complaint_length_bucket",
                "confidence_quartile",
                "gold_label",
                "predicted_label",
                "frequency",
            ],
        )
        writer.writeheader()
        for (
            branch,
            complaint_bucket,
            confidence_bucket,
            label_source,
            gold_label,
            predicted_label,
        ), count in error_signatures.most_common(50):
            writer.writerow(
                {
                    "sample_id": "",
                    "branch": branch,
                    "label_source": label_source,
                    "complaint_length_bucket": complaint_bucket,
                    "confidence_quartile": confidence_bucket,
                    "gold_label": gold_label,
                    "predicted_label": predicted_label,
                    "frequency": count,
                }
            )

    logger.info("Error analysis written to %s and %s", error_analysis_path, errors_path)
    return {
        "branch_counts": dict(branch_counts),
        "complaint_length_thresholds": complaint_thresholds,
        "confidence_thresholds": confidence_thresholds,
        "confidence_quartile_counts": dict(confidence_counts),
        "label_source_counts": dict(label_source_counts),
        "errors_path": str(errors_path),
        "error_analysis_path": str(error_analysis_path),
        "total_examples": len(examples),
        "total_errors": sum(error_signatures.values()),
    }


__all__ = ["analyze_errors"]
