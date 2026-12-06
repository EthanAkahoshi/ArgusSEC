import uuid
from dataclasses import dataclass, field

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncEngine

from app.filings import corpus
from app.retrieval.queries import SourcePassage


@dataclass
class AgentDeps:
    engine: AsyncEngine
    openai: AsyncOpenAI
    # Whose private filings this run may read; None reads only the shared corpus.
    user_id: uuid.UUID | None = None
    # Ticker -> fiscal years this user's filings cover: the shared corpus plus their own.
    years: corpus.Years = field(default_factory=lambda: corpus.YEARS)
    # Every passage a tool returned this run. Grounding checks citations against it.
    ledger: dict[uuid.UUID, SourcePassage] = field(default_factory=dict)
    searches: int = 0
    # (ticker, years) already searched. A repeat means the first search didn't find it.
    searched: set[tuple[str | None, tuple[int, ...]]] = field(default_factory=set)
    reads: int = 0
    # Titles of this user's uploaded PDFs. Empty hides search_uploads and its instructions.
    uploads: list[str] = field(default_factory=list)
