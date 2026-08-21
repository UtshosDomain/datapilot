"""Phase 7 conversation service.

A thin wrapper around the ``Conversation`` / ``Message`` ORM rows. The
service is intentionally simple:

- All ownership checks happen *outside* this layer (the API endpoints verify
  ``conversation.user_id == user_id`` before calling into here).
- Messages are append-only; there is no edit/delete endpoint in this phase.
- ``get_history_for_analysis`` returns the most recent N turns in the
  ``[{\"role\": ..., \"content\": ...}]`` shape the planner LLM prompt
  already understands.
"""
from __future__ import annotations

from datetime import datetime

from sqlalchemy.orm import Session

from app.models.analysis import Analysis
from app.models.conversation import Conversation, Message
from app.models.dataset import Dataset
from app.utils.ids import coerce_uuid as _as_uuid

# How many of the most recent user/assistant turns to feed back into the
# planner. Mirrors the slice already used inside LLMService._plan_prompt.
DEFAULT_HISTORY_WINDOW = 5

# Defensive cap on how much content we copy into the history payload sent
# to the LLM. Each message is truncated to this many characters before the
# planner prompt is built so a runaway paste never blows the context window.
HISTORY_CONTENT_CHAR_CAP = 2000


class ConversationService:
    """Service for conversational analysis sessions."""

    # ------------------------------------------------------------------
    # Conversations
    # ------------------------------------------------------------------

    @staticmethod
    def create_conversation(
        db: Session,
        user_id: str,
        dataset_id: str,
        title: Optional[str] = None,
    ) -> Conversation:
        """Create a new conversation thread.

        Raises ``ValueError`` if the dataset does not exist or does not
        belong to the caller. Ownership is enforced here (not just at the
        API layer) so any caller of the service - including tests - gets
        the same guarantee.
        """
        try:
            user_uuid = _as_uuid(user_id)
            dataset_uuid = _as_uuid(dataset_id)
        except ValueError:
            raise ValueError("Dataset not found")

        dataset = (
            db.query(Dataset).filter(Dataset.id == dataset_uuid).first()
        )
        if not dataset or str(dataset.user_id) != str(user_id):
            raise ValueError("Dataset not found")

        conversation = Conversation(
            user_id=user_uuid,
            dataset_id=dataset_uuid,
            title=title or None,
        )
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        return conversation

    @staticmethod
    def get_conversation(
        db: Session, conversation_id: str
    ) -> Optional[Conversation]:
        """Return a single non-deleted conversation (or None)."""
        try:
            conversation_uuid = _as_uuid(conversation_id)
        except ValueError:
            return None
        return (
            db.query(Conversation)
            .filter(
                Conversation.id == conversation_uuid,
                Conversation.deleted_at.is_(None),
            )
            .first()
        )

    @staticmethod
    def list_conversations_for_user(
        db: Session, user_id: str
    ) -> list[Conversation]:
        """List all non-deleted conversations for a user, newest first."""
        try:
            user_uuid = _as_uuid(user_id)
        except ValueError:
            return []
        return (
            db.query(Conversation)
            .filter(
                Conversation.user_id == user_uuid,
                Conversation.deleted_at.is_(None),
            )
            .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
            .all()
        )

    @staticmethod
    def list_conversations_for_dataset(
        db: Session, user_id: str, dataset_id: str
    ) -> list[Conversation]:
        """List non-deleted conversations for a (user, dataset) pair."""
        try:
            user_uuid = _as_uuid(user_id)
            dataset_uuid = _as_uuid(dataset_id)
        except ValueError:
            return []
        return (
            db.query(Conversation)
            .filter(
                Conversation.user_id == user_uuid,
                Conversation.dataset_id == dataset_uuid,
                Conversation.deleted_at.is_(None),
            )
            .order_by(Conversation.updated_at.desc(), Conversation.created_at.desc())
            .all()
        )

    @staticmethod
    def soft_delete_conversation(
        db: Session, conversation: Conversation
    ) -> Conversation:
        """Mark a conversation as deleted (preserves messages for audit)."""
        conversation.deleted_at = datetime.utcnow()
        conversation.updated_at = conversation.deleted_at
        db.add(conversation)
        db.commit()
        db.refresh(conversation)
        return conversation

    # ------------------------------------------------------------------
    # Messages
    # ------------------------------------------------------------------

    @staticmethod
    def add_message(
        db: Session,
        conversation: Conversation,
        role: str,
        content: str,
        analysis: Optional[Analysis] = None,
    ) -> Message:
        """Append a message to a conversation.

        ``role`` must be one of ``{"user", "assistant"}``; other values
        raise ``ValueError`` so we never persist a malformed row.
        """
        normalized = (role or "").strip().lower()
        if normalized not in {"user", "assistant"}:
            raise ValueError(f"Invalid message role: {role!r}")
        if not content:
            raise ValueError("Message content cannot be empty")

        message = Message(
            conversation_id=conversation.id,
            role=normalized,
            content=content,
            analysis_id=analysis.id if analysis is not None else None,
        )
        db.add(message)
        # Bump ``updated_at`` so list views surface the most-recently-active
        # conversation first.
        conversation.updated_at = datetime.utcnow()
        db.add(conversation)
        db.commit()
        db.refresh(message)
        return message

    @staticmethod
    def get_messages(
        db: Session, conversation: Conversation
    ) -> list[Message]:
        """Return all messages in a conversation, oldest first."""
        return (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.asc(), Message.id.asc())
            .all()
        )

    # ------------------------------------------------------------------
    # History payload for the planner
    # ------------------------------------------------------------------

    @staticmethod
    def get_history_for_analysis(
        db: Session,
        conversation: Conversation,
        window: int = DEFAULT_HISTORY_WINDOW,
    ) -> list[dict]:
        """Return the most recent ``window`` turns as planner-ready dicts.

        Each entry is ``{"role": "user"|"assistant", "content": "..."}`` and
        content is capped at :data:`HISTORY_CONTENT_CHAR_CAP` characters so
        a runaway paste doesn't blow the LLM context window. The newest
        turn is last so the planner reads the conversation chronologically.
        """
        if window <= 0:
            return []

        # Pull the latest ``window`` messages in chronological order. We use
        # an offset-based fetch (latest N) because conversations can grow
        # indefinitely but the planner only cares about the tail.
        rows: Iterable[Message] = (
            db.query(Message)
            .filter(Message.conversation_id == conversation.id)
            .order_by(Message.created_at.desc(), Message.id.desc())
            .limit(window)
            .all()
        )
        rows = list(rows)
        rows.reverse()

        history: list[dict] = []
        for row in rows:
            content = (row.content or "").strip()
            if len(content) > HISTORY_CONTENT_CHAR_CAP:
                content = content[: HISTORY_CONTENT_CHAR_CAP - 1] + "…"
            history.append({"role": row.role, "content": content})
        return history
