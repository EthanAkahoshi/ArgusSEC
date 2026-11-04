"""Eyeball retrieval on the client brief's questions: semantic vs keyword vs hybrid, side by side.

Run from backend/:
  uv run python -m evals.check_retrieval                                    # the 10 brief questions
  uv run python -m evals.check_retrieval "Data Center demand" --ticker NVDA --year 2025
"""

import argparse
import asyncio
import sys
import uuid

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.config import settings
from app.retrieval.fusion import reciprocal_rank_fusion
from app.retrieval.queries import SourcePassage, fetch_passages
from app.retrieval.retriever import hybrid_ids

SHOW = 5

# (question, tickers it is about). Brief questions span companies and years on purpose:
# one unfiltered search won't cover them all; the agent will issue filtered searches per company.
BRIEF_QUESTIONS = [
    (
        (
            "Across Apple's 2021-2025 10-Ks, how did the revenue mix between iPhone, Services, Mac, iPad, "
            "and Wearables change, and which category appears to have contributed most to any mix shift?"
        ),
        ["AAPL"],
    ),
    (
        (
            "For Amazon, compare AWS operating income and margin against North America and International "
            "from 2021-2025. In which years did AWS appear to fund losses or weaker profitability elsewhere?"
        ),
        ["AMZN"],
    ),
    (
        (
            "How did NVIDIA describe demand drivers, customer concentration, and supply constraints for its "
            "Data Center business from fiscal 2021 through fiscal 2025?"
        ),
        ["NVDA"],
    ),
    (
        (
            "Across Microsoft's 2021-2025 filings, what changed in the way the company describes Azure, "
            "AI infrastructure, and cloud capacity constraints?"
        ),
        ["MSFT"],
    ),
    (
        (
            "For Alphabet, how did Google Search, YouTube ads, Google Network, subscriptions/platforms/devices, "
            "and Google Cloud revenue trends differ across the available 10-Ks?"
        ),
        ["GOOGL"],
    ),
    (
        (
            "Which of the five companies added, removed, or materially changed risk-factor language related to "
            "AI, cloud infrastructure, export controls, supply chain concentration, or regulation between 2021 and 2025?"
        ),
        ["AAPL", "AMZN", "GOOGL", "MSFT", "NVDA"],
    ),
    (
        (
            "For Apple and NVIDIA, what do the filings say about supplier concentration or dependence on "
            "third-party manufacturing, and did the wording become more or less urgent over time?"
        ),
        ["AAPL", "NVDA"],
    ),
    (
        (
            "Compare capital expenditures and purchase commitments for Microsoft, Alphabet, Amazon, and NVIDIA. "
            "What do the filings imply about the scale and timing of AI/cloud infrastructure investment?"
        ),
        ["MSFT", "GOOGL", "AMZN", "NVDA"],
    ),
    (
        (
            "For each company, summarize the most important geographic revenue exposures disclosed in the "
            "latest 10-K, then identify any year-over-year changes that could matter to an analyst."
        ),
        ["AAPL", "AMZN", "GOOGL", "MSFT", "NVDA"],
    ),
    (
        (
            "If an analyst asks whether the filings prove that generative AI improved margins for any of these "
            "companies, what evidence exists in the corpus, and where should the bot refuse to infer beyond the filings?"
        ),
        ["AAPL", "AMZN", "GOOGL", "MSFT", "NVDA"],
    ),
]


def line(rank: int, passage: SourcePassage) -> str:
    where = f"p.{passage.page}" if passage.page is not None else "p.?"
    snippet = " ".join(passage.content.split())[:90]
    return f"  {rank}. {passage.ticker:<5} FY{passage.fiscal_year} {where:<6} {(passage.section or '-')[:40]:<40}  {snippet}"


async def show(
    engine: AsyncEngine,
    openai: AsyncOpenAI,
    query: str,
    tickers: list[str] | None,
    years: list[int] | None,
    expected: list[str] | None = None,
) -> None:
    semantic_ids, keyword_ids = await hybrid_ids(engine, openai, query, tickers, years)
    hybrid = [
        chunk_id for chunk_id, _ in reciprocal_rank_fusion([semantic_ids, keyword_ids])
    ]
    rankings: dict[str, list[uuid.UUID]] = {
        "Semantic": semantic_ids,
        "Keyword": keyword_ids,
        "Hybrid": hybrid,
    }
    async with engine.connect() as connection:
        passages = {
            label: await fetch_passages(connection, ids[:SHOW])
            for label, ids in rankings.items()
        }

    print(f"\nQ: {query}")
    print(f"   semantic {len(semantic_ids)} / keyword {len(keyword_ids)} candidates")
    for label, found in passages.items():
        print(f" {label}")
        for rank, passage in enumerate(found, start=1):
            print(line(rank, passage))
    if expected:
        covered = sorted({passage.ticker for passage in passages["Hybrid"]})
        missing = sorted(set(expected) - set(covered))
        print(
            f" Hybrid top {SHOW} covers {covered}"
            + (f"; missing {missing}" if missing else "")
        )


async def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "query", nargs="?", help="ad-hoc query; omit to run the brief questions"
    )
    parser.add_argument(
        "--ticker", action="append", help="filter by ticker (repeatable)"
    )
    parser.add_argument(
        "--year", action="append", type=int, help="filter by fiscal year (repeatable)"
    )
    args = parser.parse_args()

    engine = create_async_engine(settings.sqlalchemy_database_url)
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value())
    try:
        if args.query:
            await show(engine, openai, args.query, args.ticker, args.year)
        else:
            for question, expected in BRIEF_QUESTIONS:
                await show(engine, openai, question, args.ticker, args.year, expected)
    finally:
        await engine.dispose()


if __name__ == "__main__":
    # Filing text has symbols (e.g. ☒) the Windows console code page can't print.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # psycopg's async mode can't run on Windows' default ProactorEventLoop.
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
