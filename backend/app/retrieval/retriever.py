import asyncio
import uuid

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncEngine

from app.config import settings
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import (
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
) -> tuple[list[uuid.UUID], list[uuid.UUID]]:
    """Semantic and keyword rankings, run concurrently on separate connections."""

    async def semantic() -> list[uuid.UUID]:
        embedding = await embed_query(openai, query)
        async with engine.connect() as connection:
            return await semantic_search(
                connection, embedding, candidate_k, tickers, fiscal_years
            )

    async def keyword() -> list[uuid.UUID]:
        async with engine.connect() as connection:
            return await keyword_search(
                connection, query, candidate_k, tickers, fiscal_years
            )

    return await asyncio.gather(semantic(), keyword())


def balanced(passages: list[SourcePassage], fiscal_years: list[int], k: int) -> list[SourcePassage]:
    """The best PER_YEAR passages of each year, topped up to k, in rank order."""
    quota = dict.fromkeys(fiscal_years, PER_YEAR)
    keep = []
    for passage in passages:
        if quota.get(passage.fiscal_year, 0) > 0:
            quota[passage.fiscal_year] -= 1
            keep.append(passage.chunk_id)
    spare = max(k - len(keep), 0)
    keep += [p.chunk_id for p in passages if p.chunk_id not in keep][:spare]
    return [passage for passage in passages if passage.chunk_id in keep]


async def search(
    engine: AsyncEngine,
    openai: AsyncOpenAI,
    query: str,
    tickers: list[str] | None = None,
    fiscal_years: list[int] | None = None,
    k: int = 8,
) -> list[SourcePassage]:
    semantic_ids, keyword_ids = await hybrid_ids(
        engine, openai, query, tickers, fiscal_years
    )
    fused = [
        chunk_id for chunk_id, _ in reciprocal_rank_fusion([semantic_ids, keyword_ids])
    ]
    multi_year = len(set(fiscal_years or [])) > 1
    async with engine.connect() as connection:
        passages = await fetch_passages(connection, fused if multi_year else fused[:k])
    return balanced(passages, fiscal_years, k) if multi_year else passages


async def neighbors(
    engine: AsyncEngine, chunk_id: uuid.UUID, before: int = 1, after: int = 1
) -> list[SourcePassage]:
    async with engine.connect() as connection:
        return await fetch_neighbors(connection, chunk_id, before, after)
