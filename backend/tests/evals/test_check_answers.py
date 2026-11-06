import uuid
from datetime import date

from pydantic_ai.messages import ModelRequest, ToolReturnPart

from app.assistant.outputs import GroundedAnswer
from app.retrieval.queries import SourcePassage
from evals.check_answers import (
    numbers_not_in_sources,
    retry_reasons,
    uncited_number_sentences,
)


def result_with(answer: str, content: str) -> GroundedAnswer:
    passage = SourcePassage(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        chunk_index=1,
        ticker="AMZN",
        fiscal_year=2024,
        form="10-K",
        filing_date=date(2025, 2, 7),
        section=None,
        page=27,
        source_url="https://www.sec.gov/x.htm",
        content=content,
    )
    return GroundedAnswer(answer=answer, citations=[], cited_passages=[passage])


def test_retry_reasons_keep_only_rejections():
    parts = [
        ToolReturnPart("final_result", "Quote not found.", tool_call_id="a", outcome="retried"),
        ToolReturnPart("search_filings", "passages", tool_call_id="b"),
    ]
    assert retry_reasons([ModelRequest(parts=parts)]) == ["Quote not found."]


def test_numbers_match_regardless_of_commas_and_markers():
    result = result_with("Income was $24,967 million in 2024 [1].", "| 24967 | 2024 |")
    assert numbers_not_in_sources(result) == []


def test_number_missing_from_sources_is_reported():
    result = result_with("Income was $24,968 million [7].", "| $24,967 |")
    assert numbers_not_in_sources(result) == ["24968"]


def test_sentences_with_figures_and_no_marker_are_reported():
    text = "Sales were $10 million [1]. Margins rose to 30%. Growth was steady."
    assert uncited_number_sentences(text) == ["Margins rose to 30%."]


def test_marker_after_the_full_stop_counts_for_its_sentence():
    text = "Sales were $10 million. [1][2] Margins rose to 30%."
    assert uncited_number_sentences(text) == ["Margins rose to 30%."]


def test_years_and_filing_names_are_not_figures():
    assert uncited_number_sentences("The 2024 10-K, page 27, covers this.") == []
