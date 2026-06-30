"""Unit tests for the verbatim-snippet check — pure function, no DB or network.

This is the grounding/citation guarantee, so it's worth pinning with tests.
"""

from app.schemas import verify_snippet


def test_exact_substring_matches():
    doc = "The tenant shall pay a late fee of $50 per occurrence."
    assert verify_snippet(doc, "late fee of $50")


def test_whitespace_differences_are_tolerated():
    # PDF/paste spacing differs from the model's output; collapsing whitespace
    # should still count this as verbatim.
    doc = "The tenant   shall\n   pay a late fee."
    assert verify_snippet(doc, "tenant shall pay a late fee")


def test_text_not_in_document_fails():
    assert not verify_snippet("hello world", "goodbye world")


def test_blank_snippet_is_not_verified():
    assert not verify_snippet("anything at all", "   ")
