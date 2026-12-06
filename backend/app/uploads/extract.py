"""Per-page text and chunk rows from one uploaded PDF.

Runs as its own process (python -m app.uploads.extract in.pdf out.txt out.jsonl): pdfium is native
code reading an untrusted file, so a crash or a runaway parse can't take the API down, and the
memory goes back when the process exits. It reads no settings and touches no network.

A PDF it refuses exits with one of the REFUSALS codes; the API shows that code's message.
"""

import json
import re
import sys
from collections.abc import Callable
from pathlib import Path

MAX_PAGES = 300
# On average fewer characters than this per page means pictures of text: a scan with no text layer.
MIN_CHARS_PER_PAGE = 50
# Same as 10-K chunks (app/filings/chunking.py): small enough to cite precisely.
MAX_TOKENS = 512
ENCODING = "cl100k_base"
# Control characters pdfium leaves in (soft hyphens as \x02, \x00, form feeds); tab and newline stay.
CONTROL = re.compile(r"[\x00-\x08\x0b-\x1f\x7f￾￿]")

ENCRYPTED, TOO_LONG, SCANNED, UNREADABLE = 3, 4, 5, 6
REFUSALS = {
    ENCRYPTED: "This PDF is encrypted or password-protected. Save an unprotected copy and upload that.",
    TOO_LONG: f"This PDF has more than {MAX_PAGES} pages.",
    SCANNED: "This PDF looks scanned: it has almost no text to read, and OCR isn't supported.",
    UNREADABLE: "This file couldn't be read as a PDF.",
}


def clean(text: str) -> str:
    lines = CONTROL.sub("", text.replace("\r\n", "\n").replace("\r", "\n")).split("\n")
    return "\n".join(line.rstrip() for line in lines).strip()


def refusal(page_count: int, encrypted: bool, pages: list[str] | None = None) -> int | None:
    if encrypted:
        return ENCRYPTED
    if page_count > MAX_PAGES:
        return TOO_LONG
    if pages is not None and sum(len(page) for page in pages) < MIN_CHARS_PER_PAGE * max(page_count, 1):
        return SCANNED
    return None


def split_long(line: str, count: Callable[[str], int]) -> list[str]:
    """A line over MAX_TOKENS on its own, cut between words."""
    pieces, current = [], ""
    for word in line.split(" "):
        joined = f"{current} {word}" if current else word
        if current and count(joined) > MAX_TOKENS:
            pieces.append(current)
            joined = word
        current = joined
    return [*pieces, current] if current else pieces


def page_chunks(text: str, count: Callable[[str], int]) -> list[str]:
    """One page's text in pieces of at most about MAX_TOKENS, cut at line breaks. Never spans pages."""
    chunks, current = [], ""
    for line in text.split("\n"):
        for piece in split_long(line, count) if count(line) > MAX_TOKENS else [line]:
            joined = f"{current}\n{piece}" if current else piece
            if current and count(joined) > MAX_TOKENS:
                chunks.append(current)
                joined = piece
            current = joined
    chunks.append(current)
    return [chunk.strip() for chunk in chunks if chunk.strip()]


def chunk_rows(pages: list[str], count: Callable[[str], int]) -> list[dict]:
    rows = []
    for number, text in enumerate(pages, start=1):
        for content in page_chunks(text, count):
            rows.append({"chunk_index": len(rows), "page": number, "content": content, "token_count": count(content)})
    return rows


def read_pages(pdf_path: Path) -> list[str]:
    """Each page's text, or SystemExit with a REFUSALS code."""
    import pypdfium2 as pdfium
    import pypdfium2.raw as pdfium_c

    try:
        pdf = pdfium.PdfDocument(pdf_path)
    except pdfium.PdfiumError as error:
        raise SystemExit(ENCRYPTED if error.err_code == pdfium_c.FPDF_ERR_PASSWORD else UNREADABLE) from error
    # -1 means no security handler; anything else is encrypted, even if it opened without a password.
    encrypted = pdfium_c.FPDF_GetSecurityHandlerRevision(pdf.raw) != -1
    if code := refusal(len(pdf), encrypted):
        raise SystemExit(code)
    pages = [clean(pdf[index].get_textpage().get_text_range()) for index in range(len(pdf))]
    if code := refusal(len(pdf), encrypted, pages):
        raise SystemExit(code)
    return pages


def main(pdf_path: Path, text_path: Path, chunks_path: Path) -> None:
    import tiktoken

    pages = read_pages(pdf_path)
    encoding = tiktoken.get_encoding(ENCODING)

    def count(text: str) -> int:
        return len(encoding.encode(text, disallowed_special=()))

    # Form feeds keep the page breaks, so the page count can be read back from the text.
    text_path.write_text("\f".join(pages), encoding="utf-8")
    with chunks_path.open("w", encoding="utf-8") as out:
        for row in chunk_rows(pages, count):
            out.write(json.dumps(row, ensure_ascii=False) + "\n")


if __name__ == "__main__":
    pdf, text, chunks = sys.argv[1:]
    main(Path(pdf), Path(text), Path(chunks))
