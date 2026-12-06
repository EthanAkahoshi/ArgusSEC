import json

import pypdfium2.raw as pdfium_c
import pytest

from app.uploads import extract
from app.uploads.extract import (
    ENCRYPTED,
    MAX_PAGES,
    MAX_TOKENS,
    SCANNED,
    TOO_LONG,
    UNREADABLE,
)
from tests.uploads.pdfs import pdf_bytes

LINE = "The lessee pays rent of $4,200 on the first day of every month, by bank transfer."


def words(text: str) -> int:
    return len(text.split())


def test_clean_keeps_lines_and_drops_control_characters():
    assert extract.clean("  Rent\x02al\r\nterms \x00\r\n\r\n\x0cnext ") == "Rental\nterms\n\nnext"


@pytest.mark.parametrize(
    ("page_count", "encrypted", "pages", "expected"),
    [
        (2, False, [LINE, LINE], None),
        (2, True, None, ENCRYPTED),
        (MAX_PAGES + 1, False, None, TOO_LONG),
        (MAX_PAGES, False, None, None),
        (3, False, ["", "Scanned by an app", ""], SCANNED),
    ],
)
def test_refusals(page_count, encrypted, pages, expected):
    assert extract.refusal(page_count, encrypted, pages) == expected


def test_a_long_page_is_split_at_line_breaks_into_chunks_under_the_limit():
    page = "\n".join([LINE] * 100)
    chunks = extract.page_chunks(page, words)
    assert len(chunks) > 1 and all(words(chunk) <= MAX_TOKENS for chunk in chunks)
    # Nothing is lost or reworded, so quotes still match the page.
    assert "\n".join(chunks) == page


def test_a_line_longer_than_the_limit_is_cut_between_words():
    line = " ".join(["word"] * (MAX_TOKENS * 2 + 10))
    chunks = extract.page_chunks(line, words)
    assert [words(chunk) for chunk in chunks] == [MAX_TOKENS, MAX_TOKENS, 10]


def test_chunks_never_cross_pages_and_carry_their_page_number():
    rows = extract.chunk_rows(["Page one text.", "", "Page three text."], words)
    assert [(row["chunk_index"], row["page"], row["content"]) for row in rows] == [
        (0, 1, "Page one text."),
        (1, 3, "Page three text."),
    ]


def test_a_real_pdf_becomes_page_text_and_chunk_rows(tmp_path):
    pdf, text, chunks = tmp_path / "in.pdf", tmp_path / "pages.txt", tmp_path / "chunks.jsonl"
    pdf.write_bytes(pdf_bytes([f"{LINE}\nSecond line (with brackets).", f"Page two. {LINE}"]))
    extract.main(pdf, text, chunks)
    assert text.read_text(encoding="utf-8") == f"{LINE}\nSecond line (with brackets).\fPage two. {LINE}"
    rows = [json.loads(line) for line in chunks.read_text(encoding="utf-8").splitlines()]
    assert [(row["page"], row["content"]) for row in rows] == [
        (1, f"{LINE}\nSecond line (with brackets)."),
        (2, f"Page two. {LINE}"),
    ]
    assert all(row["token_count"] > 0 for row in rows)


@pytest.mark.parametrize(
    ("pages", "code"),
    [
        ([""] * 3, SCANNED),
        ([LINE] * (MAX_PAGES + 1), TOO_LONG),
    ],
)
def test_pdfs_that_cannot_be_used_exit_with_their_refusal(tmp_path, pages, code):
    pdf = tmp_path / "in.pdf"
    pdf.write_bytes(pdf_bytes(pages))
    with pytest.raises(SystemExit) as exit_:
        extract.read_pages(pdf)
    assert exit_.value.code == code


def test_a_file_pdfium_cannot_open_is_unreadable(tmp_path):
    pdf = tmp_path / "in.pdf"
    pdf.write_bytes(b"%PDF-1.4\nnot really a pdf")
    with pytest.raises(SystemExit) as exit_:
        extract.read_pages(pdf)
    assert exit_.value.code == UNREADABLE


def test_an_encrypted_pdf_is_refused_even_without_a_password(tmp_path, monkeypatch):
    # Building a really encrypted PDF needs a crypto library; pdfium's own check is what's trusted.
    monkeypatch.setattr(pdfium_c, "FPDF_GetSecurityHandlerRevision", lambda pdf: 3)
    pdf = tmp_path / "in.pdf"
    pdf.write_bytes(pdf_bytes([LINE]))
    with pytest.raises(SystemExit) as exit_:
        extract.read_pages(pdf)
    assert exit_.value.code == ENCRYPTED
