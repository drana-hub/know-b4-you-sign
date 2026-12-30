# 0017 — Run the eval as a CI regression gate (GitHub Actions)

Status: Accepted · Phase 3 (part 3b)

## Context
The eval harness (ADR 0014) produces a pass/fail and an exit code locally, but a
gate only protects you if it runs *automatically*. We want a change that drops
quality below our thresholds to be blocked before it merges — not caught later by
a human, or never.

## Decision
A **GitHub Actions** workflow (`.github/workflows/eval.yml`) runs the eval on
every **pull request to `main`** (and on manual dispatch): it installs the
service, runs `python -m evals.run_eval`, and the runner's **exit code** (0/1)
passes or fails the check. A failing check blocks the PR. Secrets
(`ANTHROPIC_API_KEY`, Cloudflare keys, `DATABASE_URL`) live in **GitHub repository
secrets**, injected as environment variables — never committed.

## Why
- **Quality becomes a guardrail, not a hope.** The same eval you run by hand now
  runs on every PR, so a regression can't be merged by accident.
- **Compare against a fixed floor, not the last run.** The gate checks each metric
  against the threshold constants in `run_eval.py` ("is it above the line?"),
  which is simple and stable — rather than diffing against a stored baseline
  (more powerful but more complex and flakier).
- **Gate on PRs, not every push.** Each run makes real API calls (costs a few
  cents), so gating pull-requests-into-main catches regressions at the right
  moment while keeping spend and noise down. `workflow_dispatch` allows on-demand
  runs.
- **Secrets via GitHub, env-var injection.** `pydantic-settings`
  already reads config from environment variables, so CI just sets them from
  secrets — the exact same mechanism as the local `.env`, with nothing sensitive
  in the repo.
- **One source of truth for retrieval.** The chosen retrieval combination
  (`per_entry` + `bge-m3`, top-k 6) is encoded as the **config defaults**, so CI —
  which has no local `.env` — runs the identical pipeline to local.

## Alternatives considered
- **Run on every push to every branch.** Maximum coverage, but multiplies cost
  and noise for little benefit; the merge into `main` is the moment that matters.
- **Nightly/scheduled only.** Cheaper, but lets a regression sit in an open PR
  unflagged until the next night. PR-gating is more immediate.
- **Baseline-diff gating** (fail if worse than last green run). Catches *any*
  regression, but storing/threshold-managing a baseline is more machinery and
  more prone to flakiness against a non-deterministic system. Fixed thresholds
  are the right starting point.

## Tradeoffs
- **Non-determinism vs a hard gate.** The LLM (and the judge) wobble run-to-run,
  so a threshold set *at* the baseline would fail spuriously. We set thresholds a
  few points **under** the measured baseline (and keep the wobbliest signal — the
  judge — at a generous floor) so normal variance passes. The cost is slightly
  weaker protection; the gain is a gate that isn't flaky.
- **CI spends real money + hits the live Neon DB.** A few cents per run, and the
  eval reads the seeded knowledge base over the network. Acceptable at this scale;
  a dedicated CI database (seeded in the workflow) would be the hardening step.
- **Secrets in CI.** Storing API keys as GitHub secrets is standard, but it is a
  trust surface — anyone who can change the workflow can exfiltrate them, so
  branch protection on `main` matters.
