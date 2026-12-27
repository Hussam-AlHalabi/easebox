"""HTTP endpoints for the video downloader."""

import asyncio
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request, Response
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from app.config import Settings
from app.core.errors import AppError
from app.core.rate_limit import client_id, rate_limited
from app.core.urls import ensure_public_host, hostname_of, normalize_url
from app.tools.media_downloader.engine import DownloadRequest, MediaEngine
from app.tools.media_downloader.jobs import Job, JobManager
from app.tools.media_downloader.schemas import (
    AUDIO_BITRATES_KBPS,
    CreateJobRequest,
    ErrorInfo,
    InspectRequest,
    JobStatus,
    JobView,
    MediaInfo,
    MediaKind,
)

router = APIRouter(prefix="/media", tags=["video downloader"])

JobId = Annotated[str, Path(pattern=r"^[A-Za-z0-9_-]{16,64}$")]

_inspect_limit = rate_limited(
    "media-inspect", lambda settings: settings.inspect_requests_per_minute
)
_download_limit = rate_limited("media-jobs", lambda settings: settings.download_requests_per_minute)
_VALID_AUDIO_QUALITIES = frozenset({"best", *(str(rate) for rate in AUDIO_BITRATES_KBPS)})


def _settings(request: Request) -> Settings:
    settings: Settings = request.app.state.settings
    return settings


def _engine(request: Request) -> MediaEngine:
    engine: MediaEngine = request.app.state.media_engine
    return engine


def _jobs(request: Request) -> JobManager:
    jobs: JobManager = request.app.state.media_jobs
    return jobs


def _checked_url(raw: str, settings: Settings) -> str:
    """Validate a submitted link. Does a DNS lookup, so run it off the event loop."""
    url = normalize_url(raw, allow_private_hosts=settings.allow_private_hosts)
    if not settings.allow_private_hosts:
        ensure_public_host(hostname_of(url))
    return url


def _view(job: Job, jobs: JobManager) -> JobView:
    ready = job.status is JobStatus.READY and job.file is not None
    return JobView(
        id=job.id,
        status=job.status,
        kind=job.request.kind,
        progress=job.progress,
        file_name=job.file.file_name if job.file and ready else None,
        file_size=job.file.size if job.file and ready else None,
        download_url=f"/api/v1/media/jobs/{job.id}/file" if ready else None,
        expires_in_seconds=jobs.seconds_until_expiry(job),
        error=ErrorInfo(code=job.error.code, message=job.error.message) if job.error else None,
    )


def _not_found() -> AppError:
    return AppError(404, "job_not_found", "This download has expired. Start it again.")


@router.post(
    "/inspect",
    response_model=MediaInfo,
    dependencies=[Depends(_inspect_limit)],
    summary="Look up a link and list the ways it can be saved",
)
async def inspect_media(
    body: InspectRequest,
    settings: Annotated[Settings, Depends(_settings)],
    engine: Annotated[MediaEngine, Depends(_engine)],
) -> MediaInfo:
    """Detect the platform, read the title, and list the available qualities."""
    url = await run_in_threadpool(_checked_url, body.url, settings)
    try:
        async with asyncio.timeout(settings.inspect_timeout_seconds):
            return await run_in_threadpool(engine.inspect, url)
    except TimeoutError as exc:
        raise AppError(
            504, "timeout", "The site took too long to answer. Try again in a moment."
        ) from exc


@router.post(
    "/jobs",
    response_model=JobView,
    status_code=202,
    dependencies=[Depends(_download_limit)],
    summary="Start preparing a video or MP3 file",
)
async def create_job(
    body: CreateJobRequest,
    request: Request,
    settings: Annotated[Settings, Depends(_settings)],
    jobs: Annotated[JobManager, Depends(_jobs)],
) -> JobView:
    """Queue a download and return a job to poll."""
    if body.kind is MediaKind.AUDIO and body.quality not in _VALID_AUDIO_QUALITIES:
        raise AppError(422, "invalid_request", "That audio quality isn't available.")
    url = await run_in_threadpool(_checked_url, body.url, settings)
    job = jobs.submit(
        client_id(request), DownloadRequest(url=url, kind=body.kind, quality=body.quality)
    )
    return _view(job, jobs)


@router.get("/jobs/{job_id}", response_model=JobView, summary="Check on a job")
async def get_job(job_id: JobId, jobs: Annotated[JobManager, Depends(_jobs)]) -> JobView:
    """Return the current status and progress of a job."""
    job = jobs.get(job_id)
    if job is None:
        raise _not_found()
    return _view(job, jobs)


@router.delete("/jobs/{job_id}", status_code=204, summary="Cancel a job and delete its file")
async def cancel_job(job_id: JobId, jobs: Annotated[JobManager, Depends(_jobs)]) -> Response:
    """Stop a running job, or delete a finished file straight away."""
    if not jobs.cancel(job_id):
        raise _not_found()
    return Response(status_code=204)


@router.get(
    "/jobs/{job_id}/file",
    response_class=FileResponse,
    summary="Download the finished file",
)
async def download_file(job_id: JobId, jobs: Annotated[JobManager, Depends(_jobs)]) -> FileResponse:
    """Send the finished file as an attachment."""
    job = jobs.get(job_id)
    if job is None or job.status is not JobStatus.READY or job.file is None:
        raise _not_found()
    if not job.file.path.is_file():
        raise _not_found()
    return FileResponse(
        job.file.path,
        filename=job.file.file_name,
        content_disposition_type="attachment",
        headers={"Cache-Control": "no-store", "X-Robots-Tag": "noindex"},
    )
