# Phase 7: Conversations — Implementation Complete ✅

**Phase goal (Week 8-9):** Multi-turn analytical conversations — persistence, history-aware planning, and a multi-turn chat UI.

Phase 7 gives every dataset-scoped analysis thread durable memory: questions and answers are persisted turn-by-turn, the planner is primed with the most recent turns, and the frontend chat surface survives navigation.

---

## Executive Summary

✅ **Conversation + Message models** — `conversations` (user/dataset scoped, soft-delete) and append-only `messages` with optional `analysis_id` back-link.
✅ **ConversationService** — CRUD, ownership-enforcing creation, activity-ordered lists, and `get_history_for_analysis` (windowed, char-capped, planner-ready payload).
✅ **Conversation API** — full REST surface under `/api/v1/conversations` including one-round-trip `POST /{id}/ask`.
✅ **History-aware planning** — `POST /analyses` accepts optional `conversation_id`; both endpoints persist user/assistant turns around the pipeline.
✅ **Multi-turn UI** — rewritten `/datasets/[datasetId]/analyze` page: thread selector, new-chat flow, persisted transcript bubbles, deep links into the analysis detail view.
✅ **DB migration** — `005_phase7_conversations`.
✅ **Cross-backend UUID safety** — shared `coerce_uuid` helper so string IDs from path params / JSON never hit SQLAlchemy's `Uuid` bind processor raw.
✅ **30 new tests** — service layer + standalone-app API layer; full backend suite green (**61 passed, 2 skipped**) and `next build` succeeds.

---

## Files Added or Modified

```
backend/
├── app/
│   ├── api/v1/__init__.py                 (+conversations router — was missing!)
│   ├── api/v1/conversations.py            (create/list/get/messages/ask/delete)
│   ├── api/v1/analysis.py                 (+conversation_id support on POST,
│   │                                       user/assistant turn persistence)
│   ├── database/database.py               (+conversation model import)
│   ├── database/migrations/versions/
│   │   └── 005_phase7_conversations.py    (NEW)
│   ├── models/conversation.py             (NEW: Conversation, Message)
│   ├── schemas/conversation.py            (NEW: requests/responses/mappers)
│   ├── services/conversation_service.py   (NEW: threads, messages, history)
│   ├── services/analysis_service.py       (create_analysis_record coerces IDs)
│   └── utils/ids.py                       (NEW: coerce_uuid helper)
└── tests/test_phase7_conversations.py     (NEW — 30 cases)

frontend/
├── app/datasets/[datasetId]/analyze/page.tsx  (rewritten as multi-turn chat)
├── types/index.ts                          (+Conversation, ConversationMessage…)
├── types/plotly-js-dist-min.d.ts           (NEW — dist bundle type re-export)
├── components/PlotlyChart.tsx              (dist-min import + typed casts)
└── package.json                            (fixed react-plotly.js pin → removed
                                              unused dep; added @types/node,
                                              @types/plotly.js, plotly.js-dist-min)
```

---

## Data Flow: A Multi-Turn Question

1. **Thread resolution** — The chat page reuses the selected conversation or lazily creates one (`title` = first question, truncated) on the first ask. Empty threads are never created.
2. **User turn persisted first** (`add_message(role="user")`) so a pipeline crash still leaves the question visible in the thread.
3. **History priming** — `get_history_for_analysis` returns the last 5 turns (`DEFAULT_HISTORY_WINDOW`), each capped at 2000 chars (`HISTORY_CONTENT_CHAR_CAP`), oldest-last, in the exact `{role, content}` shape `LLMService._plan_prompt` already understood since Phase 6.
4. **Pipeline runs unchanged** — Plan → Execute → Respond → Validate, exactly as Phase 6 built it; history only changes the planner's context.
5. **Assistant turn appended** — `_conversation_assistant_text` renders `summary_text` + findings bullets as one message, linked to the `Analysis` row via `Message.analysis_id`.

Every chat-persistence failure is swallowed by design: conversation bookkeeping must never break an analysis response.

## API Contract (`/api/v1/conversations`)

```
POST   /api/v1/conversations                     {dataset_id, title?}      → 201 Conversation
GET    /api/v1/conversations?dataset_id=...                                → {conversations[]}
GET    /api/v1/conversations/{id}                                          → conversation + messages[]
POST   /api/v1/conversations/{id}/messages       {content}                 → conversation + messages[]
POST   /api/v1/conversations/{id}/ask            {question}                → 201 AnalysisResponse
DELETE /api/v1/conversations/{id}                                          → 204 (soft delete)

POST   /api/v1/analyses                          {dataset_id, question,
                                                  conversation_id?}         → 201 AnalysisResponse
```

Ownership is enforced at the boundary (404 for foreign/unknown resources); soft-deleted threads disappear from all reads but keep their rows for audit.

---

## Frontend Chat Surface

`frontend/app/datasets/[datasetId]/analyze/page.tsx`

- **Bootstrap** loads the dataset plus existing threads; the most recently active thread is selected automatically.
- **Thread selector** (`<select>` + “+ New chat”) switches transcripts; new chats materialize server-side only when the first question is sent.
- **Optimistic send** appends the user bubble + an “Analyzing…” placeholder immediately; the canonical transcript is re-fetched after the ask so IDs and `analysis_id` links are server truth.
- **Assistant bubbles** render summary + findings and link to `/analyses/{id}` for SQL, chart, validation, and step log.
- Failures surface inline (thread banner + failed-turn marker) without wiping the transcript.

---

## Bug Fixes Carried in This Phase

| Issue | Fix |
|---|---|
| Conversations router was never included in `api_router` — every `/api/v1/conversations/*` route would have been 404 | Registered in `app/api/v1/__init__.py` |
| SQLAlchemy 2.0 `Uuid` bind processor raises `'str' object has no attribute 'hex'` when string IDs reach filters/inserts | Shared `app/utils/ids.py::coerce_uuid`; used by `ConversationService` and `AnalysisService.create_analysis_record` |
| `react-plotly.js@2.11.2` doesn't exist on npm → `npm install` failed outright | Removed unused dep; switched PlotlyChart to pre-bundled `plotly.js-dist-min` + type re-export declaration |
| Pre-existing TS errors blocked `tsc --noEmit` (null-narrowing, missing `file_name`, missing `@types/node`) | Fixed; `tsc --noEmit` and `next build` now pass clean |

---

## Tests Added

`tests/test_phase7_conversations.py` — **30 cases, all passing**:

| Class | What it covers |
|---|---|
| `TestCreateConversation` (4) | create, title default, unknown-dataset 404 mapping, foreign-dataset rejection |
| `TestConversationQueries` (5) | get, soft-delete hiding, activity ordering, dataset scoping, deleted excluded from lists |
| `TestAddMessage` (5) | user/assistant roles, invalid role, empty content, analysis link, `updated_at` bump |
| `TestGetMessages` (1) | chronological order |
| `TestGetHistoryForAnalysis` (4) | empty thread, window=0, most-recent-window chronological slice, char cap + ellipsis |
| `TestConversationAPI` (8) | create/get/list/delete round-trips, foreign-user 404s, dataset filter, message round-trip |
| `TestAskEndpoint` (3) | both turns persisted + planner got *pre-existing* history only, foreign-thread 404, pipeline failure → 400 with user turn preserved |

The API tests build a **standalone FastAPI app** containing only the conversations router with `get_db`/`get_current_user` overridden — deliberately avoiding `app.main`, whose import-time `create_all` requires live Postgres. The whole suite therefore runs with docker-compose down.

```bash
cd backend
python -m pytest tests/test_phase7_conversations.py -v   # 30 passed
python -m pytest tests/ -q                               # 61 passed, 2 skipped
```

Frontend:

```bash
cd frontend
npx tsc --noEmit    # clean
npm run build       # ✓ 11 routes compiled
```

---

## Acceptance Criteria Met (from Section 20 of the TDD)

- [x] Conversation storage — `conversations` + `messages` tables, migration 005
- [x] Message history — append-only turns, chronological reads, analysis back-links
- [x] Context management — windowed, char-capped history fed to the planner
- [x] Multi-turn UI — persistent threads with follow-up questions that remember context

Out of scope for Phase 7 (later phases):
- Context **summarization** for very long conversations (TDD §4.3) — current windowing keeps prompts bounded; summarization can slot into `get_history_for_analysis` later.
- WebSocket streaming of progress (TDD §3.5).

---

## What's Next (Phase 8 — Reports)

1. Report structure design from analyses (summary/findings/charts).
2. PDF generation via ReportLab (`report_service.py` helper already scaffolded).
3. Report storage + `/reports` UI.
