"""Analysis ORM models"""
from datetime import datetime
import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, JSON, Text, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.database import Base


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False)
    question = Column(String(1024), nullable=False)
    status = Column(String(50), nullable=False, default="pending")
    sql_query = Column(String(4096), nullable=True)
    result_json = Column(JSON, nullable=True)
    chart_json = Column(JSON, nullable=True)
    # Phase 6 columns: planner output, validation verdict, structured response.
    plan_json = Column(JSON, nullable=True)
    validation_status = Column(String(32), nullable=True)
    validation_json = Column(JSON, nullable=True)
    summary_text = Column(Text, nullable=True)
    findings = Column(JSON, nullable=True)
    recommendations = Column(JSON, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.utcnow)

    dataset = relationship("Dataset")


# Phase 9 performance: every list endpoint filters/sorts on these columns.
Index("ix_analyses_user_id_created_at", Analysis.__table__.c.user_id, Analysis.__table__.c.created_at.desc())
Index("ix_analyses_dataset_id", Analysis.__table__.c.dataset_id)
