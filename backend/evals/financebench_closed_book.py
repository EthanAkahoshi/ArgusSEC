"""Closed-book FinanceBench baseline: the bare model answers from memory, with no documents,
search, prompt or validator. THIS SPENDS OPENAI MONEY (cents).

Asks exactly the questions of the given preview runs, so scores compare one to one:
  uv run python -m evals.financebench_closed_book --yes --model gpt-5.4 evals/runs/<run>.jsonl ...
"""

import argparse
import asyncio
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path

from openai import AsyncOpenAI

from app.config import settings
from evals.eval_answers import git_state, percentile
from evals.financebench import DATA_DIR, RUNS_DIR, write_grading_sheet


async def ask(openai: AsyncOpenAI, model: str, question: dict) -> dict:
    started = time.monotonic()
    response = await openai.chat.completions.create(
        model=model, messages=[{"role": "user", "content": question["question"]}]
    )
    return {
        "id": question["financebench_id"],
        "doc_name": question["doc_name"],
        "question_type": question["question_type"],
        "question": question["question"],
        "gold": question["answer"],
        "answer": response.choices[0].message.content or "",
        "seconds": round(time.monotonic() - started, 1),
        "input_tokens": response.usage.prompt_tokens,
        "output_tokens": response.usage.completion_tokens,
    }


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path, help="preview runs whose questions to ask")
    parser.add_argument("--model", default=settings.OPENAI_CHAT_MODEL)
    parser.add_argument("--yes", action="store_true", help="confirm the cost")
    args = parser.parse_args()
    if not args.yes:
        parser.error("this spends money; add --yes to confirm")

    wanted = [json.loads(line)["id"] for run in args.runs for line in run.read_text(encoding="utf-8").splitlines()[1:]]
    lines = (DATA_DIR / "financebench_open_source.jsonl").read_text(encoding="utf-8").splitlines()
    by_id = {q["financebench_id"]: q for q in map(json.loads, lines)}
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)

    path = RUNS_DIR / f"financebench-closedbook-{datetime.now(UTC).strftime('%Y%m%d-%H%M%S')}.jsonl"
    meta = {"setting": "closed book: question only", "questions": len(wanted), "model": args.model, "code": git_state()}
    records = []
    with path.open("w", encoding="utf-8") as output:
        output.write(json.dumps({"meta": meta}) + "\n")
        for question_id in wanted:
            record = await ask(openai, args.model, by_id[question_id])
            records.append(record)
            output.write(json.dumps(record, ensure_ascii=False) + "\n")
            output.flush()
            print(f"{record['id']} {record['seconds']}s", flush=True)
    write_grading_sheet(records, path.with_name(f"{path.stem}_grading.csv"))
    seconds = [r["seconds"] for r in records]
    print(f"\n{path.name}: {meta}\nLatency: p50 {percentile(seconds, 0.5)}s, p95 {percentile(seconds, 0.95)}s")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main(), loop_factory=asyncio.SelectorEventLoop)
