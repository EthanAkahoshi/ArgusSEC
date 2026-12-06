import asyncio
import subprocess
import uuid

import pytest
from sqlalchemy.dialects import postgresql

from app.config import settings
from app.uploads import extract, ingest
from tests.uploads.pdfs import pdf_bytes

REQUEST, DOCUMENT, OWNER = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()


@pytest.fixture
def stored(monkeypatch, tmp_path):
    """UPLOADS_DIR in tmp_path holding the queued upload's PDF; records status changes."""
    monkeypatch.setattr(settings, "UPLOADS_DIR", tmp_path)
    ingest.pdf_path(DOCUMENT).write_bytes(pdf_bytes(["Rent is $4,200 a month."]))
    seen = []

    async def set_status(engine, request_id, status, error=None):
        assert request_id == REQUEST
        seen.append((status, error))

    monkeypatch.setattr(ingest.filings, "set_status", set_status)
    return seen


def run_with(monkeypatch, add_upload) -> None:
    monkeypatch.setattr(ingest, "add_upload", add_upload)
    asyncio.run(ingest.run_upload(None, None, REQUEST, DOCUMENT, "Lease", OWNER))


def test_a_successful_upload_runs_then_is_done_and_keeps_its_pdf(monkeypatch, stored):
    async def add_upload(engine, openai, document_id, title, user_id):
        assert (document_id, title, user_id) == (DOCUMENT, "Lease", OWNER)
        stored.append(("ingested", None))

    run_with(monkeypatch, add_upload)
    assert stored == [("running", None), ("ingested", None), ("done", None)]
    assert ingest.pdf_path(DOCUMENT).is_file()


def test_a_refused_pdf_fails_with_its_reason_and_is_deleted(monkeypatch, stored):
    async def add_upload(*args):
        raise ingest.UploadError(extract.REFUSALS[extract.SCANNED])

    run_with(monkeypatch, add_upload)
    assert stored == [("running", None), ("failed", extract.REFUSALS[extract.SCANNED])]
    assert not ingest.pdf_path(DOCUMENT).exists()


def test_an_unexpected_error_fails_without_leaking_its_text_and_is_deleted(monkeypatch, stored):
    async def add_upload(*args):
        raise RuntimeError("password=hunter2 at db.internal")

    run_with(monkeypatch, add_upload)
    assert stored == [("running", None), ("failed", ingest.FAILED)]
    assert not ingest.pdf_path(DOCUMENT).exists()


@pytest.mark.parametrize("code", list(extract.REFUSALS))
def test_the_childs_refusal_code_becomes_its_message(monkeypatch, tmp_path, code):
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess(args, code))
    with pytest.raises(ingest.UploadError, match=extract.REFUSALS[code][:20]):
        ingest.extract(tmp_path / "in.pdf", tmp_path / "out.txt", tmp_path / "out.jsonl")


def test_a_crash_or_a_hang_in_the_child_fails_the_upload(monkeypatch, tmp_path):
    paths = (tmp_path / "in.pdf", tmp_path / "out.txt", tmp_path / "out.jsonl")
    monkeypatch.setattr(subprocess, "run", lambda *args, **kwargs: subprocess.CompletedProcess(args, -11))
    with pytest.raises(subprocess.CalledProcessError):
        ingest.extract(*paths)

    def hang(*args, **kwargs):
        raise subprocess.TimeoutExpired(args, ingest.EXTRACT_TIMEOUT_SECONDS)

    monkeypatch.setattr(subprocess, "run", hang)
    with pytest.raises(ingest.UploadError, match="too long"):
        ingest.extract(*paths)


def test_the_child_process_really_runs_and_refuses_a_scan(tmp_path):
    pdf = tmp_path / "scan.pdf"
    pdf.write_bytes(pdf_bytes(["", ""]))
    with pytest.raises(ingest.UploadError, match="looks scanned"):
        ingest.extract(pdf, tmp_path / "out.txt", tmp_path / "out.jsonl")


class Recorder:
    """A connection that records inserts."""

    def __init__(self) -> None:
        self.inserts = []

    async def execute(self, statement, rows=None):
        compiled = statement.compile(dialect=postgresql.dialect())
        self.inserts.append((str(compiled), rows if rows is not None else compiled.params))


def test_store_writes_a_private_upload_and_its_page_numbered_chunks(monkeypatch, tmp_path):
    text, chunks = tmp_path / "pages.txt", tmp_path / "chunks.jsonl"
    text.write_text("Page one.\fPage two.", encoding="utf-8")
    chunks.write_text(
        '{"chunk_index": 0, "page": 1, "content": "Page one.", "token_count": 3}\n'
        '{"chunk_index": 1, "page": 2, "content": "Page two.", "token_count": 3}\n',
        encoding="utf-8",
    )
    embedded = []

    async def embed(openai, texts):
        embedded.extend(texts)
        return [[0.0] * 3 for _ in texts]

    monkeypatch.setattr(ingest, "embed", embed)
    connection = Recorder()
    asyncio.run(ingest.store(connection, None, DOCUMENT, "Lease", OWNER, text, chunks))
    (document_sql, document), (chunk_sql, rows) = connection.inserts
    assert "INSERT INTO source_documents" in document_sql
    assert {key: document[key] for key in ("id", "kind", "owner_id", "title", "page_count")} == {
        "id": DOCUMENT, "kind": "upload", "owner_id": OWNER, "title": "Lease", "page_count": 2,
    }
    assert "INSERT INTO document_chunks" in chunk_sql
    assert [(row["page"], row["content"], row["document_id"]) for row in rows] == [
        (1, "Page one.", DOCUMENT), (2, "Page two.", DOCUMENT),
    ]
    assert embedded == ["Lease\n\nPage one.", "Lease\n\nPage two."]
