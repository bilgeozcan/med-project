"""Happy-path tests for POST /api/rag/query."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_rag_query_returns_200(client: TestClient) -> None:
    response = client.post(
        "/api/rag/query",
        json={"complaint": "başım zonkluyor ve mide bulantısı var"},
    )
    assert response.status_code == 200


def test_rag_query_shape(client: TestClient) -> None:
    response = client.post("/api/rag/query", json={"complaint": "başım zonkluyor"})
    body = response.json()
    required_keys = [
        "complaint_tr",
        "normalized_complaint_tr",
        "medical_term_tr",
        "symptom_terms_tr",
        "branch",
        "icd10_candidate",
        "icd10_is_valid",
        "confidence",
        "reasoning",
        "evidence_ids_used",
        "retrieved_chunks",
        "mock_mode",
    ]
    for key in required_keys:
        assert key in body, f"Missing key: {key}"


def test_rag_query_mock_mode_flag(client: TestClient) -> None:
    response = client.post("/api/rag/query", json={"complaint": "test"})
    assert response.json()["mock_mode"] is True


def test_rag_query_validation_error_on_empty_complaint(client: TestClient) -> None:
    response = client.post("/api/rag/query", json={"complaint": ""})
    assert response.status_code == 400
    body = response.json()
    assert "error" in body
    assert body["error"]["code"] == "validation_error"


def test_rag_query_top_k_limit(client: TestClient) -> None:
    response = client.post("/api/rag/query", json={"complaint": "test", "top_k": 100})
    assert response.status_code == 400


def test_rag_query_include_evidence_false(client: TestClient) -> None:
    response = client.post(
        "/api/rag/query",
        json={"complaint": "başım ağrıyor", "include_evidence": False},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["retrieved_chunks"] == []
