"""filing_requests: who asked for which 10-K, and how its ingest went; and the filings users added."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import delete, exists, func, insert, select, text, update
from sqlalchemy.dialects.postgresql import insert as upsert
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database.models import FilingRequest, Profile, SourceDocument
from app.retrieval.queries import visible_to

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
    engine: AsyncEngine, user_id: uuid.UUID, email: str, ticker: str, fiscal_year: int
) -> uuid.UUID:
    """Queue a request, or raise Refused for a duplicate or a full queue or daily allowance.

    A duplicate is the filing in the shared corpus or this user's own, or this user already
    adding it. Other users' copies don't count: each user's added filings are private.
    """
    active = FilingRequest.status.in_(ACTIVE)
    same = (
        (FilingRequest.ticker == ticker)
        & (FilingRequest.fiscal_year == fiscal_year)
        & (FilingRequest.requested_by == user_id)
    )
    since = datetime.now(UTC) - timedelta(days=1)
    async with engine.begin() as connection:
        # Serialises concurrent requests, so two can't both pass the checks below.
        await connection.execute(text("select pg_advisory_xact_lock(hashtext('filing_requests'))"))
        counts = await connection.execute(
            select(
                exists().where(
                    SourceDocument.ticker == ticker,
                    SourceDocument.fiscal_year == fiscal_year,
                    visible_to(user_id),
                ),
                exists().where(same, active),
                select(func.count()).where(active).scalar_subquery(),
                select(func.count())
                .where(
                    FilingRequest.requested_by == user_id,
                    FilingRequest.kind == "sec_10k",
                    FilingRequest.created_at > since,
                )
                .scalar_subquery(),
            )
        )
        stored, being_added, active_count, today = counts.one()
        if refused := refusal(
            ticker, fiscal_year, stored=stored, being_added=being_added, active=active_count, today=today
        ):
            raise refused
        # The added filing's owner_id points at profiles, and nothing creates one on sign-up.
        await connection.execute(
            upsert(Profile).values(id=user_id, email=email).on_conflict_do_nothing(index_elements=["id"])
        )
        return await connection.scalar(
            insert(FilingRequest)
            .values(ticker=ticker, fiscal_year=fiscal_year, requested_by=user_id)
            .returning(FilingRequest.id)
        )


async def has_accession(engine: AsyncEngine, accession_number: str, user_id: uuid.UUID) -> bool:
    statement = select(
        exists().where(SourceDocument.accession_number == accession_number, visible_to(user_id))
    )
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


async def fail_interrupted(engine: AsyncEngine) -> list[uuid.UUID]:
    """At startup nothing is running, so any active request died with the previous process.

    Returns the document ids of the interrupted uploads, whose stored PDFs are now orphans.
    """
    async with engine.begin() as connection:
        ids = await connection.scalars(
            update(FilingRequest)
            .where(FilingRequest.status.in_(ACTIVE))
            .values(status="failed", error=INTERRUPTED, updated_at=func.now())
            .returning(FilingRequest.document_id)
        )
        return [document_id for document_id in ids if document_id is not None]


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
        .where(FilingRequest.requested_by == user_id, FilingRequest.kind == "sec_10k")
        .order_by(FilingRequest.created_at.desc())
        .limit(RECENT_LIMIT)
    )
    async with engine.connect() as connection:
        return [dict(row._mapping) for row in (await connection.execute(statement)).all()]


async def own_documents(engine: AsyncEngine, user_id: uuid.UUID) -> list[dict[str, Any]]:
    """The filings this user added, which only they can see."""
    statement = (
        select(
            SourceDocument.id,
            SourceDocument.ticker,
            SourceDocument.company,
            SourceDocument.fiscal_year,
            SourceDocument.filing_date,
        )
        .where(SourceDocument.owner_id == user_id, SourceDocument.kind == "sec_10k")
        .order_by(SourceDocument.ticker, SourceDocument.fiscal_year)
    )
    async with engine.connect() as connection:
        return [dict(row._mapping) for row in (await connection.execute(statement)).all()]


async def delete_document(engine: AsyncEngine, document_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """Delete one of the user's added filings or uploads and its chunks (FK cascade).

    Shared filings never match. An upload's stored PDF is the caller's to remove.
    """
    statement = (
        delete(SourceDocument)
        .where(SourceDocument.id == document_id, SourceDocument.owner_id == user_id)
        .returning(SourceDocument.id)
    )
    async with engine.begin() as connection:
        return (await connection.scalar(statement)) is not None
