import uuid
from datetime import date, datetime

from sqlalchemy import (
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Text,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base

KINDS = ("sec_10k", "upload")
SEC_FIELDS = ("accession_number", "ticker", "cik", "form", "fiscal_year", "filing_date", "source_url")


class SourceDocument(Base):
    __tablename__ = "source_documents"
    __table_args__ = (
        # Natural key from SEC EDGAR, once in the shared corpus and once per user, so ingestion
        # can re-run without duplicates. NULLS NOT DISTINCT makes two shared copies collide.
        # Partial, because uploads have no accession number and would collide with each other.
        Index(
            "source_documents_accession_owner_key",
            "accession_number",
            "owner_id",
            unique=True,
            postgresql_nulls_not_distinct=True,
            postgresql_where=text("kind = 'sec_10k'"),
        ),
        CheckConstraint(f"kind in {KINDS}", name="source_documents_kind"),
        CheckConstraint(
            "kind <> 'sec_10k' or (" + " and ".join(f"{field} is not null" for field in SEC_FIELDS) + ")",
            name="source_documents_sec_fields",
        ),
        # An upload is always private to the user who uploaded it.
        CheckConstraint(
            "kind <> 'upload' or (owner_id is not null and title is not null and page_count is not null)",
            name="source_documents_upload_fields",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    # sec_10k: a 10-K from EDGAR. upload: a PDF a user uploaded; the SEC columns are null.
    kind: Mapped[str] = mapped_column(Text, server_default="sec_10k")
    accession_number: Mapped[str | None] = mapped_column(Text)
    # None: the shared corpus everyone searches. Otherwise only this user can see the document.
    owner_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("profiles.id", ondelete="CASCADE"), index=True
    )
    ticker: Mapped[str | None] = mapped_column(Text, index=True)
    # The name EDGAR gives, for filings users add; the original five use short names in code.
    company: Mapped[str | None] = mapped_column(Text)
    # Uploads: the cleaned file name, shown to the user and the model.
    title: Mapped[str | None] = mapped_column(Text)
    page_count: Mapped[int | None] = mapped_column(Integer)
    cik: Mapped[str | None] = mapped_column(Text)
    form: Mapped[str | None] = mapped_column(Text)
    fiscal_year: Mapped[int | None] = mapped_column(Integer, index=True)
    filing_date: Mapped[date | None] = mapped_column(Date)
    report_date: Mapped[date | None] = mapped_column(Date)
    source_url: Mapped[str | None] = mapped_column(Text)
    # Uploads keep their extracted text here, pages separated by form feeds.
    markdown: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
