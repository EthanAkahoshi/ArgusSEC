import json
import uuid
from datetime import date
from types import SimpleNamespace

import pytest
from sqlalchemy.dialects import postgresql
from sqlalchemy.dialects.postgresql import insert

from app.config import settings
from app.database.models import DocumentChunk
from ingest.embed_chunks import (
    BATCH_SIZE,
    chunk_row,
    embed,
    load_filings,
    upsert_statement,
    validate,
)

DIMS = settings.OPENAI_EMBEDDING_DIMENSIONS
ACCESSION = "0000320193-24-000123"
DOCUMENT = SimpleNamespace(
    id=uuid.uuid4(),
    accession_number=ACCESSION,
    ticker="AAPL",
    fiscal_year=2024,
    filing_date=date(2024, 11, 1),
    form="10-K",
)


def make_chunk(index, tokens=10, embed_text="Item 7\nRevenue grew."):
    return {
        "accession_number": ACCESSION,
        "chunk_index": index,
        "section": "Item 7. MD&A",
        "page": 21,
        "content": "Revenue grew.",
        "embed_text": embed_text,
        "token_count": tokens,
    }


def test_load_filings_normalises_windows_paths(tmp_path):
    (tmp_path / "2024").mkdir()
    (tmp_path / "2024" / "aapl.jsonl").write_text(
        "\n".join(json.dumps(make_chunk(i)) for i in range(2)) + "\n", encoding="utf-8"
    )
    manifest = {"max_tokens": 512, "filings": [{"accession_number": ACCESSION, "local_path": "2024\\aapl.jsonl"}]}
    (tmp_path / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")

    _, [(filing, chunks)] = load_filings(tmp_path)

    assert filing["accession_number"] == ACCESSION
    assert [chunk["chunk_index"] for chunk in chunks] == [0, 1]


@pytest.mark.parametrize(
    "chunks",
    [
        [make_chunk(0), make_chunk(2)],
        [make_chunk(0, tokens=513)],
        [make_chunk(0, embed_text="  ")],
    ],
    ids=["gap-in-index", "over-max-tokens", "empty-embed-text"],
)
def test_validate_rejects_bad_chunks(chunks):
    with pytest.raises(ValueError):
        validate({"accession_number": ACCESSION}, chunks, max_tokens=512)


def test_chunk_row_carries_filing_metadata():
    row = chunk_row(make_chunk(3), DOCUMENT, [0.1] * DIMS)

    assert row["document_id"] == DOCUMENT.id
    assert row["chunk_index"] == 3
    assert row["metadata"] == {
        "ticker": "AAPL",
        "fiscal_year": 2024,
        "filing_date": "2024-11-01",
        "form": "10-K",
        "accession_number": ACCESSION,
    }


def test_inserts_write_metadata_column_and_never_search_vector():
    row = chunk_row(make_chunk(0), DOCUMENT, [0.0] * DIMS)
    sql = str(upsert_statement([row]).compile(dialect=postgresql.dialect()))
    # The full run's executemany insert takes the same row keys.
    bulk_sql = str(insert(DocumentChunk).values(row).compile(dialect=postgresql.dialect()))

    assert "metadata" in sql and "metadata" in bulk_sql
    assert "search_vector" not in bulk_sql
    assert "search_vector" not in sql
    assert "ON CONFLICT (document_id, chunk_index) DO UPDATE" in sql


class FakeEmbeddings:
    def __init__(self, dims=DIMS):
        self.dims = dims
        self.batches = []

    def create(self, model, input, dimensions):
        self.batches.append(input)
        items = [SimpleNamespace(index=i, embedding=[float(text)] * self.dims) for i, text in enumerate(input)]
        return SimpleNamespace(data=list(reversed(items)))


def test_embed_keeps_input_order_across_batches():
    client = SimpleNamespace(embeddings=FakeEmbeddings())
    texts = [str(i) for i in range(2 * BATCH_SIZE + 7)]

    vectors = embed(client, texts)

    assert [len(batch) for batch in client.embeddings.batches] == [BATCH_SIZE, BATCH_SIZE, 7]
    assert [vector[0] for vector in vectors] == [float(i) for i in range(len(texts))]


def test_embed_rejects_wrong_dimensions():
    client = SimpleNamespace(embeddings=FakeEmbeddings(dims=3))
    with pytest.raises(ValueError):
        embed(client, ["0"])
