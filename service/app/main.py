"""The web server — this is the file uvicorn runs.

NEW TO PYTHON / FastAPI? The two ideas to grasp here:

  1. DECORATORS. A line starting with `@` just above a function "wraps" it.
     `@app.post("/analyze")` means "when a POST request hits /analyze, run the
     function below". The function name doesn't matter to the URL; the decorator
     does.

  2. DEPENDENCY INJECTION. `session: AsyncSession = Depends(get_session)` tells
     FastAPI: "before running this function, call get_session(), and pass its
     result in as `session`." FastAPI wires it up for us — we just ask for what
     we need.

FastAPI also reads the type hints to validate input automatically, and (because
of `response_model=...`) to shape the output. Bonus: it generates a live API
explorer at http://localhost:8000/docs.
"""

import logging
import uuid

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.ext.asyncio import AsyncSession

from .analyzer import AnalyzeError, analyze_document
from .config import settings
from .db import get_session
from . import repository, retrieval
from .schemas import AnalysisSummary, AnalyzeRequest, EnrichedAnalysisResult

# Send INFO-level (and worse) log messages to the console.
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("api")

# `app` is the application object. Decorating functions with `@app.get/@app.post`
# attaches them as routes.
app = FastAPI(title="know-b4-you-sign service", version="0.1.0")

# Middleware runs around every request. CORS controls which browser origins may
# call this API directly. (Our Next proxy calls server-to-server and doesn't need
# this, but it's handy for poking the API from the browser during development.)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["*"],
    allow_headers=["*"],
)


# A tiny "is the server alive?" endpoint. Visiting GET /health returns this dict,
# which FastAPI converts to JSON: {"status": "ok"}.
@app.get("/health")
async def health() -> dict[str, str]:
    return {"status": "ok"}


# The main endpoint. `response_model=EnrichedAnalysisResult` makes FastAPI shape
# the response to that schema (and serialize it as camelCase for the frontend).
@app.post("/analyze", response_model=EnrichedAnalysisResult)
async def analyze(
    body: AnalyzeRequest,  # FastAPI validates the JSON body into this for us
    session: AsyncSession = Depends(get_session),  # a DB session, injected
) -> EnrichedAnalysisResult:
    # 1. RAG retrieval: find knowledge-base entries relevant to this document so
    # the analysis can be grounded and cited. If this fails (e.g. AWS/Bedrock not
    # set up yet, or the knowledge base isn't seeded), we log it and carry on with
    # an empty list — the analysis still works, just without grounding.
    retrieved = []
    try:
        retrieved = await retrieval.retrieve(
            session,
            query_text=body.document_text,
            strategy=settings.retrieval_strategy,
            model=settings.retrieval_model,
            k=settings.retrieval_top_k,
        )
    except Exception:
        logger.exception("retrieval failed; analyzing without grounding")

    # 2. Run the analysis (talk to Claude, validate, verify snippets, resolve refs).
    try:
        result = await analyze_document(body.document_text, body.document_type, retrieved)
    except AnalyzeError as exc:
        # A known, user-safe failure. Turn it into HTTP 502 with a clean message.
        # FastAPI sends back {"detail": "<message>"}.
        raise HTTPException(status_code=502, detail=str(exc)) from exc

    # 2. Try to save it. If saving fails, we DON'T fail the user's request — the
    # analysis itself succeeded, it just won't show up in history. We log the
    # problem and carry on. (`except Exception` catches any error here.)
    try:
        await repository.save_analysis(
            session,
            document_text=body.document_text,
            document_type=body.document_type,
            model=settings.model_name,
            result=result,
        )
    except Exception:
        logger.exception("failed to persist analysis")

    # 3. Return the result. FastAPI turns it into JSON for the frontend.
    return result


# History list: GET /analyses -> the recent analyses.
@app.get("/analyses", response_model=list[AnalysisSummary])
async def list_analyses(
    session: AsyncSession = Depends(get_session),
) -> list[AnalysisSummary]:
    return await repository.list_recent_analyses(session)


# One stored analysis: GET /analyses/<some-uuid>. FastAPI checks the URL piece is
# a real UUID before this even runs; if not, it returns an error automatically.
@app.get("/analyses/{analysis_id}", response_model=EnrichedAnalysisResult)
async def get_analysis(
    analysis_id: uuid.UUID,
    session: AsyncSession = Depends(get_session),
) -> EnrichedAnalysisResult:
    result = await repository.get_analysis(session, analysis_id)
    if result is None:
        # No analysis with that id -> HTTP 404 Not Found.
        raise HTTPException(status_code=404, detail="Analysis not found.")
    return result
