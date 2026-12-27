"""One error shape for the whole API.

Every failure is returned as ``{"error": {"code": "...", "message": "..."}}``.
``code`` is stable and meant for programs. ``message`` is written for people
and is safe to show in the interface.
"""

import logging
from collections.abc import Mapping

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    """An expected failure with a message that is safe to show to users."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        *,
        headers: Mapping[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.headers = dict(headers) if headers else None


def error_body(code: str, message: str) -> dict[str, dict[str, str]]:
    """Build the JSON body used for every error response."""
    return {"error": {"code": code, "message": message}}


def _json_error(
    status_code: int, code: str, message: str, headers: Mapping[str, str] | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content=error_body(code, message),
        headers=dict(headers) if headers else None,
    )


def install_error_handlers(app: FastAPI) -> None:
    """Register handlers so that every error leaves the API in the same shape."""

    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return _json_error(exc.status_code, exc.code, exc.message, exc.headers)

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        return _json_error(422, "invalid_request", "The request is missing something or malformed.")

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_error(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        message = "Not found." if exc.status_code == 404 else "The request could not be completed."
        return _json_error(exc.status_code, f"http_{exc.status_code}", message, exc.headers)

    @app.exception_handler(Exception)
    async def handle_unexpected_error(request: Request, exc: Exception) -> JSONResponse:
        # Log the details for operators. Never send internals to the client.
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return _json_error(500, "internal_error", "Something went wrong on our side. Try again.")
