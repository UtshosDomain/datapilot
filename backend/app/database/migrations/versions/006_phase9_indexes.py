"""Phase 9 performance: add indexes for list/filter hot paths

Revision ID: 006_phase9_indexes
Revises: 005_phase7_conversations
Create Date: 2026-08-21 00:00:00.000000
"""
from alembic import op


revision = "006_phase9_indexes"
down_revision = "005_phase7_conversations"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Composite (user_id, created_at) serves both the user-scoped filter and
    # its ORDER BY (Postgres walks it backwards for DESC). Plain dataset_id
    # index covers per-dataset history queries.
    op.create_index(
        "ix_analyses_user_id_created_at", "analyses", ["user_id", "created_at"]
    )
    op.create_index("ix_analyses_dataset_id", "analyses", ["dataset_id"])

    op.create_index(
        "ix_datasets_user_id_uploaded_at",
        "datasets",
        ["user_id", "uploaded_at"],
    )
    op.create_index(
        "ix_dataset_profiles_dataset_id", "dataset_profiles", ["dataset_id"]
    )

    op.create_index(
        "ix_reports_user_id_created_at",
        "reports",
        ["user_id", "created_at"],
    )


def downgrade() -> None:
    op.drop_index("ix_reports_user_id_created_at", table_name="reports")
    op.drop_index("ix_dataset_profiles_dataset_id", table_name="dataset_profiles")
    op.drop_index("ix_datasets_user_id_uploaded_at", table_name="datasets")
    op.drop_index("ix_analyses_dataset_id", table_name="analyses")
    op.drop_index("ix_analyses_user_id_created_at", table_name="analyses")
