# DataPilot API Documentation

## Base URL

- **Development**: http://localhost:8000
- Interactive OpenAPI docs: http://localhost:8000/docs

## Authentication

All endpoints under `/api/v1` (except `auth/*`) require a Bearer token:

```
Authorization: Bearer {access_token}
```

Tokens are JWTs (HS256) with a 30-minute expiry. Expired/invalid tokens
receive `401`; the frontend interceptor clears the session and redirects.

## Error Format

Errors are JSON with a human-readable `detail`. Unhandled server errors are
logged server-side and return a correlation id — include it in bug reports:

```json
{
  "detail": "Internal server error. Please try again later.",
  "request_id": "a1b2c3d4e5f6"
}
```

Validation failures (FastAPI/Pydantic) return `422` with per-field details.

---

## Health

| Method | Path | Description |
|---|---|---|
| GET | `/health` | Service status + version |
| GET | `/health/db` | Database connectivity |

---

## Auth

### POST /api/v1/auth/register → **201**

```json
{ "email": "user@example.com", "password": "SecurePassword123!", "full_name": "John Doe" }
```

```json
{ "access_token": "eyJ...", "token_type": "bearer" }
```

- Emails are case-insensitive (stored lowercase)
- Password policy: **8–72 bytes** (bcrypt limit enforced up-front)
- `400` duplicate email · `422` invalid email/password

### POST /api/v1/auth/login → **200**

```json
{ "email": "user@example.com", "password": "SecurePassword123!" }
```

- `401 Invalid email or password` for both unknown users and bad passwords

### POST /api/v1/auth/logout → **200**

Client-side token removal; returns `{ "status": "logged_out" }`.

---

## Datasets

### POST /api/v1/datasets/upload → **201** *(multipart/form-data)*

| Field | Type | Notes |
|---|---|---|
| `name` | string | Display name |
| `description` | string? | Optional |
| `file` | file | `.csv`, `.xlsx`, or `.parquet` (≤500 MB default) |

Upload is profiled on ingest (row/column counts, nulls, uniques, samples).
`400` for unsupported types, empty files, or unparseable content.

### GET /api/v1/datasets/?limit=&offset= → **200**

Paginated (default `limit=100`, max 200), newest first.

```json
{ "datasets": [ { "id": "...", "name": "Sales", "row_count": 1200, ... } ] }
```

### GET /api/v1/datasets/{id} → **200** · DELETE → **204**

Deleting removes the dataset, its stored file, and its profile.
Foreign or malformed IDs → `404`.

### GET /api/v1/datasets/{id}/profile → **200**

Returns the full profiling document captured at upload time.

---

## Analyses

### POST /api/v1/analyses/ → **201**

Runs the full Plan → Execute → Respond → Validate pipeline.

```json
{
  "dataset_id": "…",
  "question": "What were total sales by region?",
  "conversation_id": "… (optional, primes planner with thread history)"
}
```

Response includes generated SQL, results table, suggested chart, executive
summary, findings, recommendations, plan summary, validation verdict
(status + confidence + concerns), and the step log.

LLM outages degrade to deterministic fallbacks instead of failing; only true
execution errors return `400`.

### GET /api/v1/analyses/?dataset_id=&limit=&offset= → **200**

Paginated (default 50, max 200), newest first. List responses are **slim**:
result rows trimmed to a 5-row preview (`rows_truncated: true`) and chart
specs omitted. Fetch an individual analysis for the full payload.

### GET /api/v1/analyses/{id} → **200**

Full results, charts, plan, validation, and step log.

---

## Conversations

Dataset-scoped chat threads with persisted turns.

| Method | Path | Notes |
|---|---|---|
| POST | `/api/v1/conversations/` | `{dataset_id, title?}` → **201** |
| GET | `/api/v1/conversations/?dataset_id=` | List threads (soft-deleted excluded) |
| GET | `/api/v1/conversations/{id}` | Thread + messages |
| POST | `/api/v1/conversations/{id}/messages` | `{role, content}` append |
| POST | `/api/v1/conversations/{id}/ask` | `{question}` → runs pipeline with history, persists both turns → **201 AnalysisResponse** |
| DELETE | `/api/v1/conversations/{id}` | Soft delete → **204** |

---

## Reports

Business documents rendered from completed analyses.

### POST /api/v1/reports/ → **201**

```json
{ "analysis_id": "…", "title": "Q2 Sales Review", "description": "optional" }
```

Generates and stores HTML + PDF at creation time. The report contains:
Executive Summary, Key Findings, Recommended Follow-ups, Validation verdict
(with confidence %), Methodology (SQL), Results table (first 100 rows).

### GET /api/v1/reports/?limit=&offset= → **200**

Newest first; list items carry a ≤200-char HTML preview only.

| Method | Path | Returns |
|---|---|---|
| GET | `/api/v1/reports/{id}` | Full report incl. HTML |
| GET | `/api/v1/reports/{id}/html` | `{html, title}` |
| GET | `/api/v1/reports/{id}/pdf` | `application/pdf` attachment (lazily regenerated if missing; `501` when PDF generation unavailable) |
| DELETE | `/api/v1/reports/{id}` | **204** |

---

## Status Codes

| Code | Meaning |
|------|---------|
| 200 | OK |
| 201 | Created |
| 204 | Deleted (no body) |
| 400 | Bad request (duplicate email, bad upload, analysis failure) |
| 401 | Missing/expired/invalid token |
| 404 | Not found **or not owned** (ownership is never disclosed) |
| 422 | Validation error (bad payload, invalid pagination bounds) |
| 500 | Unhandled server error (correlation id returned) |
| 501 | Optional capability unavailable (e.g., PDF generation without reportlab) |
