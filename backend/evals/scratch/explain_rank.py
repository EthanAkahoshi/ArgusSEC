"""Why the MSFT capex search ranks its passages as it does. Locked retrieval (exact year)."""

import asyncio
import sys

from openai import AsyncOpenAI
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import create_async_engine

from app.config import settings
from app.database.models import DocumentChunk
from app.retrieval import retriever
from app.retrieval.fusion import RRF_K, reciprocal_rank_fusion
from app.retrieval.queries import fetch_passages, keyword_terms, or_tsquery
from evals.gold import cleaned

QUERY, TICKERS, YEARS = "additions to property and equipment", ["MSFT"], [2024]


async def main():
    engine = create_async_engine(settings.sqlalchemy_database_url)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    try:
        sem, kw = await retriever.hybrid_ids(engine, openai, QUERY, TICKERS, YEARS)
        fused = reciprocal_rank_fusion([sem, kw])
        embedding = await retriever.embed_query(openai, QUERY)
        terms = keyword_terms(QUERY, filtered_by_ticker=True)
        tsq = or_tsquery(terms)
        matches = DocumentChunk.search_vector.op("@@")
        print(f"keyword terms: {terms!r}; semantic list {len(sem)}, keyword list {len(kw)}\n")
        async with engine.connect() as conn:
            ids = [cid for cid, _ in fused[:10]]
            passages = {p.chunk_id: p for p in await fetch_passages(conn, ids)}
            for final, (cid, score) in enumerate(fused[:10], start=1):
                row = (await conn.execute(select(
                    DocumentChunk.embedding.cosine_distance(embedding),
                    matches(func.phraseto_tsquery("english", terms)),
                    matches(func.plainto_tsquery("english", terms)),
                    func.ts_rank_cd(DocumentChunk.search_vector, tsq),
                ).where(DocumentChunk.id == cid))).one()
                s = sem.index(cid) + 1 if cid in sem else None
                k = kw.index(cid) + 1 if cid in kw else None
                p = passages[cid]
                text = cleaned(p.content)
                at = text.find("additions to property and equipment")
                print(f"#{final} {p.location:<7} RRF {score:.5f} = semantic rank {s} + keyword rank {k}")
                print(f"    cosine distance {row[0]:.3f} | exact phrase {row[1]} | all words {row[2]} | ts_rank_cd {row[3]:.3f} | "
                      f"{len(text)} chars, phrase at char {at}")
                print(f"    {text[:150]}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
