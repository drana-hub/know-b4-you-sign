"""The public site must not reveal other people's contracts or skip its limits."""

import pytest
from fastapi.testclient import TestClient

from app import limits, main
from app.config import settings
from app.db import get_session

BODY = {"documentText": "The tenant shall pay rent monthly. " * 4, "documentType": "rental_lease"}
AUTH = {"x-service-token": "secret"}


@pytest.fixture
def client(monkeypatch):
    monkeypatch.setattr(settings, "public_demo", True)
    monkeypatch.setattr(settings, "service_token", "secret")

    async def no_db():
        yield None

    main.app.dependency_overrides[get_session] = no_db
    yield TestClient(main.app)
    main.app.dependency_overrides.clear()


def test_needs_the_service_token(client):
    assert client.post("/analyze", json=BODY).status_code == 401
    assert client.post("/analyze", json=BODY, headers={"x-service-token": "no"}).status_code == 401


def test_history_is_hidden(client):
    assert client.get("/analyses", headers=AUTH).status_code == 404
    url = "/analyses/00000000-0000-0000-0000-000000000000"
    assert client.get(url, headers=AUTH).status_code == 404


def test_long_text_is_refused_before_spending(client):
    body = {**BODY, "documentText": "a " * settings.demo_max_chars}
    assert client.post("/analyze", json=body, headers=AUTH).status_code == 413


def test_limit_stops_before_the_model(client, monkeypatch):
    async def full(*_):
        raise limits.LimitReached("come back tomorrow")

    async def must_not_run(*_, **__):
        raise AssertionError("spent money after the limit")

    monkeypatch.setattr(limits, "take_one", full)
    monkeypatch.setattr(main.retrieval, "retrieve", must_not_run)
    response = client.post("/analyze", json=BODY, headers=AUTH)
    assert response.status_code == 429 and "tomorrow" in response.json()["detail"]


def test_broken_counter_means_no_analysis(client, monkeypatch):
    async def broken(*_):
        raise RuntimeError("database down")

    monkeypatch.setattr(limits, "take_one", broken)
    assert client.post("/analyze", json=BODY, headers=AUTH).status_code == 503


def test_nothing_is_saved(client, monkeypatch):
    from app.schemas import EnrichedAnalysisResult

    async def ok(*_, **__):
        return None

    async def none_found(*_, **__):
        return []

    async def analysis(*_, **__):
        return EnrichedAnalysisResult(
            document_type="x", summary="s", flagged_clauses=[],
            overall_risk_note="", confidence_note="", disclaimer="",
        )

    async def must_not_save(*_, **__):
        raise AssertionError("saved a visitor's contract")

    monkeypatch.setattr(limits, "take_one", ok)
    monkeypatch.setattr(main.retrieval, "retrieve", none_found)
    monkeypatch.setattr(main, "analyze_document", analysis)
    monkeypatch.setattr(main.repository, "save_analysis", must_not_save)
    assert client.post("/analyze", json=BODY, headers=AUTH).status_code == 200
