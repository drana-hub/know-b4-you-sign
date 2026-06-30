# 0012 — Compare 2 chunking strategies × 2 embedding models, and measure it

Status: Accepted · Phase 2

## Context
There's no universally "correct" chunking strategy or embedding model — the right
choice depends on the data. The brief asks us to compare two of each and pick
based on evidence, not intuition. This is also a first step toward Phase 3's eval
harness.

## Decision
Build all **four combinations** (2 chunking strategies × 2 embedding models) into
the database, then run a small **labelled test set** through retrieval and report
**recall@k** and **MRR** per combination. The live analysis uses the winning
combination (set in config).

- **Chunking strategies:** `per_entry` (one chunk per whole knowledge entry) vs
  `fixed_window` (overlapping windows of ~60 words).
- **Embedding models:** Titan v2 vs Cohere Embed v3.
- **Metrics:** recall@k (was the correct entry in the top k?) and MRR (how highly
  was it ranked?) — see `app/compare_retrieval.py`.

## Why
- **Evidence over vibes.** "Which retrieves better" is measurable, so we measure
  it. Storing the combination on each chunk row lets one script compare all four
  fairly against the same queries.
- **The two chunking strategies teach the tradeoff.** Atomic per-entry chunks
  retrieve cleanly but coarsely; windowed chunks can match a sub-part of a longer
  entry but add duplication/noise. Seeing the numbers makes the concept concrete.
- **recall@k and MRR are the standard, beginner-legible retrieval metrics.**
  recall@k answers "did we find it?"; MRR answers "did we rank it well?". Together
  they're enough to choose a combination.
- **A bridge to Phase 3.** This labelled-set + metrics pattern is exactly what the
  Phase 3 eval harness scales up (planted clauses, precision/recall, CI).

## Alternatives considered
- **Just pick a combination by intuition.** Cheaper, but throws away the entire
  learning goal of the phase and gives no defensible answer in an interview.
- **Heavier metrics (nDCG, precision/recall curves).** More rigorous but more to
  explain; recall@k + MRR are the right level for a curated KB and a first eval.
- **More than two options each.** Diminishing returns for the learning goal; two
  each keeps the comparison readable.

## Tradeoffs
- **The test set is small and hand-labelled**, so the verdict is indicative, not
  statistically strong. That's the honest scope of Phase 2; Phase 3 makes it
  rigorous. The set lives in `compare_retrieval.py` and is easy to grow.
- **Storing all four combinations multiplies chunk rows** (~4× the storage). Fine
  for a small KB; it's the price of a fair comparison.
- **The "winner" is config, not code.** We run the experiment, then set
  `retrieval_strategy` / `retrieval_model`. That keeps the choice explicit and
  re-measurable rather than hard-coded.
