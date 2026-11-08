"""Score retrieval against the answer key: semantic vs keyword vs hybrid. Small embedding cost.

Run from backend/:
  uv run python -m evals.eval_retrieval                # dev split
  uv run python -m evals.eval_retrieval --split test   # only once the code is frozen

"filtered" passes the ticker and years the agent would pass. "unfiltered" searches everything,
which is harder and shows how much the filters are doing. k is the agent's own SEARCH_K.
"""

import argparse
import asyncio
import sys

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.assistant.agent import SEARCH_K
from app.config import settings
from app.retrieval import retriever
from app.retrieval.queries import SourcePassage, fetch_passages
from evals.gold import Evidence, GoldQuestion, evidence_rank, load_gold, mean

METHODS = ("semantic", "keyword", "hybrid")


async def rankings(
    engine: AsyncEngine, openai: AsyncOpenAI, query: str, tickers: list[str] | None, years: list[int] | None
) -> dict[str, list[SourcePassage]]:
    semantic_ids, keyword_ids = await retriever.hybrid_ids(engine, openai, query, tickers, years)
    async with engine.connect() as connection:
        semantic = await fetch_passages(connection, semantic_ids[:SEARCH_K])
        keyword = await fetch_passages(connection, keyword_ids[:SEARCH_K])
    # The production path, so hybrid includes the per-year balancing the agent really gets.
    hybrid = await retriever.search(engine, openai, query, tickers, years, k=SEARCH_K)
    return {"semantic": semantic, "keyword": keyword, "hybrid": hybrid}


def scores(ranks: list[int | None]) -> tuple[float, float]:
    """(recall@k, MRR@k)"""
    return mean([rank is not None for rank in ranks]), mean([1 / rank if rank else 0 for rank in ranks])


async def evaluate(
    engine: AsyncEngine, openai: AsyncOpenAI, questions: list[GoldQuestion], filtered: bool
) -> tuple[dict[str, list[int | None]], list[str]]:
    ranks: dict[str, list[int | None]] = {method: [] for method in METHODS}
    misses = []
    for question in questions:
        for evidence in question.evidence:
            found = await rankings_for(engine, openai, question, evidence, filtered)
            for method in METHODS:
                ranks[method].append(evidence_rank(evidence, found[method]))
            if ranks["hybrid"][-1] is None:
                misses.append(f"{question.id}: {evidence.ticker} {evidence.any_of[0][:50]}")
    return ranks, misses


async def rankings_for(
    engine: AsyncEngine, openai: AsyncOpenAI, question: GoldQuestion, evidence: Evidence, filtered: bool
) -> dict[str, list[SourcePassage]]:
    tickers = [evidence.ticker] if filtered else None
    years = evidence.fiscal_years if filtered else None
    return await rankings(engine, openai, question.question, tickers, years)


async def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--split", choices=["dev", "test", "test2", "all"], default="dev")
    args = parser.parse_args()

    questions = [q for q in load_gold(args.split) if q.evidence]
    engine = create_async_engine(settings.sqlalchemy_database_url)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    try:
        for filtered in (True, False):
            ranks, misses = await evaluate(engine, openai, questions, filtered)
            label = "filtered" if filtered else "unfiltered"
            print(f"\n{label}: {len(ranks['hybrid'])} evidence items, {len(questions)} questions, k={SEARCH_K}")
            for method in METHODS:
                recall, mrr = scores(ranks[method])
                hits = sum(rank is not None for rank in ranks[method])
                print(f"  {method:<9} recall {hits}/{len(ranks[method])} = {recall:.2f}   MRR {mrr:.2f}")
            for miss in misses:
                print(f"  hybrid miss: {miss}")
    finally:
        await engine.dispose()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # psycopg's async mode can't run on Windows' default ProactorEventLoop.
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
