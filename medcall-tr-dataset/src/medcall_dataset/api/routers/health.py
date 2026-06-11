"""Routers for /api/health, /api/meta/stats, and /api/meta/branches."""

from __future__ import annotations

import logging
import json
import subprocess
import sys
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path

from fastapi import APIRouter

from medcall_dataset.api.deps import PROCESSED_DIR, REPORTS_DIR, DATA_DIR, is_mock_llm
from medcall_dataset.api.schemas_io import (
    BranchItem,
    HealthResponse,
    MetaBranchesResponse,
    MetaStatsResponse,
)
from medcall_dataset.schemas import _VALID_BRANCHES_ORDERED

import os

logger = logging.getLogger(__name__)
router = APIRouter()

# ---------------------------------------------------------------------------
# Static branch label mapping (English translations of the 17 canonical names)
# ---------------------------------------------------------------------------

_BRANCH_EN: dict[str, str] = {
    "Nöroloji": "Neurology",
    "Kardiyoloji": "Cardiology",
    "Gastroenteroloji": "Gastroenterology",
    "Ortopedi": "Orthopedics",
    "Dermatoloji": "Dermatology",
    "Göz Hastalıkları": "Ophthalmology",
    "KBB": "Ear Nose Throat (ENT)",
    "Üroloji": "Urology",
    "Kadın Hastalıkları ve Doğum": "Obstetrics & Gynecology",
    "Psikiyatri": "Psychiatry",
    "Endokrinoloji": "Endocrinology",
    "Göğüs Hastalıkları": "Pulmonology",
    "Dahiliye": "Internal Medicine",
    "Pediatri": "Pediatrics",
    "Diş Hekimliği": "Dentistry",
    "Romatoloji": "Rheumatology",
    "Diğer": "Other",
}

_BRANCH_ID: dict[str, str] = {
    "Nöroloji": "noroloji",
    "Kardiyoloji": "kardiyoloji",
    "Gastroenteroloji": "gastroenteroloji",
    "Ortopedi": "ortopedi",
    "Dermatoloji": "dermatoloji",
    "Göz Hastalıkları": "goz-hastaliklari",
    "KBB": "kbb",
    "Üroloji": "uroloji",
    "Kadın Hastalıkları ve Doğum": "kadin-hastaliklari-ve-dogum",
    "Psikiyatri": "psikiyatri",
    "Endokrinoloji": "endokrinoloji",
    "Göğüs Hastalıkları": "gogus-hastaliklari",
    "Dahiliye": "dahiliye",
    "Pediatri": "pediatri",
    "Diş Hekimliği": "dis-hekimligi",
    "Romatoloji": "romatoloji",
    "Diğer": "diger",
}


@router.get("/health", response_model=HealthResponse)
async def health() -> HealthResponse:
    """Liveness probe — returns 200 when the FastAPI process is alive."""
    return HealthResponse(
        version="0.1.0",
        mock_llm=is_mock_llm(),
        llm_provider=os.environ.get("LLM_PROVIDER", "unknown"),
        llm_model=os.environ.get("LLM_MODEL", "unknown"),
    )


@router.get("/meta/stats", response_model=MetaStatsResponse)
async def meta_stats() -> MetaStatsResponse:
    """High-level dataset stats for the landing-page hero widget."""
    examples_count = _count_processed_examples(PROCESSED_DIR)
    chunks_count = _count_parquet_rows(DATA_DIR / "interim" / "chunks.parquet")
    raw_count = _count_parquet_rows(DATA_DIR / "raw" / "all_sources.parquet")
    last_updated = _last_updated(PROCESSED_DIR, REPORTS_DIR)

    return MetaStatsResponse(
        datasets_count=9,
        examples_count=examples_count,
        branches_count=len(_VALID_BRANCHES_ORDERED),
        last_updated_at=last_updated,
        chunks_count=chunks_count,
        raw_count=raw_count,
    )


@router.get("/meta/branches", response_model=MetaBranchesResponse)
async def meta_branches() -> MetaBranchesResponse:
    """Return the canonical 17 medical branches (mirrors schemas.VALID_BRANCHES)."""
    branches = [
        BranchItem(
            id=_BRANCH_ID[name],
            label_tr=name,
            label_en=_BRANCH_EN.get(name, name),
        )
        for name in _VALID_BRANCHES_ORDERED
    ]
    return MetaBranchesResponse(branches=branches)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _count_processed_examples(processed_dir: Path) -> int:
    """Count rows in the processed dataset without loading pyarrow in-process."""
    manifest_path = processed_dir / "manifest.json"
    try:
        if manifest_path.exists():
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            row_count = manifest.get("row_count")
            if isinstance(row_count, int):
                return row_count
    except Exception:
        logger.debug("Could not read manifest row count", exc_info=True)

    jsonl_path = processed_dir / "dataset.jsonl"
    try:
        if jsonl_path.exists():
            with jsonl_path.open("r", encoding="utf-8") as handle:
                return sum(1 for line in handle if line.strip())
    except Exception:
        logger.debug("Could not count processed JSONL examples", exc_info=True)
    return 0


@lru_cache(maxsize=8)
def _count_parquet_rows(path: Path) -> int:
    """Count parquet rows in a child process so Arrow crashes cannot kill the API."""
    if not path.exists():
        return 0

    code = (
        "import pyarrow.parquet as pq, sys; "
        "print(pq.read_metadata(sys.argv[1]).num_rows)"
    )
    try:
        result = subprocess.run(
            [sys.executable, "-c", code, str(path)],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
        if result.returncode == 0:
            return int(result.stdout.strip())
        logger.debug("Parquet row-count subprocess failed: %s", result.stderr)
    except Exception:
        logger.debug("Could not count rows in %s", path, exc_info=True)
    return 0


def _last_updated(processed_dir: Path, reports_dir: Path) -> str:
    """Return ISO-8601 mtime of the most recently modified artifact."""
    candidates = [
        processed_dir / "dataset.parquet",
        processed_dir / "validated.parquet",
        reports_dir / "evaluation_results.json",
    ]
    latest = None
    for p in candidates:
        if p.exists():
            mtime = datetime.fromtimestamp(p.stat().st_mtime, tz=UTC)
            if latest is None or mtime > latest:
                latest = mtime
    return (latest or datetime.now(UTC)).isoformat()
