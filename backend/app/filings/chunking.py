"""Split cleaned 10-K Markdown into retrieval chunks. data/chunk_markdown.py uses it too."""

import re
from pathlib import Path
from typing import Any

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


def parse(path: Path, html: bool = False) -> Any:
    """A DoclingDocument from Docling's own HTML or Markdown backend, as DocumentConverter makes one.

    DocumentConverter itself isn't used: importing it loads every pipeline, including speech
    recognition, which needs torch, and the server installs only Docling's HTML and Markdown parts.
    """
    from docling.backend.html_backend import HTMLDocumentBackend
    from docling.backend.md_backend import MarkdownDocumentBackend
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.document import InputDocument

    kind, backend = (InputFormat.HTML, HTMLDocumentBackend) if html else (InputFormat.MD, MarkdownDocumentBackend)
    source = InputDocument(path_or_stream=path, format=kind, backend=backend)
    if not source.valid:
        raise ValueError(f"Docling can't read {path.name}")
    # DocumentConverter's SimplePipeline does exactly this for declarative backends.
    return source._backend.convert()


class Chunker:
    """Docling's HybridChunker with Markdown tables. Building one loads the tokenizer, so reuse it."""

    def __init__(self) -> None:
        # Heavy imports stay here, so importing this module (and the API) doesn't load Docling.
        import tiktoken
        from docling_core.transforms.chunker.hierarchical_chunker import (
            ChunkingDocSerializer,
            ChunkingSerializerProvider,
        )
        from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
        from docling_core.transforms.chunker.tokenizer.openai import OpenAITokenizer
        from docling_core.transforms.serializer.markdown import (
            MarkdownParams,
            MarkdownTableSerializer,
        )

        class MarkdownTables(ChunkingSerializerProvider):
            # The default "row, column = value" triplets drop the header, so a chunk that starts
            # mid-table can't say which year a figure belongs to. Markdown rows repeat the header.
            def get_serializer(self, doc):
                return ChunkingDocSerializer(
                    doc=doc,
                    table_serializer=MarkdownTableSerializer(),
                    params=MarkdownParams(compact_tables=True),
                )

        self.encoding = tiktoken.get_encoding(ENCODING)
        tokenizer = OpenAITokenizer(tokenizer=self.encoding, max_tokens=MAX_TOKENS)
        # HybridChunker runs the hierarchical chunker, then splits oversized chunks and merges small
        # neighbours under the same heading.
        self.chunker = HybridChunker(
            tokenizer=tokenizer, merge_peers=True, serializer_provider=MarkdownTables()
        )

    def rows(self, markdown_path: Path, accession_number: str) -> list[dict[str, Any]]:
        document = parse(markdown_path)
        items = [item for item, _ in document.iterate_items()]
        pages = page_numbers([getattr(item, "text", "") for item in items])
        page_of = {item.self_ref: page for item, page in zip(items, pages)}

        rows: list[dict[str, Any]] = []
        for chunk in self.chunker.chunk(document):
            content = without_page_furniture(chunk.text)
            if not content:
                continue
            embed_text = without_page_furniture(self.chunker.contextualize(chunk))
            rows.append({
                "accession_number": accession_number,
                "chunk_index": len(rows),
                "section": chunk.meta.headings[-1] if chunk.meta.headings else None,
                "page": page_of.get(chunk.meta.doc_items[0].self_ref),
                "content": content,
                "embed_text": embed_text,
                "token_count": len(self.encoding.encode(embed_text)),
            })
        assert all(r["embed_text"].strip() and r["token_count"] <= MAX_TOKENS for r in rows)
        return rows
