# 0004 — Validate with Zod and retry once on failure

Status: Accepted · Phase 0

## Context
Even with API-level structured outputs (ADR 0002), an LLM response can still be
unusable: truncated JSON, a refusal, or a shape that doesn't match what the UI
expects. We must never render unvalidated model output, and we want a graceful
recovery from the occasional bad generation.

## Decision
In `lib/anthropic.ts`, after each model call:
1. `JSON.parse` the response, then validate it with the Zod schema.
2. If parse **or** validation fails, **retry once** (a fresh generation usually
   succeeds).
3. If the second attempt also fails, throw a typed `AnalyzeError` with a clean,
   user-safe message. The route turns that into a 502 + friendly error state.

Request input is *also* validated with Zod at the route boundary (length bounds,
required fields) before any tokens are spent.

## Why
- **Trust boundary discipline.** Model output is untrusted input. Zod is the
  gate; nothing reaches the UI without passing it.
- **Cheap resilience.** A single retry absorbs the rare transient malformed
  response without a complex backoff loop. Two strikes → honest failure rather
  than a spinner or a crash.
- **Type safety downstream.** A successful `parse` yields a fully typed result,
  so the UI code has no `any` and no defensive null-checking of model fields.
- **Cost guardrail.** Validating the *request* first (min 50 / max 50,000 chars)
  means a junk or oversized paste is rejected before it costs a token.

## Alternatives considered
- **No retry (fail on first bad parse).** Simpler, but throws away an easy,
  high-value recovery for a stochastic system.
- **Many retries with exponential backoff.** Overkill for Phase 0 parse failures
  (distinct from network 429/5xx, which the SDK already retries internally). One
  retry is the right amount of effort here.
- **Trust the structured-output guarantee and skip Zod.** Rejected — it conflates
  "usually well-formed" with "guaranteed safe to render," and gives us no typed
  result either.

## Tradeoffs
- A retry doubles latency and cost in the failure case. Acceptable: failures are
  rare and the alternative is a dead-end error for the user.
- We surface a single generic message on repeated failure rather than the raw
  validation error. We log the real cause server-side; users get a clean message.
