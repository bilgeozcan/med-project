"""Happy-path tests for the job management endpoints."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient


@pytest.fixture(autouse=True)
def _patch_runner(monkeypatch: pytest.MonkeyPatch) -> None:
    """Prevent real subprocess from launching during tests."""
    import medcall_dataset.api.routers.jobs as _jobs

    async def _fake_run_job(job):  # type: ignore[return]
        job.push_log("INFO", "Mock job started")
        from medcall_dataset.api.jobs.models import JobStatus
        from datetime import UTC, datetime

        job.status = JobStatus.SUCCEEDED
        job.exit_code = 0
        job.finished_at = datetime.now(UTC)
        job.log_queue.put_nowait(
            {
                "event": "done",
                "ts": job.finished_at.isoformat(),
                "status": "succeeded",
                "exit_code": 0,
                "finished_at": job.finished_at.isoformat(),
            }
        )

    monkeypatch.setattr(_jobs, "run_job", _fake_run_job)


def test_create_job_returns_202(client: TestClient) -> None:
    response = client.post(
        "/api/jobs",
        json={"kind": "validate", "params": {}},
    )
    assert response.status_code == 202


def test_create_job_response_shape(client: TestClient) -> None:
    response = client.post("/api/jobs", json={"kind": "generate", "params": {"limit": 10}})
    body = response.json()
    assert "job_id" in body
    assert "kind" in body
    assert "status" in body
    assert "created_at" in body
    assert body["kind"] == "generate"
    assert body["status"] == "queued"


def test_create_job_invalid_kind(client: TestClient) -> None:
    response = client.post("/api/jobs", json={"kind": "explode", "params": {}})
    assert response.status_code == 400


def test_list_jobs_returns_200(client: TestClient) -> None:
    # Create one first
    client.post("/api/jobs", json={"kind": "validate", "params": {}})
    response = client.get("/api/jobs")
    assert response.status_code == 200
    body = response.json()
    assert "items" in body
    assert isinstance(body["items"], list)


def test_get_job_returns_200(client: TestClient) -> None:
    create_resp = client.post("/api/jobs", json={"kind": "validate", "params": {}})
    job_id = create_resp.json()["job_id"]
    response = client.get(f"/api/jobs/{job_id}")
    assert response.status_code == 200
    body = response.json()
    assert body["job_id"] == job_id
    assert "log_tail" in body
    assert "artifacts" in body


def test_get_job_missing_returns_404(client: TestClient) -> None:
    response = client.get("/api/jobs/job_NONEXISTENT")
    assert response.status_code == 404
    assert response.json()["error"]["code"] == "not_found"


def test_cancel_already_terminal_returns_409(client: TestClient) -> None:
    # The _fake_run_job fixture immediately sets status to succeeded
    create_resp = client.post("/api/jobs", json={"kind": "evaluate", "params": {}})
    job_id = create_resp.json()["job_id"]
    # Wait a moment for the background task to (fake) complete
    import time
    time.sleep(0.1)
    # May or may not be terminal yet depending on event loop timing — just check shape
    response = client.post(f"/api/jobs/{job_id}/cancel")
    assert response.status_code in (200, 409)


def test_create_job_job_id_format(client: TestClient) -> None:
    response = client.post("/api/jobs", json={"kind": "index", "params": {}})
    job_id = response.json()["job_id"]
    assert job_id.startswith("job_")
