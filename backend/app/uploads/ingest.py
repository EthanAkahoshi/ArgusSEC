"""Turn a queued upload into a searchable document: PDF -> page text -> chunks -> embeddings -> Postgres.

Runs in the background of the request that uploaded it, one ingest at a time with added 10-Ks.
"""

import asyncio
import subprocess
import sys
import tempfile
import uuid
from itertools import batched
from pathlib import Path

import structlog
from openai import AsyncOpenAI
from sqlalchemy import insert
from sqlalchemy.ext.asyncio import AsyncConnection, AsyncEngine

from app.config import settings
from app.database import filings
from app.database.models import DocumentChunk, SourceDocument
from app.filings.ingest import EMBED_BATCH, embed, one_at_a_time, read_chunks
from app.retrieval.queries import UPLOAD
from app.uploads.extract import REFUSALS

logger = structlog.get_logger()

# pdfium reads a few hundred pages in seconds; past this the file is pathological.
EXTRACT_TIMEOUT_SECONDS = 180
FAILED = "Something went wrong while reading this PDF. Try again later."
TOO_SLOW = "Reading this PDF took too long. Try a smaller file."


class UploadError(Exception):
    """A PDF the extractor refused; the message is safe to show."""


def pdf_path(document_id: uuid.UUID) -> Path:
    """Where an upload's PDF is kept. Named by id only: the user's file name never reaches a path."""
    if settings.UPLOADS_DIR is None:
        raise RuntimeError("UPLOADS_DIR is not set")
    return settings.UPLOADS_DIR / f"{document_id}.pdf"


def extract(pdf: Path, text: Path, chunks: Path) -> None:
    """pdfium in a child process (see app/uploads/extract.py). Blocking: run it in a thread."""
    try:
        result = subprocess.run(
            [sys.executable, "-m", "app.uploads.extract", str(pdf), str(text), str(chunks)],
            check=False,
            timeout=EXTRACT_TIMEOUT_SECONDS,
            cwd=Path(__file__).resolve().parents[2],
        )
    except subprocess.TimeoutExpired as error:
        raise UploadError(TOO_SLOW) from error
    if message := REFUSALS.get(result.returncode):
        raise UploadError(message)
    result.check_returncode()


def chunk_row(chunk: dict, document_id: uuid.UUID, title: str, embedding: list[float]) -> dict:
    return {
        "document_id": document_id,
        "chunk_index": chunk["chunk_index"],
        "section": None,
        "page": chunk["page"],
        "content": chunk["content"],
        "token_count": chunk["token_count"],
        "embedding": embedding,
        "metadata": {"kind": UPLOAD, "title": title},
    }


async def store(
    connection: AsyncConnection,
    openai: AsyncOpenAI,
    document_id: uuid.UUID,
    title: str,
    owner_id: uuid.UUID,
    text: Path,
    chunks: Path,
) -> None:
    """Document and chunks in one transaction, so search never sees half a PDF."""
    pages = text.read_text(encoding="utf-8")
    await connection.execute(
        insert(SourceDocument).values(
            id=document_id,
            kind=UPLOAD,
            owner_id=owner_id,
            title=title,
            page_count=pages.count("\f") + 1,
            markdown=pages,
        )
    )
    for batch in batched(read_chunks(chunks), EMBED_BATCH):
        # The title goes into the embedding too, so "my lease" can find the lease's chunks.
        vectors = await embed(openai, [f"{title}\n\n{chunk['content']}" for chunk in batch])
        rows = [chunk_row(chunk, document_id, title, vector) for chunk, vector in zip(batch, vectors, strict=True)]
        await connection.execute(insert(DocumentChunk), rows)


async def add_upload(
    engine: AsyncEngine, openai: AsyncOpenAI, document_id: uuid.UUID, title: str, user_id: uuid.UUID
) -> None:
    with tempfile.TemporaryDirectory() as folder:
        text, chunks = Path(folder) / "pages.txt", Path(folder) / "chunks.jsonl"
        await asyncio.to_thread(extract, pdf_path(document_id), text, chunks)
        async with engine.begin() as connection:
            await store(connection, openai, document_id, title, user_id, text, chunks)


async def run_upload(
    engine: AsyncEngine,
    openai: AsyncOpenAI,
    request_id: uuid.UUID,
    document_id: uuid.UUID,
    title: str,
    user_id: uuid.UUID,
) -> None:
    """Background task: every outcome ends in done or failed. A failed upload's PDF is deleted."""
    async with one_at_a_time:
        await filings.set_status(engine, request_id, "running")
        try:
            await add_upload(engine, openai, document_id, title, user_id)
        except UploadError as error:
            pdf_path(document_id).unlink(missing_ok=True)
            await filings.set_status(engine, request_id, "failed", str(error))
            return
        except Exception:
            logger.exception("upload_ingest_failed", document_id=str(document_id))
            pdf_path(document_id).unlink(missing_ok=True)
            await filings.set_status(engine, request_id, "failed", FAILED)
            return
        await filings.set_status(engine, request_id, "done")
        logger.info("upload_added", document_id=str(document_id))
