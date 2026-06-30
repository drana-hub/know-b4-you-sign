"""The database tables, written as Python classes ("ORM models").

An ORM (Object-Relational Mapper) lets us work with database rows as if they were
normal Python objects, instead of writing raw SQL by hand. Each class below =
one table; each `mapped_column` = one column; each `relationship` = a link
between tables.

The shape (a "one-to-many" chain):

    documents (1) ──< (many) analyses (1) ──< (many) flagged_clauses

i.e. one document can have many analyses, and one analysis can have many flagged
clauses. We split it this way so the same document could be re-analyzed later.

NEW TO PYTHON? `Mapped[str]` is a type hint that says "this column holds text";
`mapped_column(...)` describes the column's database details (length, keys, etc.).
"""

import uuid
from datetime import datetime

from pgvector.sqlalchemy import Vector  # the column type that stores embeddings
from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    Uuid,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class Document(Base):
    # The real table name in Postgres.
    __tablename__ = "documents"

    # `primary_key=True` makes this the unique id for each row. `default=uuid.uuid4`
    # means "if we don't set one, generate a random UUID automatically".
    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # String(64) = text up to 64 characters. Text = unlimited-length text.
    document_type: Mapped[str] = mapped_column(String(64))
    source_text: Mapped[str] = mapped_column(Text)  # the raw document we analyzed
    # A timestamp. server_default=func.now() tells Postgres to fill in the current
    # time itself when the row is inserted.
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # A link to the related rows. `list["Analysis"]` = "many Analysis rows".
    # back_populates ties this to Analysis.document (the other side of the link).
    # cascade="all, delete-orphan" means: if a document is deleted, its analyses
    # are deleted too.
    analyses: Mapped[list["Analysis"]] = relationship(
        back_populates="document", cascade="all, delete-orphan"
    )


class Analysis(Base):
    __tablename__ = "analyses"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # A FOREIGN KEY: this column stores the id of the document this analysis
    # belongs to. ondelete="CASCADE" lets the database clean up children on delete.
    # index=True builds an index so "find analyses for this document" is fast.
    document_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("documents.id", ondelete="CASCADE"), index=True
    )
    summary: Mapped[str] = mapped_column(Text)
    overall_risk_note: Mapped[str] = mapped_column(Text)
    confidence_note: Mapped[str] = mapped_column(Text)
    disclaimer: Mapped[str] = mapped_column(Text)
    model: Mapped[str] = mapped_column(String(64))  # which Claude model produced this
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    # The two links: up to the parent document, and down to the child clauses.
    document: Mapped["Document"] = relationship(back_populates="analyses")
    clauses: Mapped[list["FlaggedClause"]] = relationship(
        back_populates="analysis", cascade="all, delete-orphan"
    )


class FlaggedClause(Base):
    __tablename__ = "flagged_clauses"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    analysis_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("analyses.id", ondelete="CASCADE"), index=True
    )
    # The model's own clause id (like "1", "2"). Named clause_ref so it isn't
    # confused with our database primary key `id` above.
    clause_ref: Mapped[str] = mapped_column(String(64))
    title: Mapped[str] = mapped_column(Text)
    severity: Mapped[str] = mapped_column(String(16))
    plain_english: Mapped[str] = mapped_column(Text)
    why_flagged: Mapped[str] = mapped_column(Text)
    original_snippet: Mapped[str] = mapped_column(Text)
    suggested_question: Mapped[str] = mapped_column(Text)
    snippet_verified: Mapped[bool] = mapped_column(Boolean)  # True/False
    # Phase 2: the citations for this flag, stored as a JSON list of
    # {"key", "title", "source"} dicts. `default=list` means new rows start as [].
    # (A JSON column keeps this simple; a separate child table would be the more
    # "normalized" choice if we ever needed to query citations on their own.)
    #
    # The Python attribute is `references`, but the actual DB COLUMN is named
    # "citations" — because REFERENCES is a reserved word in SQL, and avoiding it
    # as a column name is simpler than relying on automatic quoting everywhere.
    references: Mapped[list] = mapped_column("citations", JSON, default=list)

    # Link back up to the analysis this clause belongs to.
    analysis: Mapped["Analysis"] = relationship(back_populates="clauses")


# ============================================================================
# Phase 2 (RAG): the knowledge base and its embedded chunks.
#
#   clause_knowledge (1) ──< (many) knowledge_chunks
#
# `clause_knowledge` holds the human-written reference entries (from
# app/knowledge/clause_knowledge.py). `knowledge_chunks` holds the embedded
# pieces — and because we compare 2 chunking strategies x 2 embedding models, the
# SAME knowledge entry produces several chunk rows, each tagged with which
# strategy + model created it.
# ============================================================================


class ClauseKnowledge(Base):
    __tablename__ = "clause_knowledge"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    # `unique=True` means no two entries can share a key. It's our citation handle.
    key: Mapped[str] = mapped_column(String(64), unique=True, index=True)
    title: Mapped[str] = mapped_column(Text)
    applies_to: Mapped[str] = mapped_column(Text)  # comma-separated document types
    severity_hint: Mapped[str] = mapped_column(String(16))
    source: Mapped[str] = mapped_column(Text)  # the citation label shown in the UI
    content: Mapped[str] = mapped_column(Text)  # the text that gets embedded
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )

    chunks: Mapped[list["KnowledgeChunk"]] = relationship(
        back_populates="knowledge", cascade="all, delete-orphan"
    )


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[uuid.UUID] = mapped_column(Uuid, primary_key=True, default=uuid.uuid4)
    knowledge_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("clause_knowledge.id", ondelete="CASCADE"), index=True
    )
    # Which of the 4 combinations produced this chunk. We index these so we can
    # quickly filter to "only the chunks for strategy X + model Y" when searching.
    chunking_strategy: Mapped[str] = mapped_column(String(32), index=True)
    embedding_model: Mapped[str] = mapped_column(String(32), index=True)
    chunk_index: Mapped[int] = mapped_column(Integer)  # 0, 1, 2 ... within the entry
    chunk_text: Mapped[str] = mapped_column(Text)
    # THE EMBEDDING: a 1024-number vector. `Vector(1024)` is the special pgvector
    # column type. Postgres can compute distances between these vectors directly.
    embedding: Mapped[list[float]] = mapped_column(Vector(1024))

    knowledge: Mapped["ClauseKnowledge"] = relationship(back_populates="chunks")
