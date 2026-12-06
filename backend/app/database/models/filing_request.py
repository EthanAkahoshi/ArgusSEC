import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base

STATUSES = ("queued", "running", "done", "failed")
ACTIVE = "status in ('queued', 'running')"


class FilingRequest(Base):
    """A user's request to add one 10-K to their own filings, and how its ingest went."""

    __tablename__ = "filing_requests"
    __table_args__ = (
        CheckConstraint(f"status in {STATUSES}", name="filing_requests_status"),
        # One ingest per user and filing at a time, even if two requests race past the API's check.
        Index(
            "filing_requests_one_active",
            "requested_by",
            "ticker",
            "fiscal_year",
            unique=True,
            postgresql_where=text(ACTIVE),
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    ticker: Mapped[str] = mapped_column(Text)
    fiscal_year: Mapped[int] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Text, server_default="queued")
    # Shown to the user, so it never holds exception text.
    error: Mapped[str | None] = mapped_column(Text)
    requested_by: Mapped[uuid.UUID] = mapped_column(index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )
