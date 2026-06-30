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

## Phase 2 (RAG) — knowledge base + embeddings via AWS Bedrock

Phase 2 adds a clause **knowledge base** stored as vectors in Postgres (pgvector),
embedded with **Amazon Bedrock**. This part needs AWS set up once.

### One-time AWS setup

1. **Have an AWS account** and the **AWS CLI** installed
   (`brew install awscli`, or see aws.amazon.com/cli).
2. **Model access is now automatic** (AWS retired the old "Model access" page).
   Serverless models enable themselves the first time you invoke them in a region,
   so there's nothing to pre-enable — the first call from `seed_kb` does it. Two
   things to know:
   - **Titan v2** (Amazon) enables instantly on first use.
   - **Cohere Embed** is an AWS **Marketplace** model: it auto-enables on first use
     **only if your IAM identity has AWS Marketplace permissions**. An admin/root
     user already has these; a restricted user may need a policy like
     `AWSMarketplaceManageSubscriptions` (or just run the first invocation as an
     admin).
   Make sure you invoke in the region your config uses (default `us-west-2`).
3. **Configure credentials** so boto3 can authenticate:
   ```bash
   aws configure
   #   AWS Access Key ID:     <from an IAM user with Bedrock access>
   #   AWS Secret Access Key: <...>
   #   Default region name:   us-west-2
   #   Default output format: json
   ```
   The IAM user needs permission for Bedrock (the `AmazonBedrockFullAccess`
   policy is the simplest for now; we'll tighten this in Phase 4).

   > Credentials live in `~/.aws/` (managed by `aws configure`), NOT in our
   > `.env`. Only the *region* is in our config (`AWS_REGION`, default
   > `us-west-2`) — override it in `.env` if you enabled the models elsewhere.

### Build the knowledge base

```bash
uv sync                                # install the new deps (boto3, pgvector)
uv run alembic upgrade head            # migration 0002: enable pgvector + new tables
uv run python -m app.seed_kb           # chunk + embed the KB (calls Bedrock)
```

`seed_kb` prints a summary like:

```
Inserted 21 knowledge entries.
Embedding 21 chunks (strategy='per_entry', model='titan') via Bedrock ...
  stored 21 chunks; vector length = 1024
...
Done. Chunks stored per combination:
  per_entry     x titan   -> 21 chunks
  per_entry     x cohere  -> 21 chunks
  fixed_window  x titan   -> 38 chunks
  fixed_window  x cohere  -> 38 chunks
```

Seeing `vector length = 1024` confirms Bedrock embeddings are flowing into your
database.

### Run the comparison experiment (which chunking + model retrieves best)

```bash
uv run python -m app.compare_retrieval
```

This runs a labelled set of test clauses through all four combinations
(2 chunking strategies × 2 embedding models) and prints recall@k + MRR, e.g.:

```
strategy      model    recall@4   MRR
----------------------------------------
per_entry     titan    0.89       0.81
per_entry     cohere   0.94       0.88
fixed_window  titan    0.83       0.74
fixed_window  cohere   0.89       0.79
----------------------------------------

Best combination: strategy='per_entry', model='cohere'.
```

(Your numbers will vary.) Then set the winner in `app/config.py` (or `.env`):

```
RETRIEVAL_STRATEGY=per_entry
RETRIEVAL_MODEL=cohere
```

The live `/analyze` endpoint uses that combination to retrieve knowledge, ground
each flag, and attach citations.

## Phase 3 (evals) — measure quality + guard against regressions

The eval harness (`evals/`) runs the real pipeline over a labelled set of test
contracts with **planted** risky clauses, and scores it three ways:

- **detection precision / recall / F1** — did we flag the right clause types?
- **retrieval recall** — did retrieval surface the right knowledge per clause?
- **explanation quality** — an LLM judge (Claude Sonnet) scores each explanation
  1–5 against a rubric.

Run it (needs the KB seeded + AWS/Anthropic working, since it calls the real
pipeline):

```bash
uv run python -m evals.run_eval
```

It prints a per-document table and an overall scorecard, then a **gate**:

```
=== OVERALL ===
Detection precision  : 0.83   (TP=29 FP=6 FN=4)
Detection recall     : 0.88
Detection F1         : 0.85
Retrieval recall     : 0.94   (33/35 planted clauses retrieved)
Explanation quality  : 4.10 / 5   (judged 31 flags)

=== GATE ===
  PASS  detection recall
  PASS  detection precision
  PASS  retrieval recall
  PASS  explanation quality

ALL CHECKS PASSED ✅
```

(Your numbers will vary.) The process exits `0` if every check passes and `1` if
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
