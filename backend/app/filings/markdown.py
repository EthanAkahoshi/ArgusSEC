"""Docling Markdown cleanup for 10-K filings. Pure text work; data/to_markdown.py uses it too."""

import html
import re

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
