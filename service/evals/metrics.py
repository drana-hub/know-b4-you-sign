"""The metrics — turning "did we do well?" into numbers.

These are PURE functions (no database, no network), so they're easy to read and
to test. The whole vocabulary of detection evaluation lives here.

THE THREE COUNTS everything is built from, comparing what we PREDICTED against
what was EXPECTED (the ground truth):
  - True Positive  (TP): we flagged it, and it was real.        (correct catch)
  - False Positive (FP): we flagged it, but it wasn't expected. (false alarm)
  - False Negative (FN): it was expected, but we missed it.     (a miss)

From those three:
  - PRECISION = TP / (TP + FP)
      "Of everything we flagged, how much was right?"  Low precision = crying wolf.
  - RECALL    = TP / (TP + FN)
      "Of everything we SHOULD have caught, how much did we?"  Low recall = misses.
  - F1        = the balance of the two (their 'harmonic mean').
      Why F1: you can cheat precision (flag nothing risky) or recall (flag
      everything). F1 only looks good if BOTH are good.
"""


def detection_counts(expected: set[str], predicted: set[str]) -> tuple[int, int, int]:
    """Compare predicted clause-types against expected ones → (TP, FP, FN).

    `&` is set intersection (items in BOTH), `-` is set difference (items in the
    first set but not the second). So:
      TP = things in both, FP = predicted-but-not-expected, FN = expected-but-missed.
    """
    true_positives = len(predicted & expected)
    false_positives = len(predicted - expected)
    false_negatives = len(expected - predicted)
    return true_positives, false_positives, false_negatives


def precision_recall_f1(tp: int, fp: int, fn: int) -> tuple[float, float, float]:
    """Turn the three counts into precision, recall, and F1.

    The `if ... else 0.0` guards avoid dividing by zero (which would crash) when
    there were no predictions or nothing to find.
    """
    precision = tp / (tp + fp) if (tp + fp) > 0 else 0.0
    recall = tp / (tp + fn) if (tp + fn) > 0 else 0.0

    if precision + recall > 0:
        f1 = 2 * precision * recall / (precision + recall)
    else:
        f1 = 0.0

    return precision, recall, f1


def retrieval_hits(expected: set[str], retrieved_keys: list[str]) -> tuple[int, int]:
    """For one document, how many expected clause-types did RETRIEVAL surface?

    This measures the RAG retrieval step on its own (separate from whether the
    model then flagged the clause). Returns (hits, total) so the caller can add
    these up across all documents to get an overall retrieval recall.
    """
    found = expected & set(retrieved_keys)
    return len(found), len(expected)


def average(numbers: list[float]) -> float:
    """Plain mean of a list. Returns 0.0 for an empty list (so we never crash)."""
    if len(numbers) == 0:
        return 0.0
    return sum(numbers) / len(numbers)
