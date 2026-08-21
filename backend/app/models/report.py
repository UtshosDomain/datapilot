"""Report ORM models"""
from datetime import datetime
import uuid
from sqlalchemy import Column, String, DateTime, ForeignKey, Index, LargeBinary, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.database import Base


class Report(Base):
    __tablename__ = "reports"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    analysis_id = Column(UUID(as_uuid=True), ForeignKey("analyses.id"), nullable=False)
    title = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    html_content = Column(Text, nullable=True)
    pdf_content = Column(LargeBinary, nullable=True)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
    updated_at = Column(DateTime, nullable=True, onupdate=datetime.utcnow)

    analysis = relationship("Analysis")


# Phase 9 performance: report lists filter/sort on these columns.
Index("ix_reports_user_id_created_at", Report.__table__.c.user_id, Report.__table__.c.created_at.desc())
