# 0015 — Detection scored by precision/recall/F1, matched on cited keys

Status: Accepted · Phase 3 (part 3a)

## Context
The headline question is "did we flag the right clauses?" To turn that into a
number we need (a) a way to *match* a produced flag to an expected clause type,
and (b) the right metrics over those matches.

## Decision
- **Match on citations.** A flag's predicted clause-type is the set of
  knowledge-base **keys it cited** (from Phase 2), counting only red/amber flags.
  Compare that set against the document's `expected` set.
- **Metrics: precision, recall, F1**, micro-averaged across all documents (sum
  TP/FP/FN, then compute). Defined in `evals/metrics.py`.
- **Thresholds** (`run_eval.py`) define a quality floor the gate enforces.

## Why
- **Precision *and* recall, not one.** Recall alone is gamed by flagging
  everything; precision alone by flagging nothing. F1 only rewards doing both.
  This directly encodes the product's "catch the real risks without crying wolf."
- **Citation matching is deterministic and free.** It reuses the grounding keys we
  already produce, needs no extra model calls, and — crucially for a regression
  gate — gives **reproducible** numbers run to run. A gate built on a noisy metric
  is a flaky gate.
- **Micro-average** weights every clause equally (a doc with 3 clauses counts 3×
  a doc with 1), which matches "how many real clauses did we catch overall?".
- **The benign doc earns its keep.** With `expected = []`, any red/amber flag it
  produces is a false positive — so precision actually has something to lose,
  which is what stops the eval from being too easy.

## Alternatives considered
- **LLM-judge matching** (a model decides if a flag semantically addresses an
  expected clause). More robust to wording and to sparse citations — but it costs
  calls and is non-deterministic, which makes a poor *gate* metric. We
  deliberately keep detection deterministic and reserve the judge for the
  genuinely-fuzzy explanation-quality axis (ADR 0016). Upgrading detection to
  judge-matching is a documented future option.
- **Keyword/heuristic matching** on flag text. Brittle and easy to fool; rejected.
- **Macro-average** (average per-doc rates). Reasonable, but it lets a 1-clause
  doc swing the score as much as a 3-clause doc; micro fits "total clauses caught"
  better.

## Tradeoffs
- **Detection is only as good as the citations.** If the model flags a clause
  correctly but cites the wrong/no key, it scores as a miss — so this metric
  blends "did we detect it" with "did we cite it." That's a known limitation; in
  practice it also *usefully* pressures the model to cite well, and the LLM judge
  + manual review cover the gap. If citation sparsity ever distorts the signal,
  the upgrade path (judge-matching) is ready.
- **Thresholds are a judgement call.** Set from the current baseline; they protect
  against regressions but don't certify absolute quality.
