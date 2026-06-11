"""Retrieval metric computation for MedCall-TR baselines."""

from __future__ import annotations

import logging
from collections.abc import Sequence
from typing import Any

import numpy as np

logger = logging.getLogger(__name__)


def _normalize_top_k_values(k_values: Sequence[int]) -> list[int]:
    """Return unique positive K values in ascending order."""

    normalized = sorted({int(value) for value in k_values if int(value) > 0})
    if not normalized:
        raise ValueError("k_values must contain at least one positive integer")
    return normalized


def compute_metrics(
    predictions: list[list[str]],
    labels: list[str],
    k_values: list[int],
) -> dict[str, float | dict[str, Any] | None]:
    """Compute retrieval metrics for ranked candidate lists.

    Args:
        predictions: Ranked candidate identifiers for each example.
        labels: Gold identifier for each example.
        k_values: Retrieval cutoffs to score.

    Returns:
        A metrics dictionary containing top-k accuracy, mean reciprocal rank,
        exact match, and optional placeholders for branch and cosine metrics.
    """

    if len(predictions) != len(labels):
        raise ValueError("predictions and labels must have the same length")

    normalized_k_values = _normalize_top_k_values(k_values)
    labels_array = np.asarray([str(label) for label in labels], dtype=object)
    predictions_list = [list(candidate_list) for candidate_list in predictions]

    metrics: dict[str, float | dict[str, Any] | None] = {}

    for cutoff in normalized_k_values:
        hits = np.asarray(
            [1.0 if label in candidate_list[:cutoff] else 0.0 for label, candidate_list in zip(labels_array, predictions_list)],
            dtype=np.float32,
        )
        metrics[f"top_{cutoff}_accuracy"] = float(hits.mean()) if hits.size else 0.0

    reciprocal_ranks = []
    exact_matches = []
    for label, candidate_list in zip(labels_array, predictions_list):
        exact_matches.append(1.0 if candidate_list and candidate_list[0] == label else 0.0)
        if label in candidate_list:
            reciprocal_ranks.append(1.0 / float(candidate_list.index(label) + 1))
        else:
            reciprocal_ranks.append(0.0)

    metrics["mean_reciprocal_rank"] = float(np.asarray(reciprocal_ranks, dtype=np.float32).mean()) if reciprocal_ranks else 0.0
    metrics["exact_match"] = float(np.asarray(exact_matches, dtype=np.float32).mean()) if exact_matches else 0.0
    metrics["branch_accuracy"] = None
    metrics["cosine_similarity_mean"] = None
    return metrics


__all__ = ["compute_metrics"]
