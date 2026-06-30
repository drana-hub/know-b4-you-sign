# 0016 — LLM-as-judge for explanation quality (Claude Sonnet, rubric-pinned)

Status: Accepted · Phase 3 (part 3a)

## Context
Detection metrics (ADR 0015) tell us *whether* the right clause was flagged, but
not whether the **explanation** is any good — is it accurate, clear for a
non-lawyer, well-calibrated, and free of bluffing? That's a subjective judgement
that counting can't capture.

## Decision
Use an **LLM-as-judge**: a stronger model (**Claude Sonnet 4.6**) scores each
explanation 1–5 against a written **rubric** (`evals/judge.py`), and we report the
average. The judge is used **only** for this fuzzy quality axis, not for the
deterministic detection/retrieval metrics.

## Why
- **Some quality is inherently subjective.** "Is this explanation clear and not
  overstated?" has no string-match answer. A judge model approximates a human
  reviewer cheaply and at scale.
- **A stronger judge than the author.** Sonnet grades Haiku's output — using a
  more capable model to evaluate a cheaper one is the standard pattern and reduces
  the chance the judge rubber-stamps the same mistakes.
- **Rubric-pinned + structured.** A fixed 1–5 rubric and structured JSON output
  (score + one-line reason per flag) make the judge as consistent and auditable as
  an LLM judge gets, and the reasons make low scores debuggable.
- **Kept off the critical metrics.** Judge scores wobble run to run, so they're a
  *quality signal*, not the primary gate number. The reproducible precision/recall
  remain the backbone; the judge adds the dimension they can't see.

## Alternatives considered
- **Human review only.** The gold standard for quality, but doesn't scale and
  can't run in CI. The judge is the scalable approximation; humans spot-check.
- **Heuristic scoring** (length, readability formulas, keyword presence). Cheap
  and deterministic, but a fluent wrong explanation would pass — it doesn't
  measure *correctness*, which is the whole point.
- **Use the same model (Haiku) as judge.** Cheaper, but a model judging its own
  tier is more likely to share its blind spots. The small extra Sonnet cost is
  worth a more independent grader.

## Tradeoffs
- **Judges are biased and inconsistent.** They can favour verbose or confident
  answers, and scores drift between runs. Mitigations: a strict rubric, a stronger
  model, structured output, treating the score as a signal not a verdict, and
  keeping it out of the deterministic gate metrics.
- **Cost + non-determinism.** A handful of Sonnet calls per run (cents), and the
  number isn't perfectly repeatable — acceptable for a quality signal, which is
  exactly why detection/retrieval (the gate) stay deterministic.
