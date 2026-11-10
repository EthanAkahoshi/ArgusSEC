import math
import uuid
from datetime import date

import pytest

from app.retrieval.queries import SourcePassage
from evals.bench_retrieval import item, metrics
from evals.gold import Evidence, wilson


def passage(content: str) -> SourcePassage:
    return SourcePassage(
        chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), chunk_index=0, ticker="AAPL", fiscal_year=2024,
        form="10-K", filing_date=date(2024, 11, 1), section=None, page=1, source_url="", content=content,
    )


def test_metrics_scores_each_pair_by_its_first_matching_passage():
    found = item("q1", "iphone", ["AAPL"], [2024], None, [Evidence(ticker="AAPL", fiscal_years=[2024], any_of=["200,583"])], "gold")
    missed = item("q2", "mac", ["AAPL"], [2024], None, [Evidence(ticker="AAPL", fiscal_years=[2024], any_of=["29,984"])], "gold")
    results = [
        [passage("other"), passage("iPhone $200,583"), passage("iPhone again 200,583")],
        [passage("other"), passage("nothing")],
    ]
    m = metrics([found, missed], results, (1, 3))
    assert m["pairs"] == 2
    assert m["recall@1"]["value"] == 0
    assert m["recall@3"]["value"] == 0.5
    assert m["mrr@8"] == 0.25
    assert m["ndcg@3"] == round(0.5 / math.log2(3), 4)
    # Two of the first three passages of q1 hold the evidence, none of q2's.
    assert m["precision@3"] == round((2 / 3 + 0) / 2, 4)
    assert m["hit_rate@3"] == 0.5


def test_wilson_matches_reference_values():
    assert wilson(0, 10) == pytest.approx((0.0, 0.2775), abs=1e-3)
    assert wilson(10, 10) == pytest.approx((0.7225, 1.0), abs=1e-3)
    assert wilson(0, 0) == (0.0, 0.0)
