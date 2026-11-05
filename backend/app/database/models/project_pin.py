import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, Index, Text, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base


class ProjectPin(Base):
    __tablename__ = "project_pins"
    # md5, because a long quote can exceed Postgres's size limit for a btree index entry.
    __table_args__ = (
        Index(
            "project_pins_unique_quote",
            "project_id",
            "chunk_id",
            text("md5(quote)"),
            unique=True,
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        primary_key=True, server_default=text("gen_random_uuid()")
    )
    project_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("projects.id", ondelete="CASCADE")
    )
    # Nullable so re-ingesting a filing (new chunks) doesn't delete pins; the snapshot stays.
    chunk_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("document_chunks.id", ondelete="SET NULL")
    )
    thread_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("chat_threads.id", ondelete="SET NULL")
    )
    quote: Mapped[str] = mapped_column(Text)
    company: Mapped[str] = mapped_column(Text)
    filing: Mapped[str] = mapped_column(Text)
    location: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
