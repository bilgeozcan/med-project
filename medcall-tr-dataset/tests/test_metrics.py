"""Tests for retrieval metric computation."""

from __future__ import annotations

import math

import pytest

from medcall_dataset.evaluation.metrics import compute_metrics


def test_compute_metrics_matches_toy_fixture_math() -> None:
    """The toy retrieval example should produce the expected metric values."""

    predictions = [
        ["migren", "hipertansiyon", "fıtık"],
        ["hipertansiyon", "astım", "migren"],
    ]
    labels = ["migren", "migren"]

    metrics = compute_metrics(predictions, labels, [1, 3, 5])
    assert metrics["top_1_accuracy"] == 0.5
    assert metrics["top_3_accuracy"] == 1.0
    assert metrics["mean_reciprocal_rank"] == pytest.approx(2.0 / 3.0)
    assert metrics["exact_match"] == 0.5


def test_compute_metrics_returns_zeros_for_empty_input() -> None:
    """Empty inputs should return zeros rather than NaN values."""

    metrics = compute_metrics([], [], [1, 5])
    assert metrics["top_1_accuracy"] == 0.0
    assert metrics["top_5_accuracy"] == 0.0
    assert metrics["mean_reciprocal_rank"] == 0.0
    assert metrics["exact_match"] == 0.0
    assert not math.isnan(metrics["top_1_accuracy"])
