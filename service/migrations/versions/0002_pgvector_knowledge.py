"""enable pgvector + knowledge base tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-06-28

This migration does two new things for Phase 2 (RAG):
  1. Turns ON the `vector` extension in Postgres (pgvector). This adds the special
     vector data type + similarity operators. `IF NOT EXISTS` makes it safe to run
     even if it's already enabled.
  2. Creates the two knowledge-base tables: `clause_knowledge` (the reference
     entries) and `knowledge_chunks` (their embedded pieces).
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from pgvector.sqlalchemy import Vector

revision: str = "0002"
down_revision: Union[str, None] = "0001"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. Enable pgvector. op.execute runs raw SQL.
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")

    # 2a. The human-written reference entries.
    op.create_table(
        "clause_knowledge",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("key", sa.String(length=64), nullable=False),
        sa.Column("title", sa.Text(), nullable=False),
        sa.Column("applies_to", sa.Text(), nullable=False),
        sa.Column("severity_hint", sa.String(length=16), nullable=False),
        sa.Column("source", sa.Text(), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
    )
    # A UNIQUE index on `key` (no two entries share a key).
    op.create_index("ix_clause_knowledge_key", "clause_knowledge", ["key"], unique=True)

    # 2b. The embedded chunks. The `embedding` column is the pgvector type.
    op.create_table(
        "knowledge_chunks",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("knowledge_id", sa.Uuid(), nullable=False),
        sa.Column("chunking_strategy", sa.String(length=32), nullable=False),
        sa.Column("embedding_model", sa.String(length=32), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column("embedding", Vector(1024), nullable=False),
        sa.ForeignKeyConstraint(
            ["knowledge_id"], ["clause_knowledge.id"], ondelete="CASCADE"
        ),
    )
    # Indexes that make "filter to one strategy + model" fast.
    op.create_index(
        "ix_knowledge_chunks_knowledge_id", "knowledge_chunks", ["knowledge_id"]
    )
    op.create_index(
        "ix_knowledge_chunks_chunking_strategy", "knowledge_chunks", ["chunking_strategy"]
    )
    op.create_index(
        "ix_knowledge_chunks_embedding_model", "knowledge_chunks", ["embedding_model"]
    )


def downgrade() -> None:
    # Drop children first (knowledge_chunks references clause_knowledge).
    op.drop_index("ix_knowledge_chunks_embedding_model", table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_chunking_strategy", table_name="knowledge_chunks")
    op.drop_index("ix_knowledge_chunks_knowledge_id", table_name="knowledge_chunks")
    op.drop_table("knowledge_chunks")
    op.drop_index("ix_clause_knowledge_key", table_name="clause_knowledge")
    op.drop_table("clause_knowledge")
    # We intentionally leave the `vector` extension installed.
