# know-b4-you-sign — analysis service (Phase 1)

A Python **FastAPI** service that does the AI work for know-b4-you-sign: it sends
a document to Claude, validates the structured result, verifies the verbatim
snippets, and **persists** everything to **Postgres**. The Next.js app calls this
service through a server-side proxy (see the root README).

## What's in here

| Path | What it is |
| --- | --- |
| `app/main.py` | FastAPI app + routes (`/analyze`, `/analyses`, `/analyses/{id}`, `/health`) |
| `app/schemas.py` | Pydantic models (Python's Zod) + the JSON schema sent to Claude + snippet verify |
| `app/prompt.py` | the guardrailed system prompt (ported from Phase 0) |
| `app/analyzer.py` | the Claude call + validate + retry + snippet verification |
| `app/models.py` | SQLAlchemy ORM tables (`documents`, `analyses`, `flagged_clauses`) |
| `app/repository.py` | all DB reads/writes |
| `app/db.py` / `app/config.py` | engine/session + typed settings |
| `migrations/` | Alembic migrations (initial schema in `versions/0001_initial.py`) |
| `tests/` | pytest unit tests (snippet verify, schema aliases) |

## Prerequisites

- **Python 3.12+**
- **uv** (fast Python package manager). Install it:
  ```bash
  curl -LsSf https://astral.sh/uv/install.sh | sh
  ```
  (uv can manage Python itself, so you don't need to install Python separately —
  `uv` will fetch 3.12 if needed. `pip + venv` also works if you prefer; see the
  note at the bottom.)
- A **Postgres** database. Recommended: a free **Neon** project
  (<https://neon.tech>) — create one, copy its connection string.

## Setup

```bash
cd service

# 1. Install dependencies (creates .venv, installs from pyproject.toml)
uv sync

# 2. Configure secrets
cp .env.example .env
#    then edit .env:
#      ANTHROPIC_API_KEY = your (rotated!) key
#      DATABASE_URL      = the connection string Neon gave you, pasted verbatim

# 3. Create the database tables (runs the Alembic migration)
uv run alembic upgrade head

# 4. Start the service (auto-reloads on change)
uv run uvicorn app.main:app --reload --port 8000
```

Service is now at <http://localhost:8000>. Open <http://localhost:8000/docs> for
the interactive API explorer FastAPI generates for free.

## Verify it's healthy

```bash
curl http://localhost:8000/health           # -> {"status":"ok"}
```

## Run the tests

```bash
uv run pytest            # the snippet-verify + schema-alias tests (no DB/network needed)
```

## Phase 2 (RAG) — knowledge base + embeddings via Cloudflare Workers AI

The clause **knowledge base** is stored as vectors in Postgres (pgvector). The
vectors come from **Cloudflare Workers AI**, which has a free daily allowance.

### One-time setup

1. Open <https://dash.cloudflare.com>, then **Workers AI → Use REST API**.
2. Choose **Create a Workers AI API Token**, and copy the token and Account ID.
3. Put both in `service/.env` as `CLOUDFLARE_API_TOKEN` and `CLOUDFLARE_ACCOUNT_ID`.

### Build the knowledge base

```bash
uv sync                                # install the dependencies
uv run alembic upgrade head            # migration 0002: enable pgvector + new tables
uv run python -m app.seed_kb           # chunk + embed the KB (calls Cloudflare)
```

### Run the comparison experiment (which chunking + model retrieves best)

```bash
uv run python -m app.compare_retrieval
```

This runs a labelled set of test clauses through all four combinations
(2 chunking strategies × 2 embedding models) and prints recall@k and MRR. Set
the winner as `retrieval_strategy` and `retrieval_model` in `app/config.py`.

The live `/analyze` endpoint uses that combination to retrieve knowledge, ground
each flag, and attach citations.

## Phase 3 (evals) — measure quality + guard against regressions

The eval harness (`evals/`) runs the real pipeline over a labelled set of test
contracts with **planted** risky clauses, and scores it three ways:

- **detection precision / recall / F1** — did we flag the right clause types?
- **retrieval recall** — did retrieval surface the right knowledge per clause?
- **explanation quality** — an LLM judge (Claude Sonnet) scores each explanation
  1–5 against a rubric.

Run it (needs the KB seeded + Cloudflare/Anthropic working, since it calls the real
pipeline):

```bash
uv run python -m evals.run_eval
```

It prints a per-document table, a scorecard and a pass/fail gate, and saves the
scores in `evals/latest_result.json`. The process exits `0` if every check passes and `1` if
any fails — that exit code is what the CI regression gate (Phase 3b) will use to
block a change that drops quality. Tune the thresholds at the top of
`evals/run_eval.py`. Add cases to `evals/dataset.py` to make the eval stronger.

## Endpoints

| Method | Path | Purpose |
| --- | --- | --- |
| `GET`  | `/health` | liveness check |
| `POST` | `/analyze` | `{documentText, documentType}` → analysis (and persists it) |
| `GET`  | `/analyses` | recent analyses (history list) |
| `GET`  | `/analyses/{id}` | one full stored analysis |

## How config works (worth understanding)

You set **one** `DATABASE_URL`. `app/config.py` derives two URLs from it:
- `postgresql+asyncpg://…` for the app (async), with SSL passed via connect args.
- `postgresql+psycopg://…` for Alembic (sync migrations).

This is why you paste Neon's string verbatim and everything else is handled. See
`docs/adr/0008` for why migrations run sync while the app runs async.

## Working with the schema later

After you change a model in `app/models.py`:
```bash
uv run alembic revision --autogenerate -m "describe the change"
uv run alembic upgrade head
```
Always read the generated migration before applying it — autogenerate is a draft,
not gospel.

## Prefer pip over uv?

```bash
python3 -m venv .venv && source .venv/bin/activate
pip install -e .                 # installs the project + its dependencies
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
