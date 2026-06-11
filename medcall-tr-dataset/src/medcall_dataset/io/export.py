"""Dataset export helpers for deterministic split assignment and persistence."""

from __future__ import annotations

import csv
import json
import logging
import random
import subprocess
from collections.abc import Iterable, Mapping, Sequence
from datetime import UTC, datetime
from math import isclose
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from medcall_dataset.schemas import MedCallExample, Split
from medcall_dataset.validation.leakage_checks import check_leakage

logger = logging.getLogger(__name__)

DEFAULT_RANDOM_SEED = 42
DEFAULT_SCHEMA_VERSION = "0.1.0"
def _coerce_example(example: MedCallExample | Mapping[str, Any]) -> MedCallExample:
    """Validate and normalize an example into the canonical Pydantic model."""

    if isinstance(example, MedCallExample):
        return example
    return MedCallExample.model_validate(example)


def _chunk_split_counts(
    chunk_ids: Sequence[str],
    train: float,
    val: float,
    test: float,
) -> dict[str, int]:
    """Return deterministic chunk counts for each split."""

    total_chunks = len(chunk_ids)
    if total_chunks == 0:
        return {split.value: 0 for split in Split if split is not Split.UNASSIGNED}

    proportions = {
        Split.TRAIN.value: train,
        Split.VALIDATION.value: val,
        Split.TEST.value: test,
    }
    targets = {name: proportion * total_chunks for name, proportion in proportions.items()}
    counts = {name: int(target) for name, target in targets.items()}
    remainder = total_chunks - sum(counts.values())
    fractional = sorted(
        ((targets[name] - counts[name], name) for name in counts),
        key=lambda item: (-item[0], item[1]),
    )
    for _, split_name in fractional[:remainder]:
        counts[split_name] += 1

    positive_splits = [name for name, proportion in proportions.items() if proportion > 0]
    while True:
        empty_splits = [name for name in positive_splits if counts[name] == 0]
        if not empty_splits:
            break
        donor_name = max(counts, key=counts.get)
        if counts[donor_name] <= 1:
            break
        recipient_name = empty_splits[0]
        counts[donor_name] -= 1
        counts[recipient_name] += 1

    logger.debug("Chunk split counts for %d chunks: %s", total_chunks, counts)
    return counts


def _validate_split_proportions(train: float, val: float, test: float) -> None:
    """Ensure split proportions are valid and sum to one."""

    if any(value < 0 for value in (train, val, test)):
        raise ValueError("split proportions must be non-negative")
    if not isclose(train + val + test, 1.0, rel_tol=1e-9, abs_tol=1e-9):
        raise ValueError("split proportions must sum to 1.0")


def _split_examples(
    examples: Sequence[MedCallExample],
    train: float,
    val: float,
    test: float,
    seed: int,
) -> list[MedCallExample]:
    """Assign split labels at the chunk level while preserving row order."""

    _validate_split_proportions(train, val, test)
    chunk_ids = sorted({example.source_chunk_id for example in examples})
    counts = _chunk_split_counts(chunk_ids, train=train, val=val, test=test)

    shuffled_chunks = list(chunk_ids)
    random.Random(seed).shuffle(shuffled_chunks)
    split_order = (
        (Split.TRAIN.value, counts[Split.TRAIN.value]),
        (Split.VALIDATION.value, counts[Split.VALIDATION.value]),
        (Split.TEST.value, counts[Split.TEST.value]),
    )

    chunk_to_split: dict[str, str] = {}
    cursor = 0
    for split_name, count in split_order:
        for chunk_id in shuffled_chunks[cursor : cursor + count]:
            chunk_to_split[chunk_id] = split_name
        cursor += count

    assigned: list[MedCallExample] = []
    for example in examples:
        split_name = chunk_to_split.get(example.source_chunk_id)
        if split_name is None:
            raise RuntimeError(f"No split assigned for chunk_id={example.source_chunk_id!r}")
        assigned.append(example.model_copy(update={"split": Split(split_name)}))
    return assigned


def assign_splits(
    examples: Iterable[MedCallExample | Mapping[str, Any]],
    train: float = 0.8,
    val: float = 0.1,
    test: float = 0.1,
    seed: int = DEFAULT_RANDOM_SEED,
) -> list[MedCallExample]:
    """Assign deterministic train/validation/test splits grouped by source chunk.

    All rows sharing the same ``source_chunk_id`` are kept in the same split to
    prevent leakage across partitions. The chunk set is shuffled with
    ``seed=42`` by default, then allocated to train/validation/test in the
    configured proportions.

    Args:
        examples: Dataset rows to split.
        train: Proportion assigned to the training split.
        val: Proportion assigned to the validation split.
        test: Proportion assigned to the test split.
        seed: Random seed used to shuffle chunk IDs.

    Returns:
        A new list of ``MedCallExample`` rows with split labels assigned.
    """

    coerced = [_coerce_example(example) for example in examples]
    return _split_examples(coerced, train=train, val=val, test=test, seed=seed)


def _dump_jsonl(path: Path, rows: Sequence[Mapping[str, Any]]) -> None:
    """Write rows to a UTF-8 JSONL file."""

    with path.open("w", encoding="utf-8", newline="\n") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False))
            handle.write("\n")


def _best_effort_git_sha() -> str:
    """Return the current git SHA, or ``unknown`` if it cannot be resolved."""

    project_root = Path(__file__).resolve().parents[3]
    try:
        result = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=project_root,
            capture_output=True,
            text=True,
            check=False,
        )
    except OSError as exc:  # pragma: no cover - environment dependent
        logger.debug("Git SHA lookup failed: %s", exc)
        return "unknown"
    if result.returncode != 0:
        logger.debug("Git SHA lookup failed: %s", result.stderr.strip())
        return "unknown"
    return result.stdout.strip() or "unknown"


def _review_rows(rows: Sequence[Mapping[str, Any]]) -> list[dict[str, Any]]:
    """Return CSV-ready review queue rows with truncated evidence text."""

    review_rows: list[dict[str, Any]] = []
    for row in rows:
        if not row.get("needs_review"):
            continue
        review_reason = row.get("review_reason") or []
        review_rows.append(
            {
                "sample_id": row.get("sample_id", ""),
                "complaint_tr": row.get("complaint_tr", ""),
                "medical_term_tr": row.get("medical_term_tr", ""),
                "branch": row.get("branch", ""),
                "confidence": row.get("confidence", ""),
                "needs_review": row.get("needs_review", False),
                "review_reason": "; ".join(review_reason),
                "source_url": row.get("source_url") or "",
                "evidence_text": (row.get("evidence_text") or "")[:300],
            }
        )
    return review_rows


def export_dataset(
    examples: Iterable[MedCallExample | Mapping[str, Any]],
    out_dir: str | Path,
    *,
    train: float = 0.8,
    val: float = 0.1,
    test: float = 0.1,
    seed: int = DEFAULT_RANDOM_SEED,
) -> Path:
    """Export the validated dataset to parquet, JSONL, CSV, and a manifest.

    Args:
        examples: Validated MedCall rows to persist.
        out_dir: Output directory for the processed dataset files.
        train: Proportion assigned to the training split.
        val: Proportion assigned to the validation split.
        test: Proportion assigned to the test split.
        seed: Random seed used for deterministic split assignment.

    Returns:
        The path to the generated ``manifest.json`` file.
    """

    output_dir = Path(out_dir)
    output_dir.mkdir(parents=True, exist_ok=True)

    assigned_examples = assign_splits(examples, train=train, val=val, test=test, seed=seed)
    splits = {
        Split.TRAIN.value: [example for example in assigned_examples if example.split == Split.TRAIN],
        Split.VALIDATION.value: [
            example for example in assigned_examples if example.split == Split.VALIDATION
        ],
        Split.TEST.value: [example for example in assigned_examples if example.split == Split.TEST],
    }

    leakage_summary = check_leakage(
        splits[Split.TRAIN.value],
        splits[Split.VALIDATION.value],
        splits[Split.TEST.value],
    )

    records = [example.model_dump(mode="json") for example in assigned_examples]
    record_table = pa.Table.from_pylist(records)
    pq.write_table(record_table, output_dir / "dataset.parquet")
    _dump_jsonl(output_dir / "dataset.jsonl", records)
    for split_name, rows in splits.items():
        _dump_jsonl(output_dir / f"{split_name}.jsonl", [row.model_dump(mode="json") for row in rows])

    review_rows = _review_rows(records)
    review_path = output_dir / "review_queue.csv"
    with review_path.open("w", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(
            handle,
            fieldnames=[
                "sample_id",
                "complaint_tr",
                "medical_term_tr",
                "branch",
                "confidence",
                "needs_review",
                "review_reason",
                "source_url",
                "evidence_text",
            ],
        )
        writer.writeheader()
        writer.writerows(review_rows)

    schema_version = assigned_examples[0].version if assigned_examples else DEFAULT_SCHEMA_VERSION
    manifest = {
        "schema_version": schema_version,
        "random_seed": seed,
        "generated_at": datetime.now(UTC).isoformat(),
        "git_sha": _best_effort_git_sha(),
        "row_count": len(records),
        "split_counts": {name: len(rows) for name, rows in splits.items()},
        "files": {
            "dataset_parquet": "dataset.parquet",
            "dataset_jsonl": "dataset.jsonl",
            "train_jsonl": "train.jsonl",
            "validation_jsonl": "validation.jsonl",
            "test_jsonl": "test.jsonl",
            "review_queue_csv": "review_queue.csv",
        },
        "leakage_check": leakage_summary,
    }
    manifest_path = output_dir / "manifest.json"
    manifest_path.write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    logger.info("Exported %d rows to %s", len(records), output_dir)
    return manifest_path


__all__ = ["assign_splits", "export_dataset"]
