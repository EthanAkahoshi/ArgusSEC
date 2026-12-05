from pydantic import BaseModel

from app.retrieval.queries import SourcePassage


class Citation(BaseModel):
    number: int
    # The id as tools show it (first 8 characters); the validator expands it to the full id.
    chunk_id: str
    quote: str


class ChartBar(BaseModel):
    label: str
    # Copied as written in the cited quote, in the chart's unit; the validator checks it's there.
    value: float
    citation: int


class Chart(BaseModel):
    """Optional bars for an answer that compares figures; never shown unless every bar is in its quote."""

    title: str
    unit: str
    bars: list[ChartBar]


class DraftAnswer(BaseModel):
    """What the model returns. It never supplies passage metadata, only ids and quotes to check."""

    # Before `answer`, so the model writes its working out before the figures it states.
    # Code evaluates each one; see validator.calculated.
    calculations: list[str] = []
    answer: str
    citations: list[Citation]
    # The corpus can't fully answer this; may still carry citations for the part it can.
    insufficient_evidence: bool = False
    chart: Chart | None = None


class GroundedAnswer(DraftAnswer):
    """Built only by the grounding validator; cited_passages come from the server's own retrieval."""

    cited_passages: list[SourcePassage]
