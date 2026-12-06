import uuid
from datetime import UTC, datetime

import pytest
from fastapi.testclient import TestClient

from app.auth.dependencies import CurrentUser, get_current_user
from app.database import filings, uploads
from app.database.engine import get_engine, get_openai
from app.database.supabase import get_db
from app.filings import ingest
from app.main import app

ALICE = CurrentUser(id=uuid.uuid4(), email="alice@example.com")
BOB = CurrentUser(id=uuid.uuid4(), email="bob@example.com")
REQUEST_ID = uuid.uuid4()
TESLA_ID = uuid.uuid4()


@pytest.fixture
def created(monkeypatch):
    """Fake data layer and background job; records what reached them."""
    made = {"requests": [], "jobs": []}
    # Alice added Tesla's FY2023 10-K; it's hers alone.
    documents = {TESLA_ID: {"id": TESLA_ID, "ticker": "TSLA", "company": "Tesla, Inc.", "fiscal_year": 2023,
                            "filing_date": "2024-01-29", "owner": ALICE.id}}

    async def create_request(engine, user_id, email, ticker, fiscal_year):
        made["requests"].append((user_id, ticker, fiscal_year))
        return REQUEST_ID

    async def run_request(engine, openai, request_id, ticker, fiscal_year, user_id):
        made["jobs"].append((request_id, ticker, fiscal_year))
        assert user_id == ALICE.id

    async def own_documents(engine, user_id):
        return [{k: v for k, v in d.items() if k != "owner"} for d in documents.values() if d["owner"] == user_id]

    async def delete_document(engine, document_id, user_id):
        if document_id in documents and documents[document_id]["owner"] == user_id:
            del documents[document_id]
            return True
        return False

    async def recent_requests(engine, user_id):
        return [{"id": REQUEST_ID, "ticker": "TSLA", "fiscal_year": 2023, "status": "running",
                 "error": None, "created_at": datetime(2026, 12, 5, tzinfo=UTC)}]

    monkeypatch.setattr(filings, "create_request", create_request)
    monkeypatch.setattr(filings, "recent_requests", recent_requests)
    monkeypatch.setattr(filings, "own_documents", own_documents)
    monkeypatch.setattr(filings, "delete_document", delete_document)
    async def no_uploads(engine, user_id):
        return []

    monkeypatch.setattr(uploads, "own_uploads", no_uploads)
    monkeypatch.setattr(uploads, "recent_uploads", no_uploads)
    monkeypatch.setattr(ingest, "run_request", run_request)
    app.dependency_overrides[get_current_user] = lambda: ALICE
    app.dependency_overrides[get_engine] = lambda: None
    app.dependency_overrides[get_openai] = lambda: None
    yield made
    app.dependency_overrides.clear()


def post(body):
    return TestClient(app).post("/filings", json=body)


def test_a_valid_request_is_queued_and_ingested_in_the_background(created):
    response = post({"ticker": " tsla ", "fiscalYear": 2023})
    assert response.status_code == 202
    assert response.json() == {"id": str(REQUEST_ID), "ticker": "TSLA", "fiscal_year": 2023, "status": "queued"}
    assert created["requests"] == [(ALICE.id, "TSLA", 2023)]
    assert created["jobs"] == [(REQUEST_ID, "TSLA", 2023)]


def test_class_share_tickers_are_allowed(created):
    assert post({"ticker": "BRK.B", "fiscalYear": 2023}).status_code == 202


@pytest.mark.parametrize(
    "body",
    [
        {"ticker": "TSLA1", "fiscalYear": 2023},
        {"ticker": "TOOLONGX", "fiscalYear": 2023},
        {"ticker": "../etc", "fiscalYear": 2023},
        {"ticker": "", "fiscalYear": 2023},
        {"ticker": "TSLA", "fiscalYear": 2000},
        {"ticker": "TSLA", "fiscalYear": datetime.now(UTC).year + 1},
        {"ticker": "TSLA"},
    ],
)
def test_invalid_input_never_reaches_the_data_layer(created, body):
    assert post(body).status_code == 422
    assert created["requests"] == [] and created["jobs"] == []


@pytest.mark.parametrize("status", [409, 429])
def test_refusals_keep_their_status_and_start_no_job(created, monkeypatch, status):
    async def refuse(*args):
        raise filings.Refused(status, "TSLA FY2023 is already in the filings.")

    monkeypatch.setattr(filings, "create_request", refuse)
    response = post({"ticker": "TSLA", "fiscalYear": 2023})
    assert response.status_code == status
    assert response.json() == {"detail": "TSLA FY2023 is already in the filings."}
    assert created["jobs"] == []


def test_list_shows_the_shared_corpus_my_filings_and_my_requests(created):
    body = TestClient(app).get("/filings").json()
    assert body["companies"][0] == {"ticker": "AAPL", "company": "Apple", "fiscal_years": [2021, 2022, 2023, 2024, 2025]}
    assert [company["ticker"] for company in body["companies"]] == ["AAPL", "AMZN", "GOOGL", "MSFT", "NVDA", "TSLA"]
    assert [company["ticker"] for company in body["shared"]] == ["AAPL", "AMZN", "GOOGL", "MSFT", "NVDA"]
    assert [(d["id"], d["ticker"], d["fiscal_year"]) for d in body["documents"]] == [(str(TESLA_ID), "TSLA", 2023)]
    assert body["requests"][0]["status"] == "running"


def test_another_users_filings_are_not_listed(created):
    app.dependency_overrides[get_current_user] = lambda: BOB
    body = TestClient(app).get("/filings").json()
    assert body["documents"] == []
    assert "TSLA" not in [company["ticker"] for company in body["companies"]]


def test_only_the_owner_can_delete_an_added_filing(created):
    client = TestClient(app)
    app.dependency_overrides[get_current_user] = lambda: BOB
    assert client.delete(f"/filings/documents/{TESLA_ID}").status_code == 404
    # A shared filing's id matches no one's own documents.
    assert client.delete(f"/filings/documents/{uuid.uuid4()}").status_code == 404
    app.dependency_overrides[get_current_user] = lambda: ALICE
    assert client.delete(f"/filings/documents/{TESLA_ID}").status_code == 204
    assert client.get("/filings").json()["documents"] == []


def test_signed_out_users_are_refused():
    app.dependency_overrides[get_db] = lambda: None
    try:
        assert TestClient(app).post("/filings", json={"ticker": "TSLA", "fiscalYear": 2023}).status_code == 401
    finally:
        app.dependency_overrides.clear()


def test_ticker_adds_are_off_without_an_sec_contact(created, monkeypatch):
    from app.config import settings

    monkeypatch.setattr(settings, "SEC_USER_AGENT", None)
    assert post({"ticker": "TSLA", "fiscalYear": 2023}).status_code == 503
    assert created["requests"] == [] and created["jobs"] == []
