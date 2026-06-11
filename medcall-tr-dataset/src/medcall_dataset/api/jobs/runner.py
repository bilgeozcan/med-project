"""Subprocess runner for long-running MedCall pipeline jobs.

Each job is spawned as a child process running:
    python -m medcall_dataset <subcommand> [--flags]

Stdout/stderr are read line-by-line and pushed into the job's asyncio.Queue
so SSE consumers receive them in real time.  The last 1 000 lines are also
persisted to ``runtime_logs/{job_id}.log``.

Cancellation sends SIGTERM; if the process is still alive after 5 s it is
killed with SIGKILL (on Windows the distinction collapses to TerminateProcess).
"""

from __future__ import annotations

import asyncio
import logging
import os
import signal
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from medcall_dataset.api.deps import RUNTIME_LOGS_DIR
from medcall_dataset.api.jobs.models import Job, JobStatus
from medcall_dataset.api.jobs.registry import registry

logger = logging.getLogger(__name__)

# Locate the scripts/ directory relative to this file:
#   src/medcall_dataset/api/jobs/runner.py -> medcall-tr-dataset/
_PROJECT_ROOT = Path(__file__).resolve().parents[4]
_SCRIPTS_DIR = _PROJECT_ROOT / "scripts"

# Jobs that call standalone scripts instead of the medcall CLI.
# index  -> rebuild_bm25.py   (fast BM25 rebuild from existing chunks.parquet)
# evaluate -> evaluate_chroma.py (hits the live API, writes evaluation_results.json)
_SCRIPT_JOBS: dict[str, Path] = {
    "index": _SCRIPTS_DIR / "rebuild_bm25.py",
    "evaluate": _SCRIPTS_DIR / "evaluate_chroma.py",
}


def _build_argv(kind: str, params: dict[str, Any]) -> list[str]:
    """Translate a job kind + params dict into a CLI argv list."""
    # Script-based jobs bypass the medcall CLI entirely
    if kind in _SCRIPT_JOBS:
        argv = [sys.executable, str(_SCRIPT_JOBS[kind])]
        # evaluate_chroma.py supports --top-k
        if kind == "evaluate" and params.get("top_k") is not None:
            argv += ["--top-k", str(int(params["top_k"]))]
        return argv

    # CLI-based jobs (generate, validate)
    argv = [sys.executable, "-m", "medcall_dataset"]
    if params.get("log_level"):
        argv += ["--log-level", str(params["log_level"])]

    subcommand = {"generate": "generate", "validate": "validate"}.get(kind, kind)
    argv.append(subcommand)

    if kind == "generate" and params.get("limit") is not None:
        argv += ["--limit", str(int(params["limit"]))]

    return argv


async def _stream_output(job: Job, stream: asyncio.StreamReader, log_path: Path) -> None:
    """Read lines from *stream*, push to job queue and append to log file."""
    with log_path.open("a", encoding="utf-8") as fh:
        async for raw_line in stream:
            line = raw_line.decode("utf-8", errors="replace").rstrip()
            if not line:
                continue
            job.push_log("INFO", line)
            fh.write(line + "\n")
            fh.flush()


async def run_job(job: Job) -> None:
    """Spawn a subprocess for *job*, stream its output, and update registry state.

    This coroutine is launched as an asyncio background task by the jobs router.
    It runs to completion regardless of whether any SSE consumer is connected.
    """
    RUNTIME_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    log_path = RUNTIME_LOGS_DIR / f"{job.job_id}.log"

    argv = _build_argv(job.kind, job.params)
    job.started_at = datetime.now(UTC)
    registry.update_status(job.job_id, JobStatus.RUNNING)
    job.push_log("INFO", f"Starting: {' '.join(argv)}")

    # Notify SSE consumers of status change
    job.log_queue.put_nowait(
        {
            "event": "status",
            "ts": datetime.now(UTC).isoformat(),
            "status": "running",
            "progress": None,
        }
    )

    try:
        proc = await asyncio.create_subprocess_exec(
            *argv,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            env={**os.environ},
        )
        job._process = proc

        # Stream stdout+stderr (merged via STDOUT) concurrently
        if proc.stdout:
            await _stream_output(job, proc.stdout, log_path)

        await proc.wait()
        exit_code = proc.returncode or 0
        final_status = JobStatus.SUCCEEDED if exit_code == 0 else JobStatus.FAILED

    except asyncio.CancelledError:
        final_status = JobStatus.CANCELED
        exit_code = -1
        job.push_log("WARNING", "Job task was cancelled")
    except Exception as exc:
        logger.exception("Unexpected error running job %s", job.job_id)
        final_status = JobStatus.FAILED
        exit_code = -1
        job.error = str(exc)
        job.push_log("ERROR", f"Runner error: {exc}")
    finally:
        job.finished_at = datetime.now(UTC)
        job.exit_code = exit_code
        registry.update_status(job.job_id, final_status)
        finished_at_str = job.finished_at.isoformat() if job.finished_at else datetime.now(UTC).isoformat()
        # Signal SSE consumers that we're done
        job.log_queue.put_nowait(
            {
                "event": "done",
                "ts": finished_at_str,
                "status": final_status.value,
                "exit_code": exit_code,
                "finished_at": finished_at_str,
            }
        )
        job.push_log("INFO", f"Job finished with status={final_status.value} exit_code={exit_code}")


async def cancel_job(job: Job) -> None:
    """Send SIGTERM to the job's subprocess; escalate to SIGKILL after 5 s."""
    proc = job._process
    if proc is None or proc.returncode is not None:
        return

    logger.info("Cancelling job %s (pid=%s)", job.job_id, proc.pid)
    try:
        if sys.platform == "win32":
            proc.terminate()
        else:
            proc.send_signal(signal.SIGTERM)

        try:
            await asyncio.wait_for(proc.wait(), timeout=5.0)
        except asyncio.TimeoutError:
            logger.warning("Job %s did not stop after SIGTERM; sending SIGKILL", job.job_id)
            proc.kill()
            await proc.wait()
    except ProcessLookupError:
        pass  # Already gone

    job.finished_at = datetime.now(UTC)
    registry.update_status(job.job_id, JobStatus.CANCELED)
