"""Embed the chunk files written by data/chunk_markdown.py and store them in document_chunks.

Run from backend/:
  uv run python -m ingest.embed_chunks --dry-run   # validate the files and estimate cost; no API or DB
  uv run python -m ingest.embed_chunks --limit 1   # embed one chunk, upsert it, read it back
  uv run python -m ingest.embed_chunks             # full run; replaces each filing's chunks
"""

import argparse
import json
from pathlib import Path
from typing import Any

from openai import OpenAI
from sqlalchemy import Connection, Insert, create_engine, delete, select, text
from sqlalchemy.dialects.postgresql import insert

from app.config import settings
from app.database.models import DocumentChunk, SourceDocument

CHUNKS_DIR = Path(__file__).resolve().parents[2] / "data" / "chunks"
# 50 chunks x 512 tokens max stays under a new account's 40,000 tokens-per-minute limit per request.
BATCH_SIZE = 50
USD_PER_MILLION_TOKENS = 0.02  # text-embedding-3-small

Chunk = dict[str, Any]


def load_filings(chunks_dir: Path) -> tuple[dict[str, Any], list[tuple[dict[str, Any], list[Chunk]]]]:
    manifest = json.loads((chunks_dir / "manifest.json").read_text(encoding="utf-8"))
    filings = []
    for filing in manifest["filings"]:
        # Manifest paths are written on Windows ("2024\\x.jsonl"); normalise for any OS.
        path = chunks_dir / filing["local_path"].replace("\\", "/")
        lines = path.read_text(encoding="utf-8").splitlines()
        filings.append((filing, [json.loads(line) for line in lines if line.strip()]))
    return manifest, filings


def validate(filing: dict[str, Any], chunks: list[Chunk], max_tokens: int) -> None:
    accession = filing["accession_number"]
    if [chunk["chunk_index"] for chunk in chunks] != list(range(len(chunks))):
        raise ValueError(f"{accession}: chunk_index must run 0..{len(chunks) - 1} in order")
    for chunk in chunks:
        where = f"{accession} chunk {chunk['chunk_index']}"
        if chunk["accession_number"] != accession:
            raise ValueError(f"{where}: belongs to {chunk['accession_number']}")
        if not chunk["embed_text"].strip():
            raise ValueError(f"{where}: empty embed_text")
        if chunk["token_count"] > max_tokens:
            raise ValueError(f"{where}: {chunk['token_count']} tokens > max_tokens {max_tokens}")


def embed(client: OpenAI, texts: list[str]) -> list[list[float]]:
    vectors: list[list[float]] = []
    for start in range(0, len(texts), BATCH_SIZE):
        batch = texts[start : start + BATCH_SIZE]
        response = client.embeddings.create(
            model=settings.OPENAI_EMBEDDING_MODEL,
            input=batch,
            dimensions=settings.OPENAI_EMBEDDING_DIMENSIONS,
        )
        # Sort by index so a reordered response can never attach a vector to the wrong chunk.
        embeddings = [item.embedding for item in sorted(response.data, key=lambda item: item.index)]
        if len(embeddings) != len(batch):
            raise ValueError(f"Asked for {len(batch)} embeddings, got {len(embeddings)}")
        if any(len(vector) != settings.OPENAI_EMBEDDING_DIMENSIONS for vector in embeddings):
            raise ValueError(f"Expected {settings.OPENAI_EMBEDDING_DIMENSIONS}-dimension embeddings")
        vectors.extend(embeddings)
    return vectors


def chunk_row(chunk: Chunk, document: Any, embedding: list[float]) -> dict[str, Any]:
    return {
        "document_id": document.id,
        "chunk_index": chunk["chunk_index"],
        "section": chunk["section"],
        "page": chunk["page"],
        "content": chunk["content"],
        "token_count": chunk["token_count"],
        "embedding": embedding,
        # Core inserts use the column name; `meta` is only the ORM attribute name.
        "metadata": {
            "ticker": document.ticker,
            "fiscal_year": document.fiscal_year,
            "filing_date": document.filing_date.isoformat(),
            "form": document.form,
            "accession_number": document.accession_number,
        },
    }


def upsert_statement(rows: list[dict[str, Any]]) -> Insert:
    statement = insert(DocumentChunk).values(rows)
    return statement.on_conflict_do_update(
        index_elements=["document_id", "chunk_index"],
        set_={key: statement.excluded[key] for key in rows[0] if key not in ("document_id", "chunk_index")},
    )


def load_documents(connection: Connection, accession_numbers: list[str]) -> dict[str, Any]:
    columns = (
        SourceDocument.id,
        SourceDocument.accession_number,
        SourceDocument.ticker,
        SourceDocument.fiscal_year,
        SourceDocument.filing_date,
        SourceDocument.form,
    )
    rows = connection.execute(
        select(*columns).where(SourceDocument.accession_number.in_(accession_numbers))
    ).all()
    documents = {row.accession_number: row for row in rows}
    missing = sorted(set(accession_numbers) - documents.keys())
    if missing:
        raise SystemExit(f"Not in source_documents (run ingest.load_source_documents first): {missing}")
    return documents


def embed_rows(client: OpenAI, chunks: list[Chunk], document: Any) -> list[dict[str, Any]]:
    vectors = embed(client, [chunk["embed_text"] for chunk in chunks])
    return [chunk_row(chunk, document, vector) for chunk, vector in zip(chunks, vectors, strict=True)]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--dry-run", action="store_true", help="validate and estimate cost only")
    mode.add_argument("--limit", type=int, help="embed and upsert only the first N chunks of the first filing")
    parser.add_argument("--chunks-dir", type=Path, default=CHUNKS_DIR)
    args = parser.parse_args()
    if args.limit is not None and args.limit < 1:
        parser.error("--limit must be at least 1")

    manifest, filings = load_filings(args.chunks_dir)
    for filing, chunks in filings:
        validate(filing, chunks, manifest["max_tokens"])
        tokens = sum(chunk["token_count"] for chunk in chunks)
        print(f"{filing['ticker']:<5} {filing['accession_number']}  {len(chunks):>4} chunks  {tokens:>8,} tokens")
    total_chunks = sum(len(chunks) for _, chunks in filings)
    total_tokens = sum(chunk["token_count"] for _, chunks in filings for chunk in chunks)
    print(
        f"{len(filings)} filings, {total_chunks:,} chunks, {total_tokens:,} tokens, "
        f"est. ${total_tokens / 1_000_000 * USD_PER_MILLION_TOKENS:.4f}"
    )
    if args.dry_run:
        return

    # The SDK backs off on 429 rate limits (honouring retry-after); the full run hits the per-minute cap.
    client = OpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=20)
    # psycopg 3 driver, same as Alembic; the default postgresql:// would look for psycopg2.
    engine = create_engine(settings.DATABASE_URL.replace("postgresql://", "postgresql+psycopg://", 1))
    with engine.connect() as connection:
        documents = load_documents(connection, [filing["accession_number"] for filing, _ in filings])

    if args.limit:
        filing, chunks = filings[0]
        document = documents[filing["accession_number"]]
        rows = embed_rows(client, chunks[: args.limit], document)
        with engine.begin() as connection:
            connection.execute(upsert_statement(rows))
            stored = connection.execute(
                text(
                    "select chunk_index, vector_dims(embedding) as dims,"
                    " search_vector is not null as has_search_vector, section, page, metadata"
                    " from document_chunks where document_id = :id and chunk_index < :n order by chunk_index"
                ),
                {"id": document.id, "n": args.limit},
            ).all()
        for row in stored:
            print(dict(row._mapping))
        return

    for filing, chunks in filings:
        document = documents[filing["accession_number"]]
        rows = embed_rows(client, chunks, document)
        # One transaction per filing: a failure leaves that filing's previous chunks untouched.
        with engine.begin() as connection:
            connection.execute(delete(DocumentChunk).where(DocumentChunk.document_id == document.id))
            connection.execute(insert(DocumentChunk), rows)
        print(f"{filing['ticker']} {filing['accession_number']}: stored {len(rows)} chunks")
    print(f"Stored {total_chunks:,} chunks for {len(filings)} filings.")


if __name__ == "__main__":
    main()
