"""Add Phase 6 planning and validation columns to analyses

Revision ID: 004_phase6_planning_validation
Revises: 003_add_reports
Create Date: 2026-08-16 00:00:00.000000
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql


revision = "004_phase6_planning_validation"
down_revision = "003_add_reports"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "analyses",
        sa.Column("plan_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "analyses",
        sa.Column("validation_status", sa.String(length=32), nullable=True),
    )
    op.add_column(
        "analyses",
        sa.Column("validation_json", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "analyses",
        sa.Column("summary_text", sa.Text(), nullable=True),
    )
    op.add_column(
        "analyses",
        sa.Column("findings", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )
    op.add_column(
        "analyses",
        sa.Column("recommendations", postgresql.JSONB(astext_type=sa.Text()), nullable=True),
    )


def downgrade() -> None:
    op.drop_column("analyses", "recommendations")
    op.drop_column("analyses", "findings")
    op.drop_column("analyses", "summary_text")
    op.drop_column("analyses", "validation_json")
    op.drop_column("analyses", "validation_status")
    op.drop_column("analyses", "plan_json")
