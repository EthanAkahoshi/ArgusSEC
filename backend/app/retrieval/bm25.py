"""Lucene BM25 over term counts read from the stored tsvectors."""

import math
import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from typing import Any

K1 = 1.2
B = 0.75


@dataclass(frozen=True)
class CorpusStats:
    documents: int
    average_length: float
    document_frequency: dict[str, int]


def idf(document_frequency: int, documents: int) -> float:
    # Lucene's form: never negative, unlike Robertson's for words in over half the chunks.
    return math.log(
        1 + (documents - document_frequency + 0.5) / (document_frequency + 0.5)
    )


def score(term_frequency: dict[str, int], length: int, stats: CorpusStats) -> float:
    norm = K1 * (1 - B + B * length / stats.average_length)
    return sum(
        idf(stats.document_frequency.get(lexeme, 0), stats.documents)
        * tf
        * (K1 + 1)
        / (tf + norm)
        for lexeme, tf in term_frequency.items()
    )


def rank(rows: Iterable[Any], stats: CorpusStats, tiers: bool) -> list[uuid.UUID]:
    """rows have .id .tf .length .phrase .all_words (SQLAlchemy Rows do). Best first.
    tiers=True sorts by (phrase, all_words, score); tiers=False by score alone.
    Ties keep input order, so SQL's ORDER BY id makes the ranking repeatable."""

    def key(row: Any) -> tuple:
        bm25 = score(row.tf, row.length, stats)
        return (row.phrase, row.all_words, bm25) if tiers else (bm25,)

    return [row.id for row in sorted(rows, key=key, reverse=True)]
