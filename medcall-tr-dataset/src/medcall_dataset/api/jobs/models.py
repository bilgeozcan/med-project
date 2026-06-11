"""Data models for the job runner.

Kept separate so registry and runner can both import them without circular deps.
"""

from __future__ import annotations

import asyncio
from datetime import UTC, datetime
from enum import Enum
from typing import Any


class JobStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    CANCELED = "canceled"


class Job:
    """Mutable in-memory record for a single pipeline job."""

    def __init__(
        self,
        job_id: str,
        kind: str,
        params: dict[str, Any],
    ) -> None:
        self.job_id = job_id
        self.kind = kind
        self.params = params
        self.status: JobStatus = JobStatus.QUEUED
        self.progress: float | None = None
        self.created_at: datetime = datetime.now(UTC)
        self.started_at: datetime | None = None
        self.finished_at: datetime | None = None
        self.exit_code: int | None = None
        self.error: str | None = None

        # SSE log queue (unbounded — held in memory, capped on push)
        self.log_queue: asyncio.Queue[dict[str, Any]] = asyncio.Queue()
        # Rolling last-1000-lines tail for the REST detail endpoint
        self._log_lines: list[str] = []
        self._max_tail_lines: int = 1000

        # asyncio subprocess handle; set by runner
        self._process: asyncio.subprocess.Process | None = None  # type: ignore[name-defined]

    # ------------------------------------------------------------------
    # Helpers
    # ------------------------------------------------------------------

    def push_log(self, level: str, message: str, progress: float | None = None) -> None:
        ts = datetime.now(UTC).isoformat()
        entry: dict[str, Any] = {"ts": ts, "level": level, "message": message}
        if progress is not None:
            entry["progress"] = progress
        # Enqueue without awaiting so callers can be sync or async
        try:
            self.log_queue.put_nowait(entry)
        except asyncio.QueueFull:
            pass  # drop if full (shouldn't happen with default unlimited queue)
        line = f"[{ts}] {level}: {message}"
        self._log_lines.append(line)
        if len(self._log_lines) > self._max_tail_lines:
            self._log_lines = self._log_lines[-self._max_tail_lines:]

    @property
    def log_tail(self) -> str:
        return "\n".join(self._log_lines)

    def to_dict(self) -> dict[str, Any]:
        return {
            "job_id": self.job_id,
            "kind": self.kind,
            "status": self.status.value,
            "progress": self.progress,
            "params": self.params,
            "created_at": self.created_at.isoformat(),
            "started_at": self.started_at.isoformat() if self.started_at else None,
            "finished_at": self.finished_at.isoformat() if self.finished_at else None,
            "exit_code": self.exit_code,
            "error": self.error,
        }
