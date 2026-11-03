from fastapi import Request
from supabase import AsyncClient, acreate_client

from app.config import settings


async def create_admin_client() -> AsyncClient:
    # service_role bypasses RLS, so every query on user data must filter by the authenticated user.
    return await acreate_client(
        settings.SUPABASE_URL, settings.SUPABASE_SERVICE_ROLE_KEY.get_secret_value()
    )


def get_db(request: Request) -> AsyncClient:
    return request.app.state.supabase
