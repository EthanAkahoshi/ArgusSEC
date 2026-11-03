import asyncio
import re
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

from supabase import AsyncClient

from app.chat.messages import UIMessage, message_text
from app.chat.streaming import DONE, sse
from app.database import chats

# Pause between words so the stub visibly streams.
STREAM_DELAY_SECONDS = 0.03


def stub_reply(question: str) -> str:
    # shortcut: canned answer, replace with the retrieval + PydanticAI agent run (todos §5-6).
    return f'Retrieval isn\'t connected yet, so this is a placeholder reply. You asked: "{question}"'


async def stream_turn(db: AsyncClient, thread: chats.Row, question: UIMessage) -> AsyncIterator[str]:
    asked_at = datetime.now(UTC)
    question_text = message_text(question)
    reply = stub_reply(question_text)
    assistant_id = uuid.uuid4()

    yield sse({"type": "start", "messageId": str(assistant_id)})
    yield sse({"type": "text-start", "id": "text"})
    for word in re.findall(r"\S+\s*", reply):
        await asyncio.sleep(STREAM_DELAY_SECONDS)
        yield sse({"type": "text-delta", "id": "text", "delta": word})
    yield sse({"type": "text-end", "id": "text"})

    # Persist only once the whole reply went out; a client that disconnects mid-stream saves nothing.
    await chats.save_turn(
        db,
        thread,
        # Explicit ids on both rows: a bulk insert sends null for any column a row leaves out.
        {
            "id": str(uuid.uuid4()),
            "thread_id": thread["id"],
            "role": "user",
            "content": question_text,
            "parts": question.parts,
            "created_at": asked_at.isoformat(),
        },
        {
            "id": str(assistant_id),
            "thread_id": thread["id"],
            "role": "assistant",
            "content": reply,
            "parts": [{"type": "text", "text": reply}],
            "created_at": datetime.now(UTC).isoformat(),
        },
    )
    yield sse({"type": "finish", "finishReason": "stop"})
    yield DONE
