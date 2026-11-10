import pytest

from evals.financebench_judge import GARBLED, asks_only_verdict, unpadded, working


@pytest.mark.parametrize(
    ("gold", "expected"),
    [("$0.40", "$0.4"), ("$4.60", "$4.6"), ("$1577.00", "$1577"), ("0.01", "0.01"), ("10.30%", "10.3%"), ("36%", "36%")],
)
def test_padded_golds_lose_only_trailing_zeros(gold, expected):
    assert unpadded(gold) == expected


@pytest.mark.parametrize(
    ("question", "expected"),
    [
        ("Does Corning have positive working capital based on FY2022 data? If working capital is not useful, say why.", True),
        ("Did Ulta Beauty's wages expense as a percent of net sales increase or decrease in FY2023?", True),
        ("Has CVS Health reported any materially important ongoing legal battles from 2022?", False),
        ("What is the FY2018 capital expenditure amount (in USD millions) for 3M?", False),
        ("Is 3M a capital-intensive business? What is its capex ratio?", True),
    ],
)
def test_only_yes_no_questions_ask_only_for_a_verdict(question, expected):
    assert asks_only_verdict(question) is expected


def test_working_adds_digits_to_a_stated_figure_and_skips_what_it_cannot_parse():
    record = {"answer": "36.5% occurred in Q4 [1].", "calculations": ["328.1 / 900 * 100 = 36.5%", "net income / revenue"]}
    assert working(record) == "328.1 / 900 * 100 = 36.4556"


def test_working_that_contradicts_the_stated_figure_is_not_shown():
    record = {"answer": "Amazon's DPO was 95.36 days [1].", "calculations": ["365 * ((25309 + 34616) / 2) / (111934 + (16047 - 11461))"]}
    assert working(record) == ""


def test_leaked_tool_tokens_are_garbled_but_finance_symbols_are_not():
    assert GARBLED.search("support “Yes,” not “No.”}ართassistant to=functions.")
    assert not GARBLED.search("328.1 ÷ 900 × 100 ≈ 36.46%, not −14.76% – €5")
