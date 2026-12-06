"""Find and download one company's 10-K from SEC EDGAR."""

from dataclasses import dataclass
from datetime import date
from pathlib import Path
from typing import Any

import httpx

TICKERS_URL = "https://www.sec.gov/files/company_tickers.json"
SUBMISSIONS_URL = "https://data.sec.gov/submissions/{name}"
ARCHIVE_URL = "https://www.sec.gov/Archives/edgar/data/{cik}/{folder}/{document}"
# The largest of the original 25 is 10 MB (MSFT FY2023); Docling's memory grows with the page.
MAX_FILING_BYTES = 15_000_000
FORM = "10-K"


class FilingError(Exception):
    """A failure whose message is safe to show the user."""


@dataclass(frozen=True)
class Filing:
    ticker: str
    cik: str
    company: str
    accession_number: str
    primary_document: str
    filing_date: date
    report_date: date | None

    @property
    def fiscal_year(self) -> int:
        # Named after the year it ends in (NVDA's FY2025 ends 2025-01-26), as for the original 25.
        return (self.report_date or self.filing_date).year

    @property
    def source_url(self) -> str:
        folder = self.accession_number.replace("-", "")
        return ARCHIVE_URL.format(cik=int(self.cik), folder=folder, document=self.primary_document)


async def get_json(client: httpx.AsyncClient, url: str) -> Any:
    try:
        response = await client.get(url)
        response.raise_for_status()
        return response.json()
    except (httpx.HTTPError, ValueError) as error:
        raise FilingError("Couldn't reach SEC EDGAR. Try again later.") from error


async def find_cik(client: httpx.AsyncClient, ticker: str) -> str:
    # EDGAR writes class shares with a dash (BRK-B); people write BRK.B.
    wanted = ticker.replace(".", "-")
    companies = await get_json(client, TICKERS_URL)
    for company in companies.values():
        if company.get("ticker") == wanted:
            return f"{int(company['cik_str']):010d}"
    raise FilingError(f"SEC EDGAR has no company with the ticker {ticker}.")


def ten_k_in(listing: dict[str, Any], fiscal_year: int) -> dict[str, str] | None:
    """The 10-K for fiscal_year in one page of EDGAR's filing index (column arrays)."""
    columns = ("form", "accessionNumber", "primaryDocument", "filingDate", "reportDate")
    for form, accession, document, filed, reported in zip(*(listing[c] for c in columns), strict=True):
        if form == FORM and int((reported or filed)[:4]) == fiscal_year:
            return {"accession": accession, "document": document, "filed": filed, "reported": reported}
    return None


async def find_10k(client: httpx.AsyncClient, ticker: str, fiscal_year: int) -> Filing:
    cik = await find_cik(client, ticker)
    submission = await get_json(client, SUBMISSIONS_URL.format(name=f"CIK{cik}.json"))
    try:
        found = ten_k_in(submission["filings"]["recent"], fiscal_year)
        # Older filings sit in extra pages, newest first.
        for page in submission["filings"].get("files", []):
            if found:
                break
            found = ten_k_in(await get_json(client, SUBMISSIONS_URL.format(name=page["name"])), fiscal_year)
        if not found:
            raise FilingError(f"SEC EDGAR has no 10-K from {ticker} for fiscal {fiscal_year}.")
        filing = Filing(
            ticker=ticker,
            cik=cik,
            company=str(submission["name"]),
            accession_number=found["accession"],
            primary_document=found["document"],
            filing_date=date.fromisoformat(found["filed"]),
            report_date=date.fromisoformat(found["reported"]) if found["reported"] else None,
        )
    except (KeyError, TypeError, ValueError) as error:
        raise FilingError("SEC EDGAR sent a filing index this app can't read.") from error
    if not filing.primary_document.lower().endswith((".htm", ".html")):
        raise FilingError(f"That 10-K isn't a web page ({filing.primary_document}), so it can't be added.")
    return filing


async def download(client: httpx.AsyncClient, url: str, path: Path) -> None:
    """Stream to disk, stopping past MAX_FILING_BYTES, so a huge filing never sits in memory."""
    try:
        async with client.stream("GET", url) as response:
            response.raise_for_status()
            size = 0
            with path.open("wb") as out:
                async for part in response.aiter_bytes():
                    size += len(part)
                    if size > MAX_FILING_BYTES:
                        raise FilingError(
                            f"That filing is over {MAX_FILING_BYTES // 1_000_000} MB, too large to add."
                        )
                    out.write(part)
    except httpx.HTTPError as error:
        raise FilingError("Couldn't download the filing from SEC EDGAR. Try again later.") from error
