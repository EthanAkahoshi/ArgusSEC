import uuid
from datetime import date, datetime

from sqlalchemy import Date, DateTime, Integer, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base


class SourceDocument(Base):
    __tablename__ = "source_documents"

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    # Natural key from SEC EDGAR; lets ingestion re-run without creating duplicates.
    accession_number: Mapped[str] = mapped_column(Text, unique=True)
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
