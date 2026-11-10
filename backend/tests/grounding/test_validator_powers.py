import pytest

from app.grounding.validator import calculated, validate
from tests.grounding.test_validator import calculating, problems

# FinanceBench financebench_id_03718: Lockheed Martin's 2-year revenue CAGR, gold 0.4%.
LOCKHEED = "| Net sales | $ 65,984 | $ 67,044 | $ 65,398 |"
LOCKHEED_CAGR = "((65984 / 65398) ** (1 / 2) - 1) * 100"
REVENUE = "| Revenue | $ 12,500 | $ 11,900 | $ 11,200 | $ 10,700 | $ 10,100 | $ 9,800 |"


@pytest.mark.parametrize("calculation", [LOCKHEED_CAGR, LOCKHEED_CAGR.replace("**", "^")])
def test_compound_growth_rate_evaluates_and_passes(calculation):
    results, steps, found = calculated([calculation], [LOCKHEED])
    assert found == []
    assert results[0][1] == pytest.approx(0.447027, abs=1e-6)
    assert len(steps) == 5  # /, **, 1 / 2, -, * 100: each BinOp once
    answer = "Lockheed Martin's revenue grew at a CAGR of 0.4% [1]."
    draft, ledger = calculating(answer, [calculation], LOCKHEED)
    assert validate(draft, ledger, 1).answer == answer


def test_five_year_growth_rate_passes():
    answer = "Revenue grew at a CAGR of 5.0% [1]."
    draft, ledger = calculating(answer, ["((12500 / 9800) ** (1 / 5) - 1) * 100"], REVENUE)
    assert validate(draft, ledger, 1).answer == answer


@pytest.mark.parametrize(
    "calculation",
    ["65984 ** (12 + 1)", "65984 ^ (12 + 1)", "65984 ** -(12 + 1)", "(65398 - 65984) ** (1 / 2)", "2 ** 12 ** 12"],
)
def test_unbounded_or_complex_powers_are_problems_not_crashes(calculation):
    draft, ledger = calculating("Lockheed Martin's net sales were $65,984 million [1].", [calculation], LOCKHEED)
    assert "isn't plain arithmetic" in problems(draft, ledger)


def test_problem_message_teaches_the_growth_rate_form():
    _, _, found = calculated(["65984 ** (12 + 1)"], [LOCKHEED])
    assert "(end / start) ** (1 / n) - 1" in found[0]
