# 0008 — SQLAlchemy ORM (async) + Alembic for data access and migrations

Status: Accepted · Phase 1

## Context
With Postgres chosen (ADR 0007), we need a way to talk to it from Python and a
way to version schema changes. The options span a spectrum from "write every
query by hand" to "let an ORM write the SQL."

## Decision
Use **SQLAlchemy 2.0 ORM** in async mode (over `asyncpg`) for data access, and
**Alembic** for migrations. Migrations run with a **sync** driver (`psycopg`)
even though the app is async — the standard, lower-friction setup. A single
`DATABASE_URL` is normalized into both an async and a sync URL in `config.py`.

## Why
- **Job-standard stack.** SQLAlchemy + Alembic is the most common Python data
  layer in production codebases — the best résumé match for the target roles.
- **Typed models that double as the schema.** SQLAlchemy 2.0's `Mapped[...]`
  models are the single source of truth Alembic reads to generate migrations.
- **Migrations as version control for the database.** Alembic gives ordered,
  reversible schema changes — a core professional skill, and what Phase 4's CI
  will run on deploy.
- **Async end to end.** The app's DB calls are async like the LLM call, so a slow
  query doesn't block the event loop.
- **Sync migrations on purpose.** Async Alembic is fiddly; the migration tool
  doesn't need to be async. Running migrations with psycopg keeps that path
  simple while the app stays async with asyncpg. Documented in `config.py`.

## Alternatives considered
- **Raw SQL + asyncpg.** Maximum SQL learning and full transparency, and tempting
  given the "Learn SQL" goal. Rejected as the default because the job market
  overwhelmingly expects an ORM, and Alembic's migration workflow is itself a
  skill worth having. We still *see* the SQL (turn on `echo=True`, read the
  Alembic-generated DDL), so the learning isn't lost — and dropping to raw SQL
  for a hot query later is an easy, well-understood escape hatch.
- **SQLAlchemy Core (expression language) without the ORM.** A reasonable middle
  path, but the ORM is the more common interview/job expectation and models the
  data more naturally for this schema.

## Tradeoffs
- **The ORM hides SQL.** That's the point (productivity) and the cost (less raw-
  SQL fluency). Mitigations: `echo=True` to see emitted SQL, and reading the
  hand-written initial migration. If a query needs hand-tuning, SQLAlchemy lets
  us drop to Core/raw SQL for just that query.
- **Two DB drivers installed** (asyncpg for the app, psycopg for Alembic). A
  small dependency cost for a much simpler migration setup.
- **Async adds concepts** (sessions, `await`, greenlets under the hood). More to
  learn, but it's the modern FastAPI norm and worth it.
