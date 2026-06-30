# 0003 — Claude Haiku 4.5 as the Phase 0 model

Status: Accepted · Phase 0

## Context
The only running cost in Phase 0 is LLM tokens. We need a model capable of
reading a document and producing structured, schema-constrained output — but at
the lowest cost that does the job, and called only on an explicit button click.

## Decision
Use **Claude Haiku 4.5**, referenced by the alias **`claude-haiku-4-5`** in
code. The pinned snapshot is `claude-haiku-4-5-20251001`.

Model id and pricing were confirmed against Anthropic's current model catalog
(via the bundled `claude-api` reference) rather than hardcoded from memory, per
the build brief.

## Why
- **Cheapest capable tier.** $1.00 / 1M input tokens, $5.00 / 1M output tokens.
  A ~4,000-word document (~6K input tokens) plus a ~2K-token structured response
  is roughly **$0.016 per analysis** — effectively free for a demo, even with
  heavy iteration.
- **Capable enough for the task.** This is extraction + explanation constrained
  by a schema, which is squarely within Haiku 4.5's competence. It supports
  structured outputs (`output_config.format`), which ADR 0002 depends on.
- **Headroom.** 200K context window comfortably fits the 50K-character input cap
  we enforce; 64K max output is far more than we need.

## Alternatives considered
- **Sonnet / Opus tiers.** More capable, materially more expensive, and not
  needed for schema-constrained extraction in Phase 0. We can A/B against a
  stronger model in the Phase 3 eval harness if metrics justify it.
- **A non-Anthropic model.** Out of scope — the brief standardizes on the
  Anthropic SDK, and staying on one provider keeps the stack simple.

## Tradeoffs
- **Alias vs pinned snapshot.** The code uses the alias `claude-haiku-4-5`
  (always-latest — good for a moving demo). The cost is reproducibility: a future
  silent model update could shift outputs. Once Phase 3's eval harness exists,
  pinning to `claude-haiku-4-5-20251001` makes regressions attributable. We
  accept the alias now and revisit when evals land.
- Haiku may miss subtle clauses a larger model would catch. The product's "no
  bluffing → mark amber + state uncertainty" rule is the mitigation: the model is
  instructed to flag its own uncertainty rather than overreach.
