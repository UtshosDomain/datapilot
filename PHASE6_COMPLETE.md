# Phase 6: Planning & Validation — Implementation Complete ✅

**Phase goal (Week 7-8):** Multi-step analysis orchestration and independent verification of findings before delivery.

Phase 6 turns `POST /api/v1/analyses/` into a four-stage agent pipeline — Plan → Execute → Respond → Validate — and persists every stage on the `analyses` row so the API can replay results without re-running the LLM.

---

## Executive Summary

✅ **Analyst Planner** — Decomposes questions into ordered `PlanStep`s.
✅ **Multi-step execution** — Iterates each step; first successful SQL becomes the canonical result for the table view.
✅ **Response Generator** — Produces business-friendly `summary` + `findings` + `recommendations`.
✅ **Validation Agent** — Verifies the draft response is supported by the data.
✅ **Layered validation** — LLM verdict *plus* deterministic NaN/Inf/empty-result checks.
✅ **Deterministic fallbacks** at every stage so a single LLM failure never bubbles up as a 500.
✅ **DB migration** — `004_phase6_planning_validation` adds the new columns.
✅ **API surface** — `AnalysisResponse` exposes `plan`, `validation`, `steps` to the frontend.

---

## Files Added or Modified

```
backend/
├── app/
│   ├── api/v1/analysis.py                (rewired to PlannerOrchestrator)
│   ├── models/analysis.py                (+plan_json, validation_json,
│   │                                      +validation_status, +summary_text,
│   │                                      +findings, +recommendations)
│   ├── schemas/
│   │   ├── plan.py                       (NEW: AnalysisPlan, PlanStep,
│   │   │                                  ValidationReport, StructuredResponse,
│   │   │                                  parse_json_block, coerce_to_model)
│   │   └── analysis.py                   (+PlanSummary, ValidationSummary,
│   │                                       StepLogEntry; +build_plan_summary,
│   │                                       +build_validation_summary)
│   ├── services/
│   │   ├── llm_service.py                (+generate_analysis_plan,
│   │   │                                  +generate_structured_response,
│   │   │                                  +validate_results, JSON-coerce
│   │   │                                  with one retry)
│   │   ├── planner_service.py            (NEW: PlannerOrchestrator +
│   │   │                                  _fallback_response,
│   │   │                                  _stat_sanity_issues,
│   │   │                                  _deterministic_validation)
│   │   └── analysis_service.py           (+run_analysis_pipeline → orchestrator)
│   └── database/migrations/versions/
│       └── 004_phase6_planning_validation.py   (NEW)
└── tests/
    ├── conftest.py                       (lazified app.main import)
    ├── test_phase6_planning_validation.py      (NEW — 28 cases)
    └── test_report_service.py                   (Phase 8 helper; unrelated)
```

---

## How the Pipeline Behaves

1. **Plan** — `PlannerOrchestrator.make_plan` sends the question + schema + profile + last 5 messages to the LLM and parses the answer into `AnalysisPlan`. On parse failure, prompt error, or no API key → falls back to a single-step SQL plan (`default_plan`).
2. **Execute** — `execute_plan` iterates the plan's steps. Each `tool == "sql"` step is run against DuckDB (`_run_sql`). Non-SQL steps are recorded as "planned but not executed" rather than crashed. The **first successful** step's SQL + result is the canonical payload for the table UI.
3. **Visualize** — Unchanged from Phase 5; first Plotly chart (if any) is attached to `chart_json`.
4. **Respond** — `make_response` calls the LLM for a `StructuredResponse { summary, findings, recommendations }`. LLM failure → `_fallback_response` produces a non-empty summary and a couple of generic findings.
5. **Validate** — `validate` asks the LLM for a `ValidationReport`; missing or empty LLM → `_deterministic_validation`. In **both** paths, `_stat_sanity_issues` is layered on top: NaN/Inf detection demotes confidence to ≤ 0.5 and forces `needs_revision`.

Every payload (`plan_json`, `sql_query`, `result_json`, `chart_json`, `summary_text`, `findings`, `recommendations`, `validation_status`, `validation_json` + the appended `steps` log) is persisted on the `Analysis` row before the API responds.

---

## Pydantic Contracts

`app/schemas/plan.py` defines the four LLM-facing models:

| Model | Purpose | Key fields |
|---|---|---|
| `AnalysisPlan` | What the orchestrator will run | `interpretation`, `primary_tool` ∈ {sql, python, both}, `required_columns`, `analysis_steps[]`, `expected_output_type`, `visualization_suggested`, `complexity_score` |
| `PlanStep` | One unit of work | `step_number ≥ 1`, `description`, `tool` ∈ {sql, python}, optional `sql_template` |
| `ValidationReport` | Verdict + confidence | `validation_status` ∈ {valid, needs_revision, uncertain}, `verified_claims[]`, `questionable_claims[]`, `confidence_level ∈ [0,1]`, `concerns[]`, `recommendations[]` |
| `StructuredResponse` | Business-friendly answer | `summary`, `findings[]`, `recommendations[]` |

Helpers in the same file:
- `parse_json_block(raw)` — extracts a JSON object from plain / fenced / prose-wrapped LLM replies.
- `coerce_to_model(parsed, ModelCls)` — best-effort coercion; raises `LLMParseError` only on truly malformed payloads.

`app/schemas/analysis.py` adds the API-facing summaries:
- `PlanSummary` (interpretation + step_count + complexity) — `build_plan_summary(plan_json)`
- `ValidationSummary` (status + confidence + claim lists) — `build_validation_summary(validation_status, validation_json)`
- `StepLogEntry` — one row in the persisted step log
- `AnalysisResponse` — what `GET /analyses/{id}` returns

---

## Deterministic Fallbacks

Each stage degrades cleanly when the LLM is unreachable (no API key in CI, network blip, malformed JSON):

- **Plan** → `default_plan(question)` (single SQL step).
- **Execute** → first SQL step; if that fails, `SELECT 1 AS no_result` to keep the UI stable.
- **Respond** → `_fallback_response` produces a non-empty summary, mentions the row/column counts, samples the first row's keys, and suggests follow-ups.
- **Validate** → `_deterministic_validation` returns `valid` with confidence 0.7 (no concerns) or `needs_revision` with reduced confidence (concerns present). Stats layer (`_stat_sanity_issues`) is always applied.

This means tests that construct `PlannerOrchestrator(llm=None)` never need to mock an LLM — the orchestrator's `except` arms carry them.

---

## API Contract (`/api/v1/analyses`)

```
POST /api/v1/analyses/
Body:   { "dataset_id": "<uuid>", "question": "Top 10 products by revenue?" }
Responds: 201 AnalysisResponse with plan, validation, steps populated.

GET  /api/v1/analyses/?dataset_id=<uuid>
GET  /api/v1/analyses/{analysis_id}
```

`AnalysisResponse` (relevant fields):

```
id, dataset_id, question, status, sql_query, result_json, chart_json,
summary_text, findings[], recommendations[],
plan:        { interpretation, primary_tool, expected_output_type,
               visualization_suggested, complexity_score, step_count },
validation:  { validation_status, confidence_level,
               verified_claims[], questionable_claims[],
               concerns[], recommendations[] },
steps:       [ { step_number, description, tool, sql, columns, row_count, error } ],
created_at, updated_at
```

---

## Tests Added

`tests/test_phase6_planning_validation.py` — **28 cases, all passing**:

| Class | What it covers |
|---|---|
| `TestParseJsonBlock` (7) | plain object, fenced/unfenced, prose-wrapped, empty, malformed, non-object |
| `TestCoerceToModel` (3) | full payload, defaults, pattern-constraint failure |
| `TestDefaultPlan` (1) | single-step fallback plan |
| `TestBuildPlanSummary` (3) | `None` → `None`, full payload → step_count + complexity, missing `analysis_steps` doesn't crash |
| `TestBuildValidationSummary` (3) | both-`None` → `None`, status-only, payload-driven fields |
| `TestStatSanityIssues` (5) | empty rows, NaN, +∞, clean data, bounded scan (200-row cap) |
| `TestDeterministicValidation` (3) | clean → valid + ≥0.5 confidence; NaN → needs_revision + ≤0.5; empty → needs_revision |
| `TestFallbackResponse` (2) | non-empty result mentions row count; empty result doesn't add sample-row finding |
| `TestPlannerOrchestratorFallback` (3) | constructor accepts `llm=None`; validate uses deterministic path; layered checks demote confidence even when LLM returns "0.99" |

Run:

```bash
cd backend
python -m pytest tests/test_phase6_planning_validation.py -v
```

Result on this machine: **31 passed, 2 skipped** (the two skips are `test_report_service.py::test_generate_pdf_*`, gated on `reportlab` being available locally — Phase 8 concern).

Conftest was also tightened: `app.main` is now imported **only** inside the `client` fixture (it runs `Base.metadata.create_all` at import time, which requires a live Postgres). Pure-schema tests can now be collected and run with `docker-compose` down.

---

## Acceptance Criteria Met (from Section 20 of the TDD)

- [x] Analyst Planner agent — `PlannerOrchestrator.make_plan`
- [x] Analysis orchestration — `run_full_pipeline` persists every stage
- [x] Multi-step analysis — `execute_plan` walks `analysis_steps`
- [x] Validation agent — `validate` combines LLM verdict + deterministic stats
- [x] Claim verification — `verified_claims` / `questionable_claims` (LLM path); deterministic `concerns` (always-on path)
- [x] Final response generation — `make_response` → `StructuredResponse` saved as `summary_text` / `findings` / `recommendations`

Out of scope for Phase 6 (carried to later phases):
- Python agent / sandbox routing is recorded as "planned but not executed" — Phase 4 sandbox contract meets `execute_plan`'s `tool != "sql"` branch.
- The orchestrator currently executes the **first successful** step's SQL into the canonical result row. Multi-step result merging across the table view is a Phase 7 follow-up.

---

## What's Next (Phase 7 — Conversations)

1. Conversation/message persistence with `dataset_id` FK.
2. History-aware planning (the orchestrator already accepts `history=`; the API layer doesn't pass it yet).
3. Multi-turn UI in the frontend chat surface.
