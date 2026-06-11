"""Routers for GET /api/dataset and GET /api/dataset/{sample_id}.

Reads from data/processed/dataset.jsonl first. The parquet artifact is useful
for offline analysis, but pyarrow can hard-crash this Windows/Python runtime
inside a request handler.
"""

from __future__ import annotations

import json
import logging
import math
import time
from pathlib import Path
from typing import Any
from collections import Counter

from fastapi import APIRouter, Query

from medcall_dataset.api.deps import PROCESSED_DIR
from medcall_dataset.api.errors import ApiError
from medcall_dataset.api.schemas_io import DatasetFacets, DatasetListResponse, FacetItem

logger = logging.getLogger(__name__)
router = APIRouter()

# ---------------------------------------------------------------------------
# Module-level cache (TTL = 5 min)
# ---------------------------------------------------------------------------
_DF_CACHE: dict[str, Any] = {}
_ROWS_CACHE: dict[str, Any] = {}
_DF_CACHE_TTL = 300  # seconds


def _load_rows() -> list[dict[str, Any]] | None:
    """Load processed dataset rows from JSONL with a short TTL cache."""
    now = time.monotonic()
    # Compatibility for tests and older callers that patch an in-memory
    # DataFrame instead of the JSONL-backed row cache.
    if _DF_CACHE.get("df") is not None and now - _DF_CACHE.get("ts", 0) < _DF_CACHE_TTL:
        df = _DF_CACHE["df"]
        if hasattr(df, "to_dict"):
            return list(df.to_dict(orient="records"))

    if _ROWS_CACHE.get("rows") is not None and now - _ROWS_CACHE.get("ts", 0) < _DF_CACHE_TTL:
        return _ROWS_CACHE["rows"]

    for fname in ("dataset.jsonl", "validated.jsonl"):
        p: Path = PROCESSED_DIR / fname
        if p.exists():
            rows = []
            with p.open("r", encoding="utf-8") as handle:
                for line in handle:
                    line = line.strip()
                    if line:
                        rows.append(json.loads(line))
            _ROWS_CACHE["rows"] = rows
            _ROWS_CACHE["ts"] = now
            logger.info("Loaded %d rows from %s", len(rows), p)
            return rows

    return None


def _compute_facets(rows: list[dict[str, Any]]) -> DatasetFacets:
    """Compute branch, source_dataset, and label_source facet counts."""

    def _counts(col: str) -> list[FacetItem]:
        counts: Counter[str] = Counter()
        for row in rows:
            value = row.get(col)
            if value is not None and value != "":
                counts[str(value)] += 1
        return [FacetItem(value=value, count=count) for value, count in counts.most_common()]

    return DatasetFacets(
        branch=_counts("branch"),
        source_dataset=_counts("source_dataset"),
        label_source=_counts("label_source"),
    )


def _row_to_dict(row: dict[str, Any]) -> dict[str, Any]:
    """Convert a row to a JSON-serialisable dict."""
    result: dict[str, Any] = {}
    for key, val in row.items():
        if val is None:
            result[key] = None
        elif isinstance(val, float) and (math.isnan(val) or math.isinf(val)):
            result[key] = None
        elif hasattr(val, "isoformat"):
            result[key] = val.isoformat()
        elif hasattr(val, "tolist"):  # numpy arrays
            result[key] = val.tolist()
        else:
            result[key] = val
    return result


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/dataset", response_model=DatasetListResponse)
async def list_dataset(
    q: str | None = Query(None),
    branch: list[str] | None = Query(None),
    source_dataset: list[str] | None = Query(None),
    label_source: list[str] | None = Query(None),
    split: list[str] | None = Query(None),
    confidence_min: float | None = Query(None, ge=0.0, le=1.0),
    confidence_max: float | None = Query(None, ge=0.0, le=1.0),
    needs_review: bool | None = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    sort: str | None = Query(None),
) -> DatasetListResponse:
    """Paginated, filtered list of MedCallExample rows."""
    rows = _load_rows()
    if rows is None:
        raise ApiError(
            "pipeline_unavailable",
            "No processed dataset found. Run `python -m medcall_dataset validate` first.",
        )

    # ---------- filtering ----------
    filtered = rows

    if q:
        q_lower = q.lower()
        filtered = [
            row
            for row in filtered
            if q_lower in str(row.get("complaint_tr") or "").lower()
            or q_lower in str(row.get("medical_term_tr") or "").lower()
        ]

    if branch:
        branch_set = set(branch)
        filtered = [row for row in filtered if row.get("branch") in branch_set]

    if source_dataset:
        source_set = set(source_dataset)
        filtered = [row for row in filtered if row.get("source_dataset") in source_set]

    if label_source:
        label_set = set(label_source)
        filtered = [row for row in filtered if row.get("label_source") in label_set]

    if split:
        split_set = set(split)
        filtered = [row for row in filtered if row.get("split") in split_set]

    if confidence_min is not None:
        filtered = [
            row for row in filtered if float(row.get("confidence") or 0.0) >= confidence_min
        ]

    if confidence_max is not None:
        filtered = [
            row for row in filtered if float(row.get("confidence") or 0.0) <= confidence_max
        ]

    if needs_review is not None:
        filtered = [row for row in filtered if bool(row.get("needs_review")) == needs_review]

    # ---------- sorting ----------
    if sort:
        parts = sort.split(":")
        col = parts[0]
        ascending = (parts[1] != "desc") if len(parts) > 1 else True
        filtered = sorted(
            filtered,
            key=lambda row: (row.get(col) is None, str(row.get(col) or "")),
            reverse=not ascending,
        )

    total = len(filtered)
    facets = _compute_facets(filtered)

    # ---------- pagination ----------
    start = (page - 1) * page_size
    end = start + page_size
    page_rows = filtered[start:end]

    items = [_row_to_dict(row) for row in page_rows]

    return DatasetListResponse(
        items=items,
        page=page,
        page_size=page_size,
        total=total,
        facets=facets,
    )


@router.get("/dataset/{sample_id}")
async def get_example(sample_id: str) -> dict[str, Any]:
    """Return a single MedCallExample by sample_id.

    Raises 404 with error.code == "not_found" if not present.
    """
    rows = _load_rows()
    if rows is None:
        raise ApiError(
            "pipeline_unavailable",
            "No processed dataset found.",
        )

    for row in rows:
        if row.get("sample_id") == sample_id:
            return _row_to_dict(row)

    raise ApiError("not_found", f"No example with sample_id={sample_id!r}")
