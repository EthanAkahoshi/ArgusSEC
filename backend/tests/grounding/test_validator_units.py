import uuid
from datetime import date

import pytest

from app.assistant.outputs import Citation, DraftAnswer
from app.grounding.validator import GroundingError, validate
from app.retrieval.queries import SourcePassage

INTEREST = "| Interest expense, net of amounts capitalized | 137,132 | 201,477 | 594,954 | 799,593 |"
INTEREST_ANSWER = "FY2022 interest expense was $594.954 million [1]."
REVENUE = "| Net sales | 30,100 | 33,088 |"
REVENUE_ANSWER = "Net sales were $33.1 billion [1]."


def passage(content: str) -> SourcePassage:
    return SourcePassage(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        chunk_index=1,
        ticker="MGM",
        fiscal_year=2022,
        form="8-K",
        filing_date=date(2023, 2, 8),
        section="Item 2.02",
        page=11,
        source_url="https://www.sec.gov/x.htm",
        content=content,
    )


def draft_citing(source: SourcePassage, quote: str, answer: str) -> DraftAnswer:
    citation = Citation(number=1, chunk_id=str(source.chunk_id), quote=quote)
    return DraftAnswer(answer=answer, citations=[citation])


def quoting(answer: str, content: str) -> tuple[DraftAnswer, dict]:
    source = passage(content)
    return draft_citing(source, content, answer), {source.chunk_id: source}


def problems(draft: DraftAnswer, ledger: dict) -> str:
    with pytest.raises(GroundingError) as error:
        validate(draft, ledger, 1)
    return str(error.value)


@pytest.mark.parametrize("header", ["(In thousands)", "(In thousands, except per share data)", "$ in thousands"])
def test_amount_restated_from_a_thousands_table_is_backed(header):
    validate(*quoting(INTEREST_ANSWER, f"{header}\n{INTEREST}"), 1)


@pytest.mark.parametrize("header", ["(In millions)", ""])
def test_thousands_scale_needs_the_passage_to_declare_it(header):
    assert "594.954 million" in problems(*quoting(INTEREST_ANSWER, f"{header}\n{INTEREST}"))


@pytest.mark.parametrize(
    "header", ["", "(In millions)", "(In millions, except number of shares, which are reflected in thousands)"]
)
def test_millions_tables_still_back_amounts(header):
    validate(*quoting(REVENUE_ANSWER, f"{header}\n{REVENUE}"), 1)
