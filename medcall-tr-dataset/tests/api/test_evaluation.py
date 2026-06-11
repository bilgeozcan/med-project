"""Happy-path tests for GET /api/evaluation/* endpoints."""

from __future__ import annotations

import json
from pathlib import Path

import pandas as pd
import pytest
from fastapi.testclient import TestClient

_FAKE_EVAL = {
    "schema_version": "1",
    "generated_at": "2026-05-14T10:00:00+00:00",
    "split": "test",
    "baselines": {
        "bm25": {"top_1_accuracy": 0.42, "mean_reciprocal_rank": 0.55},
        "dense": {"top_1_accuracy": 0.60, "mean_reciprocal_rank": 0.70},
        "hybrid_rrf": {"top_1_accuracy": 0.65, "mean_reciprocal_rank": 0.75},
    },
}


@pytest.fixture(autouse=True)
def _patch_eval(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Write a fake evaluation_results.json and patch REPORTS_DIR."""
    import medcall_dataset.api.routers.evaluation as _ev
    import medcall_dataset.api.deps as _deps

    reports_dir = tmp_path / "reports"
    reports_dir.mkdir()
    (reports_dir / "evaluation_results.json").write_text(
        json.dumps(_FAKE_EVAL), encoding="utf-8"
    )

    monkeypatch.setattr(_ev, "REPORTS_DIR", reports_dir)
    monkeypatch.setattr(_deps, "REPORTS_DIR", reports_dir)

    # Patch processed dir with a tiny DataFrame for distribution endpoint
    fake_df = pd.DataFrame(
        [
            {"sample_id": "t1", "branch": "Nöroloji"},
            {"sample_id": "t2", "branch": "Nöroloji"},
            {"sample_id": "t3", "branch": "Kardiyoloji"},
        ]
    )
    processed_dir = tmp_path / "processed"
    processed_dir.mkdir()
    fake_df.to_parquet(processed_dir / "dataset.parquet", index=False)
    monkeypatch.setattr(_ev, "PROCESSED_DIR", processed_dir)


def test_evaluation_summary_200(client: TestClient) -> None:
    response = client.get("/api/evaluation/summary")
    assert response.status_code == 200
    body = response.json()
    assert "baselines" in body
    assert len(body["baselines"]) == 3


def test_evaluation_summary_baseline_shape(client: TestClient) -> None:
    body = client.get("/api/evaluation/summary").json()
    for baseline in body["baselines"]:
        assert "name" in baseline
        assert "label_tr" in baseline
        assert "metrics" in baseline


def test_branch_distribution_200(client: TestClient) -> None:
    response = client.get("/api/evaluation/branch-distribution")
    assert response.status_code == 200
    body = response.json()
    assert "items" in body


def test_branch_distribution_shares(client: TestClient) -> None:
    items = client.get("/api/evaluation/branch-distribution").json()["items"]
    total_share = sum(item["share"] for item in items)
    assert abs(total_share - 1.0) < 0.01, f"Shares should sum to ~1, got {total_share}"


def test_confusion_matrix_200(client: TestClient) -> None:
    response = client.get("/api/evaluation/confusion-matrix?baseline=hybrid_rrf")
    assert response.status_code == 200
    body = response.json()
    assert "matrix" in body
    assert "branches" in body
    assert body["baseline"] == "hybrid_rrf"


def test_error_samples_200(client: TestClient) -> None:
    response = client.get("/api/evaluation/error-samples?baseline=hybrid_rrf&limit=5")
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
