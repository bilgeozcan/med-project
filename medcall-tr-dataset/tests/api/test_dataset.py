"""Happy-path tests for GET /api/dataset and GET /api/dataset/{sample_id}."""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def _patch_dataset(monkeypatch: pytest.MonkeyPatch) -> None:
    """Inject a tiny in-memory DataFrame so no real parquet files are needed."""
    import medcall_dataset.api.routers.dataset as _ds

    fake_df = pd.DataFrame(
        [
            {
                "sample_id": "test_001",
                "complaint_tr": "baş ağrısı",
                "normalized_complaint_tr": "baş ağrısı",
                "medical_term_tr": "Migren",
                "symptom_terms_tr": ["baş ağrısı"],
                "branch": "Nöroloji",
                "source_dataset": "fixture",
                "label_source": "synthetic",
                "split": "train",
                "confidence": 0.85,
                "needs_review": False,
            },
            {
                "sample_id": "test_002",
                "complaint_tr": "göğüs ağrısı",
                "normalized_complaint_tr": "göğüs ağrısı",
                "medical_term_tr": "Anjin",
                "symptom_terms_tr": ["göğüs ağrısı"],
                "branch": "Kardiyoloji",
                "source_dataset": "fixture",
                "label_source": "synthetic",
                "split": "test",
                "confidence": 0.75,
                "needs_review": False,
            },
        ]
    )
    monkeypatch.setitem(_ds._DF_CACHE, "df", fake_df)
    monkeypatch.setitem(_ds._DF_CACHE, "ts", float("inf"))


def test_dataset_list_returns_200(client: TestClient) -> None:
    response = client.get("/api/dataset?page=1&page_size=10")
    assert response.status_code == 200


def test_dataset_list_shape(client: TestClient) -> None:
    response = client.get("/api/dataset?page=1&page_size=10")
    body = response.json()
    assert "items" in body
    assert "page" in body
    assert "page_size" in body
    assert "total" in body
    assert "facets" in body


def test_dataset_list_total(client: TestClient) -> None:
    response = client.get("/api/dataset?page=1&page_size=10")
    assert response.json()["total"] == 2


def test_dataset_list_branch_filter(client: TestClient) -> None:
    response = client.get("/api/dataset?branch=Nöroloji")
    body = response.json()
    assert body["total"] == 1
    assert body["items"][0]["branch"] == "Nöroloji"


def test_dataset_list_pagination(client: TestClient) -> None:
    response = client.get("/api/dataset?page=1&page_size=1")
    body = response.json()
    assert len(body["items"]) == 1
    assert body["page"] == 1
    assert body["page_size"] == 1


def test_dataset_get_existing(client: TestClient) -> None:
    response = client.get("/api/dataset/test_001")
    assert response.status_code == 200
    body = response.json()
    assert body["sample_id"] == "test_001"


def test_dataset_get_missing_returns_404(client: TestClient) -> None:
    response = client.get("/api/dataset/__missing__")
    assert response.status_code == 404
    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == "not_found"


def test_dataset_facets_structure(client: TestClient) -> None:
    response = client.get("/api/dataset")
    facets = response.json()["facets"]
    assert "branch" in facets
    assert "source_dataset" in facets
    assert "label_source" in facets
    for item in facets["branch"]:
        assert "value" in item
        assert "count" in item
