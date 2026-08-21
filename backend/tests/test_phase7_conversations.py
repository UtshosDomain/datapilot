"""Phase 7 tests: conversations, messages, and history-aware analysis.

Two layers are covered:

1. **Service layer** — runs against the SQLite ``db`` fixture from
   conftest (no HTTP, no LLM).
2. **API layer** — builds a *standalone* FastAPI app containing only the
   conversations router with ``get_db`` / ``get_current_user`` overridden.
   This deliberately avoids importing ``app.main`` (which runs
   ``Base.metadata.create_all`` against live Postgres at import time) so
   the suite runs with docker-compose down.

The ``/ask`` endpoint's pipeline is monkeypatched; the pipeline itself is
Phase 6 territory and is covered by ``test_phase6_planning_validation.py``.

Run with: ``pytest tests/test_phase7_conversations.py -v``
"""
from __future__ import annotations

import uuid

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.api.dependencies import get_current_user
from app.database.database import Base, get_db
from app.models.conversation import Conversation, Message
from app.models.dataset import Dataset
from app.models.user import User
from app.services.conversation_service import (
    DEFAULT_HISTORY_WINDOW,
    HISTORY_CONTENT_CHAR_CAP,
    ConversationService,
)

USER_A = str(uuid.uuid4())
USER_B = str(uuid.uuid4())
# Unique-per-run emails: the session-scoped SQLite file (test.db) persists
# between pytest invocations and ``users.email`` is UNIQUE.
_RUN_TAG = uuid.uuid4().hex[:8]


# ---------------------------------------------------------------------------
# Shared fixtures (service + API layers)
# ---------------------------------------------------------------------------


@pytest.fixture
def users(db):
    """Get-or-create two fixed users (idempotent across tests and runs,
    since the SQLite file and ``users.email`` UNIQUE constraint persist)."""

    def get_or_create(uid: uuid.UUID, email: str) -> User:
        row = db.query(User).filter(User.id == uid).first()
        if row is None:
            row = User(id=uid, email=email, password_hash="x")
            db.add(row)
            db.commit()
        return row

    user_a = get_or_create(uuid.UUID(USER_A), f"a-{_RUN_TAG}@example.test")
    user_b = get_or_create(uuid.UUID(USER_B), f"b-{_RUN_TAG}@example.test")
    return user_a, user_b


@pytest.fixture
def dataset(db, users):
    ds = Dataset(
        user_id=users[0].id,
        name="Sales",
        file_name="sales.csv",
        file_format="csv",
        row_count=10,
        column_count=3,
    )
    db.add(ds)
    db.commit()
    db.refresh(ds)
    return ds


# ---------------------------------------------------------------------------
# Service layer: conversations
# ---------------------------------------------------------------------------


class TestCreateConversation:
    def test_creates_thread(self, db, users, dataset):
        conv = ConversationService.create_conversation(
            db, USER_A, str(dataset.id), title="Q2 review"
        )
        assert conv.id is not None
        assert str(conv.user_id) == USER_A
        assert str(conv.dataset_id) == str(dataset.id)
        assert conv.title == "Q2 review"
        assert conv.deleted_at is None

    def test_title_defaults_to_none(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        assert conv.title is None

    def test_unknown_dataset_raises(self, db, users):
        with pytest.raises(ValueError):
            ConversationService.create_conversation(db, USER_A, str(uuid.uuid4()))

    def test_foreign_dataset_raises(self, db, users, dataset):
        # USER_B does not own the dataset.
        with pytest.raises(ValueError):
            ConversationService.create_conversation(db, USER_B, str(dataset.id))


class TestConversationQueries:
    def test_soft_delete_hides_conversation(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        ConversationService.soft_delete_conversation(db, conv)
        assert ConversationService.get_conversation(db, str(conv.id)) is None

    def test_get_returns_active_conversation(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        fetched = ConversationService.get_conversation(db, str(conv.id))
        assert fetched is not None and fetched.id == conv.id

    def test_list_orders_by_recent_activity(self, db, users, dataset):
        older = ConversationService.create_conversation(
            db, USER_A, str(dataset.id), title="older"
        )
        newer = ConversationService.create_conversation(
            db, USER_A, str(dataset.id), title="newer"
        )
        # Activity on ``older`` should float it to the top of the list.
        ConversationService.add_message(db, older, role="user", content="hello")

        rows = ConversationService.list_conversations_for_user(db, USER_A)
        # Scope to this test's threads: the shared SQLite file accumulates
        # rows from earlier tests/runs for the same user.
        order = [r.id for r in rows if r.id in {older.id, newer.id}]
        assert order == [older.id, newer.id]

    def test_list_for_dataset_filters_other_datasets(self, db, users, dataset):
        other_ds = Dataset(
            user_id=users[0].id,
            name="Other",
            file_name="other.csv",
            file_format="csv",
        )
        db.add(other_ds)
        db.commit()

        in_scope = ConversationService.create_conversation(
            db, USER_A, str(dataset.id)
        )
        out_of_scope = ConversationService.create_conversation(
            db, USER_A, str(other_ds.id)
        )

        rows = ConversationService.list_conversations_for_dataset(
            db, USER_A, str(dataset.id)
        )
        ids = {r.id for r in rows}
        assert in_scope.id in ids
        assert out_of_scope.id not in ids

    def test_soft_deleted_excluded_from_lists(self, db, users, dataset):
        keep = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        drop = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        ConversationService.soft_delete_conversation(db, drop)

        rows = ConversationService.list_conversations_for_user(db, USER_A)
        ids = {r.id for r in rows}
        assert keep.id in ids
        assert drop.id not in ids


# ---------------------------------------------------------------------------
# Service layer: messages
# ---------------------------------------------------------------------------


class TestAddMessage:
    def test_appends_user_and_assistant_turns(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        user_msg = ConversationService.add_message(
            db, conv, role="user", content="hi"
        )
        bot_msg = ConversationService.add_message(
            db, conv, role="assistant", content="hello"
        )
        assert user_msg.role == "user"
        assert bot_msg.role == "assistant"

    def test_invalid_role_raises(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        with pytest.raises(ValueError):
            ConversationService.add_message(db, conv, role="system", content="x")

    def test_empty_content_raises(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        with pytest.raises(ValueError):
            ConversationService.add_message(db, conv, role="user", content="")

    def test_links_analysis(self, db, users, dataset):
        from app.models.analysis import Analysis

        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        analysis = Analysis(
            user_id=users[0].id,
            dataset_id=dataset.id,
            question="q?",
            status="completed",
        )
        db.add(analysis)
        db.commit()
        db.refresh(analysis)

        msg = ConversationService.add_message(
            db, conv, role="assistant", content="answer", analysis=analysis
        )
        assert msg.analysis_id == analysis.id

    def test_bumps_conversation_updated_at(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        before = conv.updated_at or conv.created_at
        ConversationService.add_message(db, conv, role="user", content="ping")
        after = ConversationService.get_conversation(db, str(conv.id)).updated_at
        assert after is not None
        assert after >= before


class TestGetMessages:
    def test_returns_chronological_order(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        for i, (role, text) in enumerate(
            [("user", "first"), ("assistant", "second"), ("user", "third")]
        ):
            msg = ConversationService.add_message(db, conv, role=role, content=text)
            # Guarantee distinct created_at timestamps for ordering.
            db.query(Message).filter(Message.id == msg.id).update(
                {"created_at": msg.created_at.replace(microsecond=i * 1000)}
            )
            db.commit()

        rows = ConversationService.get_messages(db, conv)
        assert [m.content for m in rows] == ["first", "second", "third"]


# ---------------------------------------------------------------------------
# Service layer: history payload for the planner
# ---------------------------------------------------------------------------


class TestGetHistoryForAnalysis:
    def _seed(self, db, conv, texts_roles):
        last = None
        for i, (role, text) in enumerate(texts_roles):
            last = ConversationService.add_message(db, conv, role=role, content=text)
            db.query(Message).filter(Message.id == last.id).update(
                {"created_at": last.created_at.replace(microsecond=i * 1000)}
            )
            db.commit()
        return last

    def test_empty_conversation(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        assert ConversationService.get_history_for_analysis(db, conv) == []

    def test_window_zero_disables_history(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        self._seed(db, conv, [("user", "q1")])
        assert ConversationService.get_history_for_analysis(db, conv, window=0) == []

    def test_returns_most_recent_window_chronological(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        turns = [
            ("user", f"question {i}") if i % 2 == 0 else ("assistant", f"answer {i}")
            for i in range(8)
        ]
        self._seed(db, conv, turns)

        history = ConversationService.get_history_for_analysis(
            db, conv, window=DEFAULT_HISTORY_WINDOW
        )
        assert len(history) == DEFAULT_HISTORY_WINDOW
        # Oldest of the kept turns first, newest turn last.
        assert history[0]["content"] == "answer 3"
        assert history[-1]["content"] == "answer 7"
        assert all(set(t) == {"role", "content"} for t in history)

    def test_long_content_is_capped(self, db, users, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        self._seed(db, conv, [("user", "x" * (HISTORY_CONTENT_CHAR_CAP * 3))])

        history = ConversationService.get_history_for_analysis(db, conv)
        assert len(history[0]["content"]) <= HISTORY_CONTENT_CHAR_CAP
        assert history[0]["content"].endswith("…")


# ---------------------------------------------------------------------------
# API layer (standalone app — no app.main / live Postgres required)
# ---------------------------------------------------------------------------


@pytest.fixture
def api_app(db):
    from app.api.v1.conversations import router as conversations_router

    application = FastAPI()
    application.include_router(conversations_router, prefix="/api/v1")

    def override_db():
        yield db

    application.dependency_overrides[get_db] = override_db
    application.dependency_overrides[get_current_user] = lambda: USER_A
    return application


@pytest.fixture
def client(api_app):
    return TestClient(api_app)


class TestConversationAPI:
    def test_create_returns_201(self, client, dataset):
        resp = client.post(
            "/api/v1/conversations/",
            json={"dataset_id": str(dataset.id), "title": "Chat"},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["title"] == "Chat"
        assert body["dataset_id"] == str(dataset.id)
        assert "messages" not in body  # plain conversation response has no transcript

    def test_create_with_unknown_dataset_404(self, client):
        resp = client.post(
            "/api/v1/conversations/",
            json={"dataset_id": str(uuid.uuid4())},
        )
        assert resp.status_code == 404

    def test_get_includes_messages(self, client, db, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        ConversationService.add_message(db, conv, role="user", content="hello")

        resp = client.get(f"/api/v1/conversations/{conv.id}")
        assert resp.status_code == 200
        body = resp.json()
        assert [m["role"] for m in body["messages"]] == ["user"]
        assert body["messages"][0]["content"] == "hello"

    def test_get_unknown_conversation_404(self, client):
        resp = client.get(f"/api/v1/conversations/{uuid.uuid4()}")
        assert resp.status_code == 404

    def test_other_user_gets_404(self, api_app, db, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))

        api_app.dependency_overrides[get_current_user] = lambda: USER_B
        client = TestClient(api_app)
        resp = client.get(f"/api/v1/conversations/{conv.id}")
        assert resp.status_code == 404

    def test_add_message_roundtrip(self, client, db, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        resp = client.post(
            f"/api/v1/conversations/{conv.id}/messages",
            json={"content": "free-form turn"},
        )
        assert resp.status_code == 200
        roles = [m["role"] for m in resp.json()["messages"]]
        assert roles == ["user"]

    def test_delete_then_get_404(self, client, db, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        delete_resp = client.delete(f"/api/v1/conversations/{conv.id}")
        assert delete_resp.status_code == 204
        assert client.get(f"/api/v1/conversations/{conv.id}").status_code == 404

    def test_list_supports_dataset_filter(self, client, db, users):
        ds1 = Dataset(user_id=users[0].id, name="A", file_name="a.csv", file_format="csv")
        ds2 = Dataset(user_id=users[0].id, name="B", file_name="b.csv", file_format="csv")
        db.add_all([ds1, ds2])
        db.commit()
        c1 = ConversationService.create_conversation(db, USER_A, str(ds1.id))
        ConversationService.create_conversation(db, USER_A, str(ds2.id))

        resp = client.get("/api/v1/conversations", params={"dataset_id": str(ds1.id)})
        assert resp.status_code == 200
        ids = {c["id"] for c in resp.json()["conversations"]}
        assert ids == {str(c1.id)}


class TestAskEndpoint:
    def test_ask_persists_both_turns_and_primes_history(
        self, client, db, dataset, monkeypatch
    ):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        ConversationService.add_message(db, conv, role="user", content="earlier q")
        ConversationService.add_message(db, conv, role="assistant", content="earlier a")

        captured = {}

        def fake_pipeline(session, analysis, history=None):
            captured["history"] = history
            analysis.status = "completed"
            analysis.summary_text = "Total revenue is 150."
            analysis.findings = ["Revenue concentrated in Widget A"]
            session.add(analysis)
            session.commit()
            session.refresh(analysis)
            return analysis

        monkeypatch.setattr(
            "app.services.analysis_service.AnalysisService.run_analysis_pipeline",
            staticmethod(fake_pipeline),
        )

        resp = client.post(
            f"/api/v1/conversations/{conv.id}/ask",
            json={"question": "What is total revenue?"},
        )
        assert resp.status_code == 201
        body = resp.json()
        assert body["summary_text"] == "Total revenue is 150."

        # The planner received exactly the pre-existing turns (not the one
        # appended by this request).
        assert captured["history"] == [
            {"role": "user", "content": "earlier q"},
            {"role": "assistant", "content": "earlier a"},
        ]

        # Both turns persisted; assistant turn links back to the analysis.
        messages = ConversationService.get_messages(db, conv)
        assert [(m.role, m.content) for m in messages] == [
            ("user", "earlier q"),
            ("assistant", "earlier a"),
            ("user", "What is total revenue?"),
            ("assistant", "Total revenue is 150.\n\n- Revenue concentrated in Widget A"),
        ]
        assert messages[-1].analysis_id is not None

    def test_ask_on_foreign_conversation_404(self, api_app, db, dataset):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))
        api_app.dependency_overrides[get_current_user] = lambda: USER_B
        client = TestClient(api_app)
        resp = client.post(
            f"/api/v1/conversations/{conv.id}/ask",
            json={"question": "sneaky"},
        )
        assert resp.status_code == 404

    def test_ask_pipeline_failure_marks_failed_and_400(
        self, client, db, dataset, monkeypatch
    ):
        conv = ConversationService.create_conversation(db, USER_A, str(dataset.id))

        def boom(session, analysis, history=None):
            raise RuntimeError("duckdb exploded")

        monkeypatch.setattr(
            "app.services.analysis_service.AnalysisService.run_analysis_pipeline",
            staticmethod(boom),
        )

        resp = client.post(
            f"/api/v1/conversations/{conv.id}/ask",
            json={"question": "break it"},
        )
        assert resp.status_code == 400

        # The user turn survives even though the pipeline crashed.
        roles = [m.role for m in ConversationService.get_messages(db, conv)]
        assert roles == ["user"]
