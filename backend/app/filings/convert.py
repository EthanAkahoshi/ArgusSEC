"""Convert one 10-K page to cleaned Markdown and chunk rows, the same way data/ built the corpus.

Runs as its own process (python -m app.filings.convert page.htm out.md out.jsonl accession):
Docling holds the whole parsed page in memory, and a child process hands all of it back when it
exits, so the API stays small on a 1 GB server. It reads no settings and touches no network.
"""

import json
import sys
from pathlib import Path

from app.filings.chunking import Chunker, parse
from app.filings.markdown import clean_markdown


def to_markdown(html_path: Path) -> str:
    return clean_markdown(parse(html_path, html=True).export_to_markdown())


def main(html_path: Path, markdown_path: Path, chunks_path: Path, accession_number: str) -> None:
    markdown_path.write_text(to_markdown(html_path), encoding="utf-8")
    rows = Chunker().rows(markdown_path, accession_number)
    if not rows:
        raise SystemExit("no text found in the filing")
    with chunks_path.open("w", encoding="utf-8") as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    html, markdown, chunks, accession = sys.argv[1:]
    main(Path(html), Path(markdown), Path(chunks), accession)
