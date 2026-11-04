import uuid

from pydantic import BaseModel

from app.retrieval.queries import SourcePassage


class Citation(BaseModel):
    number: int
    chunk_id: uuid.UUID
    quote: str


class DraftAnswer(BaseModel):
    """What the model returns. It never supplies passage metadata, only ids and quotes to check."""

    answer: str
    citations: list[Citation]
    # The corpus can't fully answer this; may still carry citations for the part it can.
    insufficient_evidence: bool = False


class GroundedAnswer(DraftAnswer):
    """Built only by the grounding validator; cited_passages come from the server's own retrieval."""

    cited_passages: list[SourcePassage]
