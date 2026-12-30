"""Retrieval = "find the knowledge most relevant to this text".

This is the R in RAG. Given some query text (the user's document), we:
  1. Embed the query into a vector (with the SAME model used to embed the KB).
  2. Ask Postgres for the stored chunks whose vectors are CLOSEST to the query
     vector — that's the similarity search, done by pgvector right in SQL.
  3. Collapse the matching chunks down to the unique knowledge ENTRIES they came
     from, best match first, and return the top K.

WHY filter by strategy + model? Vectors are only comparable if they were made the
same way. So we always search within ONE (chunking strategy, embedding model)
combination — the one configured for live use, or the one a comparison run is
testing.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from .embeddings import embed_texts
from .models import KnowledgeChunk
from .schemas import RetrievedKnowledge


async def retrieve(
    session: AsyncSession,
    query_text: str,
    strategy: str,
    model: str,
    k: int = 4,
) -> list[RetrievedKnowledge]:
    """Return up to `k` knowledge entries most relevant to `query_text`."""

    # 1. Embed the query. purpose="query" tells the model this is a search query
    # (matters for Qwen3). embed_texts returns a list; we want the first vector.
    query_vector = (await embed_texts([query_text], model=model, purpose="query"))[0]

    # 2. Build the similarity query. `.cosine_distance(...)` is a pgvector helper:
    # smaller distance = more similar. We only look at chunks from the chosen
    # strategy + model, sort by distance, and grab extra rows (k * 5) so that
    # after we collapse duplicate entries we still have enough to return k.
    distance = KnowledgeChunk.embedding.cosine_distance(query_vector)
    stmt = (
        select(KnowledgeChunk, distance.label("distance"))
        .where(
            KnowledgeChunk.chunking_strategy == strategy,
            KnowledgeChunk.embedding_model == model,
        )
        .options(selectinload(KnowledgeChunk.knowledge))  # also load the parent entry
        .order_by(distance.asc())
        .limit(k * 5)
    )
    rows = (await session.execute(stmt)).all()  # list of (chunk, distance) pairs

    # 3. Collapse chunks -> unique knowledge entries, keeping the best (first) hit.
    results = []
    seen_keys = set()  # remember which entries we've already added
    for chunk, dist in rows:
        entry = chunk.knowledge
        if entry.key in seen_keys:
            continue  # we already have this entry from a closer chunk
        seen_keys.add(entry.key)
        results.append(
            RetrievedKnowledge(
                key=entry.key,
                title=entry.title,
                source=entry.source,
                content=entry.content,
                # cosine distance ~0 (identical) .. 2 (opposite). Turn it into a
                # friendlier "score" where higher = more relevant.
                score=1.0 - float(dist),
            )
        )
        if len(results) >= k:
            break

    return results
