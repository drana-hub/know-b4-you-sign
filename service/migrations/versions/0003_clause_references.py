"""add references (citations) column to flagged_clauses

Revision ID: 0003
Revises: 0002
Create Date: 2026-06-28

Phase 2 grounds each flag with citations. We store them as a JSON list of
{key, title, source} objects on the flagged_clauses table. Existing rows get an
empty list as the default.
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0003"
down_revision: Union[str, None] = "0002"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # Column is named "citations" (REFERENCES is a reserved SQL keyword); the
    # Python attribute on the model is `references`.
    op.add_column(
        "flagged_clauses",
        sa.Column(
            "citations",
            sa.JSON(),
            nullable=False,
            # server_default fills the column for any rows that already exist.
            server_default=sa.text("'[]'::json"),
        ),
    )


def downgrade() -> None:
    op.drop_column("flagged_clauses", "citations")
