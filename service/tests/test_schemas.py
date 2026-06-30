"""Tests for the snake_case <-> camelCase bridge.

The model speaks camelCase; Python speaks snake_case. These tests pin that the
alias mapping works in both directions, so the frontend contract stays intact
when the AI logic moved to Python.
"""

import pytest
from pydantic import ValidationError

from app.schemas import AnalysisResult, FlaggedClause


def _camel_payload() -> dict:
    return {
        "documentType": "rental_lease",
        "summary": "A short plain-English summary.",
        "flaggedClauses": [
            {
                "id": "1",
                "title": "Auto-renewal",
                "severity": "red",
                "plainEnglish": "It renews automatically.",
                "whyFlagged": "Easy to miss; can lock you in.",
                "originalSnippet": "This agreement renews automatically.",
                "suggestedQuestion": "How do I cancel before renewal?",
                "references": ["auto_renewal"],
            }
        ],
        "overallRiskNote": "Mostly fine, one renewal clause.",
        "confidenceNote": "Could not see a fee schedule.",
        "disclaimer": "Not legal advice.",
    }


def test_validates_camelcase_and_serializes_back_to_camelcase():
    result = AnalysisResult.model_validate(_camel_payload())

    # Validated into snake_case Python attributes...
    assert result.document_type == "rental_lease"
    assert result.flagged_clauses[0].plain_english == "It renews automatically."

    # ...and serializes back out as camelCase for the frontend.
    dumped = result.model_dump(by_alias=True)
    assert "documentType" in dumped
    assert "plainEnglish" in dumped["flaggedClauses"][0]


def test_invalid_severity_is_rejected():
    with pytest.raises(ValidationError):
        FlaggedClause(
            id="1",
            title="t",
            severity="purple",  # not one of red/amber/green
            plain_english="p",
            why_flagged="w",
            original_snippet="s",
            suggested_question="q",
            references=[],
        )
