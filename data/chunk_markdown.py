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
import re
import statistics
import sys
from datetime import UTC, datetime
from pathlib import Path

# Run `uv run data/chunk_markdown.py` after `uv run data/to_markdown.py`.
# `uv run data/chunk_markdown.py --self-check` tests the page mapping without running Docling.
DATA_DIR = Path(__file__).resolve().parent
INPUT_DIR = DATA_DIR / "markdown"
OUTPUT_DIR = DATA_DIR / "chunks"

# text-embedding-3-small reads up to 8,191 tokens; 512 keeps citations precise.
MAX_TOKENS = 512
ENCODING = "cl100k_base"  # text-embedding-3-small's tokenizer

# A page footer is a bare page number, or AAPL's "Apple Inc. | 2024 Form 10-K | 12".
FOOTER = re.compile(r"(?:.*Form 10-K \| )?(\d{1,3})")
# Running page headers. Bare only: "Item 7" alone is furniture, "Item 7. MD&A" is a heading.
PAGE_HEADER = re.compile(
    r"Table of Contents|PART (?:I{1,3}|IV)|Item \d{1,2}[A-C]?|\(Continued\)|\\_"
    r"|NVIDIA CORPORATION AND SUBSIDIARIES|NOTES TO THE CONSOLIDATED FINANCIAL STATEMENTS",
    re.IGNORECASE,
)


def without_page_furniture(text: str) -> str:
    """Page breaks land mid-sentence, so "our stock\\n13\\nTable of Contents\\nprice to decline" can't
    be quoted verbatim, and it reads badly as a source passage. Runs after page numbers are mapped."""
    lines = [line for line in text.splitlines() if not is_furniture(line.strip())]
    return "\n".join(lines).strip()


def is_furniture(line: str) -> bool:
    return bool(FOOTER.fullmatch(line) or PAGE_HEADER.fullmatch(line))


def page_numbers(texts: list[str]) -> list[int | None]:
    """Page of each item, in document order. A footer ends its page, so an item is on the
    page named by the next footer after it; items after the last footer are on the next page.
    Filings without footers (GOOGL 2023-25) get None throughout."""
    footers: list[tuple[int, int]] = []  # (item position, page number)
    for position, text in enumerate(texts):
        match = FOOTER.fullmatch(text.strip())
        if not match:
            continue
        number = int(match.group(1))
        last = footers[-1][1] if footers else 0
        # Page numbers only go up, a page or two at a time; anything else is a number in the text.
        if last < number <= last + 3:
            footers.append((position, number))
    if not footers:
        return [None] * len(texts)

    pages: list[int | None] = []
    footer = 0
    for position in range(len(texts)):
        while footer < len(footers) and footers[footer][0] < position:
            footer += 1
        pages.append(footers[footer][1] if footer < len(footers) else footers[-1][1] + 1)
    return pages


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
    import tiktoken  # heavy; not needed for --self-check
    from docling.datamodel.base_models import InputFormat
    from docling.document_converter import DocumentConverter
    from docling_core.transforms.chunker.hierarchical_chunker import (
        ChunkingDocSerializer,
        ChunkingSerializerProvider,
    )
    from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
    from docling_core.transforms.chunker.tokenizer.openai import OpenAITokenizer
    from docling_core.transforms.serializer.markdown import MarkdownParams, MarkdownTableSerializer

    class MarkdownTables(ChunkingSerializerProvider):
        # The default "row, column = value" triplets drop the header, so a chunk that starts
        # mid-table can't say which year a figure belongs to. Markdown rows repeat the header.
        def get_serializer(self, doc):
            return ChunkingDocSerializer(
                doc=doc,
                table_serializer=MarkdownTableSerializer(),
                params=MarkdownParams(compact_tables=True),
            )

    encoding = tiktoken.get_encoding(ENCODING)
    tokenizer = OpenAITokenizer(tokenizer=encoding, max_tokens=MAX_TOKENS)
    # HybridChunker runs the hierarchical chunker, then splits oversized chunks and merges small
    # neighbours under the same heading.
    chunker = HybridChunker(
        tokenizer=tokenizer, merge_peers=True, serializer_provider=MarkdownTables()
    )
    converter = DocumentConverter(allowed_formats=[InputFormat.MD])

    source = json.loads((INPUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    manifest = {
        "generated_at_utc": datetime.now(UTC).isoformat(),
        "max_tokens": MAX_TOKENS,
        "tokenizer": ENCODING,
        "filings": [],
    }

    for filing in source["filings"]:
        print(f"Chunking {filing['local_path']}", flush=True)
        document = converter.convert(INPUT_DIR / filing["local_path"]).document
        items = [item for item, _ in document.iterate_items()]
        pages = page_numbers([getattr(item, "text", "") for item in items])
        page_of = {item.self_ref: page for item, page in zip(items, pages)}

        rows = []
        for chunk in chunker.chunk(document):
            content = without_page_furniture(chunk.text)
            if not content:
                continue
            embed_text = without_page_furniture(chunker.contextualize(chunk))
            rows.append({
                "accession_number": filing["accession_number"],
                "chunk_index": len(rows),
                "section": chunk.meta.headings[-1] if chunk.meta.headings else None,
                "page": page_of.get(chunk.meta.doc_items[0].self_ref),
                "content": content,
                "embed_text": embed_text,
                "token_count": len(encoding.encode(embed_text)),
            })
        assert all(r["embed_text"].strip() and r["token_count"] <= MAX_TOKENS for r in rows)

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
