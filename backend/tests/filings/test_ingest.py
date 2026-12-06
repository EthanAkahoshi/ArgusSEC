import asyncio
import json
import uuid
from datetime import date

import pytest

from app.config import settings
from app.filings import corpus, edgar, ingest
from app.retrieval import queries

REQUEST = uuid.uuid4()
OWNER = uuid.uuid4()
FILING = edgar.Filing(
    ticker="TSLA",
    cik="0001318605",
    company="Tesla, Inc.",
    accession_number="0001-24-000001",
    primary_document="tsla-20231231.htm",
    filing_date=date(2024, 1, 29),
    report_date=date(2023, 12, 31),
)


@pytest.fixture
def statuses(monkeypatch):
    """Records every status change and corpus refresh instead of touching Postgres."""
    seen = []

    async def set_status(engine, request_id, status, error=None):
        seen.append((status, error))

    async def refresh(engine):
        seen.append(("refreshed", None))

    monkeypatch.setattr(ingest.filings, "set_status", set_status)
    monkeypatch.setattr(corpus, "refresh", refresh)
    return seen


def run_with(monkeypatch, add_filing) -> None:
    monkeypatch.setattr(ingest, "add_filing", add_filing)
    asyncio.run(ingest.run_request(None, None, REQUEST, "TSLA", 2023, OWNER))


def test_a_successful_ingest_runs_then_refreshes_then_is_done(monkeypatch, statuses):
    queries._stats = object()

    async def add_filing(engine, openai, ticker, fiscal_year, user_id):
        assert user_id == OWNER
        statuses.append(("ingested", f"{ticker} {fiscal_year}"))

    run_with(monkeypatch, add_filing)
    assert statuses == [("running", None), ("ingested", "TSLA 2023"), ("refreshed", None), ("done", None)]
    assert queries._stats is None


def test_an_edgar_problem_fails_with_its_own_message(monkeypatch, statuses):
    async def add_filing(*args):
        raise edgar.FilingError("SEC EDGAR has no 10-K from TSLA for fiscal 2023.")

    run_with(monkeypatch, add_filing)
    assert statuses == [("running", None), ("failed", "SEC EDGAR has no 10-K from TSLA for fiscal 2023.")]


def test_an_unexpected_error_fails_without_leaking_its_text(monkeypatch, statuses):
    async def add_filing(*args):
        raise RuntimeError("password=hunter2 at db.internal")

    run_with(monkeypatch, add_filing)
    assert statuses == [("running", None), ("failed", ingest.FAILED)]


def test_ingests_run_one_at_a_time(monkeypatch, statuses):
    active, most = 0, 0

    async def add_filing(*args):
        nonlocal active, most
        active += 1
        most = max(most, active)
        await asyncio.sleep(0.01)
        active -= 1

    monkeypatch.setattr(ingest, "add_filing", add_filing)

    async def both():
        await asyncio.gather(*(ingest.run_request(None, None, uuid.uuid4(), "TSLA", year, OWNER) for year in (2022, 2023)))

    asyncio.run(both())
    assert most == 1
    assert [status for status, _ in statuses].count("done") == 2


def test_original_page_is_kept_only_under_an_sec_style_name(tmp_path, monkeypatch):
    page = tmp_path / "page.htm"
    page.write_text("<html></html>")
    target = tmp_path / "filings"
    target.mkdir()
    monkeypatch.setattr(settings, "FILINGS_DIR", target)
    ingest.keep_original(page, FILING)
    odd = edgar.Filing(**{**FILING.__dict__, "primary_document": "../Evil.htm"})
    ingest.keep_original(page, odd)
    assert [path.name for path in target.iterdir()] == ["tsla-20231231.htm"]


def test_no_filings_dir_keeps_nothing(tmp_path, monkeypatch):
    page = tmp_path / "page.htm"
    page.write_text("<html></html>")
    monkeypatch.setattr(settings, "FILINGS_DIR", None)
    ingest.keep_original(page, FILING)
    assert [path.name for path in tmp_path.iterdir()] == ["page.htm"]


class FakeEmbeddings:
    def __init__(self) -> None:
        self.batches = []

    async def create(self, model, input, dimensions):
        self.batches.append(len(input))
        data = [type("Item", (), {"index": i, "embedding": [0.0] * dimensions}) for i in reversed(range(len(input)))]
        return type("Response", (), {"data": data})


class FakeConnection:
    def __init__(self) -> None:
        self.inserted = []
        self.documents = []

    async def execute(self, statement, rows=None):
        if rows is None:
            self.documents.append(statement.compile().params)
            document = type("Document", (), {"id": uuid.uuid4(), "ticker": "TSLA", "fiscal_year": 2023,
                                             "filing_date": date(2024, 1, 29), "form": "10-K",
                                             "accession_number": FILING.accession_number})
            return type("Result", (), {"one": lambda self: document})()
        self.inserted.extend(rows)


def test_store_embeds_in_batches_and_keeps_chunk_order(tmp_path, monkeypatch):
    monkeypatch.setattr(ingest, "EMBED_BATCH", 2)
    markdown = tmp_path / "page.md"
    markdown.write_text("# 10-K")
    chunks = tmp_path / "chunks.jsonl"
    rows = [
        {"chunk_index": i, "section": None, "page": i, "content": f"c{i}", "embed_text": f"e{i}", "token_count": 3}
        for i in range(5)
    ]
    chunks.write_text("".join(json.dumps(row) + "\n" for row in rows))
    openai = type("OpenAI", (), {"embeddings": FakeEmbeddings()})()
    connection = FakeConnection()

    asyncio.run(ingest.store(connection, openai, FILING, markdown, chunks, OWNER))

    # The added filing is private to whoever asked for it.
    assert connection.documents[0]["owner_id"] == OWNER

    assert openai.embeddings.batches == [2, 2, 1]
    assert [row["chunk_index"] for row in connection.inserted] == [0, 1, 2, 3, 4]
    assert connection.inserted[0]["metadata"]["accession_number"] == FILING.accession_number
