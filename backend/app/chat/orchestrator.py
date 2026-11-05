import asyncio
import re
import uuid
from collections.abc import AsyncIterator
from datetime import UTC, datetime

import structlog
from openai import AsyncOpenAI
from pydantic_ai.usage import RunUsage
from sqlalchemy.ext.asyncio import AsyncEngine

from app.assistant.agent import AnswerFailed, answer
from app.assistant.outputs import GroundedAnswer
from app.chat.messages import UIMessage, citations_part, message_text
from app.chat.streaming import DONE, sse
from app.database import chats

logger = structlog.get_logger()

# Pause between words so the validated answer reads as streaming, without adding much wait.
STREAM_DELAY_SECONDS = 0.01
UNEXPECTED_FAILURE = "Something went wrong answering that. Try again."


async def save(
    engine: AsyncEngine,
    thread: chats.Row,
    question: UIMessage,
    asked_at: datetime,
    assistant_id: uuid.UUID,
    result: GroundedAnswer,
    usage: RunUsage,
) -> None:
    thread_id = uuid.UUID(thread["id"])
    await chats.save_turn(
        engine,
        thread,
        {
            "id": uuid.uuid4(),
            "thread_id": thread_id,
            "role": "user",
            "content": message_text(question),
            "parts": question.parts,
            "usage": None,
            "created_at": asked_at,
        },
        {
            "id": assistant_id,
            "thread_id": thread_id,
            "role": "assistant",
            "content": result.answer,
            "parts": [citations_part(result), {"type": "text", "text": result.answer}],
            "usage": {
                "requests": usage.requests,
                "input_tokens": usage.input_tokens,
                "output_tokens": usage.output_tokens,
            },
            "created_at": datetime.now(UTC),
        },
        result,
    )


async def stream_turn(
    engine: AsyncEngine, openai: AsyncOpenAI, thread: chats.Row, question: UIMessage
) -> AsyncIterator[str]:
    asked_at = datetime.now(UTC)
    assistant_id = uuid.uuid4()
    usage = RunUsage()
    yield sse({"type": "start", "messageId": str(assistant_id)})

    # Unverified text can't be taken back once shown, so the answer is validated and saved first.
    # A failed turn saves nothing. Headers are already sent, so errors must travel in the stream.
    try:
        result = await answer(engine, openai, message_text(question), usage=usage)
        result.answer = result.answer.strip()
        await save(engine, thread, question, asked_at, assistant_id, result, usage)
    except AnswerFailed as failure:
        yield sse({"type": "error", "errorText": str(failure)})
        yield DONE
        return
    except Exception:
        logger.exception("chat_turn_failed", thread_id=thread["id"])
        yield sse({"type": "error", "errorText": UNEXPECTED_FAILURE})
        yield DONE
        return

    yield sse(citations_part(result))
    yield sse({"type": "text-start", "id": "text"})
    for word in re.findall(r"\S+\s*", result.answer):
        await asyncio.sleep(STREAM_DELAY_SECONDS)
        yield sse({"type": "text-delta", "id": "text", "delta": word})
    yield sse({"type": "text-end", "id": "text"})
    yield sse({"type": "finish", "finishReason": "stop"})
    yield DONE
