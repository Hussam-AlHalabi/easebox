"""Serve the built web app from the same origin as the API.

Unknown paths fall back to ``index.html`` so that client-side routes such as
``/tools/video-downloader`` survive a reload or a shared link.
"""

from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse
from starlette.exceptions import HTTPException

_IMMUTABLE = "public, max-age=31536000, immutable"
_REVALIDATE = "no-cache"
# Files the browser must always re-check so that new releases roll out quickly.
_ALWAYS_REVALIDATE = frozenset({"index.html", "sw.js", "registerSW.js", "manifest.webmanifest"})


def _cache_control(path: Path, static_dir: Path) -> str:
    relative = path.relative_to(static_dir)
    if relative.parts[0] == "assets" and path.name not in _ALWAYS_REVALIDATE:
        return _IMMUTABLE  # Build output with a content hash in the file name.
    return _REVALIDATE


def mount_static_site(app: FastAPI, static_dir: Path) -> None:
    """Add a catch-all route that serves files from ``static_dir``."""
    root = static_dir.resolve()
    index = root / "index.html"

    @app.get("/{requested_path:path}", include_in_schema=False)
    async def serve_site(requested_path: str) -> FileResponse:
        if requested_path == "api" or requested_path.startswith("api/"):
            raise HTTPException(status_code=404)

        candidate = (root / requested_path).resolve()
        # Refuse anything that escapes the site folder ("../" tricks).
        if candidate.is_relative_to(root) and candidate.is_file():
            return FileResponse(
                candidate, headers={"Cache-Control": _cache_control(candidate, root)}
            )

        # A missing file with an extension is a real 404. Everything else is a page.
        if Path(requested_path).suffix:
            raise HTTPException(status_code=404)
        return FileResponse(index, headers={"Cache-Control": _REVALIDATE})
