import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field


class UIMessage(BaseModel):
    """AI SDK UI message as the browser sends it; parts stay raw so they round-trip unchanged."""

    id: str
    role: Literal["system", "user", "assistant"]
    parts: list[dict[str, Any]]


class ChatRequest(BaseModel):
    threadId: uuid.UUID
    messages: list[UIMessage] = Field(min_length=1)


def message_text(message: UIMessage) -> str:
    return "".join(part.get("text", "") for part in message.parts if part.get("type") == "text")
