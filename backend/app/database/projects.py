import uuid
from datetime import UTC, datetime

from postgrest import APIError
from supabase import AsyncClient

from app.chat.messages import COMPANY_NAMES
from app.database.chats import Row

PROJECT_FIELDS = ("id", "name", "notes", "created_at", "updated_at")
PIN_FIELDS = (
    "id",
    "project_id",
    "chunk_id",
    "quote",
    "thread_id",
    "company",
    "filing",
    "location",
    "created_at",
)
CHART_PIN_FIELDS = ("id", "project_id", "thread_id", "message_id", "chart", "created_at")
UNIQUE_VIOLATION = "23505"


def project_view(row: Row) -> Row:
    return {key: row[key] for key in PROJECT_FIELDS}


def pin_view(row: Row) -> Row:
    return {key: row[key] for key in PIN_FIELDS}


async def list_projects(db: AsyncClient, user_id: uuid.UUID) -> list[Row]:
    response = await (
        db.table("projects")
        .select(", ".join(PROJECT_FIELDS))
        .eq("user_id", str(user_id))
        .order("updated_at", desc=True)
        .execute()
    )
    return response.data


async def get_project(db: AsyncClient, project_id: uuid.UUID, user_id: uuid.UUID) -> Row | None:
    response = await (
        db.table("projects")
        .select(", ".join(PROJECT_FIELDS))
        .eq("id", str(project_id))
        .eq("user_id", str(user_id))
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


async def create_project(db: AsyncClient, user_id: uuid.UUID, email: str, name: str) -> Row:
    # Nothing creates profiles on sign-up, so make sure the project's FK target exists.
    await db.table("profiles").upsert({"id": str(user_id), "email": email}).execute()
    response = await db.table("projects").insert({"user_id": str(user_id), "name": name}).execute()
    return project_view(response.data[0])


async def update_project(
    db: AsyncClient, project_id: uuid.UUID, user_id: uuid.UUID, changes: Row
) -> Row | None:
    response = await (
        db.table("projects")
        .update({**changes, "updated_at": datetime.now(UTC).isoformat()})
        .eq("id", str(project_id))
        .eq("user_id", str(user_id))
        .execute()
    )
    return project_view(response.data[0]) if response.data else None


async def delete_project(db: AsyncClient, project_id: uuid.UUID, user_id: uuid.UUID) -> bool:
    response = await (
        db.table("projects")
        .delete()
        .eq("id", str(project_id))
        .eq("user_id", str(user_id))
        .execute()
    )
    return bool(response.data)


async def get_passage(db: AsyncClient, chunk_id: uuid.UUID) -> Row | None:
    """The stored chunk plus how a pin labels it, so labels never come from the browser."""
    response = await (
        db.table("document_chunks")
        .select("content, page, section, source_documents(ticker, form, fiscal_year)")
        .eq("id", str(chunk_id))
        .limit(1)
        .execute()
    )
    if not response.data:
        return None
    chunk = response.data[0]
    document = chunk["source_documents"]
    page = chunk["page"]
    return {
        "content": chunk["content"],
        "company": COMPANY_NAMES.get(document["ticker"], document["ticker"]),
        "filing": f"FY{document['fiscal_year']} {document['form']}",
        "location": f"p. {page}" if page is not None else chunk["section"] or "",
    }


async def list_pins(db: AsyncClient, project_id: uuid.UUID) -> list[Row]:
    response = await (
        db.table("project_pins")
        .select(", ".join(PIN_FIELDS))
        .eq("project_id", str(project_id))
        .order("created_at", desc=True)
        .execute()
    )
    return response.data


async def find_pin(
    db: AsyncClient, project_id: uuid.UUID, chunk_id: uuid.UUID, quote: str
) -> Row | None:
    response = await (
        db.table("project_pins")
        .select(", ".join(PIN_FIELDS))
        .eq("project_id", str(project_id))
        .eq("chunk_id", str(chunk_id))
        .eq("quote", quote)
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


async def create_pin(
    db: AsyncClient,
    project_id: uuid.UUID,
    chunk_id: uuid.UUID,
    quote: str,
    thread_id: uuid.UUID | None,
    passage: Row,
) -> Row:
    if existing := await find_pin(db, project_id, chunk_id, quote):
        return existing
    row = {
        "project_id": str(project_id),
        "chunk_id": str(chunk_id),
        "quote": quote,
        "thread_id": str(thread_id) if thread_id else None,
        "company": passage["company"],
        "filing": passage["filing"],
        "location": passage["location"],
    }
    try:
        response = await db.table("project_pins").insert(row).execute()
    except APIError as error:
        # A double click can pass the check above twice; the unique index decides the winner.
        if error.code != UNIQUE_VIOLATION:
            raise
        return await find_pin(db, project_id, chunk_id, quote)
    return pin_view(response.data[0])


async def delete_pin(db: AsyncClient, project_id: uuid.UUID, pin_id: uuid.UUID) -> bool:
    response = await (
        db.table("project_pins")
        .delete()
        .eq("id", str(pin_id))
        .eq("project_id", str(project_id))
        .execute()
    )
    return bool(response.data)


async def get_answer(db: AsyncClient, message_id: uuid.UUID) -> Row | None:
    """Assistant messages only: a user message's parts come from the browser."""
    response = await (
        db.table("chat_messages")
        .select("id, thread_id, parts")
        .eq("id", str(message_id))
        .eq("role", "assistant")
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


def answer_chart(message: Row) -> Row | None:
    for part in message["parts"] or []:
        if part.get("type") == "data-citations":
            return part["data"].get("chart")
    return None


async def list_chart_pins(db: AsyncClient, project_id: uuid.UUID) -> list[Row]:
    response = await (
        db.table("project_chart_pins")
        .select(", ".join(CHART_PIN_FIELDS))
        .eq("project_id", str(project_id))
        .order("created_at", desc=True)
        .execute()
    )
    return response.data


async def find_chart_pin(
    db: AsyncClient, project_id: uuid.UUID, message_id: uuid.UUID
) -> Row | None:
    response = await (
        db.table("project_chart_pins")
        .select(", ".join(CHART_PIN_FIELDS))
        .eq("project_id", str(project_id))
        .eq("message_id", str(message_id))
        .limit(1)
        .execute()
    )
    return response.data[0] if response.data else None


async def create_chart_pin(
    db: AsyncClient, project_id: uuid.UUID, message: Row, chart: Row
) -> Row:
    message_id = uuid.UUID(message["id"])
    if existing := await find_chart_pin(db, project_id, message_id):
        return existing
    row = {
        "project_id": str(project_id),
        "thread_id": message["thread_id"],
        "message_id": message["id"],
        "chart": chart,
    }
    try:
        response = await db.table("project_chart_pins").insert(row).execute()
    except APIError as error:
        # Same double-click race as passage pins: the unique constraint decides the winner.
        if error.code != UNIQUE_VIOLATION:
            raise
        return await find_chart_pin(db, project_id, message_id)
    return {key: response.data[0][key] for key in CHART_PIN_FIELDS}


async def delete_chart_pin(db: AsyncClient, project_id: uuid.UUID, pin_id: uuid.UUID) -> bool:
    response = await (
        db.table("project_chart_pins")
        .delete()
        .eq("id", str(pin_id))
        .eq("project_id", str(project_id))
        .execute()
    )
    return bool(response.data)
