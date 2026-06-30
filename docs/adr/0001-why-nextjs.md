# 0001 — Next.js (App Router) + TypeScript as the whole stack

Status: Accepted · Phase 0

## Context
Phase 0 must be a clickable, deployable web app that takes pasted text, calls an
LLM, and renders structured results — built fast, at near-zero cost, by someone
strongest in Node/TypeScript. Crucially, the LLM call needs a secret API key
that must never reach the browser.

## Decision
Build the entire thing as one Next.js (App Router) + TypeScript application. The
UI is a React page; the LLM call lives in a server-side Route Handler
(`app/api/analyze/route.ts`). One repo, one deploy.

## Why
- **Key safety for free.** A Route Handler runs only on the server, so
  `ANTHROPIC_API_KEY` (read from env) never enters the client bundle. This is the
  single most important architectural property of Phase 0 and Next gives it to us
  without standing up a separate backend.
- **One deployable unit.** Frontend + backend ship together to Vercel with no
  glue, no CORS, no second service to host. Matches the "smallest thing that
  ships" goal.
- **Plays to existing strength.** Node/TypeScript throughout means time goes into
  the actual problem (prompt + structure + UX), not learning a new runtime.
- **A clean seam for later phases.** The Route Handler is a natural boundary to
  later swap for a call out to a Python/FastAPI service (Phase 1) without
  touching the UI.

## Alternatives considered
- **Separate React SPA + standalone API (Express/Nest).** More moving parts, a
  second deploy, CORS, and no Phase-0 benefit. Rejected as premature.
- **Client-only app calling Anthropic directly.** Would leak the API key into the
  browser. Disqualified outright.
- **Plain serverless function + static frontend.** Essentially what Next gives
  us, but hand-wired. Next is the batteries-included version.

## Tradeoffs
- We adopt Next's conventions (App Router, server vs client components), which is
  a learning surface of its own.
- Vendor-flavored deploy story (Vercel) — acceptable for a free Phase 0; Phase 4
  deliberately revisits portability (Docker/AWS).
