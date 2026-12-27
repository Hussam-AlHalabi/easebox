"""The download engine.

``MediaEngine`` is the small interface the rest of the tool depends on.
``YtDlpEngine`` implements it with the open-source yt-dlp library plus ffmpeg.
Keeping the interface narrow means the engine can be swapped or faked in tests
without touching the HTTP layer.
"""

import logging
import re
import unicodedata
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Protocol

from yt_dlp import YoutubeDL
from yt_dlp.utils import (
    DownloadCancelled,
    DownloadError,
    GeoRestrictedError,
    UnsupportedError,
)

from app.config import Settings
from app.core.errors import AppError
from app.core.urls import hostname_of
from app.tools.media_downloader.formats import (
    audio_selection,
    build_audio_options,
    build_video_options,
    video_selection,
)
from app.tools.media_downloader.platforms import OTHER, detect_platform
from app.tools.media_downloader.schemas import (
    JobStatus,
    MediaInfo,
    MediaKind,
    PlatformInfo,
)

logger = logging.getLogger(__name__)

ProgressCallback = Callable[[JobStatus, float | None], None]
CancelCheck = Callable[[], bool]

_MAX_FILE_STEM_LENGTH = 120
_UNSAFE_FILE_CHARS = re.compile(r'[<>:"/\\|?*\x00-\x1f\x7f]+')
_PARTIAL_SUFFIXES = (".part", ".ytdl", ".temp")


@dataclass(frozen=True, slots=True)
class DownloadRequest:
    """What to fetch. ``url`` must already be validated."""

    url: str
    kind: MediaKind
    quality: str


@dataclass(frozen=True, slots=True)
class DownloadedFile:
    """A finished file on local disk, ready to be sent to the user."""

    path: Path
    file_name: str
    size: int


class JobCancelledError(Exception):
    """Raised by an engine when a download stops because the user cancelled it."""


class MediaEngine(Protocol):
    """Everything the downloader needs from a media backend."""

    def inspect(self, url: str) -> MediaInfo:
        """Look up a link and describe what can be saved from it."""
        ...

    def download(
        self,
        request: DownloadRequest,
        workdir: Path,
        on_progress: ProgressCallback,
        should_cancel: CancelCheck,
    ) -> DownloadedFile:
        """Fetch the media into ``workdir`` and return the finished file."""
        ...


class _Cancelled(DownloadCancelled):  # type: ignore[misc]
    """Stops yt-dlp from inside a hook when the user cancels."""


class _TooLarge(DownloadCancelled):  # type: ignore[misc]
    """Stops yt-dlp from inside a hook when the size cap is exceeded."""


class _QuietLogger:
    """Route the library's console output into the standard logging module.

    Its messages often contain the link being fetched. They are kept at debug
    level so that links people submit stay out of production logs.
    """

    def debug(self, message: str) -> None:
        logger.debug("%s", message)

    def info(self, message: str) -> None:
        logger.debug("%s", message)

    def warning(self, message: str) -> None:
        logger.debug("%s", message)

    def error(self, message: str) -> None:
        logger.debug("%s", message)


def safe_file_name(title: str, extension: str, fallback: str) -> str:
    """Build a file name from a title that is safe on every operating system."""
    cleaned = unicodedata.normalize("NFC", title)
    cleaned = _UNSAFE_FILE_CHARS.sub(" ", cleaned)
    cleaned = " ".join(cleaned.split()).strip(". ")
    stem = cleaned[:_MAX_FILE_STEM_LENGTH].rstrip(". ") or fallback
    return f"{stem}.{extension.lstrip('.')}"


def translate_error(exc: BaseException) -> AppError:
    """Map a library failure to a message that helps the user."""
    cause = exc
    if isinstance(exc, DownloadError) and exc.exc_info and exc.exc_info[1] is not None:
        cause = exc.exc_info[1]
    text = str(cause).lower()

    unsupported_hints = ("unsupported url", "no suitable extractor")
    if isinstance(cause, UnsupportedError) or any(hint in text for hint in unsupported_hints):
        return AppError(
            422, "unsupported_link", "This link isn't supported yet. Try the video's own page."
        )
    if isinstance(cause, GeoRestrictedError) or "not available in your country" in text:
        return AppError(
            422, "region_blocked", "This video is blocked in the region our server runs in."
        )
    if any(hint in text for hint in ("private", "log in", "login", "sign in", "cookies")):
        return AppError(
            422,
            "login_required",
            "This video is private or needs a sign-in, so it can't be saved here.",
        )
    if any(hint in text for hint in ("no video formats", "no media", "there is no video")):
        return AppError(422, "no_media", "We couldn't find a video at that link.")
    if "ffmpeg" in text and "not found" in text:
        return AppError(500, "engine_misconfigured", "The server is missing a component.")
    if any(hint in text for hint in ("removed", "unavailable", "404", "does not exist")):
        return AppError(422, "unavailable", "This video is unavailable or has been removed.")
    return AppError(
        502,
        "fetch_failed",
        "We couldn't get this video right now. The site may be blocking downloads. Try again.",
    )


class _ProgressTracker:
    """Combine per-stream progress into one fraction for the whole download.

    A video is often fetched as two streams (picture and sound). Each stream
    is weighted by its size when sizes are known, and equally otherwise.
    """

    def __init__(self) -> None:
        self._done: dict[str, int] = {}
        self._totals: dict[str, int] = {}
        self._stream_count = 1

    def update(self, status: Mapping[str, Any]) -> None:
        name = str(status.get("filename") or "stream")
        self._done[name] = int(status.get("downloaded_bytes") or 0)
        total = status.get("total_bytes") or status.get("total_bytes_estimate")
        if isinstance(total, (int, float)) and total > 0:
            self._totals[name] = int(total)
        info = status.get("info_dict")
        if isinstance(info, Mapping):
            requested = info.get("requested_formats")
            if isinstance(requested, list) and requested:
                self._stream_count = max(self._stream_count, len(requested))

    @property
    def downloaded_bytes(self) -> int:
        return sum(self._done.values())

    def fraction(self) -> float | None:
        if not self._done:
            return None
        per_stream = []
        for name, done in self._done.items():
            total = self._totals.get(name)
            per_stream.append(min(done / total, 1.0) if total else 0.0)
        return min(sum(per_stream) / max(self._stream_count, len(per_stream)), 1.0)


class YtDlpEngine:
    """Media engine backed by yt-dlp and ffmpeg."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings

    def _base_options(self) -> dict[str, Any]:
        extractors = (
            ["default"] if self._settings.allow_generic_extractor else ["default", "-generic"]
        )
        options: dict[str, Any] = {
            "quiet": True,
            "no_warnings": True,
            "noprogress": True,
            "logger": _QuietLogger(),
            # One link means one video. Never expand channels or playlists.
            "noplaylist": True,
            "playlist_items": "1",
            "allowed_extractors": extractors,
            "socket_timeout": 20,
            "retries": 3,
            "fragment_retries": 3,
            "extractor_retries": 2,
            "cachedir": False,
        }
        if self._settings.outbound_proxy:
            options["proxy"] = self._settings.outbound_proxy
        if self._settings.cookies_file:
            options["cookiefile"] = str(self._settings.cookies_file)
        return options

    def inspect(self, url: str) -> MediaInfo:
        """Look up a link without downloading anything."""
        options = {**self._base_options(), "skip_download": True}
        try:
            with YoutubeDL(options) as ydl:
                raw = ydl.extract_info(url, download=False)
                info = ydl.sanitize_info(raw)
        except Exception as exc:
            raise translate_error(exc) from exc

        entry = _single_entry(info)
        self._check_limits(entry)

        video_options = build_video_options(entry)
        audio_options = build_audio_options(entry)
        if not video_options and not audio_options:
            raise AppError(422, "no_media", "We couldn't find a video at that link.")

        return MediaInfo(
            url=url,
            platform=_platform_for(url, entry),
            title=str(entry.get("title") or "Untitled"),
            uploader=_first_text(entry, "uploader", "channel", "creator"),
            duration_seconds=_duration_of(entry),
            thumbnail_url=_https_or_none(entry.get("thumbnail")),
            video_options=video_options,
            audio_options=audio_options,
        )

    def download(
        self,
        request: DownloadRequest,
        workdir: Path,
        on_progress: ProgressCallback,
        should_cancel: CancelCheck,
    ) -> DownloadedFile:
        """Fetch one video or its audio into ``workdir``."""
        tracker = _ProgressTracker()
        max_bytes = self._settings.max_file_size_bytes
        rejection: list[AppError] = []

        def on_download(status: Mapping[str, Any]) -> None:
            if should_cancel():
                raise _Cancelled
            if status.get("status") == "downloading":
                tracker.update(status)
                if tracker.downloaded_bytes > max_bytes:
                    raise _TooLarge
                on_progress(JobStatus.DOWNLOADING, tracker.fraction())

        def on_postprocess(status: Mapping[str, Any]) -> None:
            if should_cancel():
                raise _Cancelled
            if status.get("status") == "started":
                on_progress(JobStatus.PROCESSING, None)

        def match_filter(info: Mapping[str, Any], *, incomplete: bool = False) -> str | None:
            try:
                self._check_limits(info)
            except AppError as error:
                rejection.append(error)
                return error.code
            return None

        selection = (
            video_selection(request.quality)
            if request.kind is MediaKind.VIDEO
            else audio_selection(request.quality)
        )
        options = {
            **self._base_options(),
            **selection,
            "paths": {"home": str(workdir), "temp": str(workdir)},
            "outtmpl": {"default": "media.%(ext)s"},
            "overwrites": True,
            "max_filesize": max_bytes,
            "match_filter": match_filter,
            "progress_hooks": [on_download],
            "postprocessor_hooks": [on_postprocess],
        }

        try:
            with YoutubeDL(options) as ydl:
                info = ydl.extract_info(request.url, download=True)
        except _Cancelled as exc:
            raise JobCancelledError from exc
        except _TooLarge as exc:
            raise self._too_large() from exc
        except Exception as exc:
            raise translate_error(exc) from exc

        if rejection:
            raise rejection[0]

        entry = _single_entry(info) if isinstance(info, Mapping) else {}
        path = _find_output(entry, workdir)
        if path is None:
            # The engine skips a file silently when its size is over the cap.
            raise self._too_large()

        fallback = "video" if request.kind is MediaKind.VIDEO else "audio"
        file_name = safe_file_name(str(entry.get("title") or ""), path.suffix, fallback)
        return DownloadedFile(path=path, file_name=file_name, size=path.stat().st_size)

    def _check_limits(self, info: Mapping[str, Any]) -> None:
        if info.get("is_live"):
            raise AppError(422, "live_stream", "Live streams can't be saved while they are live.")
        duration = _duration_of(info)
        if duration is not None and duration > self._settings.max_duration_seconds:
            hours = self._settings.max_duration_seconds / 3600
            raise AppError(422, "too_long", f"This video is longer than the {hours:g} hour limit.")

    def _too_large(self) -> AppError:
        limit = self._settings.max_file_size_mb
        return AppError(
            422, "too_large", f"This file is over the {limit} MB limit. Try a lower quality."
        )


def _single_entry(info: Any) -> Mapping[str, Any]:
    """Unwrap a playlist-shaped result (carousels, multi-video posts) to one video."""
    if not isinstance(info, Mapping):
        raise AppError(422, "no_media", "We couldn't find a video at that link.")
    if info.get("_type") == "playlist" or "entries" in info:
        entries = [entry for entry in (info.get("entries") or []) if isinstance(entry, Mapping)]
        if not entries:
            raise AppError(422, "no_media", "We couldn't find a video at that link.")
        return entries[0]
    return info


def _platform_for(url: str, info: Mapping[str, Any]) -> PlatformInfo:
    platform = detect_platform(hostname_of(url))
    if platform is OTHER:
        # Fall back to the name the engine uses for the site, when it has one.
        name = info.get("extractor_key")
        if isinstance(name, str) and name and name.lower() != "generic":
            return PlatformInfo(id=name.lower(), name=name)
    return PlatformInfo(id=platform.id, name=platform.name)


def _first_text(info: Mapping[str, Any], *keys: str) -> str | None:
    for key in keys:
        value = info.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return None


def _duration_of(info: Mapping[str, Any]) -> float | None:
    duration = info.get("duration")
    if isinstance(duration, bool) or not isinstance(duration, (int, float)) or duration <= 0:
        return None
    return float(duration)


def _https_or_none(value: object) -> str | None:
    return value if isinstance(value, str) and value.startswith("https://") else None


def _find_output(info: Mapping[str, Any], workdir: Path) -> Path | None:
    downloads = info.get("requested_downloads")
    if isinstance(downloads, list):
        for download in downloads:
            raw = download.get("filepath") if isinstance(download, Mapping) else None
            if isinstance(raw, str) and Path(raw).is_file():
                return Path(raw)
    finished = [
        path
        for path in workdir.iterdir()
        if path.is_file() and path.suffix not in _PARTIAL_SUFFIXES
    ]
    return max(finished, key=lambda path: path.stat().st_size, default=None)
