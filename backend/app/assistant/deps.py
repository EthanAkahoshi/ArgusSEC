import uuid
from dataclasses import dataclass, field

from openai import AsyncOpenAI
from sqlalchemy.ext.asyncio import AsyncEngine

from app.retrieval.queries import SourcePassage


@dataclass
class AgentDeps:
    engine: AsyncEngine
    openai: AsyncOpenAI
    # Every passage a tool returned this run. Grounding checks citations against it.
    ledger: dict[uuid.UUID, SourcePassage] = field(default_factory=dict)
    searches: int = 0
    reads: int = 0
