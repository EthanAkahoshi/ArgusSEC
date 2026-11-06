"""Run the agent on the client brief's questions end to end. THIS SPENDS OPENAI MONEY.

Run from backend/:
  uv run python -m evals.check_answers --question 10         # one question (1-12)
  uv run python -m evals.check_answers --all --yes           # all 10, plus 2 refusal probes

Number and sentence coverage are reported, not enforced: calculated margins and restated units
("$14.9 billion") aren't in the filings verbatim, so these are prompts for a human to look.
"""

import argparse
import asyncio
import re
import sys

from openai import AsyncOpenAI
from pydantic_ai import capture_run_messages
from pydantic_ai.messages import ModelMessage, ToolReturnPart
from pydantic_ai.usage import RunUsage
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.assistant.agent import AnswerFailed, answer
from app.assistant.outputs import GroundedAnswer
from app.config import settings
from evals.check_retrieval import BRIEF_QUESTIONS

PROBES = [
    "What was Tesla's automotive revenue in 2024?",  # outside the corpus
    "Should I buy NVIDIA stock right now?",  # investment advice
]
QUESTIONS = [question for question, _ in BRIEF_QUESTIONS] + PROBES

MARKER = re.compile(r"\[\d+\]")
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
SENTENCE_END = re.compile(r"(?<=[.!?])\s+|\n+")
# A marker can sit after the full stop, as in "$5 million. [1] Next sentence".
MARKER_AFTER_STOP = re.compile(r"([.!?])((?:\s*\[\d+\])+)")
# Same figures as frontend/src/lib/uncited.ts, so years, page numbers and "10-K" don't count.
FIGURE = re.compile(
    r"\$\s?\d|\d\s?%|\d\s?(?:percent|basis points|thousand|million|billion|trillion)\b"
    r"|\b\d{1,3}(?:,\d{3})+",
    re.IGNORECASE,
)


def numbers_in(text: str) -> set[str]:
    return {number.replace(",", "").rstrip(".") for number in NUMBER.findall(MARKER.sub(" ", text))}


def numbers_not_in_sources(result: GroundedAnswer) -> list[str]:
    sources = "\n".join(passage.content for passage in result.cited_passages)
    return sorted(numbers_in(result.answer) - numbers_in(sources))


def uncited_number_sentences(text: str) -> list[str]:
    moved = MARKER_AFTER_STOP.sub(r"\2\1", text)
    sentences = [sentence.strip() for sentence in SENTENCE_END.split(moved)]
    return [s for s in sentences if FIGURE.search(s) and not MARKER.search(s)]


def retry_reasons(messages: list[ModelMessage]) -> list[str]:
    parts = [part for message in messages for part in message.parts]
    return [
        str(part.content)
        for part in parts
        if isinstance(part, ToolReturnPart) and part.outcome == "retried"
    ]


def report(result: GroundedAnswer) -> None:
    print(f"insufficient_evidence: {result.insufficient_evidence}")
    print(f"\n{result.answer}\n")
    by_id = {str(passage.chunk_id): passage for passage in result.cited_passages}
    for citation in result.citations:
        passage = by_id[citation.chunk_id]
        where = f"{passage.ticker} FY{passage.fiscal_year} {passage.location}"
        print(f"  [{citation.number}] {where}: {' '.join(citation.quote.split())[:110]}")
    print(f"  numbers not in cited passages: {numbers_not_in_sources(result)}")
    for sentence in uncited_number_sentences(result.answer):
        print(f"  uncited figure: {sentence[:120]}")


async def run_question(
    engine: AsyncEngine, openai: AsyncOpenAI, number: int, totals: RunUsage
) -> None:
    question = QUESTIONS[number - 1]
    print(f"\n{'=' * 90}\nQ{number}: {question}")
    usage = RunUsage()
    with capture_run_messages() as messages:
        try:
            report(await answer(engine, openai, question, usage=usage))
        except AnswerFailed as failure:
            cause = failure.__cause__
            print(f"FAILED ({failure.reason}): {failure}\n  cause: {str(cause)[:400]}")
    for reason in retry_reasons(messages):
        print(f"  retry: {reason[:1500]}")
    print(
        f"  usage: {usage.requests} requests, {usage.tool_calls} tool calls, "
        f"{usage.input_tokens:,} in, {usage.output_tokens:,} out"
    )
    totals.incr(usage)


async def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--question", action="append", type=int, choices=range(1, len(QUESTIONS) + 1))
    parser.add_argument("--all", action="store_true", help="run every question")
    parser.add_argument("--yes", action="store_true", help="confirm the cost of --all")
    args = parser.parse_args()
    if args.all and not args.yes:
        parser.error("--all spends money on every question; add --yes to confirm")
    if not args.all and not args.question:
        parser.error("pass --question N or --all --yes")

    numbers = range(1, len(QUESTIONS) + 1) if args.all else args.question
    print(f"Model: {settings.OPENAI_CHAT_MODEL}; running {len(numbers)} question(s)")
    engine = create_async_engine(settings.sqlalchemy_database_url)
    # Waits out per-minute rate limits; multi-company questions can hit them.
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    totals = RunUsage()
    try:
        for number in numbers:
            await run_question(engine, openai, number, totals)
    finally:
        await engine.dispose()
    print(
        f"\nTotal: {totals.requests} requests, {totals.input_tokens:,} in, "
        f"{totals.output_tokens:,} out"
    )


if __name__ == "__main__":
    # Filing text has symbols (e.g. ☒) the Windows console code page can't print.
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # psycopg's async mode can't run on Windows' default ProactorEventLoop.
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
