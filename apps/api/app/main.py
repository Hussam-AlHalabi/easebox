"""Application factory.

Run in development with::

    uvicorn app.main:create_app --factory --reload

"""

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, FastAPI
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from app import __version__
from app.config import Settings, get_settings
from app.core.errors import install_error_handlers
from app.core.rate_limit import SlidingWindowLimiter
from app.core.security_headers import SecurityHeadersMiddleware
from app.core.static_site import mount_static_site
from app.tools import TOOL_ROUTERS
from app.tools.media_downloader.engine import MediaEngine, YtDlpEngine
from app.tools.media_downloader.jobs import JobManager

logger = logging.getLogger(__name__)

_HOUSEKEEPING_INTERVAL_SECONDS = 30
_LIMITER_IDLE_SECONDS = 10 * 60


async def _housekeeping(app: FastAPI) -> None:
    """Delete expired files and stale rate-limit entries on a timer."""
    jobs: JobManager = app.state.media_jobs
    limiter: SlidingWindowLimiter = app.state.limiter
    while True:
        await asyncio.sleep(_HOUSEKEEPING_INTERVAL_SECONDS)
        try:
            await run_in_threadpool(jobs.purge_expired)
            limiter.prune(_LIMITER_IDLE_SECONDS)
        except Exception:
            logger.exception("Housekeeping pass failed")


def create_app(
    settings: Settings | None = None, media_engine: MediaEngine | None = None
) -> FastAPI:
    """Build the web application.

    Args:
        settings: Configuration to use. Defaults to values from the environment.
        media_engine: Download engine to use. Tests pass a fake here.
    """
    settings = settings or get_settings()
    is_production = settings.environment == "production"

    @contextlib.asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncIterator[None]:
        app.state.settings = settings
        app.state.limiter = SlidingWindowLimiter()
        app.state.media_engine = media_engine or YtDlpEngine(settings)
        app.state.media_jobs = JobManager(settings, app.state.media_engine)
        housekeeping = asyncio.create_task(_housekeeping(app))
        try:
            yield
        finally:
            housekeeping.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await housekeeping
            await run_in_threadpool(app.state.media_jobs.shutdown)

    app = FastAPI(
        title="Easebox API",
        version=__version__,
        lifespan=lifespan,
        # Interactive docs are a development aid. They stay off in production.
        docs_url=None if is_production else "/api/docs",
        redoc_url=None,
        openapi_url=None if is_production else "/api/openapi.json",
    )

    app.add_middleware(SecurityHeadersMiddleware, skip_prefixes=("/api/docs",))
    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST", "DELETE"],
            allow_headers=["Content-Type"],
        )
    install_error_handlers(app)

    api = APIRouter(prefix="/api")

    @api.get("/health", tags=["service"], summary="Liveness check")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    v1 = APIRouter(prefix="/v1")
    for router in TOOL_ROUTERS:
        v1.include_router(router)
    api.include_router(v1)
    app.include_router(api)

    if settings.static_dir and (settings.static_dir / "index.html").is_file():
        mount_static_site(app, settings.static_dir)
    elif settings.static_dir:
        logger.warning(
            "Static folder %s has no index.html. Serving the API only.", settings.static_dir
        )

    return app
