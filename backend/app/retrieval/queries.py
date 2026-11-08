import re
import uuid
from datetime import date

from pydantic import BaseModel, computed_field
from sqlalchemy import Select, Text, any_, func, select, text
from sqlalchemy.dialects.postgresql import JSONB, TSQUERY
from sqlalchemy.ext.asyncio import AsyncConnection

from app.database.models import DocumentChunk, SourceDocument
from app.retrieval import bm25
from app.retrieval.bm25 import CorpusStats

# HNSW returns at most ef_search rows (default 40), which would cap candidate_k.
HNSW_EF_SEARCH = 100
# Other numbers stay, because they name things: "Section 301", "401(k)", "ASU 2023-07".
YEAR = re.compile(r"\b(?:19|20)\d{2}\b(?!-\d{2}\b)")
# The fiscal_years filter covers these. "Fiscal" fills the prose but never a table row, so
# leaving it in pushes the row an analyst wants below prose that only repeats the word.
PERIOD_WORD = re.compile(r"\b(?:fiscal|years?)\b", re.IGNORECASE)
COMPANY_NAME = re.compile(r"\b(?:apple|amazon|alphabet|microsoft|nvidia)(?:['’]s)?(?=\s|$|[^\w'’])", re.IGNORECASE)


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


def keyword_terms(
    query: str, filtered_by_ticker: bool = False, filtered_by_year: bool = False
) -> str:
    terms = PERIOD_WORD.sub(" ", query)
    # Years swamp the ranking: every financial table repeats "2021 … 2025". The fiscal_years
    # filter covers them; without it the year is the only thing telling 2024's "as of
    # December 31" passage from 2023's (googl-employees-2024).
    if filtered_by_year:
        terms = YEAR.sub(" ", terms)
    if filtered_by_ticker:
        terms = COMPANY_NAME.sub(" ", terms)
    # A query of only these words, such as "fiscal 2024", still needs something to search for.
    return " ".join(terms.split()) or query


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
    terms = keyword_terms(
        query, filtered_by_ticker=bool(tickers), filtered_by_year=bool(fiscal_years)
    )
    tsquery = or_tsquery(terms)
    matches = DocumentChunk.search_vector.op("@@")
    statement = (
        _filtered(select(DocumentChunk.id), tickers, fiscal_years)
        .where(matches(tsquery))
        # ts_rank_cd has no idea which words are rare, so it can't favour a whole phrase alone.
        .order_by(
            matches(func.phraseto_tsquery("english", terms)).desc(),
            matches(func.plainto_tsquery("english", terms)).desc(),
            func.ts_rank_cd(DocumentChunk.search_vector, tsquery).desc(),
        )
        .limit(k)
    )
    return list((await connection.scalars(statement)).all())


# shortcut: stats load once per process, so a re-ingest needs a restart; move to app.state if ingest ever runs in-process.
_stats: CorpusStats | None = None


async def corpus_stats(connection: AsyncConnection) -> CorpusStats:
    """Corpus-wide BM25 statistics, not limited to any ticker or year filter."""
    global _stats
    if _stats is None:
        frequencies = await connection.execute(
            text("select word, ndoc from ts_stat('select search_vector from document_chunks')")
        )
        totals = await connection.execute(
            text(
                "select count(*), avg((select sum(cardinality(positions))"
                " from unnest(search_vector))) from document_chunks"
            )
        )
        documents, average_length = totals.one()
        _stats = CorpusStats(documents, float(average_length), dict(frequencies.all()))
    return _stats


def bm25_candidates(
    terms: str, tickers: list[str] | None, fiscal_years: list[int] | None
) -> Select:
    """Chunks matching any query word, with the counts BM25 needs read from the stored tsvector."""
    lexemes = func.tsvector_to_array(func.to_tsvector("english", terms))
    words = (
        func.unnest(DocumentChunk.search_vector)
        .table_valued("lexeme", "positions", "weights")
        .alias("u")
    )
    length = select(func.sum(func.cardinality(words.c.positions))).scalar_subquery()
    term_frequency = (
        select(
            func.jsonb_object_agg(
                words.c.lexeme, func.cardinality(words.c.positions), type_=JSONB
            )
        )
        .where(words.c.lexeme == any_(lexemes))
        .scalar_subquery()
    )
    matches = DocumentChunk.search_vector.op("@@")
    statement = select(
        DocumentChunk.id,
        length.label("length"),
        term_frequency.label("tf"),
        matches(func.phraseto_tsquery("english", terms)).label("phrase"),
        matches(func.plainto_tsquery("english", terms)).label("all_words"),
    )
    return (
        _filtered(statement, tickers, fiscal_years)
        .where(matches(or_tsquery(terms)))
        # Repeated boilerplate ties on BM25; a fixed input order keeps the ranking repeatable.
        .order_by(DocumentChunk.id)
    )


async def bm25_keyword_search(
    connection: AsyncConnection,
    query: str,
    k: int,
    tickers: list[str] | None = None,
    fiscal_years: list[int] | None = None,
    tiers: bool = True,
) -> list[uuid.UUID]:
    terms = keyword_terms(
        query, filtered_by_ticker=bool(tickers), filtered_by_year=bool(fiscal_years)
    )
    stats = await corpus_stats(connection)
    rows = await connection.execute(bm25_candidates(terms, tickers, fiscal_years))
    return bm25.rank(rows, stats, tiers)[:k]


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
