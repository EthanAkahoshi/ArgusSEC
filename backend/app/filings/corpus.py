"""Which companies and fiscal years the filings cover.

YEARS is the shared corpus (owner_id null), loaded at startup. Each user also sees the filings
they added; coverage() merges those in per request, so one user's filings never reach another's
prompt. Kept in this module rather than app.state because the agent's instructions and tools and
the chat labels all read it; the dicts change in place, so importers see the current corpus.
"""

import uuid

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database.models import SourceDocument

Years = dict[str, list[int]]

# Short names for the original five; filings added later use the name EDGAR gives. Holds the
# names of every user's added companies too: it's only looked up by a ticker the reader can
# already see, and a public company's name is no secret.
COMPANY_NAMES = {
    "AAPL": "Apple",
    "AMZN": "Amazon",
    "GOOGL": "Alphabet",
    "MSFT": "Microsoft",
    "NVDA": "NVIDIA",
}
# Ticker -> fiscal years with a shared 10-K. Starts as the original corpus, so code runs before the first load.
YEARS: Years = {ticker: list(range(2021, 2026)) for ticker in COMPANY_NAMES}


def tickers(years: Years | None = None) -> list[str]:
    return sorted(YEARS if years is None else years)


def first_year(years: Years | None = None) -> int:
    return min(min(found) for found in (YEARS if years is None else years).values())


def last_year(years: Years | None = None) -> int:
    return max(max(found) for found in (YEARS if years is None else years).values())


def load(rows: list[tuple[str, str | None, int]]) -> None:
    """Shared (ticker, company, fiscal_year) rows. An empty table keeps the defaults rather than cover nothing."""
    if not rows:
        return
    years: dict[str, set[int]] = {}
    for ticker, company, fiscal_year in rows:
        years.setdefault(ticker, set()).add(fiscal_year)
        if company:
            COMPANY_NAMES.setdefault(ticker, company)
    YEARS.clear()
    YEARS.update({ticker: sorted(found) for ticker, found in years.items()})


def merged(own: list[tuple[str, int]]) -> Years:
    """The shared years plus a user's own (ticker, fiscal_year) rows."""
    years = {ticker: set(found) for ticker, found in YEARS.items()}
    for ticker, fiscal_year in own:
        years.setdefault(ticker, set()).add(fiscal_year)
    return {ticker: sorted(found) for ticker, found in years.items()}


async def refresh(engine: AsyncEngine) -> None:
    statement = select(
        SourceDocument.ticker,
        SourceDocument.company,
        SourceDocument.fiscal_year,
        SourceDocument.owner_id.is_(None),
    ).where(SourceDocument.kind == "sec_10k").distinct()
    async with engine.connect() as connection:
        rows = (await connection.execute(statement)).all()
    load([(ticker, company, year) for ticker, company, year, shared in rows if shared])
    for ticker, company, _, _ in rows:
        if company:
            COMPANY_NAMES.setdefault(ticker, company)


async def coverage(engine: AsyncEngine, user_id: uuid.UUID) -> Years:
    """The shared corpus plus the user's own filings. One indexed query, so it isn't cached."""
    statement = (
        select(SourceDocument.ticker, SourceDocument.fiscal_year)
        .where(SourceDocument.owner_id == user_id, SourceDocument.kind == "sec_10k")
        .distinct()
    )
    async with engine.connect() as connection:
        own = (await connection.execute(statement)).all()
    return merged([(ticker, year) for ticker, year in own])
