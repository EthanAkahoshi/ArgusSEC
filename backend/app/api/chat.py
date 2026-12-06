import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import StreamingResponse
from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncEngine
from supabase import AsyncClient

from app.auth.dependencies import CurrentUser, get_current_user
from app.chat.messages import ChatRequest, message_text
from app.chat.orchestrator import stream_turn
from app.chat.streaming import UI_MESSAGE_STREAM_HEADERS
from app.database import chats
from app.database.engine import get_engine, get_openai
from app.database.supabase import get_db

router = APIRouter()

User = Annotated[CurrentUser, Depends(get_current_user)]
Db = Annotated[AsyncClient, Depends(get_db)]
Engine = Annotated[AsyncEngine, Depends(get_engine)]
OpenAIClient = Annotated[AsyncOpenAI, Depends(get_openai)]


async def owned_thread(db: AsyncClient, thread_id: uuid.UUID, user: CurrentUser) -> chats.Row:
    thread = await chats.get_thread(db, thread_id)
    # Same 404 for missing and not-yours, so thread ids can't be probed.
    if thread is None or thread["user_id"] != str(user.id):
        raise HTTPException(404, "Thread not found")
    return thread


@router.get("/threads/{thread_id}/messages")
async def list_messages(thread_id: uuid.UUID, user: User, db: Db) -> list[chats.Row]:
    await owned_thread(db, thread_id, user)
    return await chats.list_messages(db, thread_id)


@router.delete("/threads/{thread_id}", status_code=204)
async def delete_thread(thread_id: uuid.UUID, user: User, db: Db) -> Response:
    # The user filter in the delete is the guard; 404 for missing and not-yours alike.
    if not await chats.delete_thread(db, thread_id, user.id):
        raise HTTPException(404, "Thread not found")
    return Response(status_code=204)


@router.post("/chat/stream")
async def chat_stream(
    request: Request,
    body: ChatRequest,
    user: User,
    db: Db,
    engine: Engine,
    openai: OpenAIClient,
) -> StreamingResponse:
    thread = await owned_thread(db, body.threadId, user)
    question = body.messages[-1]
    if question.role != "user" or not message_text(question).strip():
        raise HTTPException(422, "The last message must be a non-empty user message")
    return StreamingResponse(
        stream_turn(engine, openai, thread, question, request.is_disconnected, user.id),
        media_type="text/event-stream",
        headers=UI_MESSAGE_STREAM_HEADERS,
    )
