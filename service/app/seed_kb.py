"""Seed script: load the knowledge base into Postgres and build its embeddings.

Run it (from the service/ folder) with:

    uv run python -m app.seed_kb

What it does, step by step:
  1. Clears any existing knowledge (so re-running gives a clean rebuild).
  2. Inserts the curated entries from app/knowledge/clause_knowledge.py.
  3. For each of the 4 combinations (2 chunking strategies x 2 embedding models):
       - chunk every entry's text,
       - send the chunks to Bedrock to get embeddings,
       - store one row per chunk (tagged with the strategy + model used).
  4. Prints a summary so you can confirm everything landed.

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
    # `async with` opens a database session and closes it when the block ends.
    async with SessionLocal() as session:
        # --- 1. Clear existing knowledge -----------------------------------
        # Deleting the parent rows cascades to the chunk rows (ON DELETE CASCADE).
        await session.execute(delete(ClauseKnowledge))
        await session.commit()

        # --- 2. Insert the curated entries ---------------------------------
        entries = []  # we keep the inserted objects so we can use their ids next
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
            entries.append(entry)
        await session.commit()  # after this, each entry.id is filled in
        print(f"Inserted {len(entries)} knowledge entries.")

        # --- 3. Build chunks + embeddings for all 4 combinations -----------
        counts = {}  # remember how many chunks we stored per (strategy, model)

        for strategy in CHUNKING_STRATEGIES:
            # Build this strategy's chunk list ONCE (it's the same regardless of
            # which embedding model we then use). We keep two parallel lists:
            # the texts to embed, and a note of which entry + position each came from.
            chunk_texts = []
            chunk_owner_id = []  # which knowledge entry this chunk belongs to
            chunk_position = []  # 0, 1, 2 ... within that entry

            for entry in entries:
                pieces = chunk_text(entry.content, strategy)
                for position, piece in enumerate(pieces):
                    chunk_texts.append(piece)
                    chunk_owner_id.append(entry.id)
                    chunk_position.append(position)

            for model in EMBEDDING_MODELS:
                print(
                    f"Embedding {len(chunk_texts)} chunks "
                    f"(strategy='{strategy}', model='{model}') via Bedrock ..."
                )
                # Send all the chunk texts to Bedrock and get one vector each.
                vectors = embed_texts(chunk_texts, model=model, purpose="document")

                # Store one KnowledgeChunk row per chunk. We loop by index so we can
                # line up the text, its owner, its position, and its vector.
                for i in range(len(chunk_texts)):
                    row = KnowledgeChunk(
                        knowledge_id=chunk_owner_id[i],
                        chunking_strategy=strategy,
                        embedding_model=model,
                        chunk_index=chunk_position[i],
                        chunk_text=chunk_texts[i],
                        embedding=vectors[i],
                    )
                    session.add(row)

                await session.commit()
                counts[(strategy, model)] = len(chunk_texts)
                # Confirm the embedding length matches what we expect (1024).
                example_len = len(vectors[0]) if len(vectors) > 0 else 0
                print(f"  stored {len(chunk_texts)} chunks; vector length = {example_len}")

        # --- 4. Summary -----------------------------------------------------
        print("\nDone. Chunks stored per combination:")
        for (strategy, model), n in counts.items():
            print(f"  {strategy:13s} x {model:7s} -> {n} chunks")


# This line means "only run main() if this file is executed directly" (which is
# what `python -m app.seed_kb` does), not if it's imported elsewhere.
if __name__ == "__main__":
    asyncio.run(main())
