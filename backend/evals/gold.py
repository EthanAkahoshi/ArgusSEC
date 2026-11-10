"""The answer key and the checks against it. No network or database in this module.

Split: tune on "dev". Run "test" only once the code is frozen, or its score stops meaning anything.

Evidence is matched by text, not chunk id, because ids change on re-ingest. The ticker and text are
enough: a later filing that repeats a figure as a comparative column is a correct source for it.
"""

import html
import re
from pathlib import Path
from typing import Literal

from pydantic import BaseModel

from app.assistant.outputs import GroundedAnswer
from app.grounding.validator import LAYOUT
from app.retrieval.queries import SourcePassage
from evals.check_answers import numbers_in

GOLD_PATH = Path(__file__).parent / "gold.jsonl"


class Evidence(BaseModel):
    ticker: str
    # The filter the agent would pass; a filing year, as the corpus labels it.
    fiscal_years: list[int]
    any_of: list[str]


class GoldQuestion(BaseModel):
    id: str
    # test2: a second held-out set, written after the first was spent, for the version tagged
    # locked-test2-dc96e7c.
    split: Literal["dev", "test", "test2"]
    kind: Literal["figure", "narrative", "compare", "refusal"]
    question: str
    evidence: list[Evidence] = []
    # A list entry is one requirement with alternatives, e.g. the equity note's 95.0 or the cash flow's 94,949.
    figures: list[str | list[str]] = []
    unit: Literal["millions", "exact"] = "exact"
    terms: list[str] = []
    should_refuse: bool = False
    # Flip to true only after reading the filing yourself.
    verified: bool = False


def load_gold(split: str = "all") -> list[GoldQuestion]:
    lines = GOLD_PATH.read_text(encoding="utf-8").splitlines()
    questions = [GoldQuestion.model_validate_json(line) for line in lines]
    return [q for q in questions if split in ("all", q.split)]


def cleaned(text: str) -> str:
    # Keeps table cells apart with spaces, unlike the validator's normalized().
    return " ".join(html.unescape(text).translate(LAYOUT).split()).lower()


def contains(text: str, phrase: str) -> bool:
    # The boundaries stop "2,656" matching inside "12,656" or "2,656,000".
    return re.search(rf"(?<![\d,.]){re.escape(cleaned(phrase))}(?![\d,]\d)", cleaned(text)) is not None


def evidence_rank(evidence: Evidence, passages: list[SourcePassage]) -> int | None:
    """1-based rank of the first passage holding this evidence, or None if none does."""
    for rank, passage in enumerate(passages, start=1):
        if passage.ticker == evidence.ticker and any(contains(passage.content, t) for t in evidence.any_of):
            return rank
    return None


def figure_forms(figure: str, unit: str) -> set[str]:
    """The ways a figure can correctly appear in prose. $39,834 million is also $39.8 billion."""
    digits = figure.replace(",", "")
    if unit == "exact":
        return {digits}
    billions = int(digits) / 1000
    return {digits, f"{billions:.1f}", f"{billions:.2f}", f"{billions:.3f}"}


def answer_matches(question: GoldQuestion, answer: str) -> bool:
    """Every expected figure and term is present. It can't see whether they're used correctly."""
    numbers = numbers_in(answer)
    figures_ok = all(
        any(figure_forms(alt, question.unit) & numbers for alt in ([f] if isinstance(f, str) else f))
        for f in question.figures
    )
    return figures_ok and all(term.lower() in answer.lower() for term in question.terms)


def refused(result: GroundedAnswer) -> bool:
    return result.insufficient_evidence or not result.citations


def on_target(question: GoldQuestion, passage: SourcePassage) -> bool:
    """A citation counts if its passage holds any evidence this question expects."""
    return any(evidence_rank(evidence, [passage]) for evidence in question.evidence)


def mean(values: list[float]) -> float:
    return sum(values) / len(values) if values else 0.0


def wilson(hits: int, n: int, z: float = 1.96) -> tuple[float, float]:
    """95% Wilson score interval for hits/n; honest at small n and at 0% or 100%, unlike p ± 1.96·SE."""
    if n == 0:
        return 0.0, 0.0
    p = hits / n
    centre = (p + z * z / (2 * n)) / (1 + z * z / n)
    spread = z * ((p * (1 - p) / n + z * z / (4 * n * n)) ** 0.5) / (1 + z * z / n)
    return max(0.0, centre - spread), min(1.0, centre + spread)
