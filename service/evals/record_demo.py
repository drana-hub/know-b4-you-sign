"""Record REAL runs of the pipeline for the guided demo on the portfolio site.

    uv run python -m evals.record_demo path/to/demo.json

The website replays this file, so anyone can watch each step without a key, a
wait or a cost. Nothing in it is written by hand: the vector, the search scores
and the analysis all come from the live services. Uses the made-up contracts in
the eval dataset, never a real person's document.
"""

import asyncio
import json
import sys
import time
from datetime import date

from app import analyzer, retrieval
from app.config import settings
from app.db import SessionLocal
from app.embeddings import MODEL_IDS, embed_texts
from evals.dataset import EVAL_DOCS

SAMPLES = {
    "lease_late_entry_deposit": "Renting a flat",
    "loan_acceleration_variable_prepay": "Taking a loan",
    "benign_lease_standard": "A fair agreement",
}


def pick(doc_id: str) -> dict:
    """Find a dataset entry by its id, or fail loudly."""
    matches = [d for d in EVAL_DOCS if d["id"] == doc_id]
    if len(matches) != 1:
        raise SystemExit(f"{doc_id!r} matches {len(matches)} documents")
    return matches[0]


async def main(path: str) -> None:
    runs = []
    async with SessionLocal() as session:
        for doc_id, label in SAMPLES.items():
            doc = pick(doc_id)
            print(f"Recording {doc['id']} ...", flush=True)
            vector = (await embed_texts([doc["text"]], settings.retrieval_model, "query"))[0]
            start = time.perf_counter()
            found = await retrieval.retrieve(
                session,
                doc["text"],
                strategy=settings.retrieval_strategy,
                model=settings.retrieval_model,
                k=settings.retrieval_top_k,
            )
            searched = time.perf_counter()
            result = await analyzer.analyze_document(doc["text"], doc["document_type"], found)
            done = time.perf_counter()
            runs.append(
                {
                    "id": doc["id"],
                    "label": label,
                    "contract": doc["text"],
                    "planted": doc["expected"],
                    "vector": [round(x, 3) for x in vector[:48]],
                    "vectorLength": len(vector),
                    "guides": [
                        {"key": f.key, "title": f.title, "score": round(f.score, 3)} for f in found
                    ],
                    "result": result.model_dump(by_alias=True),
                    "searchSeconds": round(searched - start, 1),
                    "modelSeconds": round(done - searched, 1),
                }
            )
    recording = {
        "recordedOn": date.today().isoformat(),
        "embeddingModel": MODEL_IDS[settings.retrieval_model],
        "writerModel": settings.model_name,
        "runs": runs,
    }
    with open(path, "w") as f:
        json.dump(recording, f, indent=1, ensure_ascii=False)
    print(f"Saved {path}")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
