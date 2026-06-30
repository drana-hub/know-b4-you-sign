# 0002 — Structured output via JSON schema, validated with Zod (defense in depth)

Status: Accepted · Phase 0

## Context
The result has to be *rendered* (severity cards, snippets, questions) and,
later, *evaluated* by an automated harness (Phase 3). Free-form prose can't be
reliably parsed into UI components, and it can't be scored mechanically. We need
the model's output to arrive in a known, validated shape.

## Decision
Constrain the model's output at two boundaries:
1. **At the API boundary** — pass `output_config.format` with our JSON schema so
   Claude is constrained to emit JSON in that shape (structured outputs).
2. **At our app boundary** — `JSON.parse` then validate with a **Zod** schema
   before anything is rendered. On failure, retry once, then surface a clean
   error (see ADR 0004).

The Zod schema (`lib/schema.ts`) is the single source of truth: it both
validates the response and derives the TypeScript type the UI consumes.

## Why
- **Renderable.** A guaranteed shape means the UI maps over `flaggedClauses`
  with full type safety instead of regexing prose.
- **Evaluable.** A fixed schema is what makes Phase 3's precision/recall metrics
  possible — you can't diff free text against a gold label.
- **Defense in depth.** Constraining at the API reduces malformed output;
  validating with Zod means we *never* trust unvalidated model output, even if a
  future model or a refusal slips something odd through. Belt and braces.
- **One shape, defined once.** Deriving the TS type from Zod removes the classic
  drift between "what the validator checks" and "what the UI assumes."

## Alternatives considered
- **Prompt-only JSON (ask for JSON, hope).** Simpler, more model-agnostic, and it
  exercises the retry path harder — but it leans entirely on the prompt and our
  validator with no API-level guarantee. We kept the validator + retry from this
  approach and *added* the API-level constraint on top.
- **Tool-use / function calling for structure.** A valid alternative way to force
  shape; `output_config.format` is the more direct fit when we just want a typed
  result back (not a tool the model "calls"). Mechanically similar guarantee.
- **Generate the JSON schema from Zod (`zod-to-json-schema`).** Avoids hand-
  keeping two schemas, but adds a dependency for a shape that's small and stable
  in Phase 0. Revisit if the schema grows.

## Tradeoffs
- We maintain the shape in two forms (Zod + a hand-written JSON schema). Accepted
  for clarity in Phase 0; the `zod-to-json-schema` upgrade is noted.
- Structure can't guarantee *content* fidelity — e.g. a verbatim snippet. That's
  handled separately by server-side verification (see ADR 0005 / `verifySnippet`).
