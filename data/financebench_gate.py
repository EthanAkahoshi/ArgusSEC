from __future__ import annotations

import json
import sys
import time
from pathlib import Path

# Phase 0 of docs/pdf-uploads-plan.md. Run with the backend venv, which has Docling:
#   backend/.venv/Scripts/python.exe -I data/financebench_gate.py pages
#   backend/.venv/Scripts/python.exe -I data/financebench_gate.py convert 3M_2018_10K
# One document per process, so peak memory is that document's alone.
DATA_DIR = Path(__file__).resolve().parent / "financebench"
PDF_DIR = DATA_DIR / "pdfs"
OUTPUT_DIR = DATA_DIR / "gate"
MAX_TOKENS = 512  # same as data/chunk_markdown.py
ENCODING = "cl100k_base"


def count_pages() -> None:
    import pypdfium2

    pages = {}
    for path in sorted(PDF_DIR.glob("*.pdf")):
        pdf = pypdfium2.PdfDocument(path)
        pages[path.stem] = len(pdf)
        pdf.close()
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / "pages.json").write_text(json.dumps(pages, indent=2) + "\n", encoding="utf-8")
    ordered = sorted(pages.items(), key=lambda kv: kv[1])
    print(f"{len(pages)} PDFs, {sum(pages.values())} pages; min {ordered[0]}, max {ordered[-1]}")
    print("largest:", ordered[-5:])


def chunker():
    import tiktoken
    from docling_core.transforms.chunker.hierarchical_chunker import (
        ChunkingDocSerializer,
        ChunkingSerializerProvider,
    )
    from docling_core.transforms.chunker.hybrid_chunker import HybridChunker
    from docling_core.transforms.chunker.tokenizer.openai import OpenAITokenizer
    from docling_core.transforms.serializer.markdown import MarkdownParams, MarkdownTableSerializer

    # Copied from data/chunk_markdown.py so upload chunks look like corpus chunks.
    class MarkdownTables(ChunkingSerializerProvider):
        def get_serializer(self, doc):
            return ChunkingDocSerializer(
                doc=doc,
                table_serializer=MarkdownTableSerializer(),
                params=MarkdownParams(compact_tables=True),
            )

    tokenizer = OpenAITokenizer(tokenizer=tiktoken.get_encoding(ENCODING), max_tokens=MAX_TOKENS)
    return HybridChunker(tokenizer=tokenizer, merge_peers=True, serializer_provider=MarkdownTables())


def convert(doc_name: str) -> None:
    import psutil
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    options = PdfPipelineOptions(do_ocr=False, do_table_structure=True)
    converter = DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=options)})

    started = time.perf_counter()
    document = converter.convert(PDF_DIR / f"{doc_name}.pdf").document
    converted = time.perf_counter() - started
    chunks_out = []
    split = chunker()
    for chunk in split.chunk(document):
        pages = sorted({p.page_no for item in chunk.meta.doc_items for p in item.prov})
        text = split.contextualize(chunk)
        chunks_out.append({
            "chunk_index": len(chunks_out),
            "pages": pages,
            "token_count": split.tokenizer.count_tokens(text),
            "embed_text": text,
        })
    total = time.perf_counter() - started

    page_count = document.num_pages()
    memory = psutil.Process().memory_info()
    peak_mb = getattr(memory, "peak_wset", memory.rss) / 2**20  # peak_wset is Windows-only
    stats = {
        "doc_name": doc_name,
        "pages": page_count,
        "chunks": len(chunks_out),
        "convert_seconds": round(converted, 1),
        "total_seconds": round(total, 1),
        "seconds_per_page": round(total / page_count, 2),
        "peak_memory_mb": round(peak_mb),
        "tables": len(document.tables),
    }
    OUTPUT_DIR.mkdir(exist_ok=True)
    (OUTPUT_DIR / f"{doc_name}.json").write_text(
        json.dumps({"stats": stats, "chunks": chunks_out}, ensure_ascii=False, indent=1) + "\n",
        encoding="utf-8",
    )
    print(json.dumps(stats))


if __name__ == "__main__":
    if sys.argv[1] == "pages":
        count_pages()
    else:
        convert(sys.argv[2])
