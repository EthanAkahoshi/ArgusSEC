import re
import uuid
from datetime import date

from pydantic import BaseModel, computed_field
from sqlalchemy import Select, Text, func, select, text
from sqlalchemy.dialects.postgresql import TSQUERY
from sqlalchemy.ext.asyncio import AsyncConnection

from app.database.models import DocumentChunk, SourceDocument

# HNSW returns at most ef_search rows (default 40), which would cap candidate_k.
HNSW_EF_SEARCH = 100
STANDALONE_NUMBER = re.compile(r"\b\d+\b")


class SourcePassage(BaseModel):
    """One retrieved chunk plus the filing metadata a citation needs."""

    chunk_id: uuid.UUID
    document_id: uuid.UUID
    chunk_index: int
    ticker: str
    fiscal_year: int
    form: str
    filing_date: date
    section: str | None
    # None for filings without page footers (GOOGL FY2023-25); cite the section instead.
    page: int | None
    source_url: str
    content: str

    @computed_field
    @property
    def location(self) -> str:
        # 26 chunks have neither; the filing metadata still identifies those.
        return f"p. {self.page}" if self.page is not None else self.section or ""


def _filtered(
    statement: Select, tickers: list[str] | None, fiscal_years: list[int] | None
) -> Select:
    statement = statement.join(
        SourceDocument, SourceDocument.id == DocumentChunk.document_id
    )
    if tickers:
        statement = statement.where(SourceDocument.ticker.in_(tickers))
    if fiscal_years:
        statement = statement.where(SourceDocument.fiscal_year.in_(fiscal_years))
    return statement


async def semantic_search(
    connection: AsyncConnection,
    embedding: list[float],
    k: int,
    tickers: list[str] | None = None,
    fiscal_years: list[int] | None = None,
) -> list[uuid.UUID]:
    # set local: these only last for this transaction, so pooled connections stay clean.
    await connection.execute(text(f"set local hnsw.ef_search = {HNSW_EF_SEARCH}"))
    # Filters run after the index scan; iterative scan keeps searching until k rows survive them.
    await connection.execute(text("set local hnsw.iterative_scan = strict_order"))
    statement = (
        _filtered(select(DocumentChunk.id), tickers, fiscal_years)
        .order_by(DocumentChunk.embedding.cosine_distance(embedding))
        .limit(k)
    )
    return list((await connection.scalars(statement)).all())


def keyword_terms(query: str) -> str:
    # Standalone numbers (mostly years) swamp the ranking: every financial table repeats
    # "2021 … 2025". Years go through the fiscal_years filter; H100-style names survive.
    return STANDALONE_NUMBER.sub(" ", query)


def or_tsquery(query: str):
    # plainto_tsquery ANDs every word, so a whole question matches almost nothing. OR the
    # stemmed lexemes instead and let ts_rank_cd favour chunks that cover more of them.
    return func.replace(
        func.plainto_tsquery("english", query).cast(Text), "&", "|"
    ).cast(TSQUERY)


async def keyword_search(
    connection: AsyncConnection,
    query: str,
    k: int,
    tickers: list[str] | None = None,
    fiscal_years: list[int] | None = None,
) -> list[uuid.UUID]:
    tsquery = or_tsquery(keyword_terms(query))
    statement = (
        _filtered(select(DocumentChunk.id), tickers, fiscal_years)
        .where(DocumentChunk.search_vector.op("@@")(tsquery))
        .order_by(func.ts_rank_cd(DocumentChunk.search_vector, tsquery).desc())
        .limit(k)
    )
    return list((await connection.scalars(statement)).all())


def _passages() -> Select:
    return select(
        DocumentChunk.id.label("chunk_id"),
        DocumentChunk.document_id,
        DocumentChunk.chunk_index,
        SourceDocument.ticker,
        SourceDocument.fiscal_year,
        SourceDocument.form,
        SourceDocument.filing_date,
        DocumentChunk.section,
        DocumentChunk.page,
        SourceDocument.source_url,
        DocumentChunk.content,
    ).join(SourceDocument, SourceDocument.id == DocumentChunk.document_id)


async def fetch_passages(
    connection: AsyncConnection, chunk_ids: list[uuid.UUID]
) -> list[SourcePassage]:
    """Passages in the order of chunk_ids; ids that no longer exist are dropped."""
    rows = await connection.execute(_passages().where(DocumentChunk.id.in_(chunk_ids)))
    by_id = {row.chunk_id: SourcePassage.model_validate(row._mapping) for row in rows}
    return [by_id[chunk_id] for chunk_id in chunk_ids if chunk_id in by_id]


async def fetch_neighbors(
    connection: AsyncConnection, chunk_id: uuid.UUID, before: int, after: int
) -> list[SourcePassage]:
    """The chunk and its neighbours in the same filing, in reading order; empty if the id is unknown."""
    target = (
        select(DocumentChunk.document_id, DocumentChunk.chunk_index)
        .where(DocumentChunk.id == chunk_id)
        .subquery()
    )
    statement = (
        _passages()
        .join(target, DocumentChunk.document_id == target.c.document_id)
        .where(
            DocumentChunk.chunk_index.between(
                target.c.chunk_index - before, target.c.chunk_index + after
            )
        )
        .order_by(DocumentChunk.chunk_index)
    )
    rows = await connection.execute(statement)
    return [SourcePassage.model_validate(row._mapping) for row in rows]
