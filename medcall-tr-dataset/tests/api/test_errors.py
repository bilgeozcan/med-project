"""Tests for error envelope shape and CORS headers."""

from __future__ import annotations

import pandas as pd
import pytest
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def _patch_dataset(monkeypatch: pytest.MonkeyPatch) -> None:
    """Inject a tiny in-memory DataFrame so dataset endpoints don't 503."""
    import medcall_dataset.api.routers.dataset as _ds

    fake_df = pd.DataFrame(
        [
            {
                "sample_id": "err_001",
                "complaint_tr": "test",
                "normalized_complaint_tr": "test",
                "medical_term_tr": "Test",
                "symptom_terms_tr": [],
                "branch": "Diğer",
                "source_dataset": "fixture",
                "label_source": "synthetic",
                "split": "train",
                "confidence": 0.5,
                "needs_review": False,
            }
        ]
    )
    monkeypatch.setitem(_ds._DF_CACHE, "df", fake_df)
    monkeypatch.setitem(_ds._DF_CACHE, "ts", float("inf"))


def test_404_error_envelope(client: TestClient) -> None:
    response = client.get("/api/dataset/__missing__")
    assert response.status_code == 404
    body = response.json()
    assert "error" in body
    err = body["error"]
    assert "code" in err
    assert "message" in err
    assert "request_id" in err
    assert err["code"] == "not_found"


def test_validation_error_envelope(client: TestClient) -> None:
    response = client.post("/api/rag/query", json={"complaint": ""})
    assert response.status_code == 400
    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == "validation_error"


def test_request_id_header_present(client: TestClient) -> None:
    response = client.get("/api/health")
    assert "x-request-id" in response.headers


def test_cors_preflight(client: TestClient) -> None:
    """OPTIONS preflight must return Access-Control-Allow-Origin."""
    response = client.options(
        "/api/health",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "GET",
        },
    )
    # Some TestClient versions return 200 or 204 for OPTIONS
    assert response.status_code in (200, 204)
    # The CORS middleware should set this header
    assert "access-control-allow-origin" in response.headers
