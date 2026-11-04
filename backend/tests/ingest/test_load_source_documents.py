from datetime import date

from ingest.load_source_documents import filing_row


def test_filing_row_maps_manifest_entry(tmp_path):
    (tmp_path / "2025").mkdir()
    (tmp_path / "2025" / "nvda.md").write_text("# NVIDIA 10-K — FY2025", encoding="utf-8")
    filing = {
        "ticker": "NVDA",
        "cik": "0001045810",
        "form": "10-K",
        "filing_date": "2025-02-26",
        "report_date": "2025-01-26",
        "accession_number": "0001045810-25-000023",
        "source_url": "https://www.sec.gov/x.htm",
        "local_path": "2025\\nvda.md",
    }

    row = filing_row(filing, tmp_path)

    assert row["fiscal_year"] == 2025
    assert row["filing_date"] == date(2025, 2, 26)
    assert row["report_date"] == date(2025, 1, 26)
    assert row["markdown"] == "# NVIDIA 10-K — FY2025"
    assert row["accession_number"] == "0001045810-25-000023"
