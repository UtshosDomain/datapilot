"""Conversation + Message ORM models (Phase 7).

A ``Conversation`` ties an ongoing analytical session to a single dataset for
one user. ``Message`` rows store the back-and-forth turns (user/assistant) so
the planner can be primed with the most recent turns and the chat UI can
replay the full transcript.

Design notes:
- Conversation owns a ``dataset_id`` so all turns in the thread are scoped to
  the same dataset; the planner therefore doesn't have to disambiguate
  between datasets when reading history.
- ``messages`` are append-only and never edited in place; the
  ``ConversationService`` never exposes an update-by-id entry point.
- Soft delete on conversations (``deleted_at``) keeps the message graph
  intact for audit; ``get_conversation`` filters out soft-deleted rows.
"""
from __future__ import annotations

import uuid
from datetime import datetime

from sqlalchemy import (
    Column,
    DateTime,
    ForeignKey,
    Index,
    String,
    Text,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.database import Base


class Conversation(Base):
    __tablename__ = "conversations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    dataset_id = Column(
        UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False
    )
    title = Column(String(255), nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.utcnow)
    deleted_at = Column(DateTime, nullable=True)

    messages = relationship(
        "Message",
        back_populates="conversation",
        cascade="all, delete-orphan",
        order_by="Message.created_at",
    )


class Message(Base):
    __tablename__ = "messages"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    conversation_id = Column(
        UUID(as_uuid=True),
        ForeignKey("conversations.id", ondelete="CASCADE"),
        nullable=False,
    )
    role = Column(String(32), nullable=False)  # 'user' | 'assistant'
    content = Column(Text, nullable=False)
    analysis_id = Column(
        UUID(as_uuid=True), ForeignKey("analyses.id"), nullable=True
    )
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    conversation = relationship("Conversation", back_populates="messages")


# Indexes - declared here so ``Base.metadata.create_all`` (used in dev/test)
# and the alembic migration agree on the schema.
Index("ix_conversations_user_id", Conversation.__table__.c.user_id)
Index("ix_conversations_dataset_id", Conversation.__table__.c.dataset_id)
Index("ix_messages_conversation_id", Message.__table__.c.conversation_id)
