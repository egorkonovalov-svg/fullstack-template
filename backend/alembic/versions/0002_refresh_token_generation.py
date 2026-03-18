"""add generation column to refresh_tokens

Revision ID: 0002
Revises: 0001
Create Date: 2026-03-18 00:00:00.000000
"""
import sqlalchemy as sa
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "refresh_tokens",
        sa.Column("generation", sa.Integer(), nullable=False, server_default="0"),
    )


def downgrade() -> None:
    op.drop_column("refresh_tokens", "generation")
