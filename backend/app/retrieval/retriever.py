import asyncio
import uuid

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import settings
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import (
    SEC_10K,
    SourcePassage,
    fetch_neighbors,
    fetch_passages,
    keyword_search,
    semantic_search,
)

# Candidates pulled from each retriever before fusion.
CANDIDATE_K = 50
# Chunks reserved for each requested year, so one year can't fill a multi-year search.
PER_YEAR = 2
# Slots an added earlier year may fill. Uncapped, neighbor filings took over half the slots
# because 10-Ks repeat tables and text year to year (dev run dev-20261108-021000).
EARLIER_SLOTS = 2


async def embed_query(openai: AsyncOpenAI, query: str) -> list[float]:
    response = await openai.embeddings.create(
        model=settings.OPENAI_EMBEDDING_MODEL,
        input=[query],
        dimensions=settings.OPENAI_EMBEDDING_DIMENSIONS,
    )
    return response.data[0].embedding


async def hybrid_ids(
    engine: AsyncEngine,
    openai: AsyncOpenAI,
    query: str,
    tickers: list[str] | None = None,
    fiscal_years: list[int] | None = None,
    candidate_k: int = CANDIDATE_K,
    user_id: uuid.UUID | None = None,
    kind: str = SEC_10K,
    titles: list[str] | None = None,
) -> tuple[list[uuid.UUID], list[uuid.UUID]]:
    """Semantic and keyword rankings over what user_id can see, run concurrently on separate connections."""

    async def semantic() -> list[uuid.UUID]:
        embedding = await embed_query(openai, query)
        async with engine.connect() as connection:
            return await semantic_search(
                connection, embedding, candidate_k, tickers, fiscal_years, user_id, kind, titles
            )

    async def keyword() -> list[uuid.UUID]:
        async with engine.connect() as connection:
            return await keyword_search(
                connection, query, candidate_k, tickers, fiscal_years, user_id, kind, titles
            )

    return await asyncio.gather(semantic(), keyword())


def balanced(
    passages: list[SourcePassage], fiscal_years: list[int], k: int, extra_slots: int = 0
) -> list[SourcePassage]:
    """The best PER_YEAR passages of each requested year, topped up to k in rank order.

    Passages from years outside fiscal_years (an added earlier year) fill at most extra_slots.
    """
    quota = dict.fromkeys(fiscal_years, PER_YEAR)
    keep = []
    for passage in passages:
        if quota.get(passage.fiscal_year, 0) > 0:
            quota[passage.fiscal_year] -= 1
            keep.append(passage.chunk_id)
    spare = max(k - len(keep), 0)
    for passage in passages:
        if spare == 0:
            break
        extra = passage.fiscal_year not in fiscal_years
        if passage.chunk_id in keep or (extra and extra_slots == 0):
            continue
        keep.append(passage.chunk_id)
        spare -= 1
        extra_slots -= extra
    return [passage for passage in passages if passage.chunk_id in keep]


async def search(
    engine: AsyncEngine,
    openai: AsyncOpenAI,
    query: str,
    tickers: list[str] | None = None,
    fiscal_years: list[int] | None = None,
    k: int = 8,
    earlier_years: list[int] | None = None,
    user_id: uuid.UUID | None = None,
    kind: str = SEC_10K,
    titles: list[str] | None = None,
) -> list[SourcePassage]:
    """The best passages from the shared filings and user_id's own; None searches only the shared.

    kind="upload" searches user_id's uploaded PDFs instead, optionally only those titles.
    """
    searched = sorted({*(fiscal_years or []), *(earlier_years or [])}) or None
    semantic_ids, keyword_ids = await hybrid_ids(
        engine, openai, query, tickers, searched, user_id=user_id, kind=kind, titles=titles
    )
    fused = [
        chunk_id for chunk_id, _ in reciprocal_rank_fusion([semantic_ids, keyword_ids])
    ]
    multi_year = len(searched or []) > 1
    async with engine.connect() as connection:
        passages = await fetch_passages(connection, fused if multi_year else fused[:k], user_id)
    extra = EARLIER_SLOTS * len(set(earlier_years or []) - set(fiscal_years or []))
    return balanced(passages, fiscal_years, k, extra) if multi_year else passages


async def neighbors(
    engine: AsyncEngine,
    chunk_id: uuid.UUID,
    before: int = 1,
    after: int = 1,
    user_id: uuid.UUID | None = None,
) -> list[SourcePassage]:
    """Empty, as for an unknown id, when the chunk is in a filing user_id can't see."""
    async with engine.connect() as connection:
        return await fetch_neighbors(connection, chunk_id, before, after, user_id)
