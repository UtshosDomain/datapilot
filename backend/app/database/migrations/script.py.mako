# Alembic migration script template
# Revision ID: ${up_revision | comma,n}
# Parent Revision ID: ${down_revision | comma,n}
# Create Date: ${create_date}

from alembic import op
import sqlalchemy as sa


def upgrade() -> None:
    """Upgrade migration"""
    ${upgrades if upgrades else "pass"}


def downgrade() -> None:
    """Downgrade migration"""
    ${downgrades if downgrades else "pass"}
