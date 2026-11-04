import re
import uuid

from app.assistant.outputs import Citation, DraftAnswer, GroundedAnswer
from app.retrieval.queries import SourcePassage

MARKER = re.compile(r"\[(\d+)\]")
# "[1, 2]" and "[1-3]" wouldn't link to anything in the UI; each citation needs its own "[n]".
GROUPED_MARKER = re.compile(r"\[\d+\s*[,;-]\s*\d+[^\]]*\]")
# Filters out quotes like "revenue" that would match almost any chunk. It is not proof of support.
MIN_QUOTE_CHARS = 15
# Stops the insufficient_evidence flag being used to skip citing a full answer.
MAX_UNCITED_REFUSAL_CHARS = 600
# Filings use straight quotes and hyphens or em dashes; models often rewrite them.
PUNCTUATION = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


class GroundingError(Exception):
    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def normalized(text: str) -> str:
    # Whitespace is dropped, not collapsed, so "$ 63,946" matches "$63,946" and table padding
    # can't fail a match. Digits are untouched: a changed figure must never pass.
    return "".join(text.translate(PUNCTUATION).split())


def citation_problems(citation: Citation, ledger: dict[uuid.UUID, SourcePassage]) -> list[str]:
    label = f"Citation [{citation.number}]"
    passage = ledger.get(citation.chunk_id)
    if passage is None:
        return [f"{label} cites chunk {citation.chunk_id}, which was not retrieved in this run."]
    quote = normalized(citation.quote)
    if len(quote) < MIN_QUOTE_CHARS:
        return [f"{label}: quote is too short; copy a full sentence or table row."]
    if quote not in normalized(passage.content):
        return [f"{label}: quote does not appear in chunk {citation.chunk_id}; copy it verbatim."]
    return []


def marker_problems(draft: DraftAnswer) -> list[str]:
    numbers = [citation.number for citation in draft.citations]
    markers = {int(number) for number in MARKER.findall(draft.answer)}
    problems = [f"Citation number {n} is used twice." for n in sorted(set(numbers)) if numbers.count(n) > 1]
    problems += [f"Marker [{n}] has no citation." for n in sorted(markers - set(numbers))]
    problems += [f"Citation [{n}] is never used in the answer." for n in sorted(set(numbers) - markers)]
    if GROUPED_MARKER.search(draft.answer):
        problems.append('Write each marker separately, like "[1][2]", not "[1, 2]".')
    return problems


def evidence_problems(draft: DraftAnswer, searches_run: int) -> list[str]:
    if draft.citations:
        return []
    if not draft.insufficient_evidence:
        return ["The answer has no citations and doesn't declare insufficient evidence."]
    problems = []
    # A search that found nothing still counts: "no filings for FY2099" is a fair refusal.
    if searches_run == 0:
        problems.append("Search the filings before saying the evidence is missing.")
    if len(draft.answer) > MAX_UNCITED_REFUSAL_CHARS:
        problems.append("An answer this long must cite its claims.")
    return problems


def validate(
    draft: DraftAnswer, ledger: dict[uuid.UUID, SourcePassage], searches_run: int
) -> GroundedAnswer:
    """Return the grounded answer, or raise with every problem so one retry can fix them all."""
    problems = [] if draft.answer.strip() else ["The answer is empty."]
    problems += evidence_problems(draft, searches_run)
    problems += marker_problems(draft)
    for citation in draft.citations:
        problems += citation_problems(citation, ledger)
    if problems:
        raise GroundingError(problems)

    cited_ids = dict.fromkeys(citation.chunk_id for citation in draft.citations)
    return GroundedAnswer(
        **draft.model_dump(), cited_passages=[ledger[chunk_id] for chunk_id in cited_ids]
    )
