"""In-memory job registry.

LIMITATION: The registry lives in the process heap.  Restarting the API
server clears all job history and any streaming consumers lose their
connection.  For a production deployment this should be replaced with a
persistent store (Redis, SQLite, PostgreSQL).  For the MedCall-TR thesis
demo running on a single laptop, in-memory is sufficient.

The registry is a plain Python dict keyed by ``job_id`` (ULID string).
It is not thread-safe in the strict sense but asyncio ensures single-threaded
access from coroutines — mix with sync code at your own risk.
"""

from __future__ import annotations

import logging
from collections import OrderedDict
from typing import Any

from medcall_dataset.api.jobs.models import Job, JobStatus

logger = logging.getLogger(__name__)

# Maximum number of completed jobs to keep in memory.
_MAX_JOBS = 500


class JobRegistry:
    """Ordered dict-backed in-memory store for Job objects."""

    def __init__(self) -> None:
        self._jobs: OrderedDict[str, Job] = OrderedDict()

    def add(self, job: Job) -> None:
        """Register a new job.  Evicts oldest entries when over capacity."""
        self._jobs[job.job_id] = job
        if len(self._jobs) > _MAX_JOBS:
            oldest_key = next(iter(self._jobs))
            del self._jobs[oldest_key]
            logger.debug("Evicted oldest job from registry: %s", oldest_key)

    def get(self, job_id: str) -> Job | None:
        return self._jobs.get(job_id)

    def list(
        self,
        *,
        status: str | None = None,
        kind: str | None = None,
        limit: int = 50,
    ) -> list[Job]:
        jobs = list(reversed(list(self._jobs.values())))
        if status:
            jobs = [j for j in jobs if j.status.value == status]
        if kind:
            jobs = [j for j in jobs if j.kind == kind]
        return jobs[:limit]

    def update_status(self, job_id: str, new_status: JobStatus, **kwargs: Any) -> Job | None:
        job = self._jobs.get(job_id)
        if job is None:
            return None
        job.status = new_status
        for key, value in kwargs.items():
            setattr(job, key, value)
        return job


# Module-level singleton — imported by routers and runner
registry = JobRegistry()
