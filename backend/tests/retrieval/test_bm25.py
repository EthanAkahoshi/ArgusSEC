import uuid
from types import SimpleNamespace

from app.retrieval.bm25 import K1, CorpusStats, idf, rank, score

STATS = CorpusStats(4365, 200.0, {"addit": 40, "equip": 1500, "properti": 900})


def test_rare_word_outweighs_common_word():
    # Entry 7: "additions" should count for more than "equipment".
    assert score({"addit": 1}, 200, STATS) > score({"equip": 1}, 200, STATS)
    assert idf(4365, 4365) > 0


def test_longer_passage_scores_lower_for_the_same_counts():
    tf = {"addit": 2, "equip": 1}
    assert score(tf, 100, STATS) > score(tf, 200, STATS) > score(tf, 800, STATS)


def test_repeated_words_have_diminishing_returns():
    s1, s2, s3 = (score({"addit": tf}, 200, STATS) for tf in (1, 2, 3))
    assert s1 < s2 < s3
    assert s2 - s1 > s3 - s2
    assert score({"addit": 1000}, 200, STATS) < idf(40, 4365) * (K1 + 1)


def test_match_tiers_outrank_a_higher_bm25_score():
    phrase, all_words, high = uuid.uuid4(), uuid.uuid4(), uuid.uuid4()
    rows = [
        SimpleNamespace(
            id=high, tf={"addit": 3}, length=200, phrase=False, all_words=False
        ),
        SimpleNamespace(
            id=all_words, tf={"equip": 1}, length=200, phrase=False, all_words=True
        ),
        SimpleNamespace(
            id=phrase, tf={"equip": 1}, length=800, phrase=True, all_words=True
        ),
    ]
    assert rank(rows, STATS) == [phrase, all_words, high]
