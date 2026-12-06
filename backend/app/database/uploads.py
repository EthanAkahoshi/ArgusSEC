"""Uploaded PDFs: the requests that track their ingest (filing_requests, kind upload) and the
documents they become (source_documents, kind upload). Every upload is private to its uploader."""

import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import func, insert, select, text
from sqlalchemy.dialects.postgresql import insert as upsert
from sqlalchemy.ext.asyncio import AsyncEngine

from app.database.filings import ACTIVE, MAX_ACTIVE, RECENT_LIMIT, Refused
from app.database.models import FilingRequest, Profile, SourceDocument
from app.retrieval.queries import UPLOAD, visible_to

DAILY_UPLOADS_PER_USER = 10
MAX_UPLOADS_PER_USER = 50


def upload_refusal(*, active: int, today: int, kept: int) -> Refused | None:
    if active >= MAX_ACTIVE:
        return Refused(429, "Several documents are being added already. Try again in a few minutes.")
    if today >= DAILY_UPLOADS_PER_USER:
        return Refused(429, f"You can upload {DAILY_UPLOADS_PER_USER} PDFs a day. Try again tomorrow.")
    if kept >= MAX_UPLOADS_PER_USER:
        return Refused(429, f"You can keep {MAX_UPLOADS_PER_USER} uploaded PDFs. Remove one to upload another.")
    return None


async def create_upload(
    engine: AsyncEngine, user_id: uuid.UUID, email: str, title: str
) -> tuple[uuid.UUID, uuid.UUID]:
    """Queue an upload as (request id, document id), or raise Refused for a full queue or allowance.

    Deleting an upload doesn't give back its daily allowance: the requests stay counted.
    """
    mine = (FilingRequest.requested_by == user_id) & (FilingRequest.kind == UPLOAD)
    since = datetime.now(UTC) - timedelta(days=1)
    async with engine.begin() as connection:
        # The same lock as 10-K requests: both share the one ingest queue that MAX_ACTIVE guards.
        await connection.execute(text("select pg_advisory_xact_lock(hashtext('filing_requests'))"))
        counts = await connection.execute(
            select(
                select(func.count()).where(FilingRequest.status.in_(ACTIVE)).scalar_subquery(),
                select(func.count()).where(mine, FilingRequest.created_at > since).scalar_subquery(),
                select(func.count())
                .where(SourceDocument.owner_id == user_id, SourceDocument.kind == UPLOAD)
                .scalar_subquery(),
                select(func.count()).where(mine, FilingRequest.status.in_(ACTIVE)).scalar_subquery(),
            )
        )
        active, today, stored, pending = counts.one()
        if refused := upload_refusal(active=active, today=today, kept=stored + pending):
            raise refused
        # The document's owner_id points at profiles, and nothing creates one on sign-up.
        await connection.execute(
            upsert(Profile).values(id=user_id, email=email).on_conflict_do_nothing(index_elements=["id"])
        )
        document_id = uuid.uuid4()
        request_id = await connection.scalar(
            insert(FilingRequest)
            .values(kind=UPLOAD, document_id=document_id, title=title, requested_by=user_id)
            .returning(FilingRequest.id)
        )
        return request_id, document_id


async def recent_uploads(engine: AsyncEngine, user_id: uuid.UUID) -> list[dict[str, Any]]:
    statement = (
        select(
            FilingRequest.id,
            FilingRequest.title,
            FilingRequest.status,
            FilingRequest.error,
            FilingRequest.created_at,
        )
        .where(FilingRequest.requested_by == user_id, FilingRequest.kind == UPLOAD)
        .order_by(FilingRequest.created_at.desc())
        .limit(RECENT_LIMIT)
    )
    async with engine.connect() as connection:
        return [dict(row._mapping) for row in (await connection.execute(statement)).all()]


async def own_uploads(engine: AsyncEngine, user_id: uuid.UUID) -> list[dict[str, Any]]:
    statement = (
        select(SourceDocument.id, SourceDocument.title, SourceDocument.page_count, SourceDocument.created_at)
        .where(SourceDocument.owner_id == user_id, SourceDocument.kind == UPLOAD)
        .order_by(SourceDocument.created_at.desc())
    )
    async with engine.connect() as connection:
        return [dict(row._mapping) for row in (await connection.execute(statement)).all()]


async def titles(engine: AsyncEngine, user_id: uuid.UUID) -> list[str]:
    """The titles of the user's uploads, for the agent's search_uploads tool."""
    statement = (
        select(SourceDocument.title)
        .where(SourceDocument.owner_id == user_id, SourceDocument.kind == UPLOAD)
        .distinct()
        .order_by(SourceDocument.title)
    )
    async with engine.connect() as connection:
        return list((await connection.scalars(statement)).all())


async def file_title(engine: AsyncEngine, document_id: uuid.UUID, user_id: uuid.UUID) -> str | None:
    """The upload's title if user_id may read it; None for missing, not an upload, or not theirs."""
    statement = select(SourceDocument.title).where(
        SourceDocument.id == document_id, SourceDocument.kind == UPLOAD, visible_to(user_id)
    )
    async with engine.connect() as connection:
        return await connection.scalar(statement)
