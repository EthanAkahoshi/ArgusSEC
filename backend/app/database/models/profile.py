import uuid
from datetime import datetime

from sqlalchemy import DateTime, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.database.models.base import Base


class Profile(Base):
    __tablename__ = "profiles"

    # Same id as Supabase's auth.users row; the FK to auth.users is added in the migration
    # because that table lives outside our metadata.
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True)
    email: Mapped[str] = mapped_column(Text, unique=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now()
    )
