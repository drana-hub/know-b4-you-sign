"""Schemas — the "shapes" our data must have. This is the Python version of the
Zod schemas from Phase 0.

NEW TO PYTHON? Key ideas in this file:
  - A `class Foo(BaseModel)` defines a data shape. Pydantic (the library) checks
    that incoming data matches the shape, and rejects it if not.
  - `field_name: str` inside such a class declares a field and its type.
  - These models do three jobs:
      1. Validate the JSON that Claude returns (so bad data never reaches the UI).
      2. Validate the incoming HTTP request body (FastAPI does this for us).
      3. Define the JSON shape we send back to the Next.js app.

THE camelCase vs snake_case PROBLEM:
  - JavaScript/JSON conventionally uses camelCase: `plainEnglish`.
  - Python conventionally uses snake_case: `plain_english`.
  We want Python code to be Pythonic AND the JSON to stay camelCase (so the
  frontend doesn't change). The `CamelModel` base class below bridges the two
  automatically: the Python field is `plain_english`, but it reads and writes
  JSON as `plainEnglish`.
"""

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

# `Literal[...]` means "the value must be EXACTLY one of these strings". So a
# severity can only ever be "red", "amber", or "green" — nothing else.
Severity = Literal["red", "amber", "green"]

# A plain dictionary mapping each severity to a sort position (red shows first).
SEVERITY_ORDER: dict[str, int] = {"red": 0, "amber": 1, "green": 2}


# Our shared base class. Every model below inherits from this, so they all get
# the snake_case <-> camelCase behavior without repeating the config.
class CamelModel(BaseModel):
    model_config = ConfigDict(
        alias_generator=to_camel,  # auto-build a camelCase "alias" for each snake_case field
        populate_by_name=True,  # also allow filling fields by their Python (snake_case) name
    )


# --- The incoming request -----------------------------------------------------

# When the frontend POSTs {documentText, documentType}, FastAPI turns it into one
# of these and validates it. The `Field(...)` adds rules: the text must be
# between 50 and 50,000 characters. If it isn't, FastAPI returns a 422 error
# automatically — we never even run the analysis.
class AnalyzeRequest(CamelModel):
    document_text: str = Field(min_length=50, max_length=50_000)
    document_type: str = Field(min_length=1)


# --- Phase 2 (RAG): retrieval + citations -------------------------------------

# A knowledge-base entry we retrieved as relevant to the document. We build the
# prompt from these and resolve the model's citations against them.
class RetrievedKnowledge(CamelModel):
    key: str  # the entry's unique handle (e.g. "auto_renewal")
    title: str
    source: str  # the citation label shown in the UI
    content: str  # the reference text we put into the prompt
    score: float  # how relevant (higher = closer match)


# A citation attached to a flag: which knowledge entry grounded it.
class Reference(CamelModel):
    key: str
    title: str
    source: str


# --- What Claude returns ------------------------------------------------------

# One flagged clause. `original_snippet` must be a word-for-word quote from the
# input; we double-check that ourselves (see verify_snippet at the bottom).
# `references` is a list of knowledge-entry KEYS the model says support this flag
# (it can only use keys we gave it in the prompt). We turn those keys into full
# Reference objects afterwards.
class FlaggedClause(CamelModel):
    id: str
    title: str
    severity: Severity
    plain_english: str
    why_flagged: str
    original_snippet: str
    suggested_question: str
    references: list[str]


# The whole analysis. `flagged_clauses: list[FlaggedClause]` means "a list whose
# items are each a FlaggedClause".
class AnalysisResult(CamelModel):
    document_type: str
    summary: str
    flagged_clauses: list[FlaggedClause]
    overall_risk_note: str
    confidence_note: str
    disclaimer: str


# --- What we add, then return + store -----------------------------------------

# This is the "finished" clause we hand to the frontend and store. It has the
# same fields as a FlaggedClause, EXCEPT `references` is now a list of full
# Reference objects (not just keys), and we add `snippet_verified`. We write it
# out in full (rather than inheriting) because the `references` type differs.
class VerifiedFlaggedClause(CamelModel):
    id: str
    title: str
    severity: Severity
    plain_english: str
    why_flagged: str
    original_snippet: str
    suggested_question: str
    snippet_verified: bool
    references: list[Reference]


class EnrichedAnalysisResult(CamelModel):
    document_type: str
    summary: str
    flagged_clauses: list[VerifiedFlaggedClause]
    overall_risk_note: str
    confidence_note: str
    disclaimer: str


# --- A lightweight row for the "recent analyses" history list -----------------


class AnalysisSummary(CamelModel):
    id: str
    document_type: str
    created_at: str
    flag_count: int
    red_count: int


# --- The JSON schema we send to Claude ----------------------------------------
#
# This is a plain Python dictionary describing the exact JSON shape we want back.
# We hand it to Claude so the model is constrained to return data in this shape.
# It uses camelCase keys (to match the frontend). Same idea as Phase 0.
ANALYSIS_JSON_SCHEMA = {
    "type": "object",
    "properties": {
        "documentType": {"type": "string"},
        "summary": {"type": "string"},
        "flaggedClauses": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "id": {"type": "string"},
                    "title": {"type": "string"},
                    "severity": {"type": "string", "enum": ["red", "amber", "green"]},
                    "plainEnglish": {"type": "string"},
                    "whyFlagged": {"type": "string"},
                    "originalSnippet": {"type": "string"},
                    "suggestedQuestion": {"type": "string"},
                    # The knowledge-entry keys that support this flag (from the
                    # reference list we put in the prompt). Empty list if none.
                    "references": {"type": "array", "items": {"type": "string"}},
                },
                "required": [
                    "id",
                    "title",
                    "severity",
                    "plainEnglish",
                    "whyFlagged",
                    "originalSnippet",
                    "suggestedQuestion",
                    "references",
                ],
                "additionalProperties": False,
            },
        },
        "overallRiskNote": {"type": "string"},
        "confidenceNote": {"type": "string"},
        "disclaimer": {"type": "string"},
    },
    "required": [
        "documentType",
        "summary",
        "flaggedClauses",
        "overallRiskNote",
        "confidenceNote",
        "disclaimer",
    ],
    "additionalProperties": False,
}


def verify_snippet(document_text: str, snippet: str) -> bool:
    """Return True if `snippet` appears word-for-word inside `document_text`.

    This is our "is the quote real?" check. We're tolerant of whitespace
    differences (a PDF/paste might use different spacing than the model), but we
    do NOT ignore the actual words.
    """
    # `snippet.strip()` removes spaces/newlines from the ends. If nothing is left,
    # there's no real quote to verify.
    if snippet.strip() == "":
        return False

    # `text.split()` with no argument splits on ANY whitespace and drops the gaps,
    # giving a list of words. `" ".join(words)` glues them back with single
    # spaces. Doing this to both texts means "late   fee" and "late fee" match.
    clean_snippet = " ".join(snippet.split())
    clean_document = " ".join(document_text.split())

    # `in` checks whether one string appears inside another. Returns True/False.
    return clean_snippet in clean_document
