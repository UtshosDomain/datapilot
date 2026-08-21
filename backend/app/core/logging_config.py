"""Application logging configuration (Phase 10).

- Development: human-readable console output.
- Production (``ENVIRONMENT != development``): single-line JSON via
  python-json-logger, ready for any log aggregator.

Every request gets a correlation id (see ``ObservabilityMiddleware`` in
``app.core.middleware``) that flows into log records and error responses,
so a user-reported ``request_id`` can be grepped straight out of the
aggregated logs.
"""
from __future__ import annotations

import contextvars
import logging
import sys

from app.core.config import settings

# Correlation id for the request currently being handled. Empty outside a
# request scope (startup, CLI, tests that call services directly).
request_id_var: contextvars.ContextVar[str] = contextvars.ContextVar(
    "request_id", default=""
)


class RequestIdFilter(logging.Filter):
    """Injects the current request_id into every LogRecord."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_var.get() or "-"
        return True


def _json_formatter() -> logging.Formatter:
    from pythonjsonlogger import jsonlogger

    return jsonlogger.JsonFormatter(
        "%(asctime)s %(levelname)s %(name)s %(message)s %(request_id)s",
        rename_fields={
            "asctime": "timestamp",
            "levelname": "level",
            "name": "logger",
        },
        static_fields={"service": settings.PROJECT_NAME},
    )


def _console_formatter() -> logging.Formatter:
    return logging.Formatter(
        "%(asctime)s [%(levelname)s] %(name)s [%(request_id)s]: %(message)s"
    )


_configured = False


def setup_logging() -> None:
    """Configure root + app logging. Idempotent; safe to call repeatedly."""
    global _configured
    if _configured:
        return

    level = settings.LOG_LEVEL.upper()
    json_output = (
        settings.LOG_JSON
        if settings.LOG_JSON is not None
        else settings.ENVIRONMENT.lower() != "development"
    )

    handler = logging.StreamHandler(sys.stdout)
    handler.setLevel(level)
    handler.setFormatter(_json_formatter() if json_output else _console_formatter())
    handler.addFilter(RequestIdFilter())

    root = logging.getLogger()
    root.setLevel(level)
    # Replace any pre-existing handlers so re-imports don't duplicate lines.
    for existing in list(root.handlers):
        root.removeHandler(existing)
    root.addHandler(handler)

    # Uvicorn installs its own handlers on import; route errors through the
    # same format. Access logs are emitted by our ObservabilityMiddleware
    # instead, so silence uvicorn.access to avoid double lines.
    for name in ("uvicorn", "uvicorn.error"):
        logger = logging.getLogger(name)
        logger.handlers = []
        logger.propagate = True
    access = logging.getLogger("uvicorn.access")
    access.handlers = []
    access.propagate = False

    _configured = True
