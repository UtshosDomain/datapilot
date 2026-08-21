"""Global error handling (Phase 9).

Lives outside ``main.py`` so it can be registered on any FastAPI instance
(production app *and* standalone test apps) and tested without importing
``app.main`` (which requires a reachable database).
"""
import logging
import uuid

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = logging.getLogger(__name__)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    """Last-resort handler: log the traceback, return a clean 500.

    Without this the client receives an opaque traceback page (or a bare
    "Internal Server Error" text) and no correlation ID. Every unhandled
    error now produces a JSON body plus a request_id that matches the id in
    the server logs.
    """
    request_id = uuid.uuid4().hex[:12]
    logger.exception(
        "Unhandled error on %s %s [request_id=%s]",
        request.method,
        request.url.path,
        request_id,
    )
    return JSONResponse(
        status_code=500,
        content={
            "detail": "Internal server error. Please try again later.",
            "request_id": request_id,
        },
    )


def register_error_handlers(app: FastAPI) -> None:
    """Attach global exception handlers to a FastAPI application."""
    app.add_exception_handler(Exception, unhandled_exception_handler)  # type: ignore[arg-type]
