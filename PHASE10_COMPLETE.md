# Phase 10: Deployment — Implementation Complete ✅

**Phase goal (Week 12):** Production Docker setup, environment configuration,
monitoring and logging, CI/CD pipeline, security hardening.

Phase 10 turns the dev-only deployment story into a real production setup:
hardened multi-stage images, a one-shot migration runner, structured JSON
logging with per-request correlation IDs, honest health probes, baseline
security hardening, and a GitHub Actions pipeline that runs the full test
suite and builds both images on every push.

---

## Executive Summary

✅ **Production Docker setup**:
- `docker/Dockerfile.backend` rebuilt as multi-stage: wheels compiled in a builder stage (gcc + libpq-dev), runtime image carries only libpq5 + curl; runs non-root behind **gunicorn with uvicorn workers** (`GUNICORN_WORKERS`, 300s timeout for long LLM calls); built-in `HEALTHCHECK`
- `docker/Dockerfile.frontend` fixed — the old one swallowed build failures (`npm run build 2>/dev/null || echo "Build warning"`) and shipped a broken image. Now: deps → builder → runner stages, standalone Next.js output (`output: 'standalone'`), `NEXT_PUBLIC_*` passed as **build args**, non-root user, healthcheck against a new `/health` route
- `docker-compose.prod.yml` (new): baked images with **no source bind mounts**, no `--reload`/`npm run dev`, databases **not exposed to the host**, uploads moved to a named volume, restart policies + json-file log rotation everywhere, and migrations as a **one-shot service** (`migrate`) that gates the backend via `service_completed_successfully`
- Dev `docker-compose.yml` unchanged for local development

✅ **Environment configuration**:
- `.env.example` refreshed to match reality: CORS_ORIGINS, rate-limit knobs, `LOG_JSON`, port overrides, production-critical markers, guidance comments (JWT secret generation, build-time frontend vars)
- Existing `ENVIRONMENT != development` placeholder-JWT-secret guard verified accurate against `.env.example`

✅ **Monitoring & logging**:
- `app/core/logging_config.py`: console format in development, **single-line JSON** (python-json-logger) in any other environment; every record carries the active `request_id`; uvicorn handlers unified, its access log silenced in favor of our own
- `app/core/middleware.py::ObservabilityMiddleware` — one pure-ASGI middleware providing: correlation id per request (+ `X-Request-ID` response header), security headers on **every** response including errors, an access-log line (`ip "METHOD /path" status duration_ms`), and clean JSON 500s with matching `request_id`
  - *Why pure ASGI:* Starlette's `ServerErrorMiddleware` sits outside custom middleware, so error responses bypassed `BaseHTTPMiddleware` stacks entirely (headerless 500s, body/header id mismatch). Pure ASGI observes the raw send channel and unwinds exceptions without task-group wrapping
- Health endpoints made real: `/health/live` (no dependencies — orchestrators never restart healthy-but-busy pods), `/health/ready` (DB round-trip, 503 when down), `/health/db` no longer a stub lying `"ok"`

✅ **Security hardening**:
- Security headers on all responses: `X-Content-Type-Options: nosniff`, `X-Frame-Options: SAMEORIGIN` (the reports UI renders server HTML in a same-origin iframe), `Referrer-Policy`, `Permissions-Policy`
- Auth rate limiting (`RateLimitMiddleware`): fixed-window per client IP (X-Forwarded-For aware) on `/api/v1/auth/*`, 429 + `Retry-After` + `X-RateLimit-*` headers, configurable via settings; documented single-instance caveat (Redis-backed when scaling out)
- Uploads volume + writable-by-app-user handling in the runtime image; container runs as uid 1000

✅ **CI/CD pipeline** (`.github/workflows/ci.yml`):
- `backend-tests` — pip cache, full pytest suite on SQLite (no services needed)
- `frontend-build` — `npm ci` → `tsc --noEmit` → `next build`
- `docker-images` — builds both images via buildx on pushes to main (after tests pass; push-to-registry left as a deploy step)
- Concurrency group cancels superseded runs

---

## Files Added or Modified

```
backend/
├── app/
│   ├── core/logging_config.py                   (NEW: JSON/console logging,
│   │                                            request_id ContextVar+filter)
│   ├── core/middleware.py                       (NEW: ObservabilityMiddleware,
│   │                                            RateLimitMiddleware)
│   ├── core/config.py                           (LOG_JSON, rate-limit settings)
│   ├── core/errors.py                           (handler reuses request_id var)
│   ├── main.py                                  (setup_logging + middleware stack)
│   ├── api/v1/health.py                         (real DB check, live/ready probes)
│   └── requirements.txt                         (+ gunicorn==21.2.0)
└── tests/
    └── test_phase10_security_ops.py             (NEW — 14 cases)

frontend/
├── next.config.js                               (output: 'standalone')
├── app/health/route.ts                          (NEW: liveness route)
└── public/robots.txt                            (NEW: makes public/ exist)

docker/
├── Dockerfile.backend                           (rewritten: multi-stage prod)
└── Dockerfile.frontend                          (rewritten: standalone, non-root)

docker-compose.prod.yml                          (NEW: production deployment)
.github/workflows/ci.yml                         (NEW: CI pipeline)
.env.example                                     (refreshed)
README.md                                        (Docker/prod docs, counts, stack)
PHASE10_COMPLETE.md                              (this file)
```

---

## Verification

```
Backend : python -m pytest tests/ -q          → 159 passed (145 → +14)
Frontend: npx tsc --noEmit                    → clean
          npm run build                      → success (standalone output confirmed:
                                               .next/standalone/server.js present)
Compose : all three YAML files parse          → OK
Docker  : no daemon on the dev machine        → image builds validated by the
                                                docker-images CI job instead
```

New test cases cover: security headers on success **and** 500 responses;
unique `X-Request-ID`s; error-body id == header id; contextvar reset after each
request; 429 after burst with `Retry-After`/remaining headers; unprotected
paths unlimited; per-IP isolation via `X-Forwarded-For`; limiter reset helper;
liveness without DB; readiness against a live session; honest 503/error
reporting when the DB is broken; request-id log filter.

---

## Known Limitations (documented, deliberate)

- Rate limiting is in-memory per process — correct for single-instance
  deploys; swap for Redis-backed limiter when running replicas.
- No TLS termination inside compose — put a reverse proxy (Caddy/nginx/Traefik)
  in front of the published ports for real-world exposure.
- Image push/registry deploy is intentionally out of CI scope (needs secrets);
  the workflow proves the images build.
