import uuid
from typing import Any, Literal

from pydantic import BaseModel, Field

from app.assistant.outputs import GroundedAnswer

# Re-exported: chat progress labels and project pins import the names from here.
from app.filings.corpus import COMPANY_NAMES
from app.retrieval.queries import UPLOAD, SourcePassage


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


def citation_records(result: GroundedAnswer) -> list[dict[str, Any]]:
    """One dict per citation, shared by the stream, chat_messages.parts and message_citations."""
    passages = {str(passage.chunk_id): passage for passage in result.cited_passages}
    records = []
    for citation in result.citations:
        passage = passages[citation.chunk_id]
        source = passage.model_dump(mode="json", exclude={"chunk_id", "chunk_index"})
        records.append(
            {
                "number": citation.number,
                "chunk_id": citation.chunk_id,
                "quote": citation.quote,
                "source": {"company": company(passage), **source},
            }
        )
    return records


def company(passage: SourcePassage) -> str:
    """Who the source is from: the company for a 10-K, the title for an upload."""
    return passage.title if passage.kind == UPLOAD else COMPANY_NAMES.get(passage.ticker, passage.ticker)


def citations_part(result: GroundedAnswer) -> dict[str, Any]:
    """A data part: sent once before the text, and stored so a reloaded thread renders the same."""
    return {
        "type": "data-citations",
        "id": "citations",
        "data": {
            "insufficient_evidence": result.insufficient_evidence,
            "citations": citation_records(result),
            "chart": result.chart.model_dump() if result.chart else None,
        },
    }
