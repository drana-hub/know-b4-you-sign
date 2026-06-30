"""Tests for the chunking strategies — pure functions, no DB or network.

These pin the behavior the comparison experiment depends on: per-entry returns
one chunk, and fixed-window splits long text into overlapping pieces.
"""

from app.chunking import chunk_fixed_window, chunk_per_entry, chunk_text


def test_per_entry_returns_single_chunk():
    text = "A short clause about late fees."
    assert chunk_per_entry(text) == [text]


def test_per_entry_ignores_blank():
    assert chunk_per_entry("   ") == []


def test_fixed_window_splits_long_text_with_overlap():
    # 100 words -> with window 60 / overlap 15 (step 45), we expect 3 windows:
    # 0..60, 45..105 (=45..100), and the loop stops when a window reaches the end.
    words = " ".join(str(i) for i in range(100))
    chunks = chunk_fixed_window(words, window_words=60, overlap_words=15)
    assert len(chunks) >= 2  # it actually split
    # The first word of window 2 should be word 45 (the overlap in action).
    assert chunks[1].split()[0] == "45"


def test_short_text_is_one_window():
    chunks = chunk_fixed_window("only a few words here", window_words=60, overlap_words=15)
    assert chunks == ["only a few words here"]


def test_chunk_text_dispatches_by_strategy():
    assert chunk_text("hello world", "per_entry") == ["hello world"]
    # fixed_window on short text returns one chunk too
    assert chunk_text("hello world", "fixed_window") == ["hello world"]
