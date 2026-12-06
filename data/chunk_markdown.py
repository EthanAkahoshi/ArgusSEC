# /// script
# requires-python = ">=3.12"
# dependencies = ["docling", "docling-core[chunking-openai]", "tiktoken"]
#
# [tool.uv]
# exclude-newer = "7 days"
# ///
from __future__ import annotations

import json
import os
import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path

# Run `uv run data/chunk_markdown.py` after `uv run data/to_markdown.py`.
# `uv run data/chunk_markdown.py --self-check` tests the page mapping without running Docling.
DATA_DIR = Path(__file__).resolve().parent
INPUT_DIR = DATA_DIR / "markdown"
OUTPUT_DIR = DATA_DIR / "chunks"

# The chunking lives in the backend so the app runs the same code when a user adds a filing.
sys.path.insert(0, str(DATA_DIR.parent / "backend"))
from app.filings.chunking import (  # noqa: E402
    ENCODING,
    MAX_TOKENS,
    Chunker,
    page_numbers,
    without_page_furniture,
)


def _self_check() -> None:
    texts = ["Cover", "Intro", "2", "Body", "Apple Inc. | 2024 Form 10-K | 3", "See note 7", "1", "End"]
    assert page_numbers(texts) == [2, 2, 2, 3, 3, 4, 4, 4], page_numbers(texts)
    assert page_numbers(["a", "b"]) == [None, None]
    broken = "could cause our stock\n13\nTable of Contents\nprice to decline.\nPART II\nItem 8\n| 13 | 14 |"
    assert without_page_furniture(broken) == "could cause our stock\nprice to decline.\n| 13 | 14 |"
    kept = "Item 8. Financial Statements\nSee Item 7 of Part II."
    assert without_page_furniture(kept) == kept
    assert without_page_furniture("13\nTable of Contents") == ""
    print("self-check passed")


def chunk_filings() -> dict:
    chunker = Chunker()

    source = json.loads((INPUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    manifest = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "max_tokens": MAX_TOKENS,
        "tokenizer": ENCODING,
        "filings": [],
    }

    for filing in source["filings"]:
        print(f"Chunking {filing['local_path']}", flush=True)
        rows = chunker.rows(INPUT_DIR / filing["local_path"], filing["accession_number"])

        jsonl_path = os.path.splitext(filing["local_path"])[0] + ".jsonl"
        output_path = OUTPUT_DIR / jsonl_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(
            "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8"
        )
        manifest["filings"].append({
            "accession_number": filing["accession_number"],
            "ticker": filing["ticker"],
            "local_path": jsonl_path,
            "chunk_count": len(rows),
            "token_total": sum(r["token_count"] for r in rows),
        })

        tokens = [r["token_count"] for r in rows]
        print(
            f"  {len(rows)} chunks, tokens min {min(tokens)} median {statistics.median(tokens):.0f}"
            f" max {max(tokens)}, section {sum(bool(r['section']) for r in rows) / len(rows):.0%},"
            f" page {sum(r['page'] is not None for r in rows) / len(rows):.0%}",
            flush=True,
        )

    (OUTPUT_DIR / "manifest.json").write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest


if __name__ == "__main__":
    if "--self-check" in sys.argv:
        _self_check()
        sys.exit(0)
    manifest = chunk_filings()
    chunks = sum(f["chunk_count"] for f in manifest["filings"])
    tokens = sum(f["token_total"] for f in manifest["filings"])
    print(f"Wrote {chunks} chunks ({tokens:,} tokens) for {len(manifest['filings'])} filing(s) into {OUTPUT_DIR}")
    print(f"Embedding cost at $0.02 per 1M tokens: ${tokens / 1_000_000 * 0.02:.4f}")
