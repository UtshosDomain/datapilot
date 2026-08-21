"""HTTP observability middleware (Phase 10).

``ObservabilityMiddleware`` is a *pure ASGI* middleware (no
``BaseHTTPMiddleware``) so it always observes the real send channel and the
real exceptions:

- assigns a short correlation id per request and exposes it via the
  ``X-Request-ID`` response header; stores it in a ContextVar consumed by
  the logging filter and included in error bodies,
- stamps conservative security headers on every response — including
  error responses, which bypass ordinary ``BaseHTTPMiddleware`` stacks
  (SAMEORIGIN framing is required: the reports UI renders server-generated
  HTML in a same-origin sandboxed iframe),
- emits one structured access-log line per request,
- converts unhandled exceptions into clean JSON 500s instead of letting
  Starlette's outermost ServerErrorMiddleware produce headerless responses.

``RateLimitMiddleware`` stays a ``BaseHTTPMiddleware``: it only needs to
short-circuit protected prefixes with a 429.

Rate limiting is a fixed-window, in-memory limiter keyed by client IP
(X-Forwarded-For aware for reverse proxies). State is per-process by
design; swap in a Redis-backed limiter when scaling horizontally.
"""
from __future__ import annotations

import logging
import time
import uuid
from collections import defaultdict, deque

from starlette.datastructures import MutableHeaders
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.logging_config import request_id_var

logger = logging.getLogger(__name__)
access_logger = logging.getLogger("datapilot.access")

SECURITY_HEADERS: tuple[tuple[str, str], ...] = (
    ("x-content-type-options", "nosniff"),
    ("x-frame-options", "SAMEORIGIN"),
    ("referrer-policy", "strict-origin-when-cross-origin"),
    ("permissions-policy", "camera=(), microphone=(), geolocation=()"),
)


class ObservabilityMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        request_id = uuid.uuid4().hex[:12]
        token = request_id_var.set(request_id)
        started_at = time.perf_counter()
        method = scope["method"]
        path = scope["path"]
        status_code = 0
        response_started = False

        async def send_with_headers(message):
            nonlocal status_code, response_started
            if message["type"] == "http.response.start":
                response_started = True
                status_code = message["status"]
                headers = MutableHeaders(scope=message)
                # Replace (not append): an inner error handler may already
                # have stamped the correlation id on its response.
                headers["X-Request-ID"] = request_id
                existing = {key.lower() for key in headers.keys()}
                for name, value in SECURITY_HEADERS:
                    if name not in existing:
                        headers[name] = value
            await send(message)

        try:
            await self.app(scope, receive, send_with_headers)
        except Exception:
            logger.exception(
                "Unhandled error on %s %s [request_id=%s]", method, path, request_id
            )
            if response_started:
                # Nothing sane left to send; let the server kill the stream.
                raise
            response = JSONResponse(
                status_code=500,
                content={
                    "detail": "Internal server error. Please try again later.",
                    "request_id": request_id,
                },
                headers={
                    "X-Request-ID": request_id,
                    **{k.title(): v for k, v in SECURITY_HEADERS},
                },
            )
            await response(scope, receive, send)
            status_code = 500
        finally:
            duration_ms = (time.perf_counter() - started_at) * 1000
            if status_code:
                client = scope.get("client")
                access_logger.info(
                    '%s "%s %s" %d %.1fms',
                    client[0] if client else "-",
                    method,
                    path,
                    status_code,
                    duration_ms,
                )
            request_id_var.reset(token)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Fixed-window rate limiting for sensitive route prefixes."""

    def __init__(
        self,
        app,
        protected_prefixes: tuple[str, ...] = ("/api/v1/auth",),
        max_requests: int = 10,
        window_seconds: int = 60,
    ):
        super().__init__(app)
        self.protected_prefixes = protected_prefixes
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def _client_ip(self, request: Request) -> str:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    def _is_protected(self, path: str) -> bool:
        return any(path.startswith(p) for p in self.protected_prefixes)

    def _prune(self, hits: deque[float], now: float) -> None:
        cutoff = now - self.window_seconds
        while hits and hits[0] <= cutoff:
            hits.popleft()

    async def dispatch(self, request: Request, call_next) -> Response:
        if not self._is_protected(request.url.path):
            return await call_next(request)

        key = self._client_ip(request)
        now = time.monotonic()
        hits = self._hits[key]
        self._prune(hits, now)

        if len(hits) >= self.max_requests:
            retry_after = max(1, int(self.window_seconds - (now - hits[0])))
            return JSONResponse(
                status_code=429,
                content={"detail": "Too many requests. Please slow down."},
                headers={
                    "Retry-After": str(retry_after),
                    "X-RateLimit-Limit": str(self.max_requests),
                    "X-RateLimit-Remaining": "0",
                },
            )

        hits.append(now)
        response = await call_next(request)
        response.headers.setdefault("X-RateLimit-Limit", str(self.max_requests))
        response.headers.setdefault(
            "X-RateLimit-Remaining",
            str(max(0, self.max_requests - len(hits))),
        )
        return response


def reset_rate_limiter(limiter: RateLimitMiddleware) -> None:
    """Test/diagnostic helper: clear all recorded hit windows."""
    limiter._hits.clear()
