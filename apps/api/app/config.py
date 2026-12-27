"""Application settings.

Every value can be overridden with an environment variable that starts with
``APP_`` (for example ``APP_MAX_FILE_SIZE_MB=1024``). See ``.env.example`` in
the repository root for the full list.
"""

import tempfile
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


def _default_work_dir() -> Path:
    return Path(tempfile.gettempdir()) / "easebox-downloads"


class Settings(BaseSettings):
    """Runtime configuration, validated once at startup."""

    model_config = SettingsConfigDict(env_prefix="APP_", env_file=".env", extra="ignore")

    environment: Literal["development", "production", "test"] = "production"

    static_dir: Path | None = None
    """Folder with the built web app. When set, the API also serves the site."""

    work_dir: Path = Field(default_factory=_default_work_dir)
    """Scratch folder for files being prepared. It is wiped on startup."""

    cors_origins: list[str] = Field(default_factory=list)
    """Extra origins allowed to call the API. Empty means same-origin only."""

    # Capacity limits.
    max_concurrent_downloads: int = Field(default=4, ge=1, le=64)
    max_queued_downloads: int = Field(default=32, ge=0, le=10_000)
    max_active_jobs_per_client: int = Field(default=2, ge=1, le=32)
    max_file_size_mb: int = Field(default=2048, ge=1)
    max_duration_seconds: int = Field(default=4 * 60 * 60, ge=1)
    job_ttl_seconds: int = Field(default=15 * 60, ge=30)
    inspect_timeout_seconds: int = Field(default=45, ge=5)

    # Per-client rate limits.
    inspect_requests_per_minute: int = Field(default=20, ge=1)
    download_requests_per_minute: int = Field(default=8, ge=1)

    # Outbound network policy.
    allow_generic_extractor: bool = False
    """Allow links from sites without a dedicated extractor. Off by default,
    because fetching arbitrary pages widens the server-side request surface."""

    allow_private_hosts: bool = False
    """Allow links that resolve to private or loopback addresses. Tests only."""

    outbound_proxy: str | None = None
    cookies_file: Path | None = None

    @property
    def max_file_size_bytes(self) -> int:
        """Largest file the service will prepare, in bytes."""
        return self.max_file_size_mb * 1024 * 1024


@lru_cache
def get_settings() -> Settings:
    """Return the process-wide settings instance."""
    return Settings()
