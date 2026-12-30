"""Tests for the Cloudflare call, using a fake transport (no network, no key)."""

import json

import httpx
import pytest

from app import embeddings
from app.config import settings


@pytest.fixture(autouse=True)
def fake_credentials(monkeypatch):
    monkeypatch.setattr(settings, "cloudflare_account_id", "acct")
    monkeypatch.setattr(settings, "cloudflare_api_token", "test-token")


def fake_client(seen, size=1024, status=200):
    def reply(request):
        body = json.loads(request.content)
        seen.append((str(request.url), body))
        texts = next(iter(body.values()))
        return httpx.Response(status, json={"result": {"data": [[0.1] * size for _ in texts]}})

    return httpx.AsyncClient(transport=httpx.MockTransport(reply))


async def test_batches_and_keeps_every_vector():
    seen = []
    out = await embeddings.embed_texts(["x"] * 70, "bge-m3", client=fake_client(seen))
    assert len(out) == 70
    assert [len(body["text"]) for _, body in seen] == [32, 32, 6]
    assert seen[0][0].endswith("/accounts/acct/ai/run/@cf/baai/bge-m3")


async def test_qwen_separates_queries_from_documents():
    seen = []
    client = fake_client(seen)
    await embeddings.embed_texts(["q"], "qwen3", "query", client)
    await embeddings.embed_texts(["d"], "qwen3", "document", client)
    assert [list(body) for _, body in seen] == [["queries"], ["documents"]]


@pytest.mark.parametrize("kwargs", [{"size": 512}, {"status": 429}])
async def test_bad_answers_are_refused(kwargs):
    with pytest.raises(embeddings.EmbeddingError):
        await embeddings.embed_texts(["x"], "bge-m3", client=fake_client([], **kwargs))


async def test_missing_credentials_are_reported(monkeypatch):
    monkeypatch.setattr(settings, "cloudflare_api_token", "")
    with pytest.raises(embeddings.EmbeddingError, match="CLOUDFLARE_API_TOKEN"):
        await embeddings.embed_texts(["x"], "bge-m3")
