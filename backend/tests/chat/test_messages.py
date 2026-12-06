import uuid
from datetime import date

from app.assistant.outputs import Citation, GroundedAnswer
from app.chat.messages import citation_records
from app.retrieval.queries import SourcePassage

FIELDS = {"chunk_index": 0, "section": None, "page": 3, "content": "The monthly rent is $4,200."}


def record(passage: SourcePassage) -> dict:
    citation = Citation(number=1, chunk_id=str(passage.chunk_id), quote=passage.content)
    answer = GroundedAnswer(answer="Rent [1].", citations=[citation], cited_passages=[passage])
    [only] = citation_records(answer)
    return only["source"]


def test_an_upload_citation_names_its_title_and_page_and_no_filing():
    upload = SourcePassage(chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), kind="upload", title="Lease 2024",
                           ticker=None, fiscal_year=None, form=None, filing_date=None, source_url=None, **FIELDS)
    source = record(upload)
    assert source["company"] == "Lease 2024" and source["kind"] == "upload" and source["location"] == "p. 3"
    assert source["document_id"] == str(upload.document_id)
    assert source["ticker"] is None and source["source_url"] is None


def test_a_filing_citation_keeps_its_company_name():
    filing = SourcePassage(chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), ticker="AMZN", fiscal_year=2024, form="10-K",
                           filing_date=date(2025, 2, 7), source_url="https://www.sec.gov/x.htm", **FIELDS)
    source = record(filing)
    assert (source["company"], source["kind"], source["fiscal_year"]) == ("Amazon", "sec_10k", 2024)
