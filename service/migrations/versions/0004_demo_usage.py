"""add demo_usage: daily counters for the public demo

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-30
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004"
down_revision: Union[str, None] = "0003"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "demo_usage",
        sa.Column("day", sa.Date(), primary_key=True),
        sa.Column("key", sa.String(length=40), primary_key=True),
        sa.Column("count", sa.Integer(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table("demo_usage")
