import uuid
from datetime import UTC, datetime
from typing import Any

from supabase import AsyncClient

Row = dict[str, Any]


async def list_threads(db: AsyncClient, user_id: uuid.UUID) -> list[Row]:
    response = await (
        db.table("chat_threads")
        .select("id, title, updated_at")
        .eq("user_id", str(user_id))
        .order("updated_at", desc=True)
        .execute()
    )
    return response.data


async def create_thread(db: AsyncClient, user_id: uuid.UUID, email: str) -> Row:
    # Nothing creates profiles on sign-up, so make sure the thread's FK target exists.
    await db.table("profiles").upsert({"id": str(user_id), "email": email}).execute()
    response = await db.table("chat_threads").insert({"user_id": str(user_id)}).execute()
    thread = response.data[0]
    return {key: thread[key] for key in ("id", "title", "updated_at")}


async def get_thread(db: AsyncClient, thread_id: uuid.UUID) -> Row | None:
    response = await (
        db.table("chat_threads")
        .select("id, user_id, title")
        .eq("id", str(thread_id))
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


async def list_messages(db: AsyncClient, thread_id: uuid.UUID) -> list[Row]:
    response = await (
        db.table("chat_messages")
        .select("id, role, parts")
        .eq("thread_id", str(thread_id))
        .order("created_at")
        .execute()
    )
    return response.data


async def save_turn(db: AsyncClient, thread: Row, user_message: Row, assistant_message: Row) -> None:
    await db.table("chat_messages").insert([user_message, assistant_message]).execute()
    changes: Row = {"updated_at": datetime.now(UTC).isoformat()}
    if thread["title"] is None:
        changes["title"] = user_message["content"][:80]
    await db.table("chat_threads").update(changes).eq("id", thread["id"]).execute()
