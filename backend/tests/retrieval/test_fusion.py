import pytest

from app.retrieval.fusion import RRF_K, reciprocal_rank_fusion


def test_item_in_both_lists_beats_items_in_one():
    fused = reciprocal_rank_fusion([["a", "b", "c"], ["c", "d"]])
    # b and d tie at rank 2; b was seen first.
    assert [item for item, _ in fused] == ["c", "a", "b", "d"]


def test_near_top_of_one_list_beats_mid_rank_in_both():
    # googl-employees-2024: the answer ranked 2nd by meaning, 40th by keywords.
    filler = [f"x{n}" for n in range(50)]
    semantic = [filler[0], "answer", *filler[1:8], "consensus", *filler[8:]]
    keyword = [*filler[10:19], "consensus", *filler[19:48], "answer"]
    ranked = [item for item, _ in reciprocal_rank_fusion([semantic, keyword])]
    assert ranked.index("answer") < ranked.index("consensus")


def test_scores_are_summed_reciprocal_ranks():
    fused = dict(reciprocal_rank_fusion([["a", "b"], ["b"]]))
    assert fused["a"] == pytest.approx(1 / (RRF_K + 1))
    assert fused["b"] == pytest.approx(1 / (RRF_K + 2) + 1 / (RRF_K + 1))


def test_ties_keep_first_seen_order():
    fused = reciprocal_rank_fusion([["a", "b"], ["b", "a"]])
    assert [item for item, _ in fused] == ["a", "b"]


def test_empty_rankings():
    assert reciprocal_rank_fusion([[], []]) == []
    assert reciprocal_rank_fusion([[], ["a"]]) == [
        ("a", pytest.approx(1 / (RRF_K + 1)))
    ]
