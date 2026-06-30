# 0013 — Per-flag citations, verified against what we retrieved

Status: Accepted · Phase 2

## Context
RAG is only valuable to the user if the grounding is visible and trustworthy. We
need each flag to show *which* knowledge entries support it — and we must not let
the model invent citations any more than we let it invent verbatim snippets.

## Decision
- The retrieved knowledge entries are injected into the prompt, each with a
  `[key]`. The model returns, per flag, a `references` array of those keys.
- Server-side, we **resolve and verify** those keys: we keep only keys that were
  actually in the retrieved set (dropping any the model made up), and turn them
  into full `{key, title, source}` citations.
- Citations are **persisted** (a JSON column on `flagged_clauses`, named
  `citations` in the DB) so they appear in history too, and shown in the UI under
  a "Grounded by" section per flag.

## Why
- **Same trust discipline as snippet verification.** Phase 0 verifies the
  verbatim quote against the input; Phase 2 verifies cited keys against what we
  retrieved. The model proposes; the server checks. A hallucinated citation is
  silently dropped rather than shown.
- **Keys, not free text.** Asking the model for entry *keys* (a closed set we
  provided) rather than prose citations makes verification a simple membership
  check and keeps the link back to the source exact.
- **Persisted so history is complete.** A stored analysis should look identical
  when reloaded, citations included — so they live in the database, not just the
  live response.
- **Graceful degradation.** If retrieval fails (AWS not configured, KB not
  seeded), the prompt simply has no reference section, flags come back with empty
  `references`, and the app still works. RAG enhances the product without being a
  single point of failure.

## Alternatives considered
- **Let the model cite in free prose.** Unverifiable and easy to fabricate;
  rejected for the same reason we don't trust unverified snippets.
- **A normalized `clause_references` child table.** More "correct" relationally
  and queryable on its own, but more schema + joins for display-only data. A JSON
  column is the pragmatic Phase-2 choice; the child table is the upgrade if we
  ever need to query citations independently.
- **Don't persist citations (live-only).** Simpler, but history would lose the
  grounding — an inconsistent experience. Persisting is worth one JSON column.

## Tradeoffs
- **JSON column = less queryable.** We can't easily ask "which flags cited entry
  X" without scanning JSON. Acceptable; we don't need that query yet.
- **The model can still under- or over-cite** within the provided set. Verifying
  membership bounds the damage (no invented sources), but ranking/selection
  quality ultimately rides on retrieval (ADR 0012) and the KB content.
- **Reserved-word footgun avoided.** The DB column is `citations`, not
  `references` (a SQL keyword), while the Python/API field stays `references`.
