import uuid
from datetime import date

import pytest

from app.assistant.outputs import Citation, DraftAnswer
from app.grounding.validator import (
    MAX_UNCITED_REFUSAL_CHARS,
    NEUTRAL_REFUSAL,
    GroundingError,
    standard_markers,
    validate,
    without_sentences,
)
from app.retrieval.queries import SourcePassage

TABLE = (
    "|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |\n"
    "| - | - | - |\n"
    "| North America | $14,877 | $24,967 |\n"
    "| AWS | 24,631 | 39,834 |"
)
PROSE = "We rely on  third-party manufacturers\nto produce our products, and that’s a risk."
ROW = "| North America | $14,877 | $24,967 |"


def passage(content: str = TABLE, page: int | None = 27) -> SourcePassage:
    return SourcePassage(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        chunk_index=1,
        ticker="AMZN",
        fiscal_year=2024,
        form="10-K",
        filing_date=date(2025, 2, 7),
        section="Item 7.",
        page=page,
        source_url="https://www.sec.gov/x.htm",
        content=content,
    )


def ledger_of(*passages: SourcePassage) -> dict[uuid.UUID, SourcePassage]:
    return {item.chunk_id: item for item in passages}


def draft_citing(source: SourcePassage, quote: str = ROW, answer: str = "Income rose [1].", **fields) -> DraftAnswer:
    citation = Citation(number=1, chunk_id=str(source.chunk_id), quote=quote)
    return DraftAnswer(answer=answer, citations=[citation], **fields)


def problems(draft: DraftAnswer, ledger: dict, searches_run: int = 1) -> str:
    with pytest.raises(GroundingError) as error:
        validate(draft, ledger, searches_run)
    return str(error.value)


def test_valid_draft_takes_passages_from_the_ledger():
    source = passage(page=None)
    result = validate(draft_citing(source), ledger_of(source), 1)
    assert result.answer == "Income rose [1]."
    assert result.cited_passages == [source]


def test_cited_passages_are_unique_in_first_cited_order():
    first, second = passage(), passage()
    citations = [
        Citation(number=1, chunk_id=str(second.chunk_id), quote=ROW),
        Citation(number=2, chunk_id=str(first.chunk_id), quote=ROW),
        Citation(number=3, chunk_id=str(second.chunk_id), quote="| AWS | 24,631 | 39,834 |"),
    ]
    draft = DraftAnswer(answer="A [1] B [2] C [3] and A again [1].", citations=citations)
    assert validate(draft, ledger_of(first, second), 1).cited_passages == [second, first]


def test_chunk_that_was_not_retrieved_is_rejected():
    assert "not retrieved" in problems(draft_citing(passage()), {})


@pytest.mark.parametrize(
    "quote",
    [
        "| North America | $14,887 | $24,967 |",  # one changed digit
        "North America ... $24,967 and more",  # spliced with an ellipsis
        "Revenue grew strongly across the segment.",  # invented
    ],
)
def test_quote_not_in_the_chunk_is_rejected(quote):
    source = passage()
    assert "does not appear" in problems(draft_citing(source, quote), ledger_of(source))


def test_quote_from_a_different_retrieved_chunk_is_rejected():
    cited, other = passage(PROSE), passage(TABLE)
    assert "does not appear" in problems(draft_citing(cited, ROW), ledger_of(cited, other))


def test_short_quote_is_rejected():
    source = passage()
    assert "too short" in problems(draft_citing(source, "$14,877"), ledger_of(source))


def test_short_quote_is_shown_its_full_row():
    source = passage("| Americas | $ 162,560 | (4)% | $ 169,658 |\n| Europe | 94,294 | 1 % | 95,118 |")
    found = problems(draft_citing(source, "$162,560", answer="Sales were $162,560 million [1]."), ledger_of(source))
    assert 'The full text in that chunk is: "| Americas | $ 162,560 | (4)% | $ 169,658 |"' in found


def test_short_quote_not_in_the_chunk_gets_no_full_text():
    source = passage()
    assert "full text" not in problems(draft_citing(source, "$99,999"), ledger_of(source))


@pytest.mark.parametrize(
    ("content", "quote"),
    [
        (PROSE, "We rely on third-party manufacturers to produce our products"),
        (PROSE, "and that's a risk."),  # straight apostrophe against the filing's curly one
        ("Net sales — North America grew", "Net sales – North America grew"),
        (TABLE, "|North America|$14,877|$24,967|"),
        (TABLE, "| North America | $ 14,877 | $ 24,967 |"),
    ],
)
def test_quote_formatting_differences_are_accepted(content, quote):
    source = passage(content)
    assert validate(draft_citing(source, quote), ledger_of(source), 1).cited_passages == [source]


@pytest.mark.parametrize(
    ("answer", "expected"),
    [
        ("No markers here.", "No marker in the answer matches a citation ([1])"),
        ("Income rose [1] and fell [2].", "[2] has no citation"),
        ("Income rose [1] and [1-2].", 'not "[1-2]"'),
    ],
)
def test_markers_and_citations_must_match(answer, expected):
    source = passage()
    assert expected in problems(draft_citing(source, answer=answer), ledger_of(source))


@pytest.mark.parametrize(
    "answer",
    ["Income rose [1, 2].", "Income rose [1,2].", "Income rose [1; 2].", "Income rose [^1][^2].",
     "Income rose 【1】【2】.", "Income rose 【1†source】【2†source】."],
)
def test_unambiguous_marker_variants_become_standard_markers(answer):
    source = passage()
    citations = [Citation(number=n, chunk_id=str(source.chunk_id), quote=ROW) for n in (1, 2)]
    result = validate(DraftAnswer(answer=answer, citations=citations), ledger_of(source), 1)
    assert result.answer == "Income rose [1][2]."
    assert [c.number for c in result.citations] == [1, 2]


def test_years_and_figures_in_brackets_are_not_markers():
    assert standard_markers("In [2023, 2024] it was [1,234].") == "In [2023, 2024] it was [1,234]."


def test_missing_markers_message_shows_a_fix_built_from_the_answer():
    source = passage()
    found = problems(draft_citing(source, answer="Income rose (1). It fell later."), ledger_of(source))
    assert 'For example: "Income rose (1) [1]."' in found
    assert 'If "(1)" is meant as a marker' in found


def test_markers_that_match_no_citation_number_name_the_citation_numbers():
    source = passage()
    citation = Citation(number=2, chunk_id=str(source.chunk_id), quote=ROW)
    found = problems(DraftAnswer(answer="Income rose [1].", citations=[citation]), ledger_of(source))
    assert "matches a citation ([2])" in found and "Marker [1] has no citation" in found


def test_duplicate_citation_number_is_rejected():
    source = passage()
    citation = Citation(number=1, chunk_id=str(source.chunk_id), quote=ROW)
    draft = DraftAnswer(answer="Income rose [1].", citations=[citation, citation])
    assert "used twice" in problems(draft, ledger_of(source))


@pytest.mark.parametrize("answer", ["Income rose [1], then [1] again.", "Income rose [1][2]."])
def test_repeated_and_adjacent_markers_are_accepted(answer):
    source = passage()
    citations = [Citation(number=1, chunk_id=str(source.chunk_id), quote=ROW)]
    if "[2]" in answer:
        citations.append(Citation(number=2, chunk_id=str(source.chunk_id), quote=ROW))
    validate(DraftAnswer(answer=answer, citations=citations), ledger_of(source), 1)


def test_uncited_answer_without_the_flag_is_rejected():
    draft = DraftAnswer(answer="Apple sold a lot of phones.", citations=[])
    assert "no citations" in problems(draft, {})


def test_refusal_needs_a_search():
    draft = DraftAnswer(answer="Not in the filings.", citations=[], insufficient_evidence=True)
    assert "Search the filings" in problems(draft, {}, searches_run=0)


def test_refusal_after_a_search_with_no_hits_is_accepted():
    draft = DraftAnswer(answer="Not in the filings.", citations=[], insufficient_evidence=True)
    assert validate(draft, {}, 1).cited_passages == []


def test_long_uncited_refusal_is_rejected():
    answer = "x" * (MAX_UNCITED_REFUSAL_CHARS + 1)
    draft = DraftAnswer(answer=answer, citations=[], insufficient_evidence=True)
    assert "must cite" in problems(draft, {})


def test_flagged_answer_still_has_its_citations_checked():
    source = passage()
    draft = draft_citing(source, "Generative AI improved our margins.", insufficient_evidence=True)
    assert "does not appear" in problems(draft, ledger_of(source))


def test_flagged_answer_can_carry_evidence():
    source = passage()
    result = validate(draft_citing(source, insufficient_evidence=True), ledger_of(source), 1)
    assert result.insufficient_evidence and result.cited_passages == [source]


def test_empty_answer_is_rejected():
    assert "empty" in problems(DraftAnswer(answer="  ", citations=[]), {})


def test_every_problem_is_reported_at_once():
    source = passage()
    draft = draft_citing(source, "$14,877", answer="Income rose [1] and fell [2].")
    with pytest.raises(GroundingError) as error:
        validate(draft, ledger_of(source), 1)
    assert len(error.value.problems) == 2


def test_citation_without_a_marker_is_dropped():
    source = passage()
    unused = Citation(number=2, chunk_id=str(uuid.uuid4()), quote="never checked at all")
    cited = Citation(number=1, chunk_id=str(source.chunk_id), quote=ROW)
    draft = DraftAnswer(answer="Income rose [1].", citations=[cited, unused])
    assert [c.number for c in validate(draft, ledger_of(source), 1).citations] == [1]


def test_refusal_with_only_unused_citations_is_accepted():
    unused = Citation(number=1, chunk_id=str(uuid.uuid4()), quote="never checked at all")
    draft = DraftAnswer(answer="Not in the filings.", citations=[unused], insufficient_evidence=True)
    assert validate(draft, {}, 1).citations == []


def test_short_chunk_id_expands_to_the_full_id():
    source = passage()
    draft = draft_citing(source)
    draft.citations[0].chunk_id = str(source.chunk_id)[:8]
    assert validate(draft, ledger_of(source), 1).citations[0].chunk_id == str(source.chunk_id)


def test_too_short_chunk_id_is_rejected():
    source = passage()
    draft = draft_citing(source)
    draft.citations[0].chunk_id = str(source.chunk_id)[:4]
    assert "not retrieved" in problems(draft, ledger_of(source))


@pytest.mark.parametrize(
    "quote",
    [
        "North America $14,877 $24,967",  # pipes dropped
        "| North America | $14,877 | $24,967",  # trailing pipe dropped
        "|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |\n| - | - | - |\n" + ROW,
        "|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |\n| AWS | 24,631 | 39,834 |",
    ],
)
def test_table_layout_differences_are_accepted(quote):
    source = passage()
    validate(draft_citing(source, quote), ledger_of(source), 1)


def test_bullet_differences_are_accepted():
    source = passage("Risks include:\n- business licensing or certification requirements;")
    quote = "\u2022 business licensing or certification requirements;"
    validate(draft_citing(source, quote), ledger_of(source), 1)


@pytest.mark.parametrize(
    "quote",
    [
        "|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |\n| AWS | 24,631 | 39,835 |",
        "|  | Year Ended December 31, 2022 | Year Ended December 31, 2024 |\n" + ROW,
        "North America $14,877 $24,968",
        "International income $14,877 $24,967",
    ],
)
def test_changed_figures_and_words_still_fail(quote):
    source = passage()
    assert "does not appear" in problems(draft_citing(source, quote), ledger_of(source))


def test_added_dollar_sign_is_accepted_but_a_changed_figure_is_not():
    source = passage("| Google Cloud | 13,059 | 19,206 |")
    validate(draft_citing(source, "| Google Cloud | $13,059 | $19,206 |"), ledger_of(source), 1)
    bad = draft_citing(source, "| Google Cloud | $13,059 | $19,207 |")
    assert "does not appear" in problems(bad, ledger_of(source))


def test_figure_in_no_cited_passage_is_rejected():
    source = passage()
    invented = draft_citing(source, answer="Income was $14,877 million on sales of $271,883 million [1].")
    missing = problems(invented, ledger_of(source)).split("in no cited passage")[1]
    assert "271,883" in missing
    assert "14,877" not in missing


def test_figure_only_in_an_uncited_passage_is_rejected():
    cited, other = passage(), passage("| Net sales | $315,880 |")
    draft = draft_citing(cited, answer="Sales were $315,880 million [1].")
    assert "315,880" in problems(draft, ledger_of(cited, other))


def two_sources(answer: str) -> tuple[DraftAnswer, dict]:
    microsoft = passage("| Additions to property and equipment | (44,477) |")
    alphabet = passage("| Purchases of property and equipment | (52,535) |")
    citations = [
        Citation(number=1, chunk_id=str(microsoft.chunk_id), quote="| Additions to property and equipment | (44,477) |"),
        Citation(number=2, chunk_id=str(alphabet.chunk_id), quote="| Purchases of property and equipment | (52,535) |"),
    ]
    return DraftAnswer(answer=answer, citations=citations), ledger_of(microsoft, alphabet)


def test_figures_swapped_between_two_sources_are_rejected():
    draft, ledger = two_sources("Microsoft spent $52,535 million [1]. Alphabet spent $44,477 million [2].")
    found = problems(draft, ledger)
    assert "52,535 is in no passage this sentence cites" in found
    assert "44,477 is in no passage this sentence cites" in found


@pytest.mark.parametrize(
    "answer",
    [
        "Microsoft spent $44,477 million [1]. Alphabet spent $52,535 million [2].",
        "Microsoft spent $44,477 million. [1] Alphabet spent $52,535 million. [2]",
        "Microsoft spent $44,477 million.[1] Alphabet spent $52,535 million.[2]",
        "They spent $44,477 million and $52,535 million [1][2].",
        "Spending rose.\n- Microsoft: $44,477 million [1]\n- Alphabet: $52,535 million [2]",
    ],
)
def test_figures_under_their_own_citations_pass(answer):
    draft, ledger = two_sources(answer)
    assert validate(draft, ledger, 1).answer == answer


def test_a_figure_in_an_unmarked_sentence_is_not_a_placement_problem():
    draft, ledger = two_sources("Microsoft spent $44,477 million. Alphabet spent $52,535 million [1][2].")
    assert validate(draft, ledger, 1).answer


def test_figure_in_no_passage_is_reported_once():
    draft, ledger = two_sources("Microsoft spent $99,999 million [1]. Alphabet spent $52,535 million [2].")
    found = problems(draft, ledger)
    assert "in no cited passage: 99,999" in found
    assert "no passage this sentence cites" not in found


def test_wrong_column_of_the_same_row_is_a_known_limit():
    source = passage("| Operating income | $22,841 | $24,631 | $39,834 |")
    quote = "| Operating income | $22,841 | $24,631 | $39,834 |"
    draft = draft_citing(source, quote, answer="AWS operating income in 2024 was $24,631 million [1].")
    assert validate(draft, ledger_of(source), 1).citations


@pytest.mark.parametrize(
    "answer",
    [
        "Income was $24,967 million [1].",
        "Income was $24.97 billion [1].",
        "Income was $25.0 billion, up from $14.9 billion [1].",
        "It rose $10,090 million from $14,877 million to $24,967 million [1].",
        "It rose $10.09 billion from $14,877 million to $24,967 million [1].",
        "It rose 67.8% from $14,877 million to $24,967 million [1].",
        "It rose 68% from $14.9 billion to $25.0 billion [1].",
        "It covers 2024, page 27, and 10-K items [1].",
    ],
)
def test_real_or_calculated_figures_pass(answer):
    source = passage()
    assert validate(draft_citing(source, answer=answer), ledger_of(source), 1).answer == answer


@pytest.mark.parametrize(
    ("answer", "figure"),
    [
        ("Income was $99.9 billion [1].", "99.9 billion"),
        ("Income was $14.877 trillion [1].", "14.877 trillion"),
        ("Margins were 88.8% [1].", "88.8%"),
        ("Income was $24,967 million, 39.4% of sales [1].", "39.4%"),
        ("It rose 90% from $14,877 million to $24,967 million [1].", "90%"),
        ("It rose $9,000 million from $14,877 million to $24,967 million [1].", "9,000"),
    ],
)
def test_figures_with_no_source_or_working_are_rejected(answer, figure):
    source = passage()
    assert f"in no cited passage: {figure}" in problems(draft_citing(source, answer=answer), ledger_of(source))


def test_missing_markers_are_not_also_reported_as_unsourced_figures():
    source = passage()
    found = problems(draft_citing(source, answer="Income was $24,967 million."), ledger_of(source))
    assert "No marker in the answer" in found
    assert "no cited passage" not in found


def test_uncited_refusal_cannot_state_a_figure():
    refusal = DraftAnswer(answer="It was $33.1 billion.", citations=[], insufficient_evidence=True)
    assert "33.1 billion" in problems(refusal, {})


def test_refusal_with_an_unsourced_figure_is_told_to_remove_it_not_search():
    answer = "FY2030 isn't filed; FY2025 revenue was $281,724 million."
    refusal = DraftAnswer(answer=answer, citations=[], insufficient_evidence=True)
    found = problems(refusal, {})
    assert "281,724" in found and "remove them" in found
    assert "Search for the passage" not in found


def grounding_error(draft: DraftAnswer, ledger: dict) -> GroundingError:
    with pytest.raises(GroundingError) as error:
        validate(draft, ledger, 1)
    return error.value


def test_refusal_whose_only_problem_is_unsourced_figures_marks_them_removable():
    refusal = DraftAnswer(answer="No App Store figure. Services were $96,169 million.", citations=[], insufficient_evidence=True)
    assert grounding_error(refusal, {}).removable == {"96,169"}


def test_unsourced_figures_are_never_removable_from_a_non_refusal_or_with_other_problems():
    source = passage()
    answer = draft_citing(source, answer="Sales were $271,883 million [1].")
    assert not grounding_error(answer, ledger_of(source)).removable
    refusal = draft_citing(source, "$14,877", answer="Sales were $271,883 million [1].", insufficient_evidence=True)
    assert not grounding_error(refusal, ledger_of(source)).removable


def test_removing_sentences_keeps_the_rest_and_its_lines():
    answer = "No App Store figure. Services were $96,169 million.\n- Growth came from ads [1]."
    assert without_sentences(answer, frozenset({"96,169"})) == "No App Store figure.\n- Growth came from ads [1]."
    assert without_sentences("Services were $96,169 million.", frozenset({"96,169"})) == NEUTRAL_REFUSAL


def test_answer_with_an_unsourced_figure_is_still_told_to_search():
    source = passage()
    assert "Search for the passage" in problems(draft_citing(source, answer="Sales were $271,883 million [1]."), ledger_of(source))


def test_percentage_point_change_between_two_shown_percents_passes():
    source = passage("Gross margin was 46.2% this year and 44.1% last year, in a long enough passage.")
    quote = "Gross margin was 46.2% this year and 44.1% last year"
    answer = "Gross margin rose 2.1% from 44.1% to 46.2% [1]."
    assert validate(draft_citing(source, quote, answer=answer), ledger_of(source), 1).answer == answer


def test_escaped_ampersand_in_a_chunk_matches_a_plain_quote():
    source = passage("Research &amp; development costs rose in the year.")
    quote = "Research & development costs rose in the year."
    assert validate(draft_citing(source, quote), ledger_of(source), 1).citations


def test_quote_in_another_retrieved_chunk_names_that_chunk_and_filing():
    quote = "We spent heavily on capital expenditures this year."
    cited, home = passage(), passage(quote)
    message = problems(draft_citing(cited, quote), ledger_of(cited, home))
    assert f"{str(home.chunk_id)[:8]} (AMZN FY2024)" in message
    assert "closest text" not in message


def test_rejected_paraphrase_is_shown_the_real_sentence():
    real = "Cash rose, mainly due to a $13.1 billion increase in acquisitions, and a $3.3 billion increase in equipment."
    source = passage(f"First sentence here.\n{real}\nLast sentence here.")
    shortened = "Cash rose, mainly due to a $3.3 billion increase in equipment."
    assert real in problems(draft_citing(source, shortened), ledger_of(source))


def test_rejected_table_quote_is_shown_the_real_row():
    source = passage()
    wrong = "|  | Year Ended December 31, 2023 | Year Ended December 31, 2024 |\n| AWS | 24,631 | 39,835 |"
    assert "| AWS | 24,631 | 39,834 |" in problems(draft_citing(source, wrong), ledger_of(source))


BALANCE = (
    "| Cash and cash equivalents | $ 4,835 | $ 2,535 |\n"
    "| Short-term investments | 1,020 | 1,073 |\n"
    "| Accounts receivable, net | 4,126 | 2,706 |\n"
    "| Total current liabilities | 6,369 | 4,240 |"
)
QUICK_ASSETS = "4,835 + 1,020 + 4,126"
QUICK_RATIO = "(4,835 + 1,020 + 4,126) / 6,369"
SEPARATION = (
    "We expect to incur costs of approximately $700 million in connection with separating Upjohn, "
    "of which approximately 90% has been incurred since inception."
)


def calculating(answer: str, calculations: list[str], content: str = BALANCE) -> tuple[DraftAnswer, dict]:
    source = passage(content)
    draft = draft_citing(source, content, answer=answer, calculations=calculations)
    return draft, ledger_of(source)


@pytest.mark.parametrize(
    ("answer", "calculations", "content"),
    [
        ("Quick assets were $9,981 million [1].", [QUICK_ASSETS], BALANCE),
        ("Quick assets were $9.98 billion [1].", [QUICK_ASSETS], BALANCE),
        ("The quick ratio was 1.57x [1].", [QUICK_RATIO], BALANCE),
        ("The quick ratio was about 1.6 times [1].", [QUICK_RATIO], BALANCE),
        ("About $70 million, or 10%, remains [1].", ["700 * (100 - 90) / 100", "100 - 90"], SEPARATION),
        ("Dividends are paid 4 times a year [1].", [], BALANCE),
    ],
)
def test_worked_calculations_pass(answer, calculations, content):
    draft, ledger = calculating(answer, calculations, content)
    assert validate(draft, ledger, 1).calculations == calculations


@pytest.mark.parametrize(
    ("answer", "calculations", "figure"),
    [
        ("Quick assets were $9,981 million [1].", [], "9,981"),
        ("The quick ratio was about 1.9x [1].", [], "1.9x"),
        ("The quick ratio was about 1.9x [1].", [QUICK_RATIO], "1.9x"),
        ("The quick ratio was 9.9x [1].", [QUICK_RATIO], "9.9x"),
        ("Quick assets were $9,891 million [1].", [QUICK_ASSETS], "9,891"),
    ],
)
def test_wrong_or_unworked_calculations_are_rejected(answer, calculations, figure):
    draft, ledger = calculating(answer, calculations)
    assert f"in no cited passage: {figure}" in problems(draft, ledger)


def test_rejection_tells_the_model_the_true_result():
    draft, ledger = calculating("The quick ratio was about 1.9x [1].", [QUICK_RATIO])
    assert f"{QUICK_RATIO} = 1.56712" in problems(draft, ledger)


def test_unworked_figure_is_told_about_calculations():
    draft, ledger = calculating("Quick assets were $9,981 million [1].", [])
    assert "`calculations`" in problems(draft, ledger)


def test_calculation_input_must_be_in_a_cited_quote():
    draft, ledger = calculating("The quick ratio was 1.57x [1].", ["(4,835 + 1,020 + 4,126) / 6,400"])
    assert "uses 6,400, which no quote you cite states" in problems(draft, ledger)


def test_calculation_input_in_the_passage_but_not_the_quote_is_rejected():
    source = passage(BALANCE)
    quote = "| Cash and cash equivalents | $ 4,835 | $ 2,535 |"
    draft = draft_citing(source, quote, answer="Cash was 1.18x short-term investments [1].", calculations=["4,835 / 1,020"])
    assert "uses 1,020" in problems(draft, ledger_of(source))


@pytest.mark.parametrize("calculation", ["__import__('os')", "4,835 ** 1,020", "4,835 / (1,020 - 1,020)", "1,020% * 4,126"])
def test_calculations_that_are_not_plain_arithmetic_are_problems_not_crashes(calculation):
    draft, ledger = calculating("Cash was $4,835 million [1].", [calculation])
    assert "isn't plain arithmetic" in problems(draft, ledger)


def test_ratio_stated_in_the_cited_passage_needs_no_calculation():
    content = "Interest coverage was 2.4x for the year, the company said in its report."
    draft, ledger = calculating("Interest coverage was 2.4x [1].", [], content)
    assert validate(draft, ledger, 1).answer


def test_correctly_cited_figure_for_the_wrong_question_is_a_known_limit():
    draft, ledger = calculating("Pfizer expects about $700 million more [1].", [], SEPARATION)
    assert validate(draft, ledger, 1).citations


def test_a_wrong_claimed_result_is_rejected_with_the_true_one():
    message = problems(*calculating("The quick ratio was 1.88x [1].", [f"{QUICK_RATIO} = 1.88x"]))
    assert "gives 1.56712, but the answer says 1.88" in message


def test_a_right_claimed_result_the_answer_states_passes():
    draft, ledger = calculating("The quick ratio was 1.57x [1].", [f"{QUICK_RATIO} = 1.57x"])
    assert validate(draft, ledger, 1).answer


TURNOVER = "| Net revenues | 6,489 | 7,500 |\n| Property and equipment, net | 253 | 282 |"


def test_averaging_constants_and_intermediate_steps_pass():
    answer = "Average PP&E was $267.5 million, so fixed asset turnover was 24.26x [1]."
    draft, ledger = calculating(answer, ["6,489 / ((253 + 282) / 2)"], TURNOVER)
    assert validate(draft, ledger, 1).answer == answer


# FinanceBench, gpt-5.4 (entry 26): right calculations, wrong figure copied into the answer.
AMAZON = "| Inventories | 11,461 | 16,047 |\n| Accounts payable | $ 25,309 | $ 34,616 |\n| Cost of sales | $ 111,934 |"
AMAZON_DPO = "365 * ((25309 + 34616) / 2) / (111934 + (16047 - 11461))"
CORNING = "| Net sales | $ 14,082 | $ 11,303 | $ 11,503 |\n| Operating income | 2,112 | 509 | 1,306 |"
CORNING_MARGIN = "((1306 / 11503 * 100) + (509 / 11303 * 100) + (2112 / 14082 * 100)) / 3"
CORNING_YEARS = ["1306 / 11503 * 100", "509 / 11303 * 100", "2112 / 14082 * 100", CORNING_MARGIN]


@pytest.mark.parametrize(
    ("answer", "calculations", "content", "true"),
    [
        ("Amazon's FY2017 DPO was 95.36 days [1].", [AMAZON_DPO], AMAZON, "93.8578"),
        ("Margins were 11.4%, 4.5% and 15.0%, a 3-year average of 10.6% [1].", CORNING_YEARS, CORNING, "10.2849"),
    ],
)
def test_a_figure_that_misstates_its_calculation_is_rejected_with_the_true_result(answer, calculations, content, true):
    draft, ledger = calculating(answer, calculations, content)
    message = problems(draft, ledger)
    assert f"gives {true}, but the answer says" in message


@pytest.mark.parametrize(
    ("answer", "calculations", "content"),
    [
        ("Amazon's FY2017 DPO was 93.86 days [1].", [AMAZON_DPO], AMAZON),
        ("Amazon's FY2017 DPO was about 94 days [1].", [AMAZON_DPO], AMAZON),
        ("Margins were 11.4%, 4.5% and 15.0%, a 3-year average of 10.3% [1].", CORNING_YEARS, CORNING),
        ("Quick assets were $9.98 billion [1].", [QUICK_ASSETS], BALANCE),
    ],
)
def test_figures_that_round_to_their_calculation_pass(answer, calculations, content):
    draft, ledger = calculating(answer, calculations, content)
    assert validate(draft, ledger, 1).answer == answer


# FinanceBench, gpt-5.4 (entry 28): the working gave the gold answer, the answer text didn't.
CORNING_AP = "| Accounts payable | 1,174 | 1,587 |\n| Inventories | 2,438 | 2,320 |\n| Cost of sales | 7,772 |"
CORNING_DPO = "365 * ((1174 + 1587) / 2) / (7772 + (2438 - 2320))"
ACTIVISION = "| Capital expenditures | 116 | 131 | 155 |\n| Net revenues | 6,489 | 7,500 | 7,017 |"
ACTIVISION_AVERAGE = "((116 / 6489) + (131 / 7500) + (155 / 7017)) / 3 * 100"


@pytest.mark.parametrize(
    ("answer", "calculation", "content", "expected"),
    [
        ("Corning's FY2020 DPO was 44.43 days [1].", f"{CORNING_DPO} = 44.43", CORNING_AP, "gives 63.8634, but the answer says 44.43"),
        ("Corning's FY2020 DPO was 44.43 days [1].", f"{CORNING_DPO} = 63.86", CORNING_AP, "= 63.86 isn't a figure your answer states"),
        (
            "The 3-year average was 1.8%, with FY2019 at 1.8% [1].",
            f"{ACTIVISION_AVERAGE} = 1.9%",
            ACTIVISION,
            "= 1.9% isn't a figure your answer states",
        ),
    ],
)
def test_a_claimed_result_ties_the_answer_to_its_calculation(answer, calculation, content, expected):
    assert expected in problems(*calculating(answer, [calculation], content))


@pytest.mark.parametrize(
    ("answer", "calculation", "content"),
    [
        ("Corning's FY2020 DPO was 63.86 days [1].", f"{CORNING_DPO} = 63.86", CORNING_AP),
        ("The 3-year average was 1.9% [1].", f"{ACTIVISION_AVERAGE} = 1.9%", ACTIVISION),
        ("Quick assets were $9.98 billion [1].", f"{QUICK_ASSETS} = $9.98 billion", BALANCE),
        ("The quick ratio was 156.7% of current liabilities [1].", f"{QUICK_RATIO} = 156.7%", BALANCE),
        # Replay (entry 28): the claim's extra digits don't matter when the answer's figure is right.
        ("The quick ratio was 156.7% of current liabilities [1].", f"{QUICK_RATIO} = 1.5673x", BALANCE),
        ("Quick assets were $9,981 million [1].", f"{QUICK_ASSETS} = 9,981,000,000", BALANCE),
    ],
)
def test_claimed_results_in_other_forms_pass(answer, calculation, content):
    draft, ledger = calculating(answer, [calculation], content)
    assert validate(draft, ledger, 1).answer == answer


CAPEX = "| Capital expenditures | 116 | 131 |\n| Net revenues | 6,489 | 7,500 |"


@pytest.mark.parametrize(
    ("answer", "calculations", "content"),
    [
        # Replay false alarms (entry 27): "FY22" isn't 22; 1.7% is the other step, 131 / 7,500;
        # $5.253 billion restates a quoted 5,253 million.
        ("Revenue grew 21.4% from FY21 to FY22 [1].", ["(6805 - 5607) / 5607"], "| Client | 6,805 | 5,607 |"),
        ("Capex was 1.8% of revenue, against 1.7% a year earlier [1].", ["116 / 6489", "131 / 7500"], CAPEX),
        ("Margin was 5.3%, after $5.253 billion of charges [1].", ["100 - 94.7"], "| Cost of sales % | 94.7 % |\n| Charges | 5,253 |"),
    ],
)
def test_other_steps_quotes_and_labels_near_a_result_are_not_misstated(answer, calculations, content):
    draft, ledger = calculating(answer, calculations, content)
    assert "but the answer says" not in str(validate_or_problems(draft, ledger))


def validate_or_problems(draft: DraftAnswer, ledger: dict) -> object:
    try:
        return validate(draft, ledger, 1)
    except GroundingError as error:
        return error


def test_a_year_near_a_result_is_not_a_misstated_figure():
    content = "| Revenue | 4,049 | 2,000 |"
    draft, ledger = calculating("In 2023 the two-year average was $2,024.5 million [1].", ["(4,049 + 2,000) / 2.99"], content)
    assert "but the answer says 2023" not in str(pytest.raises(GroundingError, validate, draft, ledger, 1).value)


def test_a_constant_outside_the_free_set_is_still_a_stray_input():
    draft, ledger = calculating("Turnover was 1.88x [1].", ["6,489 / ((253 + 282) / 13)"], TURNOVER)
    assert "uses 13, which no quote you cite states" in problems(draft, ledger)



def chart_draft(source: SourcePassage, *bars: tuple[str, float, int]) -> DraftAnswer:
    from app.assistant.outputs import Chart, ChartBar

    chart = Chart(title="Segment income", unit="$ millions", bars=[ChartBar(label=l, value=v, citation=c) for l, v, c in bars])
    return draft_citing(source, answer="North America income was $14,877 and $24,967 million [1].", chart=chart)


def test_chart_kept_when_every_bar_is_written_in_its_quote():
    source = passage()
    result = validate(chart_draft(source, ("2023", 14877, 1), ("2024", 24967, 1)), ledger_of(source), 1)
    assert result.chart is not None
    assert [bar.value for bar in result.chart.bars] == [14877, 24967]


@pytest.mark.parametrize(
    "bars",
    [
        [("2023", 14877, 1), ("2024", 10090, 1)],  # a calculated change, not in the quote
        [("2023", 14877, 1), ("2024", 24967, 2)],  # cites a quote the answer doesn't have
        [("2023", 14877, 1)],  # one bar compares nothing
        [("2023", -14877, 1), ("2024", 24967, 1)],  # negative bars aren't drawn
    ],
)
def test_chart_dropped_but_answer_kept_when_a_bar_is_not_traceable(bars):
    source = passage()
    result = validate(chart_draft(source, *bars), ledger_of(source), 1)
    assert result.chart is None
    assert result.answer.startswith("North America")


def test_answer_without_chart_has_none():
    source = passage()
    assert validate(draft_citing(source), ledger_of(source), 1).chart is None


def upload_passage(content: str) -> SourcePassage:
    return SourcePassage(
        chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), chunk_index=0, kind="upload", title="Lease 2024",
        ticker=None, fiscal_year=None, form=None, filing_date=None, section=None, page=3, source_url=None,
        content=content,
    )


def test_an_upload_quote_is_checked_like_a_filing_quote():
    source = upload_passage("The monthly rent is $4,200, payable on the first of each month.\nDeposit: $8,400")
    result = validate(draft_citing(source, "The monthly rent is $4,200, payable on the first", "Rent is $4,200 [1]."),
                      ledger_of(source), 1)
    assert result.cited_passages == [source]
    assert "does not appear" in problems(draft_citing(source, "The monthly rent is $5,000 a month"), ledger_of(source))


def test_a_quote_found_in_another_upload_names_that_upload():
    cited, other = upload_passage("Nothing relevant on this page at all."), upload_passage("The term is 36 months from signing.")
    assert '("Lease 2024")' in problems(draft_citing(cited, "The term is 36 months from signing."), ledger_of(cited, other))
