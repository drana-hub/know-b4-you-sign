"""Chunking = how we split a piece of text BEFORE turning it into a vector.

Why it matters: an embedding squeezes a whole chunk of text into one vector. If a
chunk is too big, that vector becomes a blurry "average" of several ideas and
matches poorly. If it's too small, it loses the surrounding context. There's no
universally correct size — it depends on your data — so in Phase 2 we implement
TWO strategies and measure which retrieves better.

  Strategy A — "per_entry":   one chunk = one whole knowledge entry (no splitting).
  Strategy B — "fixed_window": split the text into overlapping windows of N words.

NEW TO PYTHON? `text.split()` with no argument breaks text into a list of words.
A "list slice" like words[0:60] grabs items 0 up to (but not including) 60.
"""

# These string labels are stored in the database next to each chunk, so we can
# later ask "give me only the chunks made with strategy X". Using named constants
# (instead of typing the strings everywhere) avoids typos.
PER_ENTRY = "per_entry"
FIXED_WINDOW = "fixed_window"
CHUNKING_STRATEGIES = [PER_ENTRY, FIXED_WINDOW]

# Tuning for the fixed-window strategy.
WINDOW_WORDS = 60  # how many words per window
OVERLAP_WORDS = 15  # how many words each window shares with the previous one


def chunk_per_entry(text: str) -> list[str]:
    """Strategy A: return the text as a single chunk (a list with one item).

    We still return a LIST (with one element) so both strategies have the same
    shape — callers can loop over the result the same way either way.
    """
    cleaned = text.strip()
    if cleaned == "":
        return []  # nothing to embed
    return [cleaned]


def chunk_fixed_window(
    text: str, window_words: int = WINDOW_WORDS, overlap_words: int = OVERLAP_WORDS
) -> list[str]:
    """Strategy B: split into overlapping windows of `window_words` words.

    Overlap means consecutive windows share some words, so an idea that sits on a
    boundary isn't cut in half and lost. Example with window=60, overlap=15:
        window 1 = words 0..60
        window 2 = words 45..105   (starts 15 words before window 1 ended)
        window 3 = words 90..150
        ...
    """
    words = text.split()  # list of words
    if len(words) == 0:
        return []

    # "step" is how far we move the window start each time. With window 60 and
    # overlap 15, we advance by 45 words, leaving 15 shared.
    step = window_words - overlap_words

    chunks = []
    start = 0
    while start < len(words):
        window = words[start : start + window_words]  # a slice of up to window_words
        chunks.append(" ".join(window))  # glue the words back into a string
        # If this window already reached the end, stop (avoids an empty extra chunk).
        if start + window_words >= len(words):
            break
        start = start + step

    return chunks


def chunk_text(text: str, strategy: str) -> list[str]:
    """Pick the right chunking function based on the strategy label."""
    if strategy == PER_ENTRY:
        return chunk_per_entry(text)
    elif strategy == FIXED_WINDOW:
        return chunk_fixed_window(text)
    else:
        # Fail loudly on a typo'd strategy name rather than silently doing nothing.
        raise ValueError(f"Unknown chunking strategy: {strategy}")
