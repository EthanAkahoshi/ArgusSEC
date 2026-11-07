"""Confirm every expected passage exists in the local chunk files. Free: no OpenAI or database.

Run from backend/:
  uv run python -m evals.check_gold

Exits non-zero if evidence is missing from the years the question filters on. Run it after any
edit to gold.jsonl or any re-chunk.
"""

import json
import sys
from collections import Counter
from pathlib import Path

from evals.gold import contains, load_gold

CHUNKS = Path(__file__).parents[2] / "data" / "chunks"
# More matches than this and a phrase probably isn't specific to the right passage.
BROAD_MATCHES = 12


def load_chunks() -> list[tuple[str, int, str, int | None]]:
    """(ticker, fiscal year, content, page). Folders are named by fiscal year."""
    rows = []
    for path in sorted(CHUNKS.glob("*/*.jsonl")):
        ticker = path.name.split("_")[0].upper()
        for line in path.read_text(encoding="utf-8").splitlines():
            chunk = json.loads(line)
            rows.append((ticker, int(path.parent.name), chunk["content"], chunk["page"]))
    return rows


def main() -> None:
    questions = load_gold()
    print(f"{len(questions)} questions: {dict(Counter(q.split for q in questions))}")
    print(f"By kind: {dict(Counter(q.kind for q in questions))}")
    print(f"Verified by hand: {sum(q.verified for q in questions)}/{len(questions)}")
    chunks = load_chunks()
    problems = 0
    for question in questions:
        for evidence in question.evidence:
            found = [
                (year, page)
                for ticker, year, content, page in chunks
                if ticker == evidence.ticker and any(contains(content, t) for t in evidence.any_of)
            ]
            years = sorted({year for year, _ in found})
            missing = sorted(set(evidence.fiscal_years) - set(years))
            where = ", ".join(f"FY{y} p.{p}" for y, p in sorted(found, key=str)[:4])
            print(f"{question.id:<28} {evidence.any_of[0][:34]:<36} {len(found):>3} hits  {where}")
            if not set(evidence.fiscal_years) & set(years):
                print(f"  ERROR: not in any filtered year {evidence.fiscal_years}; found in {years}")
                problems += 1
            elif question.kind == "compare" and missing:
                print(f"  note: absent from {missing}, present in {years}")
            if len(found) > BROAD_MATCHES:
                print(f"  note: broad phrase, {len(found)} chunks match")
    print(f"\n{problems} problem(s)")
    sys.exit(1 if problems else 0)


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
