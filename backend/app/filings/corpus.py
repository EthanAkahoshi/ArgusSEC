"""Which companies and fiscal years the filings cover.

Loaded from source_documents at startup and after each added filing. Kept in this module rather
than app.state because the agent's tools, its instructions and the chat labels all read it, and
they're module-level; both dicts change in place, so importers always see the current corpus.
"""

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database.models import SourceDocument

# Short names for the original five; filings added later use the name EDGAR gives.
COMPANY_NAMES = {
    "AAPL": "Apple",
    "AMZN": "Amazon",
    "GOOGL": "Alphabet",
    "MSFT": "Microsoft",
    "NVDA": "NVIDIA",
}
# Ticker -> fiscal years with a 10-K. Starts as the original corpus, so code runs before the first load.
YEARS: dict[str, list[int]] = {ticker: list(range(2021, 2026)) for ticker in COMPANY_NAMES}


def tickers() -> list[str]:
    return sorted(YEARS)


def first_year() -> int:
    return min(min(years) for years in YEARS.values())


def last_year() -> int:
    return max(max(years) for years in YEARS.values())


def load(rows: list[tuple[str, str | None, int]]) -> None:
    """(ticker, company, fiscal_year) rows. An empty table keeps the defaults rather than cover nothing."""
    if not rows:
        return
    years: dict[str, set[int]] = {}
    for ticker, company, fiscal_year in rows:
        years.setdefault(ticker, set()).add(fiscal_year)
        if company:
            COMPANY_NAMES.setdefault(ticker, company)
    YEARS.clear()
    YEARS.update({ticker: sorted(found) for ticker, found in years.items()})


async def refresh(engine: AsyncEngine) -> None:
    statement = select(
        SourceDocument.ticker, SourceDocument.company, SourceDocument.fiscal_year
    ).distinct()
    async with engine.connect() as connection:
        load([tuple(row) for row in (await connection.execute(statement)).all()])
