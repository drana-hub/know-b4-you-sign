"""Seed script: load the knowledge base into Postgres and build its embeddings.

Run it (from the service/ folder) with:

    uv run python -m app.seed_kb

What it does, step by step:
  1. For each of the 4 combinations (2 chunking strategies x 2 embedding models),
     splits every entry's text and sends the pieces to Cloudflare for embeddings.
  2. Replaces the old knowledge with the new in one transaction, so a failure
     half way never leaves an empty knowledge base.
  3. Prints a summary so you can confirm everything landed.

NEW TO PYTHON?
  - `asyncio.run(main())` is how we start an async program from a plain script.
  - `enumerate(list)` loops giving you (position, item) pairs: 0,a then 1,b ...
  - `",".join(list_of_strings)` glues a list into one comma-separated string.
"""

import asyncio

from sqlalchemy import delete

from .chunking import CHUNKING_STRATEGIES, chunk_text
from .db import SessionLocal
from .embeddings import EMBEDDING_MODELS, embed_texts
from .knowledge.clause_knowledge import CLAUSE_KNOWLEDGE
from .models import ClauseKnowledge, KnowledgeChunk


async def main() -> None:
    # --- 1. Embed everything FIRST -----------------------------------------
    # If Cloudflare fails here, the knowledge already in the database is untouched.
    batches = []  # one (strategy, model, pieces, vectors) per combination
    for strategy in CHUNKING_STRATEGIES:
        pieces = []  # (entry key, position within the entry, chunk text)
        for item in CLAUSE_KNOWLEDGE:
            for position, piece in enumerate(chunk_text(item["content"], strategy)):
                pieces.append((item["key"], position, piece))

        for model in EMBEDDING_MODELS:
            print(f"Embedding {len(pieces)} chunks ({strategy} x {model}) ...", flush=True)
            vectors = await embed_texts([p[2] for p in pieces], model=model, purpose="document")
            batches.append((strategy, model, pieces, vectors))

    # --- 2. Swap old for new in ONE transaction ----------------------------
    # `session.begin()` commits at the end, or undoes everything on an error.
    async with SessionLocal() as session, session.begin():
        # Deleting the parent rows cascades to the chunk rows (ON DELETE CASCADE).
        await session.execute(delete(ClauseKnowledge))

        entries = {}  # key -> database row, so each chunk can find its owner
        for item in CLAUSE_KNOWLEDGE:
            entry = ClauseKnowledge(
                key=item["key"],
                title=item["title"],
                applies_to=",".join(item["applies_to"]),  # list -> "a,b,c"
                severity_hint=item["severity_hint"],
                source=item["source"],
                content=item["content"],
            )
            session.add(entry)
            entries[item["key"]] = entry
        await session.flush()  # sends the rows, which fills in each entry.id

        for strategy, model, pieces, vectors in batches:
            for (key, position, piece), vector in zip(pieces, vectors, strict=True):
                session.add(
                    KnowledgeChunk(
                        knowledge_id=entries[key].id,
                        chunking_strategy=strategy,
                        embedding_model=model,
                        chunk_index=position,
                        chunk_text=piece,
                        embedding=vector,
                    )
                )

    print(f"\nDone. {len(entries)} knowledge entries. Chunks per combination:")
    for strategy, model, pieces, vectors in batches:
        print(f"  {strategy:13s} x {model:7s} -> {len(pieces)} chunks, {len(vectors[0])} numbers each")


# This line means "only run main() if this file is executed directly" (which is
# what `python -m app.seed_kb` does), not if it's imported elsewhere.
if __name__ == "__main__":
    asyncio.run(main())
