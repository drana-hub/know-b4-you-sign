# 0005 — Product guardrails live in the system prompt (and snippets are verified)

Status: Accepted · Phase 0

## Context
The product has hard behavioral boundaries that are features, not niceties:
it must not give legal advice or say whether to sign; it must not bluff
(uncertainty → amber + stated); every `originalSnippet` must be verbatim from the
input; and non-agreements must be called out, not force-flagged. These rules
have to be *enforced*, and we have to be able to explain *how*.

## Decision
- Encode every boundary explicitly in the **system prompt** (`lib/prompt.ts`),
  with a severity rubric so red/amber/green mean the same thing every run.
- Keep the prompt in its own file, commented with the *why* of each rule, because
  the prompt is the product logic in Phase 0.
- Don't rely on the prompt alone for the verbatim claim: **verify it in code**.
  After validation, `verifySnippet` checks (whitespace-tolerant) that each quoted
  snippet actually appears in the user's input, and the UI shows that result.

## Why
- **The prompt is where behavior is shaped.** For an LLM product, the guardrails
  *are* the system prompt; putting them anywhere else would be theater.
- **Severity rubric = evaluability.** Defining what red/amber/green mean makes
  output consistent run-to-run and gives Phase 3 a fixed target to score against.
- **Trust, but verify the citation.** A model can claim a quote is verbatim and be
  wrong. The snippet is our grounding/citation, so we check it mechanically
  rather than trusting prose. This is the seed of what RAG formalizes in Phase 2.
- **"No bluffing" is a safety property.** Instructing the model to mark
  uncertainty as amber and state it — rather than inventing confident red flags —
  is what keeps a comprehension tool honest.

## Alternatives considered
- **Post-hoc filtering / regex on the output to enforce tone.** Brittle and
  easy to evade; the behavior should be shaped at generation time.
- **Trust the verbatim instruction without verification.** Rejected — it's the
  one claim we can cheaply check, and checking it is a core trust feature.
- **A separate "is this legal advice?" classifier pass.** Over-engineered for
  Phase 0; the prompt boundary plus the disclaimer field is sufficient now.

## Tradeoffs
- Prompt-encoded rules are not a hard guarantee — a model can still slip. The
  mitigations are the schema (shape), the verbatim check (citation), and the
  always-present `disclaimer` field. Phase 3's eval harness is where we measure
  how often the guardrails actually hold.
- Whitespace-tolerant snippet matching can, in rare cases, mark a genuinely
  verbatim quote as unverified (e.g. exotic unicode/quote characters). We
  surface "couldn't match — double-check" rather than failing hard, which is the
  safe direction for a comprehension aid.
