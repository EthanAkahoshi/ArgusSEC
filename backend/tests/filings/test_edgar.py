import asyncio
from datetime import date

import httpx
import pytest

from app.filings import edgar

TICKERS = {"0": {"cik_str": 1318605, "ticker": "TSLA", "title": "Tesla, Inc."}, "1": {"cik_str": 1067983, "ticker": "BRK-B", "title": "Berkshire"}}


def listing(*filings: tuple[str, str, str, str, str]) -> dict:
    columns = ("form", "accessionNumber", "primaryDocument", "filingDate", "reportDate")
    return {column: [filing[i] for filing in filings] for i, column in enumerate(columns)}


RECENT = listing(
    ("10-Q", "0001-24-000002", "tsla-20240930.htm", "2024-10-23", "2024-09-30"),
    ("10-K", "0001-24-000001", "tsla-20231231.htm", "2024-01-29", "2023-12-31"),
    ("10-K/A", "0001-24-000003", "tsla-20231231a.htm", "2024-04-29", "2023-12-31"),
)
OLDER = listing(("10-K", "0001-20-000001", "tsla-10k_20191231.htm", "2020-02-13", "2019-12-31"))


def client(routes: dict[str, object], seen: list | None = None) -> httpx.AsyncClient:
    def handle(request: httpx.Request) -> httpx.Response:
        if seen is not None:
            seen.append(request)
        body = routes.get(str(request.url))
        if body is None:
            return httpx.Response(404)
        return httpx.Response(200, content=body) if isinstance(body, bytes) else httpx.Response(200, json=body)

    return httpx.AsyncClient(transport=httpx.MockTransport(handle), headers={"User-Agent": "Test t@example.com"})


SUBMISSION = {"name": "Tesla, Inc.", "filings": {"recent": RECENT, "files": [{"name": "CIK0001318605-submissions-001.json"}]}}
ROUTES = {
    edgar.TICKERS_URL: TICKERS,
    "https://data.sec.gov/submissions/CIK0001318605.json": SUBMISSION,
    "https://data.sec.gov/submissions/CIK0001318605-submissions-001.json": OLDER,
}


def find(ticker: str, year: int, routes=ROUTES, seen=None) -> edgar.Filing:
    return asyncio.run(edgar.find_10k(client(routes, seen), ticker, year))


def test_finds_the_10k_for_the_fiscal_year_ending_in_it():
    filing = find("TSLA", 2023)
    assert filing == edgar.Filing(
        ticker="TSLA",
        cik="0001318605",
        company="Tesla, Inc.",
        accession_number="0001-24-000001",
        primary_document="tsla-20231231.htm",
        filing_date=date(2024, 1, 29),
        report_date=date(2023, 12, 31),
    )
    assert filing.fiscal_year == 2023
    assert filing.source_url == "https://www.sec.gov/Archives/edgar/data/1318605/000124000001/tsla-20231231.htm"


def test_older_years_come_from_the_extra_index_pages():
    assert find("TSLA", 2019).accession_number == "0001-20-000001"


def test_the_extra_pages_are_not_fetched_when_recent_has_it():
    seen = []
    find("TSLA", 2023, seen=seen)
    assert not any("submissions-001" in str(request.url) for request in seen)


def test_every_request_carries_the_contact_user_agent():
    seen = []
    find("TSLA", 2023, seen=seen)
    assert {request.headers["user-agent"] for request in seen} == {"Test t@example.com"}


def test_class_shares_are_looked_up_with_a_dash():
    routes = {**ROUTES, "https://data.sec.gov/submissions/CIK0001067983.json": {"name": "Berkshire", "filings": {"recent": OLDER}}}
    assert find("BRK.B", 2019, routes).cik == "0001067983"


@pytest.mark.parametrize(
    ("ticker", "year", "message"),
    [
        ("ZZZZ", 2023, "no company with the ticker ZZZZ"),
        ("TSLA", 2015, "no 10-K from TSLA for fiscal 2015"),
    ],
)
def test_missing_company_or_year_is_a_user_safe_error(ticker, year, message):
    with pytest.raises(edgar.FilingError, match=message):
        find(ticker, year)


def test_amendments_and_other_forms_are_never_chosen():
    amendment = ("10-K/A", "0001-24-000003", "tsla-20231231a.htm", "2024-04-29", "2023-12-31")
    routes = {**ROUTES, "https://data.sec.gov/submissions/CIK0001318605.json": {"name": "T", "filings": {"recent": listing(amendment)}}}
    with pytest.raises(edgar.FilingError, match="no 10-K"):
        find("TSLA", 2023, routes)


def test_a_plain_text_10k_is_refused():
    old = listing(("10-K", "0001-02-000001", "0001-02-000001.txt", "2002-03-01", "2001-12-31"))
    routes = {**ROUTES, "https://data.sec.gov/submissions/CIK0001318605.json": {"name": "T", "filings": {"recent": old}}}
    with pytest.raises(edgar.FilingError, match="isn't a web page"):
        find("TSLA", 2001, routes)


def test_an_unreadable_index_is_a_user_safe_error():
    routes = {**ROUTES, "https://data.sec.gov/submissions/CIK0001318605.json": {"filings": {}}}
    with pytest.raises(edgar.FilingError, match="can't read"):
        find("TSLA", 2023, routes)


def test_edgar_being_down_is_a_user_safe_error():
    with pytest.raises(edgar.FilingError, match="Couldn't reach SEC EDGAR"):
        find("TSLA", 2023, routes={})


def test_download_writes_the_page(tmp_path):
    url = "https://www.sec.gov/x.htm"
    path = tmp_path / "page.htm"
    asyncio.run(edgar.download(client({url: b"<html>10-K</html>"}), url, path))
    assert path.read_bytes() == b"<html>10-K</html>"


def test_download_stops_past_the_size_limit(tmp_path, monkeypatch):
    monkeypatch.setattr(edgar, "MAX_FILING_BYTES", 10)
    url = "https://www.sec.gov/x.htm"
    with pytest.raises(edgar.FilingError, match="too large"):
        asyncio.run(edgar.download(client({url: b"x" * 11}), url, tmp_path / "page.htm"))
