import uuid
from datetime import date

from app.retrieval.queries import SourcePassage
from app.retrieval.retriever import balanced


def passage(fiscal_year: int) -> SourcePassage:
    return SourcePassage(
        chunk_id=uuid.uuid4(),
        document_id=uuid.uuid4(),
        chunk_index=1,
        ticker="GOOGL",
        fiscal_year=fiscal_year,
        form="10-K",
        filing_date=date(2025, 2, 7),
        section=None,
        page=1,
        source_url="https://www.sec.gov/x.htm",
        content="text",
    )


def years(passages: list[SourcePassage]) -> list[int]:
    return [item.fiscal_year for item in passages]


def test_one_dominant_year_cant_crowd_out_the_others():
    ranked = [passage(2025) for _ in range(8)] + [passage(2021) for _ in range(3)]
    assert sorted(years(balanced(ranked, [2021, 2025], 6))) == [2021, 2021, 2025, 2025, 2025, 2025]


def test_quota_can_exceed_k_so_every_year_is_represented():
    ranked = [passage(year) for year in [2025] * 3 + [2024, 2023, 2022, 2021] * 3]
    result = balanced(ranked, [2021, 2022, 2023, 2024, 2025], 6)
    assert len(result) == 10
    assert set(years(result)) == {2021, 2022, 2023, 2024, 2025}


def test_rank_order_is_kept():
    ranked = [passage(2025), passage(2021), passage(2025)]
    assert balanced(ranked, [2021, 2025], 6) == ranked


def test_a_year_with_no_passages_tops_up_from_the_best_of_the_rest():
    ranked = [passage(2025) for _ in range(8)]
    assert balanced(ranked, [2021, 2025], 6) == ranked[:6]


def test_an_added_earlier_year_fills_at_most_its_extra_slots():
    ranked = [passage(2022) for _ in range(4)] + [passage(2023) for _ in range(8)]
    assert years(balanced(ranked, [2023], 8, extra_slots=2)) == [2022, 2022] + [2023] * 6


def test_an_added_earlier_year_gets_nothing_without_extra_slots():
    ranked = [passage(2022)] + [passage(2023) for _ in range(8)]
    assert years(balanced(ranked, [2023], 8)) == [2023] * 8
