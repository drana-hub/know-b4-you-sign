# 0014 — Build an evaluation harness with planted ground truth

Status: Accepted · Phase 3 (part 3a — local harness)

## Context
Through Phase 2, "is the app good?" was answered by clicking around and eyeballing
results. That doesn't scale and doesn't catch regressions: LLM output is
non-deterministic and subjective, so a prompt tweak or model swap can quietly
make things worse with no failing test to warn you. We need to *measure* quality.

## Decision
Build an **eval harness**: a labelled dataset of ~15 test contracts with
**deliberately planted** risky clauses (`evals/dataset.py`), and a runner
(`evals/run_eval.py`) that runs the real pipeline on each and scores it on three
axes — **detection precision/recall**, **retrieval relevance**, and
**explanation quality** (an LLM judge). The runner exits non-zero if scores fall
below baseline thresholds, so it can later gate CI.

## Why
- **You can't improve what you don't measure.** Evals turn "I think it's better"
  into "recall went 0.78 → 0.91" — the difference between hoping and knowing.
- **Planted ground truth.** Because we author the documents, we know exactly what
  *should* be flagged, which is the only honest basis for scoring detection.
- **A test designed to be *hard*.** Phase 2's retrieval comparison scored a
  perfect 100% — which told us the test was too easy, not that the system was
  perfect. This dataset deliberately includes multi-clause docs (stress recall),
  a benign doc with no risky clauses (stress precision / false alarms), and
  bunched look-alike clauses (arbitration / jury / class-action).
- **Three axes because the pipeline has three failure modes.** Retrieval can
  fetch the wrong knowledge; detection can miss or over-flag; the explanation can
  be wrong even when detection is right. We measure each so a failure is
  diagnosable, not just "the score dropped."

## Alternatives considered
- **Manual spot-checking.** What we did before — doesn't scale, isn't
  reproducible, and can't gate CI.
- **Only unit tests on the code.** They confirm the code *runs*, not that the
  *outputs are good* — orthogonal to what evals measure (we keep both).
- **A huge public benchmark dataset.** Overkill and off-target; a small,
  hand-labelled, domain-specific set is more useful here and fully under our
  control. (Growing it is the obvious next improvement.)

## Tradeoffs
- **The dataset is small (~15 docs).** Results are indicative, not statistically
  airtight; the fix is to grow it over time. The harness is built so adding cases
  is just appending to a list.
- **Each run costs real (cheap) API calls** (retrieval + analysis + judge). That's
  the price of evaluating the *real* pipeline rather than a mock — and it's what
  the Phase 3b CI-cadence decision manages.
- **Authoring ground truth is work** and embeds our own judgement of what "should"
  be flagged. Documented per-doc so it's reviewable.
