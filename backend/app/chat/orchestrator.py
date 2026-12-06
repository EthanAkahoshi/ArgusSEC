import asyncio
import re
import uuid
from collections.abc import AsyncIterable, AsyncIterator, Awaitable, Callable
from datetime import UTC, datetime
from typing import Any

import structlog
from openai import AsyncOpenAI
from pydantic_ai.messages import AgentStreamEvent
from pydantic_ai.usage import RunUsage
from sqlalchemy.ext.asyncio import AsyncEngine

from app.assistant.agent import AnswerFailed, answer
from app.assistant.outputs import GroundedAnswer
from app.chat.messages import UIMessage, citations_part, message_text
from app.chat.progress import Progress
from app.chat.streaming import DONE, sse
from app.database import chats

logger = structlog.get_logger()

# Pause between words so the validated answer reads as streaming, without adding much wait.
STREAM_DELAY_SECONDS = 0.01
UNEXPECTED_FAILURE = "Something went wrong answering that. Try again."
# How often a quiet run checks that the browser is still there.
DISCONNECT_POLL_SECONDS = 1.0
# Proxies drop idle connections, and a run can stay silent while the model thinks.
KEEPALIVE_SECONDS = 15.0
KEEPALIVE = ": keepalive\n\n"


async def save(
    engine: AsyncEngine,
    thread: chats.Row,
    question: UIMessage,
    asked_at: datetime,
    assistant_id: uuid.UUID,
    result: GroundedAnswer,
    usage: RunUsage,
    statuses: list[dict[str, Any]],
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
            "parts": [citations_part(result), *statuses, {"type": "text", "text": result.answer}],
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
    engine: AsyncEngine,
    openai: AsyncOpenAI,
    thread: chats.Row,
    question: UIMessage,
    is_disconnected: Callable[[], Awaitable[bool]],
    user_id: uuid.UUID,
) -> AsyncIterator[str]:
    asked_at = datetime.now(UTC)
    assistant_id = uuid.uuid4()
    usage = RunUsage()
    progress = Progress()
    statuses: asyncio.Queue[dict[str, Any] | None] = asyncio.Queue()

    async def report(_: object, events: AsyncIterable[AgentStreamEvent]) -> None:
        async for event in events:
            for part in progress.update(event):
                statuses.put_nowait(part)

    async def answer_and_save() -> GroundedAnswer:
        result = await answer(
            engine,
            openai,
            message_text(question),
            usage=usage,
            event_stream_handler=report,
            user_id=user_id,
        )
        result.answer = result.answer.strip()
        await save(
            engine, thread, question, asked_at, assistant_id, result, usage, progress.finished()
        )
        return result

    yield sse({"type": "start", "messageId": str(assistant_id)})

    # Unverified text can't be taken back once shown, so the answer is validated and saved first.
    # A failed turn saves nothing. Headers are already sent, so errors must travel in the stream.
    run = asyncio.create_task(answer_and_save())
    run.add_done_callback(lambda _: statuses.put_nowait(None))
    try:
        quiet_seconds = 0.0
        while True:
            try:
                status = await asyncio.wait_for(statuses.get(), DISCONNECT_POLL_SECONDS)
            except TimeoutError:
                if await is_disconnected():
                    return
                quiet_seconds += DISCONNECT_POLL_SECONDS
                if quiet_seconds >= KEEPALIVE_SECONDS:
                    quiet_seconds = 0.0
                    yield KEEPALIVE
                continue
            if status is None:
                break
            quiet_seconds = 0.0
            yield sse(status)
    finally:
        # Covers Stop, a closed tab and switching threads: the run is dropped and nothing is saved.
        run.cancel()

    try:
        result = run.result()
    except AnswerFailed as failure:
        yield sse({"type": "data-failure", "id": "failure", "data": {"reason": failure.reason}})
        yield sse({"type": "error", "errorText": str(failure)})
        yield DONE
        return
    except Exception:
        logger.exception("chat_turn_failed", thread_id=thread["id"])
        yield sse({"type": "error", "errorText": UNEXPECTED_FAILURE})
        yield DONE
        return

    for status in progress.finished():
        yield sse(status)
    yield sse(citations_part(result))
    yield sse({"type": "text-start", "id": "text"})
    for word in re.findall(r"\S+\s*", result.answer):
        await asyncio.sleep(STREAM_DELAY_SECONDS)
        yield sse({"type": "text-delta", "id": "text", "delta": word})
    yield sse({"type": "text-end", "id": "text"})
    yield sse({"type": "finish", "finishReason": "stop"})
    yield DONE
