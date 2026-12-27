"""Shared test fixtures."""

import threading
from collections.abc import Iterator
from pathlib import Path

import pytest
from app.config import Settings
from app.core.errors import AppError
from app.main import create_app
from app.tools.media_downloader.engine import (
    CancelCheck,
    DownloadedFile,
    DownloadRequest,
    JobCancelledError,
    ProgressCallback,
)
from app.tools.media_downloader.schemas import (
    AudioOption,
    JobStatus,
    MediaInfo,
    PlatformInfo,
    VideoOption,
)
from fastapi.testclient import TestClient


class FakeEngine:
    """A media engine that never touches the network."""

    def __init__(self) -> None:
        self.release = threading.Event()
        self.release.set()
        self.fail_with: AppError | None = None
        self.inspected: list[str] = []
        self.downloads: list[DownloadRequest] = []

    def inspect(self, url: str) -> MediaInfo:
        self.inspected.append(url)
        if self.fail_with:
            raise self.fail_with
        return MediaInfo(
            url=url,
            platform=PlatformInfo(id="youtube", name="YouTube"),
            title="A test video",
            uploader="Tester",
            duration_seconds=12.0,
            thumbnail_url="https://img.example/thumb.jpg",
            video_options=[VideoOption(id="best", label="Original (1080p)", resolution=1080)],
            audio_options=[AudioOption(id="320", label="MP3 320 kbps", bitrate_kbps=320)],
        )

    def download(
        self,
        request: DownloadRequest,
        workdir: Path,
        on_progress: ProgressCallback,
        should_cancel: CancelCheck,
    ) -> DownloadedFile:
        self.downloads.append(request)
        on_progress(JobStatus.DOWNLOADING, 0.5)
        while not self.release.wait(timeout=0.01):
            if should_cancel():
                raise JobCancelledError
        if should_cancel():
            raise JobCancelledError
        if self.fail_with:
            raise self.fail_with
        path = workdir / ("media.mp3" if request.kind == "audio" else "media.mp4")
        path.write_bytes(b"0123456789")
        return DownloadedFile(path=path, file_name=f"A test video{path.suffix}", size=10)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    static_dir = tmp_path / "site"
    (static_dir / "assets").mkdir(parents=True)
    (static_dir / "index.html").write_text("<!doctype html><title>site</title>")
    (static_dir / "assets" / "app-abc123.js").write_text("console.log('hi')")
    (tmp_path / "secret.txt").write_text("do not serve")
    return Settings(
        environment="test",
        work_dir=tmp_path / "work",
        static_dir=static_dir,
        allow_private_hosts=True,
        inspect_requests_per_minute=1000,
        download_requests_per_minute=1000,
        max_active_jobs_per_client=2,
        max_concurrent_downloads=2,
        max_queued_downloads=1,
        _env_file=None,
    )


@pytest.fixture
def engine() -> FakeEngine:
    return FakeEngine()


@pytest.fixture
def client(settings: Settings, engine: FakeEngine) -> Iterator[TestClient]:
    with TestClient(create_app(settings, media_engine=engine)) as test_client:
        yield test_client
