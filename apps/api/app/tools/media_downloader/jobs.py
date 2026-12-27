"""Download jobs.

Preparing a file can take a while, so the API starts a job and the browser
polls for progress. Jobs and their files live in this process and on local
disk, and are deleted after a short time. Nothing is kept long term.
"""

import logging
import secrets
import shutil
import threading
import time
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace
from pathlib import Path

from app.config import Settings
from app.core.errors import AppError
from app.tools.media_downloader.engine import (
    DownloadedFile,
    DownloadRequest,
    JobCancelledError,
    MediaEngine,
)
from app.tools.media_downloader.schemas import JobStatus

logger = logging.getLogger(__name__)

_MAX_PROGRESS_BEFORE_READY = 0.99


@dataclass(slots=True)
class Job:
    """Internal state of one download."""

    id: str
    client_id: str
    request: DownloadRequest
    workdir: Path
    status: JobStatus = JobStatus.QUEUED
    progress: float = 0.0
    file: DownloadedFile | None = None
    error: AppError | None = None
    expires_at: float | None = None
    cancel_event: threading.Event = field(default_factory=threading.Event, repr=False)


class JobManager:
    """Runs downloads on a bounded pool of worker threads.

    All state is guarded by one lock. Public methods return copies, so callers
    never observe a job while a worker is changing it.
    """

    def __init__(
        self,
        settings: Settings,
        engine: MediaEngine,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self._settings = settings
        self._engine = engine
        self._clock = clock
        self._jobs: dict[str, Job] = {}
        self._lock = threading.Lock()
        self._executor = ThreadPoolExecutor(
            max_workers=settings.max_concurrent_downloads, thread_name_prefix="download"
        )
        self._reset_work_dir()

    def submit(self, client_id: str, request: DownloadRequest) -> Job:
        """Queue a download.

        Raises:
            AppError: If the client or the service is already at capacity.
        """
        with self._lock:
            active = [job for job in self._jobs.values() if job.status.is_active]
            mine = sum(1 for job in active if job.client_id == client_id)
            if mine >= self._settings.max_active_jobs_per_client:
                raise AppError(
                    429,
                    "too_many_downloads",
                    "You already have downloads in progress. Wait for one to finish.",
                )
            capacity = self._settings.max_concurrent_downloads + self._settings.max_queued_downloads
            if len(active) >= capacity:
                raise AppError(
                    503,
                    "busy",
                    "The service is busy right now. Try again in a minute.",
                    headers={"Retry-After": "60"},
                )

            job_id = secrets.token_urlsafe(18)
            workdir = self._settings.work_dir / job_id
            workdir.mkdir(parents=True, exist_ok=False)
            job = Job(id=job_id, client_id=client_id, request=request, workdir=workdir)
            self._jobs[job_id] = job
            snapshot = replace(job)

        self._executor.submit(self._run, job_id)
        return snapshot

    def get(self, job_id: str) -> Job | None:
        """Return a copy of the job, or ``None`` if it is unknown or expired."""
        with self._lock:
            job = self._jobs.get(job_id)
            return replace(job) if job else None

    def cancel(self, job_id: str) -> bool:
        """Cancel a job and delete its files. Returns ``False`` if unknown."""
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None:
                return False
            job.cancel_event.set()
            if not job.status.is_active:
                # Finished already: nothing is running, so remove it right away.
                del self._jobs[job_id]
                shutil.rmtree(job.workdir, ignore_errors=True)
            elif job.status is JobStatus.QUEUED:
                self._finish(job, JobStatus.CANCELLED)
        return True

    def seconds_until_expiry(self, job: Job) -> int | None:
        """Seconds before a finished job and its file are deleted."""
        if job.expires_at is None:
            return None
        return max(0, int(job.expires_at - self._clock()))

    def purge_expired(self) -> int:
        """Delete finished jobs whose time is up. Returns how many were removed."""
        now = self._clock()
        with self._lock:
            expired = [
                job
                for job in self._jobs.values()
                if job.expires_at is not None and job.expires_at <= now
            ]
            for job in expired:
                del self._jobs[job.id]
        for job in expired:
            shutil.rmtree(job.workdir, ignore_errors=True)
        return len(expired)

    def shutdown(self) -> None:
        """Stop workers and remove every file. Called when the server exits."""
        with self._lock:
            for job in self._jobs.values():
                job.cancel_event.set()
        self._executor.shutdown(wait=True, cancel_futures=True)
        shutil.rmtree(self._settings.work_dir, ignore_errors=True)

    def _reset_work_dir(self) -> None:
        # Files from a previous run can't be reached any more, so start clean.
        shutil.rmtree(self._settings.work_dir, ignore_errors=True)
        self._settings.work_dir.mkdir(parents=True, exist_ok=True)

    def _finish(
        self,
        job: Job,
        status: JobStatus,
        *,
        file: DownloadedFile | None = None,
        error: AppError | None = None,
    ) -> None:
        """Move a job to a final state. The caller must hold the lock."""
        job.status = status
        job.file = file
        job.error = error
        job.expires_at = self._clock() + self._settings.job_ttl_seconds
        if status is JobStatus.READY:
            job.progress = 1.0
        else:
            shutil.rmtree(job.workdir, ignore_errors=True)

    def _report(self, job_id: str, status: JobStatus, fraction: float | None) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or not job.status.is_active:
                return
            job.status = status
            if fraction is not None:
                # Progress only moves forward, and 100% is reserved for "ready".
                job.progress = max(job.progress, min(fraction, _MAX_PROGRESS_BEFORE_READY))

    def _run(self, job_id: str) -> None:
        with self._lock:
            job = self._jobs.get(job_id)
            if job is None or job.status is not JobStatus.QUEUED:
                return
            job.status = JobStatus.DOWNLOADING
            request, workdir, cancel_event = job.request, job.workdir, job.cancel_event

        file: DownloadedFile | None = None
        error: AppError | None = None
        status = JobStatus.READY
        try:
            file = self._engine.download(
                request,
                workdir,
                on_progress=lambda state, fraction: self._report(job_id, state, fraction),
                should_cancel=cancel_event.is_set,
            )
        except JobCancelledError:
            status = JobStatus.CANCELLED
        except AppError as exc:
            status, error = JobStatus.FAILED, exc
            # Log the reason only. Links and job tokens stay out of the logs.
            logger.info("A download failed: %s", exc.code)
        except Exception:
            logger.exception("A download job crashed")
            status = JobStatus.FAILED
            error = AppError(500, "internal_error", "Something went wrong on our side. Try again.")

        with self._lock:
            current = self._jobs.get(job_id)
            if current is None:
                # Cancelled and removed while the worker was finishing.
                shutil.rmtree(workdir, ignore_errors=True)
                return
            if cancel_event.is_set() and status is JobStatus.READY:
                status, file = JobStatus.CANCELLED, None
            self._finish(current, status, file=file, error=error)
