"""Compare FinanceBench run files on accuracy, latency and tokens, side by side. Costs nothing.

Run from backend/:
  uv run python -m evals.compare_runs evals/runs/<a>.jsonl evals/runs/<b>.jsonl ...

Accuracy comes from each run's filled-in <name>_grading.csv. "correct" is the official key; "adjudicated", where
filled, overrides it for confirmed gold errors (listed in docs/improvements.md), and is the headline score.
Runs without a sheet show "-".
Only questions present in every run are compared, so the columns are paired.
"""

import csv
import json
import statistics
import sys
from pathlib import Path

from evals.eval_answers import percentile
from evals.gold import wilson


def load(path: Path) -> tuple[dict, dict[str, dict]]:
    lines = path.read_text(encoding="utf-8").splitlines()
    meta = json.loads(lines[0])["meta"]
    records = {r["id"]: r for r in map(json.loads, lines[1:])}
    grading = path.with_name(f"{path.stem}_grading.csv")
    if grading.exists():
        for row in csv.DictReader(grading.open(encoding="utf-8")):
            if row["id"] in records and row["correct"].strip():
                official = row["correct"].strip().lower() == "y"
                adjudicated = (row.get("adjudicated") or "").strip().lower()
                records[row["id"]]["official"] = official
                records[row["id"]]["correct"] = adjudicated == "y" if adjudicated else official
    return meta, records


def stats(records: list[dict]) -> dict:
    seconds = [r["seconds"] for r in records]
    tokens_in = [r["input_tokens"] for r in records]
    tokens_out = [r["output_tokens"] for r in records]
    graded = [r["correct"] for r in records if "correct" in r]
    correct = sum(graded)
    official = sum(r["official"] for r in records if "official" in r)
    complete = graded and len(graded) == len(records)
    return {
        "questions": len(records),
        "completed": sum(r.get("status", "answered") == "answered" for r in records),
        "correct (gold errors fixed)": f"{correct}/{len(graded)} ({correct / len(graded):.1%}, CI "
        f"{wilson(correct, len(graded))[0]:.0%}–{wilson(correct, len(graded))[1]:.0%})" if complete else "-",
        "correct (official key)": f"{official}/{len(graded)} ({official / len(graded):.1%})" if complete else "-",
        "latency p50 / p95 / mean s": f"{percentile(seconds, 0.5)} / {percentile(seconds, 0.95)} / {statistics.mean(seconds):.1f}",
        "input tokens median / mean": f"{statistics.median(tokens_in):,.0f} / {statistics.mean(tokens_in):,.0f}",
        "output tokens median / mean": f"{statistics.median(tokens_out):,.0f} / {statistics.mean(tokens_out):,.0f}",
        "total tokens in / out": f"{sum(tokens_in):,} / {sum(tokens_out):,}",
        "input tokens per correct answer": f"{sum(tokens_in) / correct:,.0f}" if graded and correct else "-",
    }


def main() -> None:
    runs = [(Path(p).stem, *load(Path(p))) for p in sys.argv[1:]]
    shared = set.intersection(*(set(records) for _, _, records in runs))
    columns = {name: stats([records[i] for i in sorted(shared)]) for name, _, records in runs}
    print(f"{len(shared)} questions in every run\n")
    width = max(len(name) for name in columns)
    for row in next(iter(columns.values())):
        print(f"{row:<32}" + "  ".join(f"{columns[name][row]:>{width}}" for name in columns))
    print("\nmodels: " + ", ".join(f"{name} = {meta.get('model')}" for name, meta, _ in runs))

    # Which questions changed verdict, for each run against the first.
    base_name, _, base = runs[0]
    for name, _, records in runs[1:]:
        if all("correct" in records[i] and "correct" in base[i] for i in shared):
            gained = sorted(i for i in shared if records[i]["correct"] and not base[i]["correct"])
            lost = sorted(i for i in shared if base[i]["correct"] and not records[i]["correct"])
            print(f"\n{name} vs {base_name}: +{len(gained)} gained, -{len(lost)} lost")
            print("  gained: " + ", ".join(i.removeprefix("financebench_id_") for i in gained))
            print("  lost:   " + ", ".join(i.removeprefix("financebench_id_") for i in lost))


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    main()
