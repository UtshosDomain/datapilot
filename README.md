# DataPilot

**Your AI Data Analyst**

A production-grade AI-powered data analytics platform: upload a dataset, ask
questions in natural language, and receive **accurate, validated** analytical
insights — complete with generated SQL, results tables, charts, multi-turn
conversations, and downloadable business reports — without writing SQL or Python.

---

## Feature Overview (Phases 1–10 complete)

| Capability | What you get |
|---|---|
| **Auth** | JWT register/login, bcrypt-hashed passwords, case-insensitive emails |
| **Datasets** | CSV / XLSX / Parquet upload with automatic profiling (nulls, uniques, samples) |
| **Analysis pipeline** | Plan → Execute → Respond → Validate. The LLM decomposes your question into steps, runs SQL over DuckDB, writes an executive summary with findings & recommendations, then validates its own claims with confidence scoring |
| **Graceful degradation** | Every LLM stage has a deterministic fallback — an outage never crashes the product |
| **Visualizations** | Auto-suggested Plotly charts from result shapes |
| **Conversations** | Multi-turn chat per dataset; the planner is primed with recent history |
| **Reports** | One-click business report (exec summary, findings, recommendations, validation verdict, methodology, results) as HTML + cached PDF download |
| **Production ops** | Multi-stage non-root Docker images with healthchecks, one-shot migrations, JSON logging with per-request correlation IDs, security headers, auth rate limiting, liveness/readiness probes, GitHub Actions CI |

Phase completion details live in [`PHASE6_COMPLETE.md`](./PHASE6_COMPLETE.md),
[`PHASE7_COMPLETE.md`](./PHASE7_COMPLETE.md), [`PHASE8_COMPLETE.md`](./PHASE8_COMPLETE.md),
[`PHASE9_COMPLETE.md`](./PHASE9_COMPLETE.md), and [`PHASE10_COMPLETE.md`](./PHASE10_COMPLETE.md).

---

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL *(optional for local dev/testing — tests run on SQLite)*
- Docker & Docker Compose *(optional)*

### Backend

```bash
cd backend
python -m venv ../.venv && source ../.venv/bin/activate  # Windows: ..\.venv\Scripts\activate
pip install -r requirements.txt
cp ../.env.example .env                                   # set DATABASE_URL + API keys

uvicorn app.main:app --reload                             # http://localhost:8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev                                               # http://localhost:3000
```

### Database migrations

```bash
cd backend
python -m alembic upgrade head
```

### Docker

Development (hot reload, source bind mounts):

```bash
docker-compose up -d
docker-compose exec backend python -m alembic upgrade head
```

Production (`docker-compose.prod.yml` — baked images, no bind mounts, one-shot
migration runner, rotated logs, databases not exposed to the host):

```bash
cp .env.example .env        # then set strong secrets + CORS_ORIGINS
docker compose -f docker-compose.prod.yml up -d --build
curl http://localhost:8000/api/v1/health/ready   # {"status":"ready",...}
```

> **Security note:** `ENVIRONMENT != development` refuses to boot with the
> placeholder JWT secret — set a strong `JWT_SECRET_KEY` (e.g.
> `openssl rand -hex 32`) before deploying.

---

## Running Tests

```bash
cd backend
python -m pytest tests/ -q        # 159 tests; SQLite, no services needed
```

The suite covers auth, dataset ingestion/profiling, the analysis orchestrator
(with a scriptable fake LLM), conversations, reports/PDF generation,
cross-cutting hardening (error handling, pagination, payload slimming), and
production ops (security headers, correlation IDs, rate limiting, health probes).
No network access or API keys required.

```bash
cd frontend
npx tsc --noEmit                  # typecheck
npm run build                     # production build check
```

---

## Project Structure

```
datapilot/
├── backend/
│   ├── app/
│   │   ├── api/v1/          # REST routers (auth, datasets, analyses,
│   │   │                    #   conversations, reports, health)
│   │   ├── core/            # config, global error handlers
│   │   ├── database/        # engine, session, Alembic migrations
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── schemas/         # Pydantic request/response contracts
│   │   ├── services/        # business logic (auth, datasets, planner
│   │   │                    #   orchestrator, LLM, visualization,
│   │   │                    #   conversations, reports)
│   │   └── utils/           # shared helpers (UUID coercion)
│   └── tests/               # pytest suites per phase/domain
├── frontend/
│   ├── app/                 # Next.js App Router pages
│   ├── components/          # Plotly chart wrapper, feedback UI
│   ├── hooks/               # auth store (zustand)
│   ├── lib/                 # axios client + auth API
│   └── types/               # shared TypeScript types
├── docker/                  # Dockerfiles
├── docs/                    # API.md, DEVELOPMENT.md
└── docker-compose.yml
```

---

## Architecture: An Analysis Request

```
POST /api/v1/analyses {dataset_id, question, conversation_id?}
        │
        ▼
PlannerOrchestrator.run_full_pipeline
        │
        ├─ 1. PLAN      LLM decomposes question → AnalysisPlan (steps w/ SQL)
        ├─ 2. EXECUTE   DuckDB runs each SQL step against the dataset
        │               (DataFrame cache skips re-parsing on repeat queries)
        ├─ 3. RESPOND   LLM writes summary + findings + recommendations
        └─ 4. VALIDATE  LLM verdict ⊕ deterministic NaN/empty sanity checks
                        → status + confidence score persisted on the row
        │
        ▼
201 AnalysisResponse (sql, results, chart, plan, validation, steps log)
```

Every stage output is persisted (`plan_json`, `validation_json`, …) so the UI
and reports replay results without re-running the LLM.

---

## Documentation

- [API Reference](./docs/API.md) — full endpoint catalog
- [Development Guide](./docs/DEVELOPMENT.md)
- [Interactive OpenAPI docs](http://localhost:8000/docs) — served by FastAPI at runtime
- [Technical Design Document](../TECHNICAL_DESIGN_DOCUMENT.md)

## Tech Stack

- **Frontend**: Next.js 14, TypeScript, Tailwind CSS, Plotly.js
- **Backend**: FastAPI, Python 3.11+, SQLAlchemy 2, Alembic, Gunicorn
- **Data**: DuckDB (in-dataset SQL), Pandas, NumPy
- **LLM**: OpenAI API and/or Claude (Anthropic)
- **Storage**: PostgreSQL (+ Redis in the stack, reserved for queues)
- **Ops**: Docker Compose, GitHub Actions CI

## License

MIT
