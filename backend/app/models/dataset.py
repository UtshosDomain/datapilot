"""Dataset ORM models"""
from datetime import datetime
import uuid
from sqlalchemy import Column, String, Integer, DateTime, ForeignKey, JSON, Index
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship

from app.database.database import Base


class Dataset(Base):
    __tablename__ = "datasets"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    name = Column(String(255), nullable=False)
    description = Column(String(1024), nullable=True)
    file_name = Column(String(255), nullable=False)
    file_format = Column(String(50), nullable=False)
    row_count = Column(Integer, nullable=False, default=0)
    column_count = Column(Integer, nullable=False, default=0)
    uploaded_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    # cascade: profiles are 1:1 children owned by the dataset; without
    # "all, delete-orphan" SQLAlchemy tries to SET NULL on dataset_id when
    # the dataset is deleted, violating the NOT NULL constraint.
    profile = relationship(
        "DatasetProfile",
        back_populates="dataset",
        uselist=False,
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class DatasetProfile(Base):
    __tablename__ = "dataset_profiles"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    dataset_id = Column(UUID(as_uuid=True), ForeignKey("datasets.id"), nullable=False, unique=True)
    profile_json = Column(JSON, nullable=False)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

    dataset = relationship("Dataset", back_populates="profile")


# Phase 9 performance: list/profile lookups filter on these columns.
Index("ix_datasets_user_id_uploaded_at", Dataset.__table__.c.user_id, Dataset.__table__.c.uploaded_at.desc())
Index("ix_dataset_profiles_dataset_id", DatasetProfile.__table__.c.dataset_id)
