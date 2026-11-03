import uuid
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Header, HTTPException
from supabase import AsyncClient
from supabase_auth.errors import AuthApiError

from app.database.supabase import get_db


@dataclass(frozen=True)
class CurrentUser:
    id: uuid.UUID
    email: str


async def get_current_user(
    db: Annotated[AsyncClient, Depends(get_db)],
    authorization: Annotated[str | None, Header()] = None,
) -> CurrentUser:
    scheme, _, token = (authorization or "").partition(" ")
    if scheme.lower() != "bearer" or not token:
        raise HTTPException(401, "Missing bearer token")
    try:
        response = await db.auth.get_user(token)
    except AuthApiError:
        response = None
    if response is None:
        raise HTTPException(401, "Invalid or expired token")
    return CurrentUser(id=uuid.UUID(response.user.id), email=response.user.email or "")
