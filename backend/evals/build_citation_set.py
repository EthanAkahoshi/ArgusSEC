"""Build the blind citation-support grading sheet from the test and test2 answer runs. Costs nothing.

Run from backend/:
  uv run python -m evals.build_citation_set <path/outside/the/repo/citation_key.json>

Writes evals/citation_grading/sheet.csv. A few rows are planted decoys whose sentence the quote
doesn't support; which ones goes only to the key path given, so keep that outside the repo.
"""

import argparse
import csv
import html
import json
import random
import re
from pathlib import Path

EVALS_DIR = Path(__file__).parent
REPO_DIR = EVALS_DIR.parents[1]
MARKDOWN_DIR = REPO_DIR / "data" / "markdown"
RUNS = {
    "test": EVALS_DIR / "runs" / "test-20261108-010804.jsonl",
    "test2": EVALS_DIR / "runs" / "test2-20261108-083950.jsonl",
}
SHEET = EVALS_DIR / "citation_grading" / "sheet.csv"
COLUMNS = ["id", "split", "question_id", "sentence", "quote", "ticker", "fiscal_year", "location", "filing", "line", "supported", "note"]
DECOYS_PER_TYPE = 4
NUMBER = re.compile(r"\d[\d,]*(?:\.\d+)?")
# Same rule as app.grounding.validator.normalized (not imported: that pulls in app settings).
LAYOUT = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'} | dict.fromkeys("|•·-–—$"))


def filing_paths() -> dict[tuple[str, int], str]:
    # Same rule as ingest.load_source_documents: the fiscal year is the year the report date falls in.
    manifest = json.loads((MARKDOWN_DIR / "manifest.json").read_text(encoding="utf-8"))
    return {
        (f["ticker"], int(f["report_date"][:4])): "data/markdown/" + f["local_path"].replace("\\", "/")
        for f in manifest["filings"]
    }


def records(path: Path) -> list[dict]:
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()[1:]]


def usable(record: dict) -> bool:
    return record["status"] == "answered" and bool(record["citations"])


def chosen_record(runs: list[dict]) -> dict | None:
    first = next((r for r in runs if r["run"] == 1), None)
    if first and usable(first):
        return first
    return next((r for r in sorted(runs, key=lambda r: r["run"]) if usable(r)), None)


def squash(text: str) -> str:
    return "".join(html.unescape(text).translate(LAYOUT).split())


def find_line(filing_text: list[str], quote: str) -> int | None:
    first = next(line.strip() for line in quote.splitlines() if line.strip())
    squashed = squash(first)
    for number, line in enumerate(filing_text, 1):
        if first in line:
            return number
    for number, line in enumerate(filing_text, 1):
        if squashed in squash(line):
            return number
    return None


def located(citation: dict, split: str, question_id: str, paths: dict, texts: dict) -> dict:
    filing = paths[(citation["ticker"], citation["fiscal_year"])]
    if filing not in texts:
        texts[filing] = (REPO_DIR / filing).read_text(encoding="utf-8").splitlines()
    return {
        "split": split,
        "question_id": question_id,
        "sentence": citation["sentence"],
        "quote": citation["quote"],
        "ticker": citation["ticker"],
        "fiscal_year": citation["fiscal_year"],
        "location": citation["location"],
        "filing": filing,
        "line": find_line(texts[filing], citation["quote"]),
    }


def figures(text: str) -> list[str]:
    """Numbers with at least three digits, minus bare years: the ones a decoy can safely change."""
    found = NUMBER.findall(text)
    return [n for n in found if sum(c.isdigit() for c in n) >= 3 and not re.fullmatch(r"(19|20)\d\d", n)]


def altered(number: str, rng: random.Random) -> str | None:
    """Swap two adjacent different digits past the first, e.g. 105,362 -> 105,632; magnitude stays put."""
    digits = [i for i, c in enumerate(number) if c.isdigit()]
    pairs = [(a, b) for a, b in zip(digits[1:], digits[2:]) if number[a] != number[b]]
    if not pairs:
        return None
    a, b = rng.choice(pairs)
    chars = list(number)
    chars[a], chars[b] = chars[b], chars[a]
    return "".join(chars)


def altered_decoy(item: dict, rng: random.Random) -> dict | None:
    for number in figures(item["sentence"]):
        new = altered(number, rng)
        # Only a figure the quote actually shows breaks support when changed.
        if number not in item["quote"] or new is None or new in item["quote"] or new.replace(",", "") in item["quote"]:
            continue
        sentence = re.sub(rf"(?<![\d,.]){re.escape(number)}(?![\d]|[,.]\d)", new, item["sentence"], count=1)
        if sentence != item["sentence"]:
            return item | {"sentence": sentence}
    return None


def swapped_decoy(item: dict, pool: list[dict], rng: random.Random) -> dict | None:
    claimed = figures(item["sentence"])
    if not claimed:
        return None
    candidates = [
        other for other in pool
        if other["ticker"] == item["ticker"]
        and other["question_id"] != item["question_id"]
        and not any(n in other["quote"] or n.replace(",", "") in other["quote"] for n in claimed)
    ]
    # A table row from the same year looks most like a real citation for a figure.
    candidates = [c for c in candidates if figures(c["quote"])] or candidates
    candidates = [c for c in candidates if c["fiscal_year"] == item["fiscal_year"]] or candidates
    if not candidates:
        return None
    other = rng.choice(candidates)
    return item | {k: other[k] for k in ("quote", "ticker", "fiscal_year", "location", "filing", "line")}


def plant_decoys(reals: list[dict], pool: list[dict], rng: random.Random) -> tuple[list[dict], list[tuple[dict, str, dict]]]:
    """Each decoy replaces its source row, so no question_id or sentence shows up twice on the sheet."""
    kept, decoys = list(reals), []
    for item in rng.sample(reals, len(reals)):
        counts = {k: sum(1 for _, kind, _ in decoys if kind == k) for k in ("altered", "swapped")}
        if counts["altered"] < DECOYS_PER_TYPE:
            decoy, kind = altered_decoy(item, rng), "altered"
        elif counts["swapped"] < DECOYS_PER_TYPE:
            decoy, kind = swapped_decoy(item, pool, rng), "swapped"
        else:
            break
        if decoy:
            kept.remove(item)
            decoys.append((decoy, kind, item))
    assert len(decoys) == 2 * DECOYS_PER_TYPE, f"only found {len(decoys)} decoys"
    return kept, decoys


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("key", type=Path, help="where the answer key goes; keep it outside the repo")
    args = parser.parse_args()
    assert REPO_DIR.resolve() not in args.key.resolve().parents, "the key must live outside the repo"

    rng = random.Random(0)
    paths, texts = filing_paths(), {}
    reals, pool, skipped = [], [], []
    for split, path in RUNS.items():
        by_question: dict[str, list[dict]] = {}
        for record in records(path):
            by_question.setdefault(record["question_id"], []).append(record)
        for question_id, runs in by_question.items():
            if runs[0]["kind"] == "refusal":
                continue
            record = chosen_record(runs)
            if record is None:
                skipped.append(f"{split}/{question_id}")
                continue
            reals.append(located(rng.choice(record["citations"]), split, question_id, paths, texts))
            pool += [located(c, split, question_id, paths, texts) for r in runs for c in r["citations"]]
    # Swapped quotes come from citations not on the sheet, so no quote shows up twice either.
    sheet_quotes = {item["quote"] for item in reals}
    pool = [c for c in pool if c["quote"] not in sheet_quotes]

    kept, decoys = plant_decoys(reals, pool, rng)
    rows = [(item, "real", None) for item in kept] + decoys
    rng.shuffle(rows)
    ids = {id(item): f"C{n:02d}" for n, (item, _, _) in enumerate(rows, 1)}

    SHEET.parent.mkdir(exist_ok=True)
    with SHEET.open("w", encoding="utf-8", newline="") as sheet:
        writer = csv.DictWriter(sheet, COLUMNS)
        writer.writeheader()
        for item, _, _ in rows:
            writer.writerow(item | {"id": ids[id(item)], "line": item["line"] or "", "supported": "", "note": ""})
    key = {
        ids[id(item)]: {
            "decoy": kind != "real",
            "type": kind,
            "source_id": source and f"{source['split']}/{source['question_id']}",
        }
        for item, kind, source in rows
    }
    args.key.parent.mkdir(parents=True, exist_ok=True)
    args.key.write_text(json.dumps(key, indent=2), encoding="utf-8")

    per_split = {s: sum(1 for item, kind, _ in rows if kind == "real" and item["split"] == s) for s in RUNS}
    print(f"real {per_split}, decoys {len(decoys)}, total {len(rows)}")
    print(f"skipped: {skipped or 'none'}")
    print(f"quotes without a line: {sum(1 for item, _, _ in rows if item['line'] is None)}")


if __name__ == "__main__":
    main()
