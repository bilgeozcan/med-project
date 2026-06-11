"""Happy-path tests for GET /api/health, /api/meta/stats, /api/meta/branches."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_health_returns_200(client: TestClient) -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert "version" in body
    assert "mock_llm" in body


def test_health_mock_llm_true(client: TestClient) -> None:
    """MOCK_LLM=true is set by conftest; flag must be reflected in health."""
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["mock_llm"] is True


def test_meta_branches_returns_17(client: TestClient) -> None:
    response = client.get("/api/meta/branches")
    assert response.status_code == 200
    body = response.json()
    assert "branches" in body
    assert len(body["branches"]) == 17


def test_meta_branches_shape(client: TestClient) -> None:
    response = client.get("/api/meta/branches")
    branches = response.json()["branches"]
    for branch in branches:
        assert "id" in branch
        assert "label_tr" in branch
        assert "label_en" in branch


def test_meta_branches_contains_noroloji(client: TestClient) -> None:
    response = client.get("/api/meta/branches")
    labels = [b["label_tr"] for b in response.json()["branches"]]
    assert "Nöroloji" in labels


def test_meta_stats_returns_200(client: TestClient) -> None:
    response = client.get("/api/meta/stats")
    assert response.status_code == 200
    body = response.json()
    assert "datasets_count" in body
    assert "examples_count" in body
    assert "branches_count" in body
    assert body["branches_count"] == 17
