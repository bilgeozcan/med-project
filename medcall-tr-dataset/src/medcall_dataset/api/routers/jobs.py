"""Routers for the job management endpoints.

POST   /api/jobs              — create + start a job (202)
GET    /api/jobs              — list recent jobs
GET    /api/jobs/{job_id}     — single job + log tail
GET    /api/jobs/{job_id}/logs — SSE stream
POST   /api/jobs/{job_id}/cancel — best-effort cancellation
"""

from __future__ import annotations

import asyncio
import logging
from datetime import UTC, datetime
from typing import Any

import ulid as _ulid_module
from fastapi import APIRouter, Query
from sse_starlette.sse import EventSourceResponse

from medcall_dataset.api.errors import ApiError
from medcall_dataset.api.jobs.models import Job, JobStatus
from medcall_dataset.api.jobs.registry import registry
from medcall_dataset.api.jobs.runner import cancel_job, run_job
from medcall_dataset.api.schemas_io import (
    JobCreateRequest,
    JobCreateResponse,
    JobDetailResponse,
    JobListResponse,
    JobResponse,
)

logger = logging.getLogger(__name__)
router = APIRouter()

_HEARTBEAT_INTERVAL = 15  # seconds


def _job_to_response(job: Job) -> JobResponse:
    return JobResponse(
        job_id=job.job_id,
        kind=job.kind,
        status=job.status.value,
        progress=job.progress,
        params=job.params,
        created_at=job.created_at.isoformat(),
        started_at=job.started_at.isoformat() if job.started_at else None,
        finished_at=job.finished_at.isoformat() if job.finished_at else None,
        exit_code=job.exit_code,
        error=job.error,
    )


# ---------------------------------------------------------------------------
# POST /api/jobs — create a job
# ---------------------------------------------------------------------------


@router.post("/jobs", status_code=202, response_model=JobCreateResponse)
async def create_job(body: JobCreateRequest) -> JobCreateResponse:
    """Create and start a pipeline job.  Returns 202 immediately."""
    job_id = f"job_{_ulid_module.new()!s}"
    job = Job(job_id=job_id, kind=body.kind, params=body.params)
    registry.add(job)

    # Fire-and-forget background task
    asyncio.create_task(run_job(job))

    logger.info("Created job %s kind=%s params=%s", job_id, body.kind, body.params)
    return JobCreateResponse(
        job_id=job_id,
        kind=body.kind,
        status=JobStatus.QUEUED.value,
        created_at=job.created_at.isoformat(),
    )


# ---------------------------------------------------------------------------
# GET /api/jobs — list jobs
# ---------------------------------------------------------------------------


@router.get("/jobs", response_model=JobListResponse)
async def list_jobs(
    status: str | None = Query(None),
    kind: str | None = Query(None),
    limit: int = Query(50, ge=1, le=200),
) -> JobListResponse:
    """Return recent jobs in reverse-chronological order."""
    jobs = registry.list(status=status, kind=kind, limit=limit)
    return JobListResponse(items=[_job_to_response(j) for j in jobs])


# ---------------------------------------------------------------------------
# GET /api/jobs/{job_id} — single job detail
# ---------------------------------------------------------------------------


@router.get("/jobs/{job_id}", response_model=JobDetailResponse)
async def get_job(job_id: str) -> JobDetailResponse:
    """Return full details including log tail and artifact list."""
    job = registry.get(job_id)
    if job is None:
        raise ApiError("not_found", f"No job with id={job_id!r}")

    from medcall_dataset.api.deps import RUNTIME_LOGS_DIR

    artifacts: list[dict[str, Any]] = []
    log_path = RUNTIME_LOGS_DIR / f"{job_id}.log"
    if log_path.exists():
        artifacts.append(
            {
                "name": log_path.name,
                "size_bytes": log_path.stat().st_size,
                "path": str(log_path),
            }
        )

    return JobDetailResponse(
        **_job_to_response(job).model_dump(),
        log_tail=job.log_tail,
        artifacts=artifacts,
    )


# ---------------------------------------------------------------------------
# GET /api/jobs/{job_id}/logs — SSE stream
# ---------------------------------------------------------------------------


@router.get("/jobs/{job_id}/logs")
async def stream_job_logs(job_id: str) -> EventSourceResponse:
    """Server-Sent Events stream for a job's log output.

    Emits:
      event: log     — each stdout/stderr line
      event: status  — on status changes
      event: done    — last event; connection closes afterwards
    """
    job = registry.get(job_id)
    if job is None:
        raise ApiError("not_found", f"No job with id={job_id!r}")

    async def _generate():  # type: ignore[return]
        """Async generator consumed by EventSourceResponse."""
        import json as _json

        # First drain lines already buffered before the consumer connected
        while True:
            try:
                entry = job.log_queue.get_nowait()
            except asyncio.QueueEmpty:
                break
            else:
                event_type = entry.pop("event", "log")
                yield {"event": event_type, "data": _json.dumps(entry)}
                if event_type == "done":
                    return

        # Then wait for new entries with a heartbeat
        while True:
            try:
                entry = await asyncio.wait_for(
                    job.log_queue.get(), timeout=float(_HEARTBEAT_INTERVAL)
                )
            except asyncio.TimeoutError:
                # Heartbeat comment to keep the connection alive
                yield {"comment": "heartbeat"}
                # If job is already in a terminal state and queue is empty, close
                if job.status in (
                    JobStatus.SUCCEEDED,
                    JobStatus.FAILED,
                    JobStatus.CANCELED,
                ):
                    # emit a synthetic done if not already sent
                    finished_at = job.finished_at.isoformat() if job.finished_at else datetime.now(UTC).isoformat()
                    yield {
                        "event": "done",
                        "data": _json.dumps(
                            {
                                "status": job.status.value,
                                "exit_code": job.exit_code,
                                "finished_at": finished_at,
                            }
                        ),
                    }
                    return
                continue

            event_type = entry.pop("event", "log")
            yield {"event": event_type, "data": _json.dumps(entry)}
            if event_type == "done":
                return

    return EventSourceResponse(_generate())


# ---------------------------------------------------------------------------
# POST /api/jobs/{job_id}/cancel
# ---------------------------------------------------------------------------


@router.post("/jobs/{job_id}/cancel")
async def cancel_job_endpoint(job_id: str) -> JobResponse:
    """Best-effort cancellation.  Returns 409 if job is already terminal."""
    job = registry.get(job_id)
    if job is None:
        raise ApiError("not_found", f"No job with id={job_id!r}")

    terminal = {JobStatus.SUCCEEDED, JobStatus.FAILED, JobStatus.CANCELED}
    if job.status in terminal:
        raise ApiError(
            "validation_error",
            f"Job {job_id!r} is already in terminal state {job.status.value!r}",
            status_code=409,
        )

    await cancel_job(job)
    return _job_to_response(job)
