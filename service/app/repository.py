"""The ONLY file that reads from / writes to the database.

Keeping all database code in one place means the web routes (main.py) stay about
"handle the HTTP request", and the data access lives here, testable and tidy.

NEW TO PYTHON / SQLAlchemy?
  - `select(Thing)` builds a query ("SELECT ... FROM things"). You then run it.
  - `await session.execute(stmt)` runs the query and waits for the result.
  - `.scalars().all()` turns the raw result into a plain list of objects.
  - `session.add(obj)` stages a new row; `await session.commit()` saves it.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .models import Analysis, Document, FlaggedClause
from .schemas import (
    AnalysisSummary,
    EnrichedAnalysisResult,
    Reference,
    VerifiedFlaggedClause,
)


# The `*` in the arguments means "everything after this must be passed BY NAME".
# So callers must write save_analysis(session, document_text=..., model=..., ...),
# which makes the call easy to read. `session` before the * can be positional.
async def save_analysis(
    session: AsyncSession,
    *,
    document_text: str,
    document_type: str,
    model: str,
    result: EnrichedAnalysisResult,
) -> uuid.UUID:
    """Save one document + its analysis + all its flagged clauses, then return the
    new analysis's id."""

    # 1. Build the parent objects (Python objects for now — not in the DB yet).
    document = Document(document_type=document_type, source_text=document_text)
    analysis = Analysis(
        document=document,  # links this analysis to the document above
        summary=result.summary,
        overall_risk_note=result.overall_risk_note,
        confidence_note=result.confidence_note,
        disclaimer=result.disclaimer,
        model=model,
    )

    # 2. Build a FlaggedClause object for each clause, collected into a list.
    clause_rows = []
    for clause in result.flagged_clauses:
        # Turn each Reference object into a plain dict for the JSON column.
        reference_dicts = []
        for ref in clause.references:
            reference_dicts.append(ref.model_dump())

        row = FlaggedClause(
            clause_ref=clause.id,
            title=clause.title,
            severity=clause.severity,
            plain_english=clause.plain_english,
            why_flagged=clause.why_flagged,
            original_snippet=clause.original_snippet,
            suggested_question=clause.suggested_question,
            snippet_verified=clause.snippet_verified,
            references=reference_dicts,
        )
        clause_rows.append(row)
    analysis.clauses = clause_rows  # attach the clauses to the analysis

    # 3. Add the document and SAVE. Because the objects are linked together,
    # adding the document also saves the analysis and all the clauses in one go.
    session.add(document)
    await session.commit()
    await session.refresh(analysis)  # reload so analysis.id is filled in
    return analysis.id


async def list_recent_analyses(
    session: AsyncSession, limit: int = 20
) -> list[AnalysisSummary]:
    """The most recent analyses, summarized, for the history list."""

    # Build the query: newest first, at most `limit` rows. `.options(selectinload(...))`
    # tells SQLAlchemy to also load each analysis's clauses and document in an
    # efficient way (avoids the "N+1 queries" problem).
    stmt = (
        select(Analysis)
        .options(selectinload(Analysis.clauses), selectinload(Analysis.document))
        .order_by(Analysis.created_at.desc())
        .limit(limit)
    )
    result = await session.execute(stmt)
    analyses = result.scalars().all()  # a plain list of Analysis objects

    # Turn each Analysis row into a small summary object.
    summaries = []
    for a in analyses:
        # Count how many of this analysis's clauses are "red".
        red_count = 0
        for clause in a.clauses:
            if clause.severity == "red":
                red_count = red_count + 1

        summary = AnalysisSummary(
            id=str(a.id),  # str(...) turns the UUID into plain text for JSON
            document_type=a.document.document_type,
            created_at=a.created_at.isoformat(),  # date as a standard text format
            flag_count=len(a.clauses),  # len(list) = how many items in the list
            red_count=red_count,
        )
        summaries.append(summary)

    return summaries


async def get_analysis(
    session: AsyncSession, analysis_id: uuid.UUID
) -> EnrichedAnalysisResult | None:
    """Load one full analysis by id and rebuild it in the shape the frontend
    expects. Returns None if no analysis has that id."""

    stmt = (
        select(Analysis)
        .where(Analysis.id == analysis_id)  # WHERE id = ...
        .options(selectinload(Analysis.clauses), selectinload(Analysis.document))
    )
    result = await session.execute(stmt)
    # `.scalar_one_or_none()` returns exactly one Analysis, or None if there isn't one.
    analysis = result.scalar_one_or_none()

    if analysis is None:
        return None

    # Rebuild the clause list (DB rows -> the API shape).
    clauses = []
    for c in analysis.clauses:
        # Rebuild Reference objects from the stored JSON list. `c.references or []`
        # guards against an old row that has no references saved.
        clause_references = []
        for ref_dict in c.references or []:
            clause_references.append(
                Reference(
                    key=ref_dict["key"],
                    title=ref_dict["title"],
                    source=ref_dict["source"],
                )
            )

        clause = VerifiedFlaggedClause(
            id=c.clause_ref,
            title=c.title,
            severity=c.severity,  # type: ignore[arg-type]  # Pydantic checks it's red/amber/green
            plain_english=c.plain_english,
            why_flagged=c.why_flagged,
            original_snippet=c.original_snippet,
            suggested_question=c.suggested_question,
            snippet_verified=c.snippet_verified,
            references=clause_references,
        )
        clauses.append(clause)

    return EnrichedAnalysisResult(
        document_type=analysis.document.document_type,
        summary=analysis.summary,
        overall_risk_note=analysis.overall_risk_note,
        confidence_note=analysis.confidence_note,
        disclaimer=analysis.disclaimer,
        flagged_clauses=clauses,
    )
