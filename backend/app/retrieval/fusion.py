from collections import defaultdict
from collections.abc import Hashable

# Smoothing constant from the original RRF paper (Cormack et al., SIGIR 2009).
RRF_K = 60


def reciprocal_rank_fusion[T: Hashable](
    rankings: list[list[T]], k: int = RRF_K
) -> list[tuple[T, float]]:
    """Fuse ranked lists by rank, not score: cosine distance and ts_rank_cd aren't on the same scale."""
    scores: dict[T, float] = defaultdict(float)
    for ranking in rankings:
        for rank, item in enumerate(ranking, start=1):
            scores[item] += 1.0 / (k + rank)
    # sorted() is stable, so ties keep the order items were first seen in.
    return sorted(scores.items(), key=lambda pair: -pair[1])
