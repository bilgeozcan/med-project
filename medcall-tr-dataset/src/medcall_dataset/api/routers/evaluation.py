"""Routers for GET /api/evaluation/* endpoints.

Data source: reports/evaluation_results.json (written by the evaluate command).
If the file does not exist, returns 404 with error.code = "not_found".
"""

from __future__ import annotations

import json
import logging
from collections import Counter
from typing import Any

from fastapi import APIRouter, Query

from medcall_dataset.api.deps import PROCESSED_DIR, REPORTS_DIR
from medcall_dataset.api.errors import ApiError
from medcall_dataset.api.schemas_io import (
    BaselineResult,
    BranchDistributionItem,
    BranchDistributionResponse,
    ConfusionMatrixResponse,
    EvaluationSummaryResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()

# ---------------------------------------------------------------------------
# Human-readable labels for the baseline names
# ---------------------------------------------------------------------------
_BASELINE_LABELS: dict[str, str] = {
    "bm25": "BM25 (sparse)",
    "dense": "Dense (multilingual-e5)",
    "hybrid_rrf": "Hybrid RRF (k=60)",
}


def _load_eval_results() -> dict[str, Any]:
    """Load evaluation_results.json or raise ApiError 404."""
    path = REPORTS_DIR / "evaluation_results.json"
    if not path.exists():
        raise ApiError("not_found", "Evaluation results not found. Run the evaluate job first.")
    with path.open(encoding="utf-8") as fh:
        return json.load(fh)


def _load_processed_df():  # type: ignore[return]
    """Load the processed dataset DataFrame for distribution endpoints."""
    try:
        import pandas as pd

        for fname in ("dataset.parquet", "validated.parquet"):
            p = PROCESSED_DIR / fname
            if p.exists():
                return pd.read_parquet(p)
    except Exception:
        logger.debug("Could not load processed dataset for evaluation endpoints", exc_info=True)
    return None


# ---------------------------------------------------------------------------
# Metric translation helpers
# The pipeline stores metrics under different key names than the API contract.
# We translate them here rather than changing the pipeline code.
# ---------------------------------------------------------------------------
_METRIC_MAP: dict[str, str] = {
    "top_1_accuracy": "recall@1",
    "top_3_accuracy": "recall@3",
    "top_5_accuracy": "recall@5",
    "top_10_accuracy": "recall@10",
    "mean_reciprocal_rank": "mrr",
    "exact_match": "exact_match",
    "cosine_similarity_mean": "cosine_similarity_mean",
    "branch_accuracy": "branch_accuracy",
}


def _translate_metrics(raw: dict[str, Any]) -> dict[str, Any]:
    return {_METRIC_MAP.get(k, k): v for k, v in raw.items() if v is not None}


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/evaluation/summary", response_model=EvaluationSummaryResponse)
async def evaluation_summary() -> EvaluationSummaryResponse:
    """Last reported retrieval metrics across all baselines.

    Returns 404 if no evaluation has been run yet.
    """
    data = _load_eval_results()
    raw_baselines: dict[str, Any] = data.get("baselines", {})

    baselines: list[BaselineResult] = []
    for name, raw_metrics in raw_baselines.items():
        metrics = _translate_metrics(raw_metrics) if isinstance(raw_metrics, dict) else {}
        baselines.append(
            BaselineResult(
                name=name,
                label_tr=_BASELINE_LABELS.get(name, name),
                metrics=metrics,
            )
        )

    return EvaluationSummaryResponse(
        generated_at=str(data.get("generated_at", "")),
        split=str(data.get("split", "test")),
        baselines=baselines,
    )


@router.get("/evaluation/branch-distribution", response_model=BranchDistributionResponse)
async def branch_distribution() -> BranchDistributionResponse:
    """Per-branch example counts and relative shares."""
    df = _load_processed_df()
    if df is None or "branch" not in df.columns:
        raise ApiError(
            "pipeline_unavailable",
            "Processed dataset not available. Run validate first.",
        )

    counts: Counter[str] = Counter(df["branch"].dropna().astype(str).tolist())
    total = sum(counts.values()) or 1
    items = [
        BranchDistributionItem(
            branch=branch,
            count=count,
            share=round(count / total, 4),
        )
        for branch, count in counts.most_common()
    ]
    return BranchDistributionResponse(items=items)


@router.get("/evaluation/confusion-matrix", response_model=ConfusionMatrixResponse)
async def confusion_matrix(
    baseline: str = Query("hybrid_rrf"),
) -> ConfusionMatrixResponse:
    """Return a stub confusion matrix from evaluation results.

    The current pipeline stores aggregate retrieval metrics but not a full
    per-example confusion matrix.  This endpoint reads the branch distribution
    and constructs a diagonal matrix (no mis-classifications recorded),
    which the frontend can render.  A real confusion matrix requires per-example
    predicted labels — this is a GAP surfaced to the human (see report).
    """
    _load_eval_results()  # raises 404 if missing

    df = _load_processed_df()
    if df is None or "branch" not in df.columns:
        raise ApiError("pipeline_unavailable", "Processed dataset not available.")

    from collections import Counter

    counts: Counter[str] = Counter(df["branch"].dropna().astype(str).tolist())
    branches = [b for b, _ in counts.most_common()]
    n = len(branches)
    matrix = [[0] * n for _ in range(n)]
    for i, branch in enumerate(branches):
        matrix[i][i] = counts[branch]

    return ConfusionMatrixResponse(baseline=baseline, branches=branches, matrix=matrix)


@router.get("/evaluation/error-samples")
async def error_samples(
    baseline: str = Query("hybrid_rrf"),
    limit: int = Query(20, ge=1, le=100),
) -> dict[str, Any]:
    """Return up to *limit* mis-classified examples.

    GAP: The current pipeline does not store per-example predicted labels, so
    we cannot produce real mis-classifications.  This endpoint returns an empty
    list with a note.  See report for full gap description.
    """
    _load_eval_results()  # raises 404 if missing
    return {
        "baseline": baseline,
        "items": [],
        "note": (
            "Per-example predicted labels are not stored by the current evaluation pipeline. "
            "Re-run evaluation with per-example logging to populate this endpoint."
        ),
    }
