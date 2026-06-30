# 0007 — Persist to Postgres, with a normalized three-table schema

Status: Accepted · Phase 1

## Context
Phase 0 was stateless — every analysis vanished when the response was sent. To
learn SQL and to build toward later phases, we need to persist results. We also
need somewhere the eval harness (Phase 3) can read real documents and outputs
from.

## Decision
Persist each analysis to **Postgres**, hosted on **Neon's free tier** for
development. Schema is three normalized tables:

```
documents (1) ──< (many) analyses (1) ──< (many) flagged_clauses
```

- `documents` — the raw input + type + timestamp.
- `analyses` — one run over a document (summary, notes, disclaimer, which model).
- `flagged_clauses` — the per-clause rows for an analysis.

## Why
- **Relational data → relational database.** A document has many clauses; an
  analysis has many flagged clauses. That's a textbook one-to-many, which is
  exactly the SQL we want to learn (foreign keys, joins, cascades).
- **Postgres specifically.** It's the default serious relational DB, what most
  jobs use, and what Phase 2's pgvector extension builds on — so RAG later is an
  extension of the same database, not a new system.
- **Neon for dev.** Managed, free, zero local install, and close to the managed
  AWS RDS for PostgreSQL we'll target in Phase 4 — so the connection model we
  learn now carries forward.
- **Why split `documents` from `analyses`** (instead of one flat table): so the
  same document can be analyzed more than once — a different model, or a re-run.
  Phase 3's evals will compare outputs for the same input, which this makes
  natural. Small extra normalization now, real payoff later.

## Alternatives considered
- **One flat `analyses` table with clauses as JSON.** Simpler, but throws away
  the chance to learn relational modeling and makes per-clause querying (e.g.
  "all red clauses across documents" for evals) awkward. Rejected — the
  relational shape *is* part of the learning goal.
- **SQLite.** Zero-setup and fine locally, but it isn't what the jobs use, has no
  pgvector, and wouldn't carry into Phase 2/4. Postgres is the forward-compatible
  choice.
- **A document/NoSQL store.** The data is inherently relational and we want to
  learn SQL; NoSQL would be the wrong tool for this dataset and this goal.

## Tradeoffs
- A managed dev DB means an external dependency + internet for local work (vs. a
  fully-local SQLite). Accepted for production-likeness and zero install.
- Normalization means reconstructing a result requires a join across three
  tables. That's the cost of the queryability we want, and the repository hides
  it behind one function.
