# know-b4-you-sign

**Know what you're signing before you sign it.**

Paste a document you're about to sign — a rental lease, job offer, insurance
policy, loan agreement, or terms of service — pick its type, and get back:

1. **A plain-English summary** of the whole document.
2. **Flagged clauses, ranked by severity (red / amber / green)** — each with what
   it means in plain words, *why* it's flagged, the **exact verbatim snippet** it
   came from (so you can find it in your copy), and a question you could ask the
   other party.
3. **The model's own caveats** — an overall read, a confidence note on what it
   couldn't assess, and a clear *not legal advice* disclaimer.

It is a **comprehension aid, not legal advice**. It never tells you whether to
sign — think smoke detector, not firefighter.

**[Watch a guided demo](https://www.mindful-engineer.in/projects/know-b4-you-sign)**
that follows a contract through every step in simple words.

## Results

15 made-up contracts with 30 planted risks, run 3 times on 30 December 2026
([raw scores](service/evals/latest_result.json)):

| Check | Score | Pass mark |
| --- | --- | --- |
| Detection recall | 93% (84 of 90) | 90% |
| Detection precision | 99% (1 false alarm) | 85% |
| Retrieval recall | 93% | 90% |
| Explanation quality, judged by Claude Sonnet | 4.6 / 5 | 4.0 |

This is a small set that I wrote myself, so treat the scores as a guide. Every
missed risk was one where the search did not return the right guide.

## Architecture

```
Browser
  └─> Next.js  (UI + thin proxy /api/*)              :3000
        └─> FastAPI service  /analyze, /analyses      :8000   ← Anthropic key lives here
              ├─> Cloudflare Workers AI (turns text into vectors)
              ├─> Claude (Anthropic Python SDK)
              └─> Postgres  (documents → analyses → flagged_clauses)
```

The browser only ever calls same-origin `/api/*` routes; those proxy to the
service server-to-server (no CORS, service URL stays private). The Anthropic key
lives **only** in the service now — it's gone from the Next app entirely. The
Python service has its own README: [`service/README.md`](service/README.md).

---

## How it works (and why each piece)

| Piece | What it does | Why this choice |
| --- | --- | --- |
| **Next.js (App Router) + TypeScript** | The whole app: a React page + a server-side API route. | One deployable unit; the LLM call runs server-side so the API key never reaches the browser. → [ADR 0001](docs/adr/0001-why-nextjs.md) |
| **Tailwind CSS + shadcn-style components** | The UI. | Polished, restrained SaaS look fast and free. Components are hand-placed in the shadcn idiom to keep the dependency surface minimal (no Radix). |
| **FastAPI service (Python)** | Hosts the AI logic + persistence; Next proxies to it. | Python is where the AI/ML ecosystem (and the jobs) live; FastAPI is async + auto-validating. → [ADR 0006](docs/adr/0006-why-python-fastapi-service.md), [ADR 0009](docs/adr/0009-service-topology-next-proxy.md) |
| **Anthropic SDK + Claude Haiku 4.5** | Reads the document, returns the analysis (now in the Python service). | Cheapest capable model (~$0.016/analysis); called only on an explicit Analyze click. → [ADR 0003](docs/adr/0003-why-haiku-model.md) |
| **Structured outputs + Pydantic (+ one retry)** | Forces the model into a known JSON shape, then validates it. | Same defense-in-depth as Phase 0; Pydantic is Python's Zod. → [ADR 0002](docs/adr/0002-structured-output-via-tool-use.md), [ADR 0004](docs/adr/0004-zod-validation-and-retry.md) |
| **Postgres + SQLAlchemy ORM + Alembic** | Persists every analysis; powers the history list. | Relational data → relational DB; job-standard data stack; Neon free tier. → [ADR 0007](docs/adr/0007-why-postgres-and-the-schema.md), [ADR 0008](docs/adr/0008-db-access-layer.md) |
| **Guardrailed system prompt + snippet verification** | Enforces "not legal advice / no bluffing / verbatim snippets"; verifies each quote against the source. | The prompt *is* the product logic; the verbatim quote is our citation, so we check it in code. → [ADR 0005](docs/adr/0005-guardrails-in-system-prompt.md) |
| **Vercel (Hobby)** | Hosts the Next.js site and the Python service. | Free when idle. → [ADR 0019](docs/adr/0019-public-demo-hosting-limits-privacy.md) |

The result shape (single source of truth in [`lib/schema.ts`](lib/schema.ts)):

```ts
{
  documentType: string,
  summary: string,                       // plain English, ~5-8 sentences
  flaggedClauses: Array<{
    id: string,
    title: string,
    severity: "red" | "amber" | "green",
    plainEnglish: string,                // what the clause means
    whyFlagged: string,                  // why it's worth attention
    originalSnippet: string,             // VERBATIM from input, never paraphrased
    suggestedQuestion: string,           // what to ask the other party
    snippetVerified: boolean             // server-side: does the quote appear in the input?
  }>,
  overallRiskNote: string,
  confidenceNote: string,                // where the model is unsure
  disclaimer: string                     // "not legal advice" framing
}
```

(`snippetVerified` is added by the server after validation — it's our check on the
model's verbatim claim, not something the model provides.)

---

## Project layout

```
app/                      # ── Next.js frontend ──
  layout.tsx              # root layout + Inter font
  page.tsx                # the single page (idle | loading | success | error) + history
  globals.css             # Tailwind entry
  api/analyze/route.ts    # POST proxy → FastAPI /analyze
  api/analyses/route.ts   # GET proxy → recent analyses (history list)
  api/analyses/[id]/route.ts  # GET proxy → one stored analysis
components/
  analyze-form.tsx        # textarea + type select + Analyze button
  results-view.tsx        # summary + severity-sorted flags + caveats + disclaimer
  flag-card.tsx           # one clause: severity, plain English, verbatim snippet, question
  history.tsx             # "recent analyses" list (reads from Postgres via the proxy)
  states.tsx              # empty / loading / error states
  ui/                     # small shadcn-style primitives (button, card, badge, …)
lib/
  schema.ts               # frontend types (Severity, EnrichedAnalysisResult, AnalysisSummary…)
  service.ts              # service URL + FastAPI error normalization (server-only)
  doc-types.ts            # the document-type options
  utils.ts                # cn() class-merge helper

service/                  # ── Python FastAPI service (see service/README.md) ──
  app/                    # main, config, schemas, prompt, analyzer, db, models, repository
  migrations/             # Alembic migrations (0001_initial)
  tests/                  # pytest unit tests
docs/
  adr/                    # one Architecture Decision Record per meaningful decision
```

---

## Run it locally

Phase 1 runs **two processes**: the Python service (`:8000`) and the Next app
(`:3000`). Start the service first.

Prerequisites: **Node 18.18+**, **Python 3.12+** + **uv**, an Anthropic API key,
and a Postgres database (a free [Neon](https://neon.tech) project is easiest).

**1. The Python service** — full detail in [`service/README.md`](service/README.md):

```bash
cd service
uv sync                                  # install Python deps
cp .env.example .env                     # then add ANTHROPIC_API_KEY + DATABASE_URL
uv run alembic upgrade head              # create the tables
uv run uvicorn app.main:app --reload --port 8000
```

**2. The Next.js app** (in a second terminal, from the repo root):

```bash
npm install
npm run dev
```

Open <http://localhost:3000>, paste a document, pick a type, press **Analyze** —
and watch it show up in **Recent analyses** below (proof the database round-trip
works).

The Next app no longer needs an Anthropic key. It finds the service at
`http://localhost:8000` by default; override with `FASTAPI_URL` if needed
(create `.env.local` with `FASTAPI_URL=...`).

Useful scripts:

```bash
npm run typecheck                  # frontend type-check (tsc --noEmit)
cd service && uv run pytest        # service unit tests
```

---

## Deploy

Two Vercel projects from this one repository:

| Project | Folder | Settings it needs |
| --- | --- | --- |
| Service (FastAPI) | `service/` | `ANTHROPIC_API_KEY`, `DATABASE_URL`, `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, `PUBLIC_DEMO=true`, `SERVICE_TOKEN` |
| Site (Next.js) | root | `FASTAPI_URL`, `SERVICE_TOKEN` (the same value), `NEXT_PUBLIC_DEMO=true` |

With `PUBLIC_DEMO=true` the service saves no contracts, hides the history, and
allows 3 analyses per visitor and 20 in total per day.

---

## Cost

The only spend is LLM tokens. Haiku 4.5 is $1.00 / 1M input and $5.00 / 1M output
tokens; a typical analysis is roughly **$0.016**. The API is called only on an
explicit Analyze click, and input is length-capped (50–50,000 characters) before
any tokens are spent. Hosting on Vercel Hobby is free.

---

## Roadmap

- **Phase 0** — ✅ Single Next.js app: paste → analyze → structured result.
- **Phase 1** — ✅ AI logic in a Python **FastAPI** service; **Postgres**
  persistence (SQLAlchemy + Alembic); history view.
- **Phase 2** — ✅ **RAG**: a curated clause knowledge base embedded with **Cloudflare
  Workers AI** (originally Amazon Bedrock, see [ADR 0018](docs/adr/0018-cloudflare-workers-ai-embeddings.md)), stored in **pgvector**, retrieved to ground each flag with
  citations; plus a script comparing 2 chunking strategies × 2 embedding models.
- **Phase 3** — ✅ An **eval harness** (planted risky clauses; detection
  precision/recall/F1; retrieval recall; an LLM-judge for explanation quality; a
  pass/fail gate) **+ a GitHub Actions regression gate** that runs it on every PR
  to `main`. (Push to GitHub + add repo secrets to activate it.)
- **Phase 4** — Public demo: the site and the service run on **Vercel**, with
  Postgres on **Neon**. Daily limits protect the bill and nothing is stored.

---

## Disclaimer

know-b4-you-sign explains documents in plain language and points out clauses
worth attention. It is **not legal advice**, it does not tell you whether to
sign, and it can miss things. For anything important, have a qualified
professional review it.
