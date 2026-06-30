# 0009 — Next.js stays as the UI + a thin proxy to the service

Status: Accepted · Phase 1

## Context
With the AI logic now in a separate FastAPI service (ADR 0006), the browser needs
to reach it somehow. Either the browser calls the service directly, or it keeps
calling Next.js and Next forwards the request.

## Decision
Keep the browser talking only to same-origin **`/api/*`** routes in Next.js. Those
routes are now thin **proxies** that forward to the FastAPI service
(`FASTAPI_URL`, default `http://localhost:8000`). The Anthropic key is removed
from the Next app entirely and lives only in the service's env.

## Why
- **No CORS, no client config.** The browser hits same-origin `/api/analyze`
  exactly as in Phase 0; the cross-service call happens server-to-server. The UI
  is unchanged.
- **The service's address stays private.** The browser never learns where the
  service lives; only the Next server does. Cleaner security and deployment story.
- **The UI keeps working throughout.** Phase 0's frontend is untouched — same
  request/response shape — so we didn't risk a working app to add a backend.
- **One clear error-normalization point.** The proxy collapses FastAPI's two
  error shapes (`{detail: "..."}` and validation `{detail: [...]}`) into our
  `{error}` shape the UI already understands.

## Alternatives considered
- **Browser → FastAPI directly.** Removes a hop, but forces CORS configuration,
  exposes the service URL to the client, and would mean changing the frontend's
  fetch targets. More moving parts for no real benefit at this stage.
- **A reverse proxy / API gateway in front of both.** Overkill for local Phase 1;
  that kind of routing is a Phase 4 (deploy) concern.

## Tradeoffs
- **An extra network hop** (browser → Next → service). Negligible latency for
  this workload, and it buys same-origin simplicity + a private service.
- **Validation now lives in the service** (Pydantic), so the Next proxy no longer
  re-validates the body. Slightly less defense-in-depth at the Node layer, but
  the single authoritative validator (Pydantic) avoids two schemas drifting. The
  proxy still guards against malformed JSON and an unreachable service.
