import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, Index, Integer, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base

STATUSES = ("queued", "running", "done", "failed")
ACTIVE = "status in ('queued', 'running')"


class FilingRequest(Base):
    """A user's request to add one 10-K or upload one PDF, and how its ingest went."""

    __tablename__ = "filing_requests"
    __table_args__ = (
        CheckConstraint(f"status in {STATUSES}", name="filing_requests_status"),
        CheckConstraint(
            "(kind = 'sec_10k' and ticker is not null and fiscal_year is not null)"
            " or (kind = 'upload' and document_id is not null and title is not null)",
            name="filing_requests_kind_fields",
        ),
        # One ingest per user and filing at a time, even if two requests race past the API's check.
        # Uploads have no ticker, and NULLs are distinct here, so they never collide.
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
    # sec_10k or upload, as source_documents.kind. Uploads count here even after they're deleted.
    kind: Mapped[str] = mapped_column(Text, server_default="sec_10k")
    ticker: Mapped[str | None] = mapped_column(Text)
    fiscal_year: Mapped[int | None] = mapped_column(Integer)
    # Uploads: the id the document gets when ingest succeeds, which also names its stored PDF.
    document_id: Mapped[uuid.UUID | None] = mapped_column()
    title: Mapped[str | None] = mapped_column(Text)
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
