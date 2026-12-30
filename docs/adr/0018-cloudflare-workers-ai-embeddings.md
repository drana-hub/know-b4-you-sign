# 0018 — Cloudflare Workers AI for embeddings, replacing Amazon Bedrock

Status: Accepted · 30 December 2026 · Replaces the embeddings half of ADR 0011

## Context
Embeddings were the only reason this project needed an AWS account, with IAM
users, keys and billing. The project is also about to have a public demo, where
an unexpected bill matters more.

## Decision
Call **Cloudflare Workers AI** over its REST API. Use **bge-m3** by default and
keep comparing it with **Qwen3 Embedding 0.6B**. Both return 1,024 numbers.

## Why
- **Free daily allowance.** On the free plan, going over it returns an error, not
  a charge. Our use is tiny.
- **No schema change.** The vector column stays `Vector(1024)`.
- **Longer input.** bge-m3 lists a 60,000 token context window, so a contract at
  our 50,000 character limit fits in one call.
- **Less code.** One HTTP call with `httpx`, which the Anthropic SDK already uses.
  It is async, so waiting for a vector no longer blocks other requests.

## What the move required
- Vectors from different models cannot be compared, so the whole knowledge base
  was embedded again. `seed_kb` now embeds first and swaps in one transaction.
- The evals had to run again. Old scores say nothing about a new model.

## Measured on 30 December 2026
18 test questions, top 4 results. MRR is 1.00 when the right guide is always first.

| Split | Model | Recall@4 | MRR |
| --- | --- | --- | --- |
| per_entry | bge-m3 | 1.00 | 1.00 |
| per_entry | qwen3 | 1.00 | 0.97 |
| fixed_window | bge-m3 | 1.00 | 1.00 |
| fixed_window | qwen3 | 1.00 | 0.97 |

The split made no difference, so we keep the simpler one, with bge-m3. The set is
too easy to separate them further.

## Tradeoffs
- One more provider account and token, although simpler than IAM.
- If Cloudflare is down or the allowance is used up, analysis continues without
  citations, as before.
- A long contract is still one vector, so many topics blur together. Embedding it
  section by section is the next improvement.
