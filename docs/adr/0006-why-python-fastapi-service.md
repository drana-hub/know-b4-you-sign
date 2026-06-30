# 0006 — Move the AI logic into a Python FastAPI service

Status: Accepted · Phase 1

## Context
Phase 0 ran the LLM call inside the Next.js route handler (TypeScript). The
roadmap's goal for Phase 1 is to learn the stack those AI/ML roles actually use —
Python, FastAPI, SQL — and to create a clean home for AI logic that will keep
growing (RAG, evals, model routing in later phases).

## Decision
Extract the analysis logic into a standalone **Python FastAPI** service that
Next.js calls. The service owns the Claude call, validation, retry, and
snippet verification (all ported from Phase 0), and now also persistence.

## Why
- **The ecosystem lives in Python.** Embeddings, vector stores, eval tooling, and
  most ML libraries are Python-first. Putting the AI logic there now means
  Phases 2–3 (RAG, evals) don't require another rewrite.
- **FastAPI is the right Python web framework here.** Async (matches the
  I/O-bound LLM call), automatic request validation from type hints, and a free
  interactive API explorer at `/docs`.
- **Pydantic ≈ Zod.** The validation concept transfers directly from Phase 0:
  define the shape once, validate at the boundary. Low conceptual cost to move.
- **Separation of concerns.** Next becomes purely the UI + a proxy; the service
  is purely AI + data. Each can later scale, deploy, and be tested on its own
  (Phase 4 containerizes the service).

## Alternatives considered
- **Keep everything in Next.js / add AI logic in TS.** Works, but the AI/ML job
  market and tooling are Python; staying in TS would mean learning none of the
  target stack and rewriting later anyway.
- **Flask / Django.** Flask is sync-first (awkward for async LLM calls without
  extra setup); Django is a heavy full-stack framework we don't need for a JSON
  API. FastAPI is the modern, async, lightweight fit.
- **A serverless Python function instead of a long-running service.** Fine for
  Phase 0-sized work, but a persistent service is a better base for DB
  connection pooling and the stateful pieces coming in later phases.

## Tradeoffs
- **Two processes in development** (Next on :3000, FastAPI on :8000). More to run;
  mitigated by clear README steps and the proxy keeping the UI unchanged.
- **A second language in the repo.** Deliberate — learning Python is a Phase 1
  goal, not an accident.
- **Network hop** between Next and the service adds a little latency. Negligible
  for this workload and worth it for the separation.
