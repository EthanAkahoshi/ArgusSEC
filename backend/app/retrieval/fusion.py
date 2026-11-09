from collections import defaultdict
from collections.abc import Hashable

# The paper's 60 (Cormack et al., SIGIR 2009) let chunks both searches rank mid-list bury one
# that a single search ranks 2nd, and here the two rarely agree on the answer: the meaning search
# ranks tables poorly, keyword search long prose. 10 found 7 more of 341 replayed dev searches, losing none.
RRF_K = 10


def reciprocal_rank_fusion[T: Hashable](
    rankings: list[list[T]], k: int = RRF_K
) -> list[tuple[T, float]]:
    """Fuse ranked lists by rank, not score: cosine distance and BM25 scores aren't on the same scale."""
    scores: dict[T, float] = defaultdict(float)
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] += 1.0 / (k + rank)
    # sorted() is stable, so ties keep the order items were first seen in.
    return sorted(scores.items(), key=lambda pair: -pair[1])
