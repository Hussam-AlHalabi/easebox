"""Request and response shapes for the video downloader API.

JSON uses camelCase property names. Python code uses snake_case.
"""

from enum import StrEnum
from typing import Annotated, Literal

from pydantic import BaseModel, ConfigDict, Field, StringConstraints
from pydantic.alias_generators import to_camel

from app.core.urls import MAX_URL_LENGTH

AUDIO_BITRATES_KBPS: tuple[int, ...] = (320, 256, 192, 128)

Quality = Annotated[str, StringConstraints(pattern=r"^(best|[1-9][0-9]{2,3})$")]
"""``best`` for the original, or a number: resolution for video, kbps for audio."""


class ApiModel(BaseModel):
    """Base model: camelCase on the wire, immutable in code."""

    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True, frozen=True)


class MediaKind(StrEnum):
    """What the user wants to save."""

    VIDEO = "video"
    AUDIO = "audio"


class JobStatus(StrEnum):
    """Lifecycle of a download job."""

    QUEUED = "queued"
    DOWNLOADING = "downloading"
    PROCESSING = "processing"
    READY = "ready"
    FAILED = "failed"
    CANCELLED = "cancelled"

    @property
    def is_active(self) -> bool:
        """Whether the job still occupies a worker or a place in the queue."""
        return self in (JobStatus.QUEUED, JobStatus.DOWNLOADING, JobStatus.PROCESSING)


class InspectRequest(ApiModel):
    """A link to look up. Shared text that contains a link is fine too."""

    url: str = Field(min_length=1, max_length=MAX_URL_LENGTH + 512)


class PlatformInfo(ApiModel):
    """The site a link belongs to."""

    id: str
    name: str


class VideoOption(ApiModel):
    """One video quality the user can pick."""

    id: Quality
    label: str
    resolution: int | None = None
    approx_bytes: int | None = None


class AudioOption(ApiModel):
    """One MP3 quality the user can pick."""

    id: Quality
    label: str
    bitrate_kbps: int
    approx_bytes: int | None = None


class MediaInfo(ApiModel):
    """What was found at a link, and the ways it can be saved."""

    url: str
    platform: PlatformInfo
    title: str
    uploader: str | None = None
    duration_seconds: float | None = None
    thumbnail_url: str | None = None
    video_options: list[VideoOption]
    audio_options: list[AudioOption]


class CreateJobRequest(ApiModel):
    """Start preparing a file."""

    url: str = Field(min_length=1, max_length=MAX_URL_LENGTH + 512)
    kind: MediaKind
    quality: Quality = "best"


class ErrorInfo(ApiModel):
    """Why a job failed."""

    code: str
    message: str


class JobView(ApiModel):
    """The public state of a download job."""

    id: str
    status: JobStatus
    kind: MediaKind
    progress: float = Field(ge=0.0, le=1.0)
    file_name: str | None = None
    file_size: int | None = None
    download_url: str | None = None
    expires_in_seconds: int | None = None
    error: ErrorInfo | None = None


JobIdPath = Annotated[str, StringConstraints(pattern=r"^[A-Za-z0-9_-]{16,64}$")]
ApiVersion = Literal["v1"]
