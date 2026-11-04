# /// script
# requires-python = ">=3.12"
# dependencies = ["docling"]
#
# [tool.uv]
# exclude-newer = "7 days"
# ///
from __future__ import annotations

import html
import json
import os
import re
import sys
from datetime import UTC, datetime
from pathlib import Path


# Run `uv run data/to_markdown.py` after `uv run data/download.py`.
# `uv run data/to_markdown.py --self-check` tests the cleanup without running Docling.
DATA_DIR = Path(__file__).resolve().parent
INPUT_DIR = DATA_DIR / "downloads"
OUTPUT_DIR = DATA_DIR / "markdown"

SEPARATOR_ROW = re.compile(r"\|(\s*:?-+:?\s*\|)+")
# Link text may itself hold brackets, e.g. "[[Reserved]](#i13...)".
ANCHOR_LINK = re.compile(r"\[((?:[^\[\]]|\[[^\]]*\])*)\]\(#[^)]*\)")
OPENING = re.compile(r"\$|\(|\(\s*\$|\$\s*\(")
CLOSING = re.compile(r"\)|%|\)\s*%|%\s*\)")
ZERO_DASH = re.compile(r"(\$?)\s*-\s*(%?)")
AMOUNT = re.compile(r"[$(—]*[\d,.]+\)?%?")
YEAR = re.compile(r"(19|20)\d\d")
DATE = re.compile(r".*,\s+(19|20)\d\d")
# "Item 1A. Risk Factors" alone on a line; prose ("Item 7 of Part II") and MSFT's running
# "Item 1" page headers have no period after the number, so they don't match.
ITEM_TITLE = re.compile(r"item\s+(\d{1,2}[a-c]?)\.\s+\S.{0,200}", re.IGNORECASE)
# Regulation S-K item titles. Used for every filing so sections are named the same across
# companies, and because Docling breaks MSFT's titles mid-word ("RIS K FACTORS").
SECTION_TITLES = {
    "1": "Business",
    "1A": "Risk Factors",
    "1B": "Unresolved Staff Comments",
    "1C": "Cybersecurity",
    "2": "Properties",
    "3": "Legal Proceedings",
    "4": "Mine Safety Disclosures",
    "5": "Market for Registrant's Common Equity, Related Stockholder Matters and Issuer"
    " Purchases of Equity Securities",
    "6": "[Reserved]",
    "7": "Management's Discussion and Analysis of Financial Condition and Results of Operations",
    "7A": "Quantitative and Qualitative Disclosures About Market Risk",
    "8": "Financial Statements and Supplementary Data",
    "9": "Changes in and Disagreements with Accountants on Accounting and Financial Disclosure",
    "9A": "Controls and Procedures",
    "9B": "Other Information",
    "9C": "Disclosure Regarding Foreign Jurisdictions that Prevent Inspections",
    "10": "Directors, Executive Officers and Corporate Governance",
    "11": "Executive Compensation",
    "12": "Security Ownership of Certain Beneficial Owners and Management and Related"
    " Stockholder Matters",
    "13": "Certain Relationships and Related Transactions, and Director Independence",
    "14": "Principal Accountant Fees and Services",
    "15": "Exhibits and Financial Statement Schedules",
    "16": "Form 10-K Summary",
}


def item_heading(text: str) -> str | None:
    match = ITEM_TITLE.fullmatch(text.strip())
    if not match:
        return None
    number = match.group(1).upper()
    title = SECTION_TITLES.get(number, text.strip().split(".", 1)[1].strip())
    return f"## Item {number}. {title}"


def mergeable(left: str, right: str) -> bool:
    # Docling repeats spanned cells and splits "$", ")" and "%" into cells of their own.
    # Real columns (e.g. two fiscal years) always differ in some row, usually the header.
    return (
        left == right
        or not left
        or not right
        or bool(OPENING.fullmatch(left))
        or bool(CLOSING.fullmatch(right))
    )


def tidy_cell(cell: str) -> str:
    cell = re.sub(r"\(\s+", "(", cell)
    cell = re.sub(r"\s+\)", ")", cell)
    cell = re.sub(r"\$\s+(?=[\d(])", "$", cell)
    # SEC filings use an em dash for zero/nil; Docling turns it into a hyphen that reads as a minus.
    return ZERO_DASH.sub(r"\1—\2", cell) if ZERO_DASH.fullmatch(cell) else cell


def is_header_row(first: list[str], second: list[str]) -> bool:
    values = second[1:]
    if any(AMOUNT.fullmatch(cell) and not YEAR.fullmatch(cell) for cell in values):
        return False
    # A date only counts under a blank label: AAPL's "| | September 25, 2021 |" is a header, but a
    # signature table's "| Sundar Pichai | CEO | February 1, 2022 |" is data.
    dated = not second[0] and any(DATE.fullmatch(cell) for cell in values)
    return not any(first[1:]) or dated or any(YEAR.fullmatch(cell) for cell in values)


def fold(top: str, below: str) -> str:
    return top if top == below else f"{top} {below}".strip()


def clean_table(lines: list[str]) -> list[str]:
    rows = [
        [html.unescape(cell.strip()).replace("|", "\\|") for cell in line.strip()[1:-1].split("|")]
        for line in lines
        if not SEPARATOR_ROW.fullmatch(line.strip())
    ]
    width = max(len(row) for row in rows)
    rows = [row + [""] * (width - len(row)) for row in rows]

    columns: list[list[str]] = []
    for column in (list(c) for c in zip(*rows) if any(c)):
        if columns and all(mergeable(l, r) for l, r in zip(columns[-1], column)):
            columns[-1] = [l if l == r else l + r for l, r in zip(columns[-1], column)]
        else:
            columns.append(column)

    rows = [[tidy_cell(cell) for cell in row] for row in zip(*columns)]
    rows = [row for row in rows if any(row)]
    if not rows:
        return []
    # Only the first row becomes the Markdown header, so a split header loses its labels once
    # chunked: MSFT's "(In millions)" sits alone above the real header, and "Year Ended December
    # 31," sits above a row of years. Fold the second row in, unless it is data (a table continued
    # from the previous page, or a debt table whose years are maturities).
    # shortcut: three-row headers (11 GOOGL/NVDA hedging tables) keep years in a data row; extend if those matter.
    if len(rows) > 1 and len(rows[0]) > 1 and is_header_row(rows[0], rows[1]):
        rows = [[fold(top, below) for top, below in zip(rows[0], rows[1])], *rows[2:]]
    # AMZN lays out each section title as a one-row "| Item 1A. | Risk Factors |" table;
    # its table of contents has a third page-number column and several rows, so it stays a table.
    if len(rows) == 1 and len(rows[0]) == 2 and (heading := item_heading(" ".join(rows[0]))):
        return [heading]
    table =["| " + " | ".join(row) + " |" for row in rows]
    table.insert(1, "|" + "---|" * len(rows[0]))
    return table


def clean_markdown(text: str) -> str:
    output: list[str] = []
    table: list[str] = []
    for line in ANCHOR_LINK.sub(r"\1", text).splitlines():
        if line.startswith("|"):
            table.append(line)
            continue
        if table:
            output += clean_table(table)
            table = []
        line = html.unescape(line)
        # Only promoted Item titles are headings; a stray leading "#" (an NVDA footnote) is text.
        output.append(item_heading(line) or (f"\\{line}" if line.startswith("#") else line))
    if table:
        output += clean_table(table)
    return "\n".join(output) + "\n"


def _self_check() -> None:
    raw = "\n".join([
        "See [Item 7](#i7) &amp; [SEC](https://sec.gov). Item 6. [[Reserved]](#i6)",
        "",
        "|          |          |      |      |   |      |      |",
        "|----------|----------|------|------|---|------|------|",
        "|          |          | 2021 | 2021 |   | 2020 | 2020 |",
        "| Revenue  | Revenue  | $    | 100  |   | $    | 90   |",
        "| Treasury | Treasury | ( 5  | )    |   | ( 5  | )    |",
        "| Growth   | Growth   | 4    | %    |   | -    | %    |",
        "| R&amp;D  | R&amp;D  | 3    | 3    |   | 2    | 2    |",
        "| A &#124; B | A &#124; B | 1 | 1 |   | 1    | 1    |",
        "|          |          |      |      |   |      |      |",
        "",
        "| | |",
        "|---|---|",
        "| | |",
        "",
        "Item 1A. Risk Factors",
        "ITEM 1A. RIS K FACTORS",
        "| Item 7. | Management's Discussion |",
        "",
        "| Item 1. | Business | 3 |",
        "| Item 2. | Properties | 18 |",
        "",
        "Item 1",
        "See Item 7 of Part II.",
        "# In accordance with Item 601(b)(32)(ii)",
        "",
        "| (In millions) |      |      |",
        "|---------------|------|------|",
        "| Year Ended    | 2025 | 2024 |",
        "| Revenue       | 10   | 9    |",
        "",
        "| Gross margin: |       |       |",
        "|---------------|-------|-------|",
        "| Products      | 35.3% | 31.5% |",
        "",
        "|        | Year Ended December 31, | Year Ended December 31, |",
        "|--------|-------------------------|-------------------------|",
        "|        | 2023                    | 2024                    |",
        "| Income | $14,877                 | $24,967                 |",
        "",
        "|        | Year Ended | Year Ended |          |",
        "|--------|------------|------------|----------|",
        "|        | 2023       | 2024       | % Change |",
        "| Income | 10         | 12         | 20%      |",
        "",
        "| (In millions) | (In millions) | (In millions) |",
        "|---------------|---------------|---------------|",
        "| June 30,      | 2021          | 2020          |",
        "| Revenue       | 10            | 9             |",
        "",
        "|            | Maturity | Rate  | 2024  |",
        "|------------|----------|-------|-------|",
        "| 2012 Notes | 2022     | 2.50% | 1,250 |",
        "",
        "|        | Years ended          | Years ended          |",
        "|--------|----------------------|----------------------|",
        "|        | September 25,   2021 | September 26,   2020 |",
        "| Income | 10                   | 9                    |",
        "",
        "| Signature | Title | Date             |",
        "|-----------|-------|------------------|",
        "| /s/ Pat   | CEO   | February 1, 2022 |",
    ])
    expected = "\n".join([
        "See Item 7 & [SEC](https://sec.gov). Item 6. [Reserved]",
        "",
        "|  | 2021 | 2020 |",
        "|---|---|---|",
        "| Revenue | $100 | $90 |",
        "| Treasury | (5) | (5) |",
        "| Growth | 4% | —% |",
        "| R&D | 3 | 2 |",
        "| A \\| B | 1 | 1 |",
        "",
        "",
        "## Item 1A. Risk Factors",
        "## Item 1A. Risk Factors",
        "## Item 7. Management's Discussion and Analysis of Financial Condition and Results of"
        " Operations",
        "",
        "| Item 1. | Business | 3 |",
        "|---|---|---|",
        "| Item 2. | Properties | 18 |",
        "",
        "Item 1",
        "See Item 7 of Part II.",
        "\\# In accordance with Item 601(b)(32)(ii)",
        "",
        "| (In millions) Year Ended | 2025 | 2024 |",
        "|---|---|---|",
        "| Revenue | 10 | 9 |",
        "",
        "| Gross margin: |  |  |",
        "|---|---|---|",
        "| Products | 35.3% | 31.5% |",
        "",
        "|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |",
        "|---|---|---|",
        "| Income | $14,877 | $24,967 |",
        "",
        "|  | Year Ended 2023 | Year Ended 2024 | % Change |",
        "|---|---|---|---|",
        "| Income | 10 | 12 | 20% |",
        "",
        "| (In millions) June 30, | (In millions) 2021 | (In millions) 2020 |",
        "|---|---|---|",
        "| Revenue | 10 | 9 |",
        "",
        "|  | Maturity | Rate | 2024 |",
        "|---|---|---|---|",
        "| 2012 Notes | 2022 | 2.50% | 1,250 |",
        "",
        "|  | Years ended September 25,   2021 | Years ended September 26,   2020 |",
        "|---|---|---|",
        "| Income | 10 | 9 |",
        "",
        "| Signature | Title | Date |",
        "|---|---|---|",
        "| /s/ Pat | CEO | February 1, 2022 |",
    ]) + "\n"
    assert clean_markdown(raw) == expected, clean_markdown(raw)
    print("self-check passed")


def convert_filings() -> tuple[dict, list[str]]:
    from docling.document_converter import DocumentConverter  # heavy; not needed for --self-check

    source = json.loads((INPUT_DIR / "manifest.json").read_text(encoding="utf-8"))
    manifest = {k: v for k, v in source.items() if k not in ("filings", "downloaded_count")}
    manifest.update(
        generated_at_utc=datetime.now(UTC).isoformat(), converted_count=0, filings=[]
    )
    failures = []
    converter = DocumentConverter()

    for filing in source["filings"]:
        # Same relative path as the download, in the manifest's own separator style.
        md_path = os.path.splitext(filing["local_path"])[0] + ".md"
        print(f"Converting {filing['local_path']}", flush=True)
        try:
            result = converter.convert(INPUT_DIR / filing["local_path"])
        except Exception as error:  # one bad filing shouldn't lose the rest of the batch
            failures.append(f"{filing['local_path']}: {error}")
            continue

        output_path = OUTPUT_DIR / md_path
        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(clean_markdown(result.document.export_to_markdown()), encoding="utf-8")
        manifest["filings"].append({**filing, "local_path": md_path})
        manifest["converted_count"] += 1

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    manifest_path = OUTPUT_DIR / "manifest.json"
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    return manifest, failures


if __name__ == "__main__":
    if "--self-check" in sys.argv:
        _self_check()
        sys.exit(0)
    manifest, failures = convert_filings()
    print(f"Converted {manifest['converted_count']} filing(s) into {OUTPUT_DIR}")
    print(f"Manifest: {OUTPUT_DIR / 'manifest.json'}")
    for failure in failures:
        print(f"FAILED {failure}", file=sys.stderr)
    sys.exit(1 if failures else 0)
