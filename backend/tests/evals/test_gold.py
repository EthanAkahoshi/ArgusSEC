import uuid
from collections import Counter
from datetime import date

import pytest
from pydantic_ai.messages import ModelResponse, ToolCallPart

from app.assistant.outputs import Citation, GroundedAnswer
from app.retrieval.queries import SourcePassage
from evals.eval_answers import (
    percentile,
    result_record,
    searches_in,
    sentence_with,
    summary,
)
from evals.eval_retrieval import scores
from evals.gold import (
    Evidence,
    GoldQuestion,
    answer_matches,
    contains,
    evidence_rank,
    figure_forms,
    load_gold,
    on_target,
    refused,
)


def passage(content: str, ticker: str = "AMZN") -> SourcePassage:
    return SourcePassage(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        chunk_index=1,
        ticker=ticker,
        fiscal_year=2024,
        form="10-K",
        filing_date=date(2025, 2, 7),
        section=None,
        page=66,
        source_url="https://www.sec.gov/x.htm",
        content=content,
    )


def question(**fields) -> GoldQuestion:
    defaults = {"id": "q", "split": "dev", "kind": "figure", "question": "?"}
    return GoldQuestion(**(defaults | fields))


def test_gold_file_is_well_formed():
    questions = load_gold()
    assert len(questions) == 155
    assert len({q.id for q in questions}) == 155
    assert Counter(q.kind for q in questions) == {"figure": 67, "narrative": 40, "compare": 24, "refusal": 24}
    for q in questions:
        assert q.should_refuse == (q.kind == "refusal")
        assert q.should_refuse or (q.evidence and (q.figures or q.terms))


def test_splits_cover_every_kind():
    for split in ("dev", "test", "test2"):
        assert {q.kind for q in load_gold(split)} == {"figure", "narrative", "compare", "refusal"}


@pytest.mark.parametrize(
    ("text", "phrase", "expected"),
    [
        ("| Operating income | $22,841 | $24,631 | $39,834 |", "39,834", True),
        ("| Operating income | $22,841 | $24,631 |", "24,631", True),
        ("| Total | 139,834 |", "39,834", False),
        ("| Total | 39,834,000 |", "39,834", False),
        ("a charge of $ 10.2 billion, net", "$10.2 billion", True),
        ("Research &amp; Development", "research & development", True),
        ("revenue was 39,834.", "39,834", True),
    ],
)
def test_contains(text, phrase, expected):
    assert contains(text, phrase) is expected


def test_evidence_rank_needs_the_right_company():
    evidence = Evidence(ticker="AMZN", fiscal_years=[2024], any_of=["39,834"])
    wrong_company = passage("| x | 39,834 |", ticker="GOOGL")
    right = passage("| x | 39,834 |")
    assert evidence_rank(evidence, [wrong_company, right]) == 2
    assert evidence_rank(evidence, [wrong_company]) is None


@pytest.mark.parametrize("text", ["$39,834 million", "39.8 billion", "$39.83 billion", "$39.834 billion"])
def test_a_millions_figure_can_appear_as_billions(text):
    assert answer_matches(question(figures=["39,834"], unit="millions"), f"AWS made {text} [1].")


def test_wrong_figure_fails():
    assert not answer_matches(question(figures=["39,834"], unit="millions"), "AWS made $24.6 billion [1].")


def test_citation_markers_are_not_read_as_figures():
    assert not answer_matches(question(figures=["13"]), "One customer was large [13].")


def test_compare_needs_every_figure():
    gold = question(figures=["44,477", "52,535"], unit="millions")
    assert answer_matches(gold, "$44.5 billion versus $52.5 billion [1][2].")
    assert not answer_matches(gold, "$44.5 billion [1].")


@pytest.mark.parametrize("text", ["$95.0 billion", "$94,949 million"])
def test_any_alternative_meets_a_figure(text):
    assert answer_matches(question(figures=[["95.0", "94,949"]]), f"Apple spent {text} [1].")


@pytest.mark.parametrize("text", ["$94.9 billion", "$77,550 million"])
def test_no_alternative_fails(text):
    assert not answer_matches(question(figures=[["95.0", "94,949"]]), f"Apple spent {text} [1].")


def test_plain_and_alternative_figures_are_all_required():
    gold = question(figures=["499", ["95.0", "94,949"]])
    assert answer_matches(gold, "It bought 499 million shares for $95.0 billion [1].")
    assert not answer_matches(gold, "It bought shares for $95.0 billion [1].")


def test_terms_are_required_and_case_insensitive():
    gold = question(terms=["Regulatory"])
    assert answer_matches(gold, "It ended over regulatory challenges [1].")
    assert not answer_matches(gold, "It ended [1].")


def test_figure_forms_exact_has_no_rounding():
    assert figure_forms("137.4", "exact") == {"137.4"}


def grounded(answer: str, insufficient: bool = False) -> GroundedAnswer:
    source = passage("| Operating income | $39,834 |")
    citation = Citation(number=1, chunk_id=str(source.chunk_id), quote="| Operating income | $39,834 |")
    return GroundedAnswer(
        answer=answer, citations=[citation], insufficient_evidence=insufficient, cited_passages=[source]
    )


def test_refused_means_flagged_or_uncited():
    assert refused(grounded("Not covered.", insufficient=True))
    assert refused(GroundedAnswer(answer="Not covered.", citations=[], cited_passages=[]))
    assert not refused(grounded("It was $39,834 million [1]."))


def test_on_target_rejects_a_passage_without_the_evidence():
    gold = question(evidence=[Evidence(ticker="AMZN", fiscal_years=[2024], any_of=["39,834"])])
    assert on_target(gold, passage("| x | 39,834 |"))
    assert not on_target(gold, passage("| x | 24,631 |"))


def test_result_record_scores_a_grounded_answer():
    gold = question(
        figures=["39,834"], unit="millions", evidence=[Evidence(ticker="AMZN", fiscal_years=[2024], any_of=["39,834"])]
    )
    record = result_record(gold, 1, grounded("AWS made $39.8 billion [1]."))
    assert record["correct"] is True
    assert record["refused"] is False
    assert record["citations"][0]["on_target"] is True
    assert record["citations"][0]["sentence"] == "AWS made $39.8 billion [1]."


def test_right_figure_in_a_refusal_is_not_correct():
    gold = question(figures=["39,834"], unit="millions")
    assert result_record(gold, 1, grounded("It may be $39,834 million [1].", insufficient=True))["correct"] is False


def test_refusal_question_is_correct_only_when_refused():
    gold = question(kind="refusal", should_refuse=True)
    assert result_record(gold, 1, grounded("Not covered.", insufficient=True))["correct"] is True
    assert result_record(gold, 1, grounded("It was $39,834 million [1]."))["correct"] is False


def test_sentence_with_finds_the_marked_sentence():
    assert sentence_with("First point [1]. Second point [2].", 2) == "Second point [2]."
    assert sentence_with("First point. [1] Second point. [2]", 2) == "Second point [2]."


def test_percentile_uses_a_value_from_the_data():
    assert percentile([1, 2, 3, 4], 0.5) == 3
    assert percentile([1, 2, 3, 4], 0.95) == 4


def test_scores():
    assert scores([1, 2, None, None]) == (0.5, 0.375)


def test_summary_counts_failures_and_unanswered_as_misses():
    base = {"seconds": 1.0, "input_tokens": 10, "output_tokens": 5, "uncited_figures": 0, "citations": []}
    records = [
        base | {"question_id": "a", "kind": "figure", "status": "answered", "refused": False, "correct": True},
        base | {"question_id": "b", "kind": "figure", "status": "grounding", "refused": False, "correct": False},
    ]
    text = "\n".join(summary(records, []))
    assert "Completed:             1/2 (50%)" in text
    assert "{'grounding': 1}" in text
    assert "Questions with a miss: b" in text


def test_right_source_counts_an_answer_with_one_on_target_citation():
    base = {"seconds": 1.0, "input_tokens": 1, "output_tokens": 1, "uncited_figures": 0, "refused": False, "correct": True}
    sourced = [{"on_target": False}, {"on_target": True}]
    records = [
        base | {"question_id": "a", "kind": "figure", "status": "answered", "citations": sourced},
        base | {"question_id": "b", "kind": "figure", "status": "answered", "citations": [{"on_target": False}]},
    ]
    text = chr(10).join(summary(records, []))
    assert "Right-source answers:  1/2 (50%)" in text


def test_confidently_wrong_counts_unflagged_misses_but_not_refusals_or_failures():
    base = {"seconds": 1.0, "input_tokens": 1, "output_tokens": 1, "uncited_figures": 0, "citations": []}
    records = [
        base | {"question_id": "a", "kind": "figure", "status": "answered", "refused": False, "correct": False},
        base | {"question_id": "b", "kind": "figure", "status": "answered", "refused": True, "correct": False},
        base | {"question_id": "c", "kind": "figure", "status": "answered", "refused": False, "correct": True},
        base | {"question_id": "d", "kind": "figure", "status": "grounding", "refused": False, "correct": False},
    ]
    text = chr(10).join(summary(records, []))
    assert "Confidently wrong:     1/3 (33%)" in text


def test_searches_in_keeps_only_search_calls():
    response = ModelResponse(
        parts=[
            ToolCallPart("search_filings", {"query": "cash flows statement", "ticker": "MSFT"}),
            ToolCallPart("read_chunk", {"chunk_id": "abcd1234"}),
        ]
    )
    assert searches_in([response]) == [{"query": "cash flows statement", "ticker": "MSFT"}]
