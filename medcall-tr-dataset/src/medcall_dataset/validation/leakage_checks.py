"""Split leakage detection for MedCall-TR datasets.

Chunk-level leakage is forbidden and must be checked before exporting final
splits. Complaint-level overlap is allowed but logged so reviewers can inspect
whether the same patient wording appears across different partitions.
"""

from __future__ import annotations

import logging
from collections.abc import Mapping, Sequence

logger = logging.getLogger(__name__)


class LeakageError(RuntimeError):
    """Raised when train/validation/test splits share source chunks."""


def _value(row: object, field: str) -> str:
    """Return a string field from either a mapping or an object with attributes."""
    if isinstance(row, Mapping):
        value = row.get(field)
    else:
        value = getattr(row, field, None)
    return "" if value is None else str(value)


def _overlap(left: Sequence[object], right: Sequence[object], field: str) -> tuple[int, set[str]]:
    """Return the size and members of the exact overlap between two splits."""
    left_values = {_value(row, field) for row in left if _value(row, field)}
    right_values = {_value(row, field) for row in right if _value(row, field)}
    shared = left_values & right_values
    return len(shared), shared


def check_leakage(
    train: list[object],
    val: list[object],
    test: list[object],
) -> dict[str, dict[str, int]]:
    """Check for exact complaint overlap and forbidden chunk-level leakage.

    Args:
        train: Training split rows.
        val: Validation split rows.
        test: Test split rows.

    Returns:
        A nested dictionary with pairwise overlap counts for complaints and chunks.

    Raises:
        LeakageError: If any chunk ID appears in more than one split.
    """
    pairs = {
        "train_val": (train, val),
        "train_test": (train, test),
        "val_test": (val, test),
    }

    complaint_overlaps: dict[str, int] = {}
    chunk_overlaps: dict[str, int] = {}
    leaked_chunks: set[str] = set()

    for pair_name, (left, right) in pairs.items():
        complaint_count, complaint_shared = _overlap(left, right, "complaint_tr")
        chunk_count, chunk_shared = _overlap(left, right, "source_chunk_id")
        complaint_overlaps[pair_name] = complaint_count
        chunk_overlaps[pair_name] = chunk_count
        if complaint_shared:
            logger.warning(
                "Complaint-level overlap detected for %s: %s",
                pair_name,
                ", ".join(sorted(complaint_shared)),
            )
        if chunk_shared:
            leaked_chunks.update(chunk_shared)

    if leaked_chunks:
        raise LeakageError(
            "Forbidden chunk-level leakage detected across splits: "
            + ", ".join(sorted(leaked_chunks))
        )

    complaint_overlaps["total"] = sum(complaint_overlaps.values())
    chunk_overlaps["total"] = sum(chunk_overlaps.values())
    return {
        "complaint_overlaps": complaint_overlaps,
        "chunk_overlaps": chunk_overlaps,
    }
