"""Server-side tools.

Each tool lives in its own package and exposes one ``router``. To add a tool,
create the package and append its router to ``TOOL_ROUTERS`` below. See
docs/ADDING_A_TOOL.md for a walkthrough.
"""

from fastapi import APIRouter

from app.tools.media_downloader.router import router as media_downloader_router

TOOL_ROUTERS: tuple[APIRouter, ...] = (media_downloader_router,)
