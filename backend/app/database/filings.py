"""filing_requests: who asked for which 10-K, and how its ingest went."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import exists, func, insert, select, text, update
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database.models import FilingRequest, SourceDocument

# Ingests run one at a time; more than this waiting means someone is filling the queue.
MAX_ACTIVE = 3
DAILY_LIMIT_PER_USER = 5
RECENT_LIMIT = 10
ACTIVE = ("queued", "running")
INTERRUPTED = "The server restarted while adding this filing. Try again."


class Refused(Exception):
    """A request the API turns down; the message is safe to show."""

    def __init__(self, status_code: int, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code


def refusal(
    ticker: str, fiscal_year: int, *, stored: bool, being_added: bool, active: int, today: int
) -> Refused | None:
    if stored:
        return Refused(409, f"{ticker} FY{fiscal_year} is already in the filings.")
    if being_added:
        return Refused(409, f"{ticker} FY{fiscal_year} is already being added.")
    if active >= MAX_ACTIVE:
        return Refused(429, "Several filings are being added already. Try again in a few minutes.")
    if today >= DAILY_LIMIT_PER_USER:
        return Refused(429, f"You can add {DAILY_LIMIT_PER_USER} filings a day. Try again tomorrow.")
    return None


async def create_request(
    engine: AsyncEngine, user_id: uuid.UUID, ticker: str, fiscal_year: int
) -> uuid.UUID:
    """Queue a request, or raise Refused for a duplicate or a full queue or daily allowance."""
    active = FilingRequest.status.in_(ACTIVE)
    same = (FilingRequest.ticker == ticker) & (FilingRequest.fiscal_year == fiscal_year)
    since = datetime.now(UTC) - timedelta(days=1)
    async with engine.begin() as connection:
        # Serialises concurrent requests, so two can't both pass the checks below.
        await connection.execute(text("select pg_advisory_xact_lock(hashtext('filing_requests'))"))
        counts = await connection.execute(
            select(
                exists().where(SourceDocument.ticker == ticker, SourceDocument.fiscal_year == fiscal_year),
                exists().where(same, active),
                select(func.count()).where(active).scalar_subquery(),
                select(func.count())
                .where(FilingRequest.requested_by == user_id, FilingRequest.created_at > since)
                .scalar_subquery(),
            )
        )
        stored, being_added, active_count, today = counts.one()
        if refused := refusal(
            ticker, fiscal_year, stored=stored, being_added=being_added, active=active_count, today=today
        ):
            raise refused
        return await connection.scalar(
            insert(FilingRequest)
            .values(ticker=ticker, fiscal_year=fiscal_year, requested_by=user_id)
            .returning(FilingRequest.id)
        )


async def has_accession(engine: AsyncEngine, accession_number: str) -> bool:
    statement = select(exists().where(SourceDocument.accession_number == accession_number))
    async with engine.connect() as connection:
        return bool(await connection.scalar(statement))


async def set_status(
    engine: AsyncEngine, request_id: uuid.UUID, status: str, error: str | None = None
) -> None:
    async with engine.begin() as connection:
        await connection.execute(
            update(FilingRequest)
            .where(FilingRequest.id == request_id)
            .values(status=status, error=error, updated_at=func.now())
        )


async def fail_interrupted(engine: AsyncEngine) -> None:
    """At startup nothing is running, so any active request died with the previous process."""
    async with engine.begin() as connection:
        await connection.execute(
            update(FilingRequest)
            .where(FilingRequest.status.in_(ACTIVE))
            .values(status="failed", error=INTERRUPTED, updated_at=func.now())
        )


async def recent_requests(engine: AsyncEngine, user_id: uuid.UUID) -> list[dict[str, Any]]:
    columns = (
        FilingRequest.id,
        FilingRequest.ticker,
        FilingRequest.fiscal_year,
        FilingRequest.status,
        FilingRequest.error,
        FilingRequest.created_at,
    )
    statement = (
        select(*columns)
        .where(FilingRequest.requested_by == user_id)
        .order_by(FilingRequest.created_at.desc())
        .limit(RECENT_LIMIT)
    )
    async with engine.connect() as connection:
        return [dict(row._mapping) for row in (await connection.execute(statement)).all()]
