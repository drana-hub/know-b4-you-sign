"""Turn text into vectors using Amazon Bedrock.

A vector ("embedding") is just a list of numbers that captures the MEANING of a
piece of text. Two texts about the same idea get vectors that point in similar
directions, which is how we'll later find "the knowledge most relevant to this
clause".

We compare TWO Bedrock embedding models:
    "titan"  -> Amazon Titan Text Embeddings v2
    "cohere" -> Cohere Embed English v3
Both return 1024-number vectors.

HOW BEDROCK CALLS WORK (the boto3 pattern):
    1. Build a request `body` as a Python dict, then turn it into a JSON string.
    2. Call client.invoke_model(modelId=..., body=<json string>).
    3. The response's "body" is a stream — `.read()` it, then json.loads it back
       into a dict.
Each model has its OWN request/response shape, so we have one function per model.

CREDENTIALS: boto3 finds your AWS keys automatically (from `aws configure` /
~/.aws or AWS_* env vars). We only tell it the region.
"""

import json

import boto3

from .config import settings

# Short labels we use everywhere (and store in the DB) for the two models.
TITAN = "titan"
COHERE = "cohere"
EMBEDDING_MODELS = [TITAN, COHERE]

# Cohere lets us embed up to 96 texts in one call; we send in batches of this size.
COHERE_MAX_BATCH = 96


# We create the Bedrock client ONCE and reuse it. `_bedrock` starts as None and
# is built on first use (a common "lazy initialization" pattern). The leading
# underscore is a Python convention meaning "internal — don't use from outside".
_bedrock = None


def _client():
    global _bedrock  # `global` lets us reassign the module-level variable above
    if _bedrock is None:
        # "bedrock-runtime" is the service that actually runs models (as opposed
        # to "bedrock", which manages them).
        _bedrock = boto3.client("bedrock-runtime", region_name=settings.aws_region)
    return _bedrock


def _embed_titan(texts: list[str]) -> list[list[float]]:
    """Embed each text with Titan. Titan handles ONE text per call, so we loop."""
    vectors = []
    for text in texts:
        body = {"inputText": text, "dimensions": settings.embedding_dim, "normalize": True}
        response = _client().invoke_model(
            modelId=settings.titan_embed_model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )
        result = json.loads(response["body"].read())
        vectors.append(result["embedding"])  # Titan returns {"embedding": [...]}
    return vectors


def _embed_cohere(texts: list[str], purpose: str) -> list[list[float]]:
    """Embed a batch of texts with Cohere.

    Cohere wants to know whether the text is a stored DOCUMENT or a live QUERY
    (it embeds them slightly differently for better search results).
    """
    # Map our simple "document"/"query" into Cohere's expected value.
    input_type = "search_query" if purpose == "query" else "search_document"

    vectors = []
    # Send the texts in batches of at most COHERE_MAX_BATCH. `range(0, n, step)`
    # gives 0, step, 2*step, ... so we walk through the list a batch at a time.
    for start in range(0, len(texts), COHERE_MAX_BATCH):
        batch = texts[start : start + COHERE_MAX_BATCH]
        body = {"texts": batch, "input_type": input_type, "truncate": "END"}
        response = _client().invoke_model(
            modelId=settings.cohere_embed_model_id,
            contentType="application/json",
            accept="application/json",
            body=json.dumps(body),
        )
        result = json.loads(response["body"].read())
        # Cohere returns {"embeddings": [[...], [...], ...]} — one vector per text.
        vectors.extend(result["embeddings"])  # .extend adds all items from the batch
    return vectors


def embed_texts(texts: list[str], model: str, purpose: str = "document") -> list[list[float]]:
    """Embed a list of texts with the chosen model. Returns one vector per text.

    `purpose` is "document" when embedding things we STORE, and "query" when
    embedding the text we're SEARCHING WITH. (Only Cohere uses this distinction.)
    """
    if len(texts) == 0:
        return []
    if model == TITAN:
        return _embed_titan(texts)
    elif model == COHERE:
        return _embed_cohere(texts, purpose)
    else:
        raise ValueError(f"Unknown embedding model: {model}")
