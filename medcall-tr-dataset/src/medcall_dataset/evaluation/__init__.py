"""Evaluation helpers for MedCall-TR baselines and error analysis."""

from __future__ import annotations

from medcall_dataset.evaluation.error_analysis import analyze_errors
from medcall_dataset.evaluation.evaluate_retrieval import evaluate_baselines
from medcall_dataset.evaluation.metrics import compute_metrics

__all__ = ["analyze_errors", "compute_metrics", "evaluate_baselines"]
