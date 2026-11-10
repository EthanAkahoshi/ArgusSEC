"""Score the full agent against the answer key. THIS SPENDS OPENAI MONEY.

Run from backend/:
  uv run python -m evals.eval_answers --limit 1 --yes             # one dev question, a smoke test
  uv run python -m evals.eval_answers --split dev --runs 3 --yes
  uv run python -m evals.eval_answers --split test --runs 3 --yes # only once the code is frozen
  uv run python -m evals.eval_answers --summarize evals/runs/<name>.jsonl

Each run writes evals/runs/<name>.jsonl as it goes, so a crash keeps what finished, plus a
<name>_grading.csv. Fill in the sheet's "supported" column with y or n, then --summarize again:
the script can't tell whether a quote really backs a claim, which is why a person has to.
"""

import argparse
import asyncio
import csv
import hashlib
import json
import os
import platform
import random
import subprocess
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from openai import AsyncOpenAI
from pydantic_ai import capture_run_messages
from pydantic_ai.messages import ModelMessage, ToolCallPart
from pydantic_ai.usage import RunUsage
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from app.assistant import agent as app_agent
from app.assistant.agent import SEARCH_K, AnswerFailed, answer
from app.assistant.outputs import GroundedAnswer
from app.config import settings
from app.retrieval import bm25, fusion, retriever
from evals.check_answers import (
    MARKER_AFTER_STOP,
    SENTENCE_END,
    uncited_number_sentences,
)
from evals.gold import (
    GoldQuestion,
    answer_matches,
    load_gold,
    on_target,
    refused,
    wilson,
)

RUNS_DIR = Path(__file__).parent / "runs"
GRADING_SAMPLE = 50
GRADING_COLUMNS = ["question_id", "run", "citation", "sentence", "quote", "supported"]


def git_state() -> str:
    commit = subprocess.run(["git", "rev-parse", "--short", "HEAD"], capture_output=True, text=True, check=True).stdout
    dirty = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True, check=True).stdout
    return commit.strip() + ("+uncommitted" if dirty.strip() else "")


def environment() -> dict:
    """What a run's numbers depend on besides the code, recorded in every run file's meta."""
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout
    instructions = Path(app_agent.__file__).parent / "instructions.md"
    return {
        "started": datetime.now(UTC).isoformat(timespec="seconds"),
        "commit": commit.strip(),
        "embedding_model": f"{settings.OPENAI_EMBEDDING_MODEL} ({settings.OPENAI_EMBEDDING_DIMENSIONS}d)",
        "retrieval": {
            "search_k": SEARCH_K,
            "candidate_k": retriever.CANDIDATE_K,
            "rrf_k": fusion.RRF_K,
            "per_year": retriever.PER_YEAR,
            "earlier_slots": retriever.EARLIER_SLOTS,
            "bm25_k1_b": [bm25.K1, bm25.B],
        },
        "prompt_sha256": hashlib.sha256(instructions.read_bytes()).hexdigest()[:12],
        "python": platform.python_version(),
        "platform": platform.platform(),
        "cpus": os.cpu_count(),
    }


def sentence_with(answer_text: str, number: int) -> str:
    moved = MARKER_AFTER_STOP.sub(r"\2\1", answer_text)
    return next((s.strip() for s in SENTENCE_END.split(moved) if f"[{number}]" in s), "")


def result_record(question: GoldQuestion, run: int, result: GroundedAnswer) -> dict:
    passages = {str(passage.chunk_id): passage for passage in result.cited_passages}
    citations = [
        {
            "number": citation.number,
            "ticker": passages[citation.chunk_id].ticker,
            "fiscal_year": passages[citation.chunk_id].fiscal_year,
            "location": passages[citation.chunk_id].location,
            "quote": citation.quote,
            "sentence": sentence_with(result.answer, citation.number),
            "on_target": on_target(question, passages[citation.chunk_id]),
        }
        for citation in result.citations
    ]
    return {
        "question_id": question.id,
        "kind": question.kind,
        "run": run,
        "status": "answered",
        "refused": refused(result),
        # A right figure in a refusal isn't a right answer: an analyst is told not to rely on it.
        "correct": refused(result) == question.should_refuse
        and (question.should_refuse or answer_matches(question, result.answer)),
        "uncited_figures": len(uncited_number_sentences(result.answer)),
        "answer": result.answer,
        "citations": citations,
    }


def failure_record(question: GoldQuestion, run: int, reason: str) -> dict:
    return {
        "question_id": question.id,
        "kind": question.kind,
        "run": run,
        "status": reason,
        "refused": False,
        "correct": False,
        "uncited_figures": 0,
        "answer": "",
        "citations": [],
    }


def searches_in(messages: list[ModelMessage]) -> list[dict]:
    parts = [part for message in messages for part in message.parts]
    return [p.args_as_dict() for p in parts if isinstance(p, ToolCallPart) and p.tool_name == "search_filings"]


async def run_once(engine: AsyncEngine, openai: AsyncOpenAI, question: GoldQuestion, run: int) -> dict:
    usage = RunUsage()
    started = time.monotonic()
    with capture_run_messages() as messages:
        try:
            record = result_record(question, run, await answer(engine, openai, question.question, usage=usage))
        except AnswerFailed as failure:
            record = failure_record(question, run, failure.reason)
    record |= {
        "searches": searches_in(messages),
        "seconds": round(time.monotonic() - started, 1),
        "input_tokens": usage.input_tokens,
        "output_tokens": usage.output_tokens,
    }
    return record


def percentile(values: list[float], share: float) -> float:
    ordered = sorted(values)
    return ordered[min(int(len(ordered) * share), len(ordered) - 1)]


def count(records: list[dict], passes) -> str:
    hits = sum(1 for record in records if passes(record))
    return f"{hits}/{len(records)}" + (f" ({hits / len(records):.0%})" if records else "")


def questions_line(records: list[dict]) -> str:
    """The headline metric: a question counts only if every run of it was correct."""
    correct: dict[str, bool] = {}
    for record in records:
        correct[record["question_id"]] = correct.get(record["question_id"], True) and record["correct"]
    hits, n = sum(correct.values()), len(correct)
    low, high = wilson(hits, n)
    return f"Questions right every run: {hits}/{n} ({hits / n:.1%}; 95% CI {low:.0%}–{high:.0%})"


def summary(records: list[dict], grades: list[dict]) -> list[str]:
    answered = [r for r in records if r["status"] == "answered"]
    answerable = [r for r in records if r["kind"] != "refusal"]
    answered_answerable = [r for r in answered if r["kind"] != "refusal"]
    lines = [
        f"Runs:                  {len(records)}",
        f"Completed:             {count(records, lambda r: r['status'] == 'answered')}",
    ]
    for kind in ("figure", "narrative", "compare", "refusal"):
        lines.append(f"Correct, {kind + ':':<13}{count([r for r in records if r['kind'] == kind], lambda r: r['correct'])}")
    lines += [
        f"Correct, all:          {count(records, lambda r: r['correct'])}",
        questions_line(records),
        f"Wrongly refused:       {count(answerable, lambda r: r['refused'])}",
        # Worse than a refusal: shown as a full answer, but the expected figures or terms are missing.
        f"Confidently wrong:     {count(answered_answerable, lambda r: not r['refused'] and not r['correct'])}",
        f"Right-source answers:  {count(answered_answerable, lambda r: any(c['on_target'] for c in r['citations']))}",
        f"Answers with uncited figures: {count(answered, lambda r: r['uncited_figures'] > 0)}",
    ]
    failures: dict[str, int] = {}
    for record in records:
        if record["status"] != "answered":
            failures[record["status"]] = failures.get(record["status"], 0) + 1
    lines.append(f"Failures by reason:    {failures or 'none'}")
    seconds = [r["seconds"] for r in records]
    lines.append(f"Latency:               p50 {percentile(seconds, 0.5)}s, p95 {percentile(seconds, 0.95)}s")
    tokens_in = sum(r["input_tokens"] for r in records)
    tokens_out = sum(r["output_tokens"] for r in records)
    lines.append(f"Tokens per run:        {tokens_in // len(records):,} in, {tokens_out // len(records):,} out")
    graded = [g for g in grades if g["supported"].strip().lower() in ("y", "n")]
    lines.append(
        f"Claim support (hand):  {count(graded, lambda g: g['supported'].strip().lower() == 'y')}"
        if graded
        else "Claim support (hand):  not graded yet"
    )
    wrong = sorted({r["question_id"] for r in records if not r["correct"]})
    lines.append(f"Questions with a miss: {', '.join(wrong) or 'none'}")
    return lines


def write_grading_sheet(records: list[dict], path: Path) -> None:
    rows = [
        {
            "question_id": record["question_id"],
            "run": record["run"],
            "citation": citation["number"],
            "sentence": sentence_with(record["answer"], citation["number"]),
            "quote": citation["quote"],
            "supported": "",
        }
        for record in records
        if record["kind"] != "refusal"
        for citation in record["citations"]
    ]
    # Seeded so a rerun of the summary never reshuffles a half-filled sheet's sample.
    sample = random.Random(0).sample(rows, min(GRADING_SAMPLE, len(rows)))
    with path.open("w", encoding="utf-8", newline="") as sheet:
        writer = csv.DictWriter(sheet, GRADING_COLUMNS)
        writer.writeheader()
        writer.writerows(sample)


def read_run(path: Path) -> tuple[dict, list[dict]]:
    rows = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()]
    return rows[0], rows[1:]


def show_summary(path: Path) -> None:
    meta, records = read_run(path)
    sheet = path.with_name(f"{path.stem}_grading.csv")
    if not sheet.exists():
        write_grading_sheet(records, sheet)
    with sheet.open(encoding="utf-8", newline="") as grades:
        graded = list(csv.DictReader(grades))
    print(f"\n{path.name}: {meta}")
    print("\n".join(summary(records, graded)))


async def run_all(args: argparse.Namespace, questions: list[GoldQuestion]) -> Path:
    RUNS_DIR.mkdir(exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%d-%H%M%S")
    path = RUNS_DIR / f"{args.split}-{stamp}.jsonl"
    meta = {
        "split": args.split,
        "runs": args.runs,
        "questions": len(questions),
        "model": settings.OPENAI_CHAT_MODEL,
        "code": git_state(),
        "unverified_questions": sum(not q.verified for q in questions),
        **environment(),
    }
    engine = create_async_engine(settings.sqlalchemy_database_url)
    # Waits out per-minute rate limits; multi-company questions can hit them.
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    try:
        with path.open("w", encoding="utf-8") as output:
            output.write(json.dumps({"meta": meta}) + "\n")
            for run in range(1, args.runs + 1):
                for question in questions:
                    record = await run_once(engine, openai, question, run)
                    output.write(json.dumps(record, ensure_ascii=False) + "\n")
                    output.flush()
                    mark = "ok  " if record["correct"] else "MISS"
                    print(f"{mark} run {run} {question.id:<28} {record['status']:<10} {record['seconds']}s", flush=True)
    finally:
        await engine.dispose()
    return path


async def main() -> None:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--split", choices=["dev", "test", "test2"], default="dev")
    parser.add_argument("--runs", type=int, default=1, help="times to ask each question")
    parser.add_argument("--limit", type=int, help="only the first N questions")
    parser.add_argument("--yes", action="store_true", help="confirm the cost")
    parser.add_argument("--summarize", type=Path, help="score an existing run; costs nothing")
    args = parser.parse_args()
    if args.summarize:
        show_summary(args.summarize)
        return
    if not args.yes:
        parser.error("this spends money; add --yes to confirm")
    questions = load_gold(args.split)[: args.limit]
    show_summary(await run_all(args, questions))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    # psycopg's async mode can't run on Windows' default ProactorEventLoop.
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
