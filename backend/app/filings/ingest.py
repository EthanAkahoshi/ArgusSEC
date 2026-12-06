"""Add one 10-K to a user's own filings: EDGAR -> Markdown -> chunks -> embeddings -> Postgres.

The same steps the original 25 went through (data/ and ingest/), run for one filing in the
background of the request that asked for it.
"""

import asyncio
import json
import re
import shutil
import subprocess
import sys
import tempfile
import uuid
from collections.abc import Iterator
from itertools import batched
from pathlib import Path
from typing import Any

import httpx
import structlog
from openai import AsyncOpenAI
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from app.config import settings
from app.database import filings
from app.database.models import DocumentChunk, SourceDocument
from app.filings import corpus, edgar
from app.retrieval import queries

logger = structlog.get_logger()

# 50 chunks x 512 tokens max stays under a new account's 40,000 tokens-per-minute limit per request.
EMBED_BATCH = 50
# Docling takes about 20 s on the largest filing; past this something is wrong.
CONVERT_TIMEOUT_SECONDS = 600
# The source panel only frames pages named like SEC's own (frontend/src/lib/filing.ts).
PAGE_NAME = re.compile(r"[a-z0-9_-]+\.htm")
FAILED = "Something went wrong while adding this filing. Try again later."

# One ingest at a time: Docling needs a few hundred MB, and the server has 1 GB.
one_at_a_time = asyncio.Semaphore(1)


def chunk_row(chunk: dict[str, Any], document: Any, embedding: list[float]) -> dict[str, Any]:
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


async def embed(openai: AsyncOpenAI, texts: list[str]) -> list[list[float]]:
    response = await openai.embeddings.create(
        model=settings.OPENAI_EMBEDDING_MODEL,
        input=texts,
        dimensions=settings.OPENAI_EMBEDDING_DIMENSIONS,
    )
    # Sort by index so a reordered response can never attach a vector to the wrong chunk.
    vectors = [item.embedding for item in sorted(response.data, key=lambda item: item.index)]
    if len(vectors) != len(texts):
        raise ValueError(f"Asked for {len(texts)} embeddings, got {len(vectors)}")
    if any(len(vector) != settings.OPENAI_EMBEDDING_DIMENSIONS for vector in vectors):
        raise ValueError(f"Expected {settings.OPENAI_EMBEDDING_DIMENSIONS}-dimension embeddings")
    return vectors


def read_chunks(path: Path) -> Iterator[dict[str, Any]]:
    with path.open(encoding="utf-8") as lines:
        for line in lines:
            yield json.loads(line)


def convert(html: Path, markdown: Path, chunks: Path, accession_number: str) -> None:
    """Docling in a child process (see app/filings/convert.py). Blocking: run it in a thread."""
    subprocess.run(
        [sys.executable, "-m", "app.filings.convert", str(html), str(markdown), str(chunks), accession_number],
        check=True,
        timeout=CONVERT_TIMEOUT_SECONDS,
        cwd=Path(__file__).resolve().parents[2],
    )


def keep_original(html: Path, filing: edgar.Filing) -> None:
    if settings.FILINGS_DIR and PAGE_NAME.fullmatch(filing.primary_document):
        shutil.copyfile(html, settings.FILINGS_DIR / filing.primary_document)


async def store(
    connection: AsyncConnection,
    openai: AsyncOpenAI,
    filing: edgar.Filing,
    markdown: Path,
    chunks: Path,
    owner_id: uuid.UUID,
) -> None:
    """Document and chunks in one transaction, so search never sees half a filing.

    owner_id makes the filing private to the user who added it.
    """
    document = (
        await connection.execute(
            insert(SourceDocument)
            .values(
                accession_number=filing.accession_number,
                owner_id=owner_id,
                ticker=filing.ticker,
                company=filing.company,
                cik=filing.cik,
                form=edgar.FORM,
                fiscal_year=filing.fiscal_year,
                filing_date=filing.filing_date,
                report_date=filing.report_date,
                source_url=filing.source_url,
                markdown=markdown.read_text(encoding="utf-8"),
            )
            .returning(
                SourceDocument.id,
                SourceDocument.ticker,
                SourceDocument.fiscal_year,
                SourceDocument.filing_date,
                SourceDocument.form,
                SourceDocument.accession_number,
            )
        )
    ).one()
    # Batches keep one batch of vectors in memory, not the whole filing's.
    for batch in batched(read_chunks(chunks), EMBED_BATCH):
        vectors = await embed(openai, [chunk["embed_text"] for chunk in batch])
        rows = [chunk_row(chunk, document, vector) for chunk, vector in zip(batch, vectors, strict=True)]
        await connection.execute(insert(DocumentChunk), rows)


async def add_filing(
    engine: AsyncEngine, openai: AsyncOpenAI, ticker: str, fiscal_year: int, user_id: uuid.UUID
) -> None:
    headers = {"User-Agent": settings.SEC_USER_AGENT}
    async with httpx.AsyncClient(headers=headers, timeout=60, follow_redirects=True) as client:
        filing = await edgar.find_10k(client, ticker, fiscal_year)
        # Another ticker for the same company (GOOG for GOOGL) finds the same 10-K.
        if await filings.has_accession(engine, filing.accession_number, user_id):
            raise edgar.FilingError(f"That 10-K is already in the filings ({filing.accession_number}).")
        with tempfile.TemporaryDirectory() as folder:
            html, markdown, chunks = (Path(folder) / name for name in ("page.htm", "page.md", "chunks.jsonl"))
            await edgar.download(client, filing.source_url, html)
            await asyncio.to_thread(convert, html, markdown, chunks, filing.accession_number)
            keep_original(html, filing)
            async with engine.begin() as connection:
                await store(connection, openai, filing, markdown, chunks, user_id)


async def run_request(
    engine: AsyncEngine,
    openai: AsyncOpenAI,
    request_id: uuid.UUID,
    ticker: str,
    fiscal_year: int,
    user_id: uuid.UUID,
) -> None:
    """Background task: every outcome ends in done or failed, so no request stays running."""
    async with one_at_a_time:
        await filings.set_status(engine, request_id, "running")
        try:
            await add_filing(engine, openai, ticker, fiscal_year, user_id)
            # The user's coverage is read per chat turn; this only picks up the company's name.
            await corpus.refresh(engine)
            queries.forget_corpus_stats()
        except edgar.FilingError as error:
            await filings.set_status(engine, request_id, "failed", str(error))
            return
        except Exception:
            logger.exception("filing_ingest_failed", ticker=ticker, fiscal_year=fiscal_year)
            await filings.set_status(engine, request_id, "failed", FAILED)
            return
        await filings.set_status(engine, request_id, "done")
        logger.info("filing_added", ticker=ticker, fiscal_year=fiscal_year)
