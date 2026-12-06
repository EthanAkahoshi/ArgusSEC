import copy
import uuid
from collections.abc import Sequence
from dataclasses import replace
from pathlib import Path
from typing import Annotated, Literal

import structlog
from openai import AsyncOpenAI, OpenAIError
from pydantic import Field
from pydantic_ai import Agent, ModelRetry, RunContext
from pydantic_ai.agent import EventStreamHandler
from pydantic_ai.exceptions import (
    ModelAPIError,
    RunTimedOut,
    UnexpectedModelBehavior,
    UsageLimitExceeded,
)
from pydantic_ai.messages import ModelMessage
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider
from pydantic_ai.tools import ToolDefinition
from pydantic_ai.usage import RunUsage, UsageLimits
from sqlalchemy.ext.asyncio import AsyncEngine

from app.assistant.deps import AgentDeps
from app.assistant.outputs import DraftAnswer, GroundedAnswer
from app.config import settings
from app.database import uploads
from app.filings import corpus
from app.grounding.validator import (
    MIN_ID_CHARS,
    GroundingError,
    find_passage,
    validate,
    without_sentences,
)
from app.retrieval import retriever
from app.retrieval.queries import UPLOAD, SourcePassage

logger = structlog.get_logger()

# Checked in the tool, not the schema: a rejected "TSLA" call never counts as a search, so the
# model loops between retrying it and being told to search before refusing.
# The covered tickers and years are the shared corpus plus the user's own (AgentDeps.years).
UNKNOWN_TICKER = "No filings for that ticker. The filings cover only {tickers}."
# Without this, a search for FY2030 returned "No passages found.", so the model searched FY2025 and
# drafted around its figures until citation retries or the request limit ran out (ref-future-year).
NO_LATER_FILING = (
    "No filings for {years}: the latest filings are for fiscal {last}, and no later 10-K exists. "
    "Figures from other years don't answer a question about {years}, so say {years} isn't in the filings."
)
# A 10-K reports earlier years as comparatives, so FY2021's covers FY2020 and FY2019.
NO_EARLIER_FILING = "No filing for {years}; searched FY{first} instead, whose 10-K reports earlier years as comparatives."

# At 6, 17 expected passages sat in the last two slots of the agent's own searches; 8 finds 164/165.
SEARCH_K = 8
# Soft caps: past these, tools tell the model to answer, so analysts get a partial answer.
MAX_SEARCHES = 12
MAX_READS = 6
# Every request resends all it has read, so late searches cost the most. Past this, the rest of
# the hard token cap is kept for drafting and citation retries.
MAX_RETRIEVAL_TOKENS = 150_000
OVER_BUDGET = "Retrieval budget used. Answer from what you have and say what wasn't covered."
EARLIER_NOTE = (
    "Repeat search, so FY{year} was searched too: events are often first reported in the "
    "previous year's filing. Check each passage's fiscal year."
)
# Hard caps for a run that ignores the soft ones.
LIMITS = UsageLimits(request_limit=10, tool_calls_limit=24, total_tokens_limit=400_000)
# Reasoning tokens count against this too, so it sits above the longest expected answer.
MAX_OUTPUT_TOKENS = 8_000
RUN_TIMEOUT_SECONDS = 300

FAILURE_MESSAGES = {
    "grounding": "I couldn't verify an answer against the filings, so I'm not showing one.",
    "limit": "That question needs more searching than one answer allows. Try fewer companies or years.",
    "upstream": "The language model is unavailable right now. Try again shortly.",
}


class AnswerFailed(Exception):
    """A controlled failure; its message is safe to show and never holds unverified answer text."""

    def __init__(self, reason: Literal["grounding", "limit", "upstream"]) -> None:
        super().__init__(FAILURE_MESSAGES[reason])
        self.reason = reason


INSTRUCTIONS = (Path(__file__).parent / "instructions.md").read_text(encoding="utf-8")
# Added only for users with uploads, so everyone else's prompt stays byte-identical.
UPLOADS_INSTRUCTIONS = """

## Uploaded documents

This user also uploaded PDFs of their own, listed in `search_uploads`. They aren't SEC filings, and questions about them are in scope: search them with `search_uploads`, and cite them exactly like filings. Name the document a figure comes from instead of a company and fiscal year. The rules above about which companies and years the filings cover don't apply to them."""
UNKNOWN_DOCUMENT = "No upload has that title. The uploads are: {titles}."
NUMBER_WORDS = ["zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten"]


def listed(items: list[str]) -> str:
    return items[0] if len(items) == 1 else f"{', '.join(items[:-1])} and {items[-1]}"


def instructions(ctx: RunContext[AgentDeps]) -> str:
    """The instructions, naming the companies and years this user's filings cover."""
    years = ctx.deps.years
    tickers = corpus.tickers(years)
    names = [corpus.COMPANY_NAMES.get(ticker, ticker) for ticker in tickers]
    count = len(tickers)
    rendered = INSTRUCTIONS.format(
        companies=listed([f"{name} ({ticker})" for name, ticker in zip(names, tickers)]),
        names=listed(names),
        count=NUMBER_WORDS[count] if count < len(NUMBER_WORDS) else str(count),
        first_year=corpus.first_year(years),
        last_year=corpus.last_year(years),
    )
    return rendered.rstrip("\n") + UPLOADS_INSTRUCTIONS if ctx.deps.uploads else rendered


async def list_tickers(ctx: RunContext[AgentDeps], tool: ToolDefinition) -> ToolDefinition:
    """Names the covered tickers in the search tool's ticker description."""
    schema = copy.deepcopy(tool.parameters_json_schema)
    tickers = corpus.tickers(ctx.deps.years)
    schema["properties"]["ticker"]["description"] = (
        f"Limit the search to one company: {', '.join(tickers[:-1])} or {tickers[-1]}."
        if len(tickers) > 1
        else f"Limit the search to one company: {tickers[0]}."
    )
    return replace(tool, parameters_json_schema=schema)


def quoted_titles(titles: list[str]) -> str:
    return "; ".join(f'"{title}"' for title in titles)


async def list_uploads(ctx: RunContext[AgentDeps], tool: ToolDefinition) -> ToolDefinition | None:
    """Hides the tool from users without uploads; for the rest, names their uploads in its description."""
    if not ctx.deps.uploads:
        return None
    return replace(tool, description=f"{tool.description}\n\nThe user's uploads: {quoted_titles(ctx.deps.uploads)}.")


agent = Agent(
    deps_type=AgentDeps,
    output_type=DraftAnswer,
    instructions=instructions,
    retries={"tools": 2, "output": 3},
    model_settings={"max_tokens": MAX_OUTPUT_TOKENS},
)


def recorded(deps: AgentDeps, passages: list[SourcePassage]) -> str:
    """Add passages to the ledger and render them; content stays unmodified so quotes can match."""
    if not passages:
        return "No passages found."
    deps.ledger.update({passage.chunk_id: passage for passage in passages})
    return "\n\n".join(
        f"chunk_id: {str(passage.chunk_id)[:MIN_ID_CHARS]}\n{source_line(passage)}\n{passage.content}"
        for passage in passages
    )


def source_line(passage: SourcePassage) -> str:
    if passage.kind == UPLOAD:
        return f'Uploaded document "{passage.title}", {passage.location}'
    return f"{passage.ticker} FY{passage.fiscal_year} {passage.form}, filed {passage.filing_date}, {passage.location}"


@agent.tool(prepare=list_tickers)
async def search_filings(
    ctx: RunContext[AgentDeps],
    query: str,
    ticker: str | None = None,
    fiscal_years: list[int] | None = None,
) -> str:
    """Search the filings by meaning and keywords.

    Args:
        query: What to look for, in plain words.
        ticker: Limit the search to one company: AAPL, AMZN, GOOGL, MSFT or NVDA.
        fiscal_years: Limit the search to these fiscal years.
    """
    deps = ctx.deps
    if deps.searches >= MAX_SEARCHES or ctx.usage.total_tokens >= MAX_RETRIEVAL_TOKENS:
        return OVER_BUDGET
    deps.searches += 1
    if ticker and ticker not in deps.years:
        return UNKNOWN_TICKER.format(tickers=", ".join(corpus.tickers(deps.years)))
    notes = []
    if fiscal_years:
        fiscal_years, notes = covered_years(fiscal_years, deps.years)
        if not fiscal_years:
            return notes[0]
    tickers = [ticker] if ticker else None
    earlier = repeat_search_fallback(deps, ticker, fiscal_years)
    passages = await retriever.search(
        deps.engine,
        deps.openai,
        query,
        tickers,
        fiscal_years,
        k=SEARCH_K,
        earlier_years=earlier,
        user_id=deps.user_id,
    )
    if earlier and passages:
        notes.append(EARLIER_NOTE.format(year=earlier[0]))
    return "\n\n".join([*notes, recorded(deps, passages)])


@agent.tool(prepare=list_uploads)
async def search_uploads(ctx: RunContext[AgentDeps], query: str, document: str | None = None) -> str:
    """Search the PDFs this user uploaded, by meaning and keywords.

    Args:
        query: What to look for, in plain words.
        document: Limit the search to one upload, by its exact title.
    """
    deps = ctx.deps
    if deps.searches >= MAX_SEARCHES or ctx.usage.total_tokens >= MAX_RETRIEVAL_TOKENS:
        return OVER_BUDGET
    deps.searches += 1
    if document is not None and document not in deps.uploads:
        return UNKNOWN_DOCUMENT.format(titles=quoted_titles(deps.uploads))
    passages = await retriever.search(
        deps.engine,
        deps.openai,
        query,
        None,
        None,
        k=SEARCH_K,
        user_id=deps.user_id,
        kind=UPLOAD,
        titles=[document] if document else None,
    )
    return recorded(deps, passages)


def covered_years(
    fiscal_years: list[int], years: corpus.Years | None = None
) -> tuple[list[int], list[str]]:
    """The years that have filings, with a note for each requested year that doesn't."""
    first, last = corpus.first_year(years), corpus.last_year(years)
    later = sorted({year for year in fiscal_years if year > last})
    earlier = sorted({year for year in fiscal_years if year < first})
    years = sorted({max(year, first) for year in fiscal_years if year <= last})
    notes = []
    if later:
        notes.append(NO_LATER_FILING.format(years=", ".join(f"FY{year}" for year in later), last=last))
    if earlier:
        notes.append(NO_EARLIER_FILING.format(years=", ".join(f"FY{year}" for year in earlier), first=first))
    return years, notes


def repeat_search_fallback(deps: AgentDeps, ticker: str | None, fiscal_years: list[int] | None) -> list[int] | None:
    """On a repeat search of the same company and years, also search the year before them.

    The agent re-searching a year means the first search missed. Events are often first reported
    in the previous year's 10-K, as a subsequent event or outlook (googl-layoff in the test run).
    """
    if not fiscal_years:
        return None
    key = (ticker, tuple(sorted(set(fiscal_years))))
    repeat = key in deps.searched
    deps.searched.add(key)
    previous = min(fiscal_years) - 1
    return [previous] if repeat and previous >= corpus.first_year(deps.years) else None


@agent.tool
async def read_chunk(ctx: RunContext[AgentDeps], chunk_id: str) -> str:
    """Read one passage by its chunk_id.

    Args:
        chunk_id: The id of a passage.
    """
    return await read(ctx, chunk_id, 0, 0)


@agent.tool
async def read_surrounding_chunks(
    ctx: RunContext[AgentDeps],
    chunk_id: str,
    before: Annotated[int, Field(ge=0, le=3)] = 1,
    after: Annotated[int, Field(ge=0, le=3)] = 1,
) -> str:
    """Read a passage with the chunks around it, in reading order.

    Args:
        chunk_id: The id of the passage in the middle.
        before: Chunks to read before it.
        after: Chunks to read after it.
    """
    return await read(ctx, chunk_id, before, after)


def resolve_chunk_id(deps: AgentDeps, reference: str) -> uuid.UUID | None:
    """A short id from this run, or a full id carried over from an earlier turn."""
    if passage := find_passage(deps.ledger, reference):
        return passage.chunk_id
    try:
        return uuid.UUID(reference)
    except ValueError:
        return None


async def read(ctx: RunContext[AgentDeps], reference: str, before: int, after: int) -> str:
    deps = ctx.deps
    if deps.reads >= MAX_READS or ctx.usage.total_tokens >= MAX_RETRIEVAL_TOKENS:
        return OVER_BUDGET
    deps.reads += 1
    chunk_id = resolve_chunk_id(deps, reference)
    if chunk_id is None:
        return recorded(deps, [])
    # Another user's chunk comes back empty, so it reads exactly like an unknown id.
    passages = await retriever.neighbors(deps.engine, chunk_id, before, after, deps.user_id)
    return recorded(deps, passages)


@agent.output_validator
def grounded(ctx: RunContext[AgentDeps], draft: DraftAnswer) -> DraftAnswer:
    try:
        validate(draft, ctx.deps.ledger, ctx.deps.searches)
    except GroundingError as error:
        # The draft is logged so a retry loop can be read from eval logs; it never reaches the user.
        logger.info(
            "citations_rejected",
            problems=error.problems,
            answer=draft.answer[:500],
            citations=[citation.number for citation in draft.citations],
            calculations=draft.calculations,
            retry=ctx.retry,
        )
        # A refusal needs none of its figures, so on the last try (ref-app-store kept 96,169 through
        # every retry) the sentences stating unsourced ones go instead of the whole answer.
        stripped = without_sentences(draft.answer, error.removable)
        # The equality check stops recursion if a figure spans a line break and so can't be removed.
        if error.removable and ctx.retry >= ctx.max_retries and stripped != draft.answer:
            logger.info("refusal_figures_removed", figures=sorted(error.removable))
            return grounded(ctx, draft.model_copy(update={"answer": stripped}))
        raise ModelRetry(str(error)) from error
    return draft


async def answer(
    engine: AsyncEngine,
    openai: AsyncOpenAI,
    question: str,
    history: Sequence[ModelMessage] | None = None,
    usage: RunUsage | None = None,
    event_stream_handler: EventStreamHandler[AgentDeps] | None = None,
    user_id: uuid.UUID | None = None,
) -> GroundedAnswer:
    """Answer from the shared filings and user_id's own, or raise AnswerFailed.

    Pass usage to measure failed runs too. Without user_id only the shared corpus is used.
    """
    # Built per call so a ledger can never carry over between runs.
    deps = AgentDeps(engine, openai, user_id)
    if user_id is not None:
        deps.years = await corpus.coverage(engine, user_id)
        deps.uploads = await uploads.titles(engine, user_id)
    model = OpenAIChatModel(settings.OPENAI_CHAT_MODEL, provider=OpenAIProvider(openai_client=openai))
    try:
        result = await agent.run(
            question,
            deps=deps,
            model=model,
            message_history=history,
            usage_limits=LIMITS,
            usage=usage,
            timeout=RUN_TIMEOUT_SECONDS,
            event_stream_handler=event_stream_handler,
        )
        return validate(result.output, deps.ledger, deps.searches)
    except UsageLimitExceeded as error:
        raise AnswerFailed("limit") from error
    # OpenAIError: a failed embedding call inside a tool escapes agent.run unwrapped.
    except (ModelAPIError, RunTimedOut, OpenAIError) as error:
        raise AnswerFailed("upstream") from error
    except (UnexpectedModelBehavior, GroundingError) as error:
        raise AnswerFailed("grounding") from error
