"""Turn text into vectors using Cloudflare Workers AI.

A vector ("embedding") is just a list of numbers that captures the MEANING of a
piece of text. Two texts about the same idea get vectors that point in similar
directions, which is how we find "the knowledge most relevant to this clause".

We compare TWO embedding models, both hosted by Cloudflare:
    "bge-m3" -> BAAI bge-m3 (reads very long text in one go)
    "qwen3"  -> Qwen3 Embedding 0.6B
Both return 1024-number vectors, so they fit the same database column.

HOW THE CALL WORKS: one HTTPS POST per batch of texts.
    POST https://api.cloudflare.com/client/v4/accounts/<ACCOUNT>/ai/run/<MODEL>
    Authorization: Bearer <API TOKEN>
Cloudflare answers {"success": true, "result": {"data": [[...], [...]]}}.

The function is `async`: while we wait for Cloudflare, the server can work on
other requests. See docs/adr/0018 for why we moved here from Amazon Bedrock.
"""

import httpx

from .config import settings

BGE_M3 = "bge-m3"
QWEN3 = "qwen3"
EMBEDDING_MODELS = [BGE_M3, QWEN3]

MODEL_IDS = {
    BGE_M3: "@cf/baai/bge-m3",
    QWEN3: "@cf/qwen/qwen3-embedding-0.6b",
}

# How many texts go into one request (Qwen3 accepts at most 32).
MAX_BATCH = 32


class EmbeddingError(Exception):
    """Raised when Cloudflare cannot give us usable vectors."""


def build_body(texts: list[str], model: str, purpose: str) -> dict:
    """Qwen3 embeds a live QUERY and a stored DOCUMENT slightly differently, so it
    has a field for each. bge-m3 treats both the same and takes `text`."""
    if model == QWEN3:
        return {"queries": texts} if purpose == "query" else {"documents": texts}
    return {"text": texts}


async def embed_texts(
    texts: list[str],
    model: str,
    purpose: str = "document",
    client: httpx.AsyncClient | None = None,
) -> list[list[float]]:
    """Embed a list of texts with the chosen model. Returns one vector per text.

    `purpose` is "document" for things we STORE and "query" for the text we are
    SEARCHING WITH. Tests pass their own `client` so they never touch the network.
    """
    if len(texts) == 0:
        return []
    if model not in MODEL_IDS:
        raise ValueError(f"Unknown embedding model: {model}")
    if not settings.cloudflare_account_id or not settings.cloudflare_api_token:
        raise EmbeddingError(
            "Set CLOUDFLARE_ACCOUNT_ID and CLOUDFLARE_API_TOKEN in service/.env"
        )

    url = (
        "https://api.cloudflare.com/client/v4/accounts/"
        f"{settings.cloudflare_account_id}/ai/run/{MODEL_IDS[model]}"
    )
    headers = {"Authorization": f"Bearer {settings.cloudflare_api_token}"}

    own_client = client is None
    client = client or httpx.AsyncClient(timeout=30)
    vectors: list[list[float]] = []
    try:
        for start in range(0, len(texts), MAX_BATCH):
            batch = texts[start : start + MAX_BATCH]
            response = await client.post(
                url, headers=headers, json=build_body(batch, model, purpose)
            )
            # Report only the status and Cloudflare's message, never the token.
            if response.status_code != 200:
                raise EmbeddingError(
                    f"Cloudflare returned {response.status_code}: {response.text[:300]}"
                )
            data = (response.json().get("result") or {}).get("data") or []
            # Never store or search with vectors of the wrong count or size.
            if len(data) != len(batch) or any(
                len(vector) != settings.embedding_dim for vector in data
            ):
                raise EmbeddingError("Cloudflare returned vectors of an unexpected shape")
            vectors.extend(data)
    finally:
        if own_client:
            await client.aclose()
    return vectors
