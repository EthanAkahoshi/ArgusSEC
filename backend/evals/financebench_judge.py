"""Grade FinanceBench run answers with a model judge. THIS SPENDS OPENAI MONEY (cents per run).

Run from backend/:
  uv run python -m evals.financebench_judge --yes evals/runs/<run>.jsonl ...
  uv run python -m evals.financebench_judge --yes --fill-sheet evals/runs/<run>.jsonl   # also fill an empty _grading.csv

Writes <run>_judge.csv next to each run: the verdict against the official gold, the verdict against
the corrected gold (differs only for GOLD_CORRECTIONS), and the judge's reason. When the run's
_grading.csv is already graded, prints how often the judge agrees with it and every disagreement.
"""

import argparse
import ast
import asyncio
import csv
import json
import re
import sys
from pathlib import Path
from typing import Literal

from openai import AsyncOpenAI
from pydantic import BaseModel
from pydantic_ai import Agent
from pydantic_ai.models.openai import OpenAIChatModel
from pydantic_ai.providers.openai import OpenAIProvider

from app.config import settings
from app.grounding.validator import (
    ANY_NUMBER,
    CALCULATION_SYMBOLS,
    MARKER,
    evaluate,
    figure,
)

DATA = Path(__file__).resolve().parents[2] / "data" / "financebench" / "financebench_open_source.jsonl"
JUDGE_MODEL = "gpt-5.4"
CONCURRENCY = 8
# Gold answers confirmed wrong against the source documents (docs/improvements.md entries 16, 25, 28).
GOLD_CORRECTIONS = {
    "financebench_id_02419": "No. The Upjohn spin-off was completed in November 2020, so Pfizer was not spinning off a large segment as of Q2 2023.",
    "financebench_id_00283": "About $70 million: of roughly $700 million of expected separation costs, about 90% had been incurred, leaving about 10%.",
    "financebench_id_01328": "0. PepsiCo's income statement has no restructuring line; the $411 million appears only in Note 3.",
    # Entry 32. Boeing's own table: "Effective income tax rate | (0.6) % | 14.8 % |"; the gold flips both signs.
    "financebench_id_00585": "The effective tax rate was (0.6)% in FY2022, compared with 14.8% in FY2021, a decrease of about 15.4 percentage points.",
    # The guidance table's "Adjusted EPS (Diluted)" line, the question's term, is $10.55, +4.0%, against
    # FY2022's 3.6%; the gold's 3.5% is the separate "Adjusted Operational EPS" line.
    "financebench_id_00651": "Yes. Guided FY2023 adjusted EPS (diluted) of $10.55 at the midpoint is growth of 4.0%, above FY2022's 3.6%. (Adjusted operational EPS, which excludes currency, is guided to grow 3.5%.)",
    # The 10-Q: "four major reportable business segments ... In addition, there is a Corporate segment."
    "financebench_id_00299": "Commercial Banking, with total net revenue of $2,393 million, is the lowest of JPMorgan's four business segments. (The separate Corporate segment's net revenue was -$473 million.)",
}
# FinanceBench pads golds to two places: "$0.40" is $0.4 billion, so $0.389 billion matches it.
PADDED_GOLD = re.compile(r"(\$?-?[\d,]+\.\d*?)0+(%?)")
# "Does Corning have positive working capital?" asks only for the verdict. "Has CVS reported any
# legal battles?" is left out: its gold names them, as an answer to "which ones" would.
YES_NO = re.compile(r"\s*(?:does|do|is|are|has|have|had|did|was|were|will|can|could|should)\b", re.IGNORECASE)
ASKS_MORE = re.compile(r"\b(?:how much|how many|what|which|calculate|compute|list|name|any)\b", re.IGNORECASE)
# One reason came back ending "}ართassistant to=functions.": leaked tool-call tokens, not a grade.
GARBLED = re.compile(r"to=functions|[^\x00-\u02ff\u2000-\u22ff]")
MAX_ATTEMPTS = 3

INSTRUCTIONS = """\
You grade an answer to a financial question against a gold answer. Return correct, incorrect or refused, with a one-sentence reason.

Grade only what the question asks for. The gold often adds detail the question didn't ask for, such as a percentage or extra examples; the answer doesn't need it.

Figures: compare at the gold's precision, after converting units.
- Round the answer's figure to the gold's decimal places, then compare: 93.858 matches 93.86.
- Round the most precise value the answer or its working gives, not a figure the answer already rounded: working of 36.4556 matches a gold of 36%, even when the answer writes 36.5%. The working only ever adds digits to a figure the answer states.
- A ratio and its percent are the same figure: 1.42% is 0.0142, which rounds to the gold's 0.01, so it matches. -1.53% matches -0.02.
- Convert units first: "$302,578 thousand" is $302.578 million, which matches $303 million; "5,466,312 (in thousands)" is $5,466 million.

Verdicts: for yes/no, up/down or which-one questions, the verdict decides.
- If the question asks only for the verdict (the prompt says so when it does), supporting figures that differ from the gold's because they use another reasonable definition don't make the answer incorrect.
- Supporting figures that contradict the answer's own verdict do.

correct: the answer gives what the question asks for, and its verdict and asked-for figures match the gold as above. Extra detail that doesn't contradict the gold is fine.

incorrect:
- a different asked-for figure or verdict;
- a verdict contradicted by the answer's own figures, such as "Yes" followed by figures showing no;
- only part of what the gold gives, such as one of two amounts;
- hedging that never commits to the gold's verdict or figure, or choosing a different candidate figure than the gold;
- a different method whose result differs from the gold beyond rounding. The gold's justification shows how the gold was worked out.

refused: the answer says it can't answer and gives no answer. An empty answer counts as refused.
"""


class Verdict(BaseModel):
    verdict: Literal["correct", "incorrect", "refused"]
    reason: str


judge = Agent(output_type=Verdict, instructions=INSTRUCTIONS)


def unpadded(gold: str) -> str:
    padded = PADDED_GOLD.fullmatch(gold.strip())
    return padded[1].rstrip(".") + padded[2] if padded else gold


def asks_only_verdict(question: str) -> bool:
    first = question.split("?")[0]
    return bool(YES_NO.match(first)) and not ASKS_MORE.search(first)


def working(record: dict) -> str:
    """The full-precision value of each calculation whose result the answer states, rounded.

    Only those: shown a working of 93.8578, the judge credited an answer that said 95.36 days.
    """
    shown = [figure(n, n) for n in ANY_NUMBER.findall(MARKER.sub("", record.get("answer") or ""))]
    lines = []
    for calculation in record.get("calculations") or []:
        expression = calculation.split("=")[0].strip()
        try:
            value = evaluate(ast.parse(expression.translate(CALCULATION_SYMBOLS), mode="eval").body)
        except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
            continue
        if any(abs(f.value - abs(value) * s) <= f.margin for f in shown for s in (1, 100)):
            lines.append(f"{expression} = {value:.6g}")
    return "\n".join(lines)


def prompt(record: dict, question: dict, gold: str) -> str:
    verdict_only = "\n\nThis question asks only for a verdict." if asks_only_verdict(question["question"]) else ""
    shown = working(record)
    return (
        f"Question:\n{question['question']}{verdict_only}\n\nGold answer:\n{unpadded(gold)}\n\n"
        f"Gold justification:\n{question.get('justification') or '(none)'}\n\n"
        f"Answer to grade:\n{record.get('answer') or '(empty)'}"
        + (f"\n\nThe answer's working, worked out by code:\n{shown}" if shown else "")
    )


async def grade(model: OpenAIChatModel, limit: asyncio.Semaphore, record: dict, question: dict) -> dict:
    async def ask(gold: str) -> Verdict:
        for _ in range(MAX_ATTEMPTS):
            async with limit:
                verdict = (await judge.run(prompt(record, question, gold), model=model)).output
            if verdict.reason.strip() and not GARBLED.search(verdict.reason):
                return verdict
        raise RuntimeError(f"{record['id']}: judge reason garbled {MAX_ATTEMPTS} times: {verdict.reason[:200]!r}")

    official = await ask(question["answer"])
    corrected = GOLD_CORRECTIONS.get(record["id"])
    adjudicated = await ask(corrected) if corrected else official
    return {
        "id": record["id"],
        "official": official.verdict,
        "adjudicated": adjudicated.verdict,
        "reason": adjudicated.reason if corrected else official.reason,
    }


def agreement(path: Path, judged: dict[str, dict]) -> None:
    sheet = path.with_name(f"{path.stem}_grading.csv")
    if not sheet.exists():
        return
    rows = [r for r in csv.DictReader(sheet.open(encoding="utf-8")) if r["correct"].strip()]
    if not rows:
        return
    for column, field in (("correct", "official"), ("adjudicated", "adjudicated")):
        pairs = [
            (((r.get(column) or "").strip() or r["correct"].strip()).lower() == "y", judged[r["id"]][field] == "correct")
            for r in rows
        ]
        same = sum(a == b for a, b in pairs)
        print(f"  agreement with the sheet's {column}: {same}/{len(pairs)} ({same / len(pairs):.1%})")
    for r in rows:
        sheet_says = ((r.get("adjudicated") or "").strip() or r["correct"].strip()).lower() == "y"
        if sheet_says != (judged[r["id"]]["adjudicated"] == "correct"):
            print(f"  DIFFERS {r['id'][-5:]}: sheet {'y' if sheet_says else 'n'}, judge {judged[r['id']]['adjudicated']} - {judged[r['id']]['reason'][:150]}")


def fill_sheet(path: Path, judged: dict[str, dict]) -> None:
    sheet = path.with_name(f"{path.stem}_grading.csv")
    rows = list(csv.DictReader(sheet.open(encoding="utf-8")))
    if any(r["correct"].strip() for r in rows):
        print(f"  {sheet.name} is already graded; not overwritten")
        return
    fields = [*rows[0], *(["adjudicated"] if "adjudicated" not in rows[0] else [])]
    for r in rows:
        j = judged[r["id"]]
        r["correct"] = "y" if j["official"] == "correct" else "n"
        r["adjudicated"] = "y" if j["adjudicated"] == "correct" else "n"
        r["note"] = f"judge {JUDGE_MODEL}: {j['reason']}"
    with sheet.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"  filled {sheet.name}")


async def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("runs", nargs="+", type=Path)
    parser.add_argument("--yes", action="store_true", help="confirm the cost")
    parser.add_argument("--fill-sheet", action="store_true", help="fill an empty _grading.csv from the judge")
    args = parser.parse_args()
    if not args.yes:
        parser.error("this spends money; add --yes to confirm")

    questions = {q["financebench_id"]: q for q in map(json.loads, DATA.read_text(encoding="utf-8").splitlines())}
    openai = AsyncOpenAI(api_key=settings.OPENAI_API_KEY.get_secret_value(), max_retries=8)
    model = OpenAIChatModel(JUDGE_MODEL, provider=OpenAIProvider(openai_client=openai))
    limit = asyncio.Semaphore(CONCURRENCY)
    for path in args.runs:
        records = [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()[1:]]
        results = await asyncio.gather(*(grade(model, limit, r, questions[r["id"]]) for r in records))
        judged = {r["id"]: r for r in results}
        with path.with_name(f"{path.stem}_judge.csv").open("w", encoding="utf-8", newline="") as out:
            writer = csv.DictWriter(out, fieldnames=["id", "official", "adjudicated", "reason"])
            writer.writeheader()
            writer.writerows(results)
        official = sum(r["official"] == "correct" for r in results)
        adjudicated = sum(r["adjudicated"] == "correct" for r in results)
        print(f"{path.name}: judge {official}/{len(results)} official, {adjudicated}/{len(results)} gold errors fixed")
        agreement(path, judged)
        if args.fill_sheet:
            fill_sheet(path, judged)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    asyncio.run(main())
