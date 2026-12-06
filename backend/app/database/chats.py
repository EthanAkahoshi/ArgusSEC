import uuid
from datetime import UTC, datetime
from typing import Any

from sqlalchemy import insert, update
from sqlalchemy.ext.asyncio import AsyncEngine
from supabase import AsyncClient

from app.assistant.outputs import GroundedAnswer
from app.chat.messages import citation_records
from app.database.models import ChatMessage, ChatThread, MessageCitation

Row = dict[str, Any]


async def list_threads(
    db: AsyncClient, user_id: uuid.UUID, project_id: uuid.UUID | None = None
) -> list[Row]:
    query = db.table("chat_threads").select("id, title, updated_at, project_id")
    query = query.eq("user_id", str(user_id))
    if project_id:
        query = query.eq("project_id", str(project_id))
    response = await query.order("updated_at", desc=True).execute()
    return response.data


async def create_thread(
    db: AsyncClient, user_id: uuid.UUID, email: str, project_id: uuid.UUID | None = None
) -> Row:
    # Nothing creates profiles on sign-up, so make sure the thread's FK target exists.
    await db.table("profiles").upsert({"id": str(user_id), "email": email}).execute()
    row = {"user_id": str(user_id), "project_id": str(project_id) if project_id else None}
    response = await db.table("chat_threads").insert(row).execute()
    thread = response.data[0]
    return {key: thread[key] for key in ("id", "title", "updated_at", "project_id")}


async def get_thread(db: AsyncClient, thread_id: uuid.UUID) -> Row | None:
    response = await (
        db.table("chat_threads")
        .select("id, user_id, title")
        .eq("id", str(thread_id))
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


async def delete_thread(db: AsyncClient, thread_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    """Messages and citations go with it (FK cascade); pins made from it stay in their project."""
    response = await (
        db.table("chat_threads")
        .delete()
        .eq("id", str(thread_id))
        .eq("user_id", str(user_id))
        .execute()
    )
    return bool(response.data)


async def list_messages(db: AsyncClient, thread_id: uuid.UUID) -> list[Row]:
    response = await (
        db.table("chat_messages")
        .select("id, role, parts")
        .eq("thread_id", str(thread_id))
        .order("created_at")
        .execute()
    )
    return response.data


async def save_turn(
    engine: AsyncEngine,
    thread: Row,
    user_message: Row,
    assistant_message: Row,
    result: GroundedAnswer,
) -> None:
    """One transaction, because PostgREST can't span tables: an answer never loses its citations."""
    citations = [
        {
            "message_id": assistant_message["id"],
            "chunk_id": uuid.UUID(record["chunk_id"]),
            "citation_number": record["number"],
            "quote": record["quote"],
            "source": record["source"],
        }
        for record in citation_records(result)
    ]
    changes: Row = {"updated_at": datetime.now(UTC)}
    if thread["title"] is None:
        changes["title"] = user_message["content"][:80]

    async with engine.begin() as connection:
        await connection.execute(insert(ChatMessage), [user_message, assistant_message])
        if citations:
            await connection.execute(insert(MessageCitation), citations)
        await connection.execute(
            update(ChatThread).where(ChatThread.id == uuid.UUID(thread["id"])).values(changes)
        )
