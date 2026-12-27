"""Tests for the real engine.

The integration test runs the whole pipeline (lookup, download, MP3
conversion) against a tiny video served from a local web server, so it needs
ffmpeg but no internet access.
"""

import functools
import shutil
import subprocess
import threading
from collections.abc import Iterator
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest
from app.config import Settings
from app.core.errors import AppError
from app.tools.media_downloader.engine import (
    DownloadRequest,
    JobCancelledError,
    YtDlpEngine,
    safe_file_name,
    translate_error,
)
from app.tools.media_downloader.schemas import JobStatus, MediaKind
from yt_dlp.utils import DownloadError, UnsupportedError

needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="ffmpeg is not installed")


@pytest.mark.parametrize(
    ("title", "expected"),
    [
        ("My holiday video", "My holiday video.mp4"),
        ('bad <chars>: "a/b\\c|d?e*"', "bad chars a b c d e.mp4"),
        ("  spaced   out  ", "spaced out.mp4"),
        ("...", "video.mp4"),
        ("", "video.mp4"),
        ("فيديو تجريبي", "فيديو تجريبي.mp4"),
        ("x" * 300, "x" * 120 + ".mp4"),
    ],
)
def test_safe_file_name(title: str, expected: str) -> None:
    assert safe_file_name(title, ".mp4", "video") == expected


@pytest.mark.parametrize(
    ("message", "code"),
    [
        ("Unsupported URL: https://example.com", "unsupported_link"),
        ("This video is private", "login_required"),
        ("Sign in to confirm your age", "login_required"),
        ("Video unavailable. This video has been removed", "unavailable"),
        ("No video formats found!", "no_media"),
        ("HTTP Error 500", "fetch_failed"),
    ],
)
def test_translate_error_maps_messages_to_codes(message: str, code: str) -> None:
    assert translate_error(DownloadError(message)).code == code


def test_translate_error_recognises_the_unsupported_exception_type() -> None:
    wrapped = DownloadError("x", (UnsupportedError, UnsupportedError("https://e.example"), None))
    assert translate_error(wrapped).code == "unsupported_link"


@pytest.fixture
def media_server(tmp_path: Path) -> Iterator[str]:
    """Serve a 3 second test clip (picture plus tone) from localhost."""
    served = tmp_path / "served"
    served.mkdir()
    subprocess.run(  # noqa: S603
        [
            shutil.which("ffmpeg") or "ffmpeg",
            "-loglevel", "error", "-y",
            "-f", "lavfi", "-i", "testsrc=duration=3:size=320x240:rate=15",
            "-f", "lavfi", "-i", "sine=frequency=440:duration=3",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", "-shortest",
            str(served / "clip.mp4"),
        ],
        check=True,
    )  # fmt: skip
    handler = functools.partial(SimpleHTTPRequestHandler, directory=str(served))
    server = ThreadingHTTPServer(("127.0.0.1", 0), handler)
    thread = threading.Thread(target=server.serve_forever, daemon=True)
    thread.start()
    try:
        yield f"http://127.0.0.1:{server.server_address[1]}/clip.mp4"
    finally:
        server.shutdown()
        thread.join()


def _engine(tmp_path: Path, **overrides: object) -> YtDlpEngine:
    values: dict[str, object] = {
        "environment": "test",
        "work_dir": tmp_path / "work",
        "allow_generic_extractor": True,
        "allow_private_hosts": True,
        "_env_file": None,
        **overrides,
    }
    return YtDlpEngine(Settings(**values))  # type: ignore[arg-type]


@needs_ffmpeg
@pytest.mark.integration
def test_real_pipeline_inspects_and_downloads_video(media_server: str, tmp_path: Path) -> None:
    engine = _engine(tmp_path)

    info = engine.inspect(media_server)
    assert info.title == "clip"
    assert info.video_options[0].id == "best"
    assert [option.bitrate_kbps for option in info.audio_options] == [320, 256, 192, 128]

    workdir = tmp_path / "video-job"
    workdir.mkdir()
    progress: list[tuple[JobStatus, float | None]] = []
    result = engine.download(
        DownloadRequest(url=media_server, kind=MediaKind.VIDEO, quality="best"),
        workdir,
        on_progress=lambda status, fraction: progress.append((status, fraction)),
        should_cancel=lambda: False,
    )
    assert result.path.suffix == ".mp4"
    assert result.file_name == "clip.mp4"
    assert result.size == result.path.stat().st_size > 1000
    assert any(status is JobStatus.DOWNLOADING for status, _ in progress)


@needs_ffmpeg
@pytest.mark.integration
def test_real_pipeline_converts_to_mp3(media_server: str, tmp_path: Path) -> None:
    engine = _engine(tmp_path)
    workdir = tmp_path / "audio-job"
    workdir.mkdir()
    progress: list[JobStatus] = []
    result = engine.download(
        DownloadRequest(url=media_server, kind=MediaKind.AUDIO, quality="192"),
        workdir,
        on_progress=lambda status, _: progress.append(status),
        should_cancel=lambda: False,
    )
    assert result.file_name == "clip.mp3"
    assert result.path.read_bytes()[:3] in (b"ID3", b"\xff\xfb\x90") or result.path.suffix == ".mp3"
    assert JobStatus.PROCESSING in progress

    probe = subprocess.run(  # noqa: S603
        [
            shutil.which("ffprobe") or "ffprobe",
            "-v", "error", "-select_streams", "a:0",
            "-show_entries", "stream=codec_name,bit_rate", "-of", "csv=p=0",
            str(result.path),
        ],
        check=True, capture_output=True, text=True,
    )  # fmt: skip
    codec, bit_rate = probe.stdout.strip().split(",")
    assert codec == "mp3"
    assert abs(int(bit_rate) - 192_000) < 8_000


@needs_ffmpeg
@pytest.mark.integration
def test_real_pipeline_honours_cancel_and_size_cap(media_server: str, tmp_path: Path) -> None:
    request = DownloadRequest(url=media_server, kind=MediaKind.VIDEO, quality="best")

    cancelled_dir = tmp_path / "cancelled"
    cancelled_dir.mkdir()
    with pytest.raises(JobCancelledError):
        _engine(tmp_path).download(
            request, cancelled_dir, on_progress=lambda *_: None, should_cancel=lambda: True
        )

    capped_dir = tmp_path / "capped"
    capped_dir.mkdir()
    tiny_cap = _engine(tmp_path, max_file_size_mb=1)
    object.__setattr__(tiny_cap._settings, "max_file_size_mb", 0)
    with pytest.raises(AppError) as error:
        tiny_cap.download(
            request, capped_dir, on_progress=lambda *_: None, should_cancel=lambda: False
        )
    assert error.value.code == "too_large"


@needs_ffmpeg
@pytest.mark.integration
def test_generic_links_are_refused_unless_enabled(media_server: str, tmp_path: Path) -> None:
    engine = _engine(tmp_path, allow_generic_extractor=False)
    with pytest.raises(AppError) as error:
        engine.inspect(media_server)
    assert error.value.code == "unsupported_link"
