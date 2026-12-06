import uuid
from datetime import date, datetime

from sqlalchemy import (
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Text,
    UniqueConstraint,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base


class SourceDocument(Base):
    __tablename__ = "source_documents"
    __table_args__ = (
        # Natural key from SEC EDGAR, once in the shared corpus and once per user, so ingestion
        # can re-run without duplicates. NULLS NOT DISTINCT makes two shared copies collide.
        UniqueConstraint(
            "accession_number",
            "owner_id",
            name="source_documents_accession_owner_key",
            postgresql_nulls_not_distinct=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    accession_number: Mapped[str] = mapped_column(Text)
    # None: the shared corpus everyone searches. Otherwise only this user can see the filing.
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True
    )
    ticker: Mapped[str] = mapped_column(Text, index=True)
    # The name EDGAR gives, for filings users add; the original five use short names in code.
    company: Mapped[str | None] = mapped_column(Text)
    cik: Mapped[str] = mapped_column(Text)
    form: Mapped[str] = mapped_column(Text)
    fiscal_year: Mapped[int] = mapped_column(Integer, index=True)
    filing_date: Mapped[date] = mapped_column(Date)
    report_date: Mapped[date | None] = mapped_column(Date)
    source_url: Mapped[str] = mapped_column(Text)
    markdown: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
