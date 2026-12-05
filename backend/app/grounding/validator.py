import ast
import html
import math
import operator
import re
import uuid
from collections.abc import Sequence
from difflib import SequenceMatcher
from itertools import permutations
from typing import NamedTuple

from app.assistant.outputs import Chart, Citation, DraftAnswer, GroundedAnswer
from app.retrieval.queries import SourcePassage

MARKER = re.compile(r"\[(\d+)\]")
# Unambiguous variants models write instead of "[1][2]": "[1, 2]", "[^1]", "【1】", "【1†source】".
# One or two digits only, so "[2023, 2024]" or "[1,234]" are never read as markers.
LISTED_MARKER = re.compile(r"\[(\d{1,2}(?:\s*[,;]\s*\d{1,2})+)\]")
VARIANT_MARKER = re.compile(r"\[\^(\d{1,2})\]|【(\d{1,2})(?:†[^】]*)?】")
# "[1-3]" wouldn't link to anything in the UI; each citation needs its own "[n]".
GROUPED_MARKER = re.compile(r"\[\d+\s*[,;-]\s*\d+[^\]]*\]")
# Not rewritten, since "(1)" is also a table footnote; only quoted back when no marker matched.
ODD_MARKER = re.compile(r"\(\d{1,2}\)|\[[^\]\n]{0,20}\d[^\]\n]{0,20}\]")
NEUTRAL_REFUSAL = "The filings found don't answer this question."
# Filters out quotes like "revenue" that would match almost any chunk. It is not proof of support.
MIN_QUOTE_CHARS = 15
# Stops the insufficient_evidence flag being used to skip citing a full answer.
MAX_UNCITED_REFUSAL_CHARS = 600
# Tools show the first 8 characters of a chunk id, because models mistype full UUIDs.
MIN_ID_CHARS = 8
SENTENCE_OR_LINE = re.compile(r"(?<=[.!?])\s+|\n")
# A marker can sit after the full stop, as in "$5 million. [1] Next sentence".
MARKER_AFTER_STOP = re.compile(r"([.!?])((?:\s*\[\d+\])+)")
MAX_NEAREST_CHARS = 600
FILING_FIGURE = re.compile(r"(?<![\d,.])\d{1,3}(?:,\d{3})+(?!\d)")
NUMBER = r"\d+(?:,\d{3})*(?:\.\d+)?"
ANY_NUMBER = re.compile(rf"(?<![\d,.]){NUMBER}")
AMOUNT = re.compile(rf"(?<![\d,.])({NUMBER})\s*(million|billion|trillion)\b", re.IGNORECASE)
PERCENT = re.compile(rf"(?<![\d,.])({NUMBER})\)?\s*(?:%|percent\b)", re.IGNORECASE)
UNIT = {"million": 1e6, "billion": 1e9, "trillion": 1e12}
# Filing tables are in millions, so "33,088" in a table backs "$33.1 billion" in an answer.
TABLE_UNIT = UNIT["million"]
# Earnings releases state tables "(In thousands)". Only a passage that says so gets that scale, as
# multiplying every number by 1,000 too would back far more unrelated figures. It adds to millions
# rather than replacing it: 10-K headers say "In millions, except ... shares in thousands".
THOUSANDS = re.compile(r"\bin thousands\b", re.IGNORECASE)
# "1.57x" or "1.6 times". The "x" must touch the number and no letter may precede it, so the
# product name "A100X" and the multiplication "281,724 × 100" aren't ratios (held-out answers had both).
# "times" only after a decimal, so "4 times a year" isn't one either.
RATIO = re.compile(rf"(?<![\w,.])({NUMBER})x(?!\w)|(?<![\w,.])(\d+\.\d+)\s+times\b", re.IGNORECASE)
ARITHMETIC = {
    ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv, ast.Pow: operator.pow
}
# Growth over n years needs a root, "** (1 / n)"; nothing a filing asks needs more than 12 periods,
# and a bigger exponent only risks overflow (FinanceBench Lockheed CAGR, financebench_id_03718).
MAX_EXPONENT = 12
# "%" stays, so "10% * 700" is refused rather than read as 10 * 700; the rules say to use 100.
# "^" is what models write for a power; in Python it's XOR.
CALCULATION_SYMBOLS = str.maketrans({"−": "-", "×": "*", "÷": "/", "^": "**"} | dict.fromkeys("$,"))
# Bounds parsing, so a pathological expression can't exhaust the parser's recursion.
MAX_CALCULATION_CHARS = 300
# Numbers a calculation may use that no quote states: counts for averaging (2 years, 4 quarters,
# 12 months), 100 for percents, and day counts. FinanceBench's fixed asset turnover needed "/ 2".
FREE_CONSTANTS = {float(n) for n in range(1, 13)} | {100.0, 360.0, 365.0}
# A result may be written as it is, as a percent, or in a quote's millions, billions or trillions.
RESULT_SCALES = (1, 100, *UNIT.values())
# A figure this close to a calculation's result, but not equal to it, is a mis-copy of the result:
# gpt-5.4 wrote 95.36 days for 93.858 and 10.6% for 10.285 (FinanceBench, entry 26).
NEAR_MISS = 0.05
YEAR = re.compile(r"(?:19|20)\d{2}")
# A claimed result and the answer's figure may differ by a percent or one unit: 0.397 and 39.7%,
# 9,981 and 9.98 (billion), in either direction.
CLAIM_SCALES = (1, 100, 0.01, 1000, 0.001)
# Not glued to a letter, so the "22" of "FY22" isn't a figure (two FinanceBench answers in the replay).
STANDALONE_NUMBER = re.compile(rf"(?<![\w,.]){NUMBER}")
# Layout only: curly quotes fold, while table pipes, bullets, hyphens, dashes and "$" are ignored,
# which also removes "| - | - |" separator rows. Letters and digits are never touched.
LAYOUT = str.maketrans(
    {"‘": "'", "’": "'", "“": '"', "”": '"'} | dict.fromkeys("|•·-–—$")
)


class Figure(NamedTuple):
    text: str
    value: float
    # Half the last written digit, so "$33.1 billion" covers anything that rounds to it.
    margin: float


class GroundingError(Exception):
    def __init__(self, problems: list[str], removable: frozenset[str] = frozenset()) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems
        # Set only for a refusal whose sole problem is these unsourced figures, so the sentences
        # stating them can be dropped instead of failing the run.
        self.removable = removable


def normalized(text: str) -> str:
    # Whitespace is dropped, not collapsed, so "$ 63,946" matches "$63,946". A changed word or
    # figure still fails. shortcut: adjacent cells join up, so "1 | 234" would match "1234";
    # add cell boundaries if a quote is ever seen abusing that.
    # Unescaped because chunking stored 8% of chunks with "&amp;", so a correct "&" quote failed.
    return "".join(html.unescape(text).translate(LAYOUT).split())


def find_passage(
    ledger: dict[uuid.UUID, SourcePassage], reference: str
) -> SourcePassage | None:
    if len(reference) < MIN_ID_CHARS:
        return None
    reference = reference.lower()
    return next((p for chunk_id, p in ledger.items() if str(chunk_id).startswith(reference)), None)


def quote_in_passage(quote: str, passage: SourcePassage) -> bool:
    # Line by line, so a table header followed by the one row it labels is a valid quote even
    # though other rows sit between them.
    content = normalized(passage.content)
    lines = [line for line in map(normalized, quote.splitlines()) if line]
    return bool(lines) and all(line in content for line in lines)


def nearest_text(quote: str, passage: SourcePassage) -> str:
    """The passage's closest sentence or row to the first quoted line that didn't match."""
    content = normalized(passage.content)
    target = next((line for line in quote.splitlines() if normalized(line) not in content), quote)
    candidates = [text for text in SENTENCE_OR_LINE.split(passage.content) if text.strip()]
    closest = max(candidates, key=lambda text: SequenceMatcher(None, target, text).ratio())
    return closest.strip()[:MAX_NEAREST_CHARS]


def containing_text(quote: str, passage: SourcePassage) -> str | None:
    """The passage's first sentence or row that contains a too-short quote."""
    target = normalized(quote)
    texts = SENTENCE_OR_LINE.split(passage.content)
    found = next((text for text in texts if target and target in normalized(text)), None)
    return found.strip()[:MAX_NEAREST_CHARS] if found else None


def citation_problems(citation: Citation, ledger: dict[uuid.UUID, SourcePassage]) -> list[str]:
    label = f"Citation [{citation.number}]"
    passage = find_passage(ledger, citation.chunk_id)
    if passage is None:
        return [f"{label} cites chunk {citation.chunk_id}, which was not retrieved in this run."]
    if len(normalized(citation.quote)) < MIN_QUOTE_CHARS:
        short = f"{label}: quote is too short; copy a full sentence or table row."
        # Without the full row, the model resends the same bare figure on every retry.
        if full := containing_text(citation.quote, passage):
            return [f'{short} The full text in that chunk is: "{full}"']
        return [short]
    if not quote_in_passage(citation.quote, passage):
        where = f'quote "{citation.quote[:200]}" does not appear in chunk {citation.chunk_id}'
        # Not repointed automatically: the same text recurs across filings, so that could put a
        # figure under the wrong year. nearest_text would imply the quote itself is wrong.
        if homes := [p for p in ledger.values() if quote_in_passage(citation.quote, p)]:
            found = ", ".join(f"{str(p.chunk_id)[:MIN_ID_CHARS]} ({p.ticker} FY{p.fiscal_year})" for p in homes)
            return [f"{label}: {where}, but it is in {found}. Cite the filing your claim is about."]
        # Without the real text, the model repeats the same paraphrase on every retry.
        nearest = nearest_text(citation.quote, passage)
        fix = "Copy text exactly, with every word and cell. Rows go on separate lines."
        return [f'{label}: {where}. {fix} The closest text in that chunk is: "{nearest}"']
    return []


def used_markers(answer: str) -> set[int]:
    return {int(number) for number in MARKER.findall(answer)}


def standard_markers(answer: str) -> str:
    answer = LISTED_MARKER.sub(lambda m: "".join(f"[{n}]" for n in re.findall(r"\d+", m[1])), answer)
    return VARIANT_MARKER.sub(lambda m: f"[{m[1] or m[2]}]", answer)


def missing_marker_problem(draft: DraftAnswer) -> str:
    numbers = ", ".join(f"[{citation.number}]" for citation in draft.citations)
    problem = (
        f"No marker in the answer matches a citation ({numbers}). "
        "Put one straight after each claim it supports, before the full stop."
    )
    # A bare instruction got the same unmarked draft back four times (cmp-aws-ic-2024).
    if first := SENTENCE_OR_LINE.split(draft.answer.strip())[0].rstrip(".!? ")[:200]:
        problem += f' For example: "{first} [{draft.citations[0].number}]."'
    if odd := ODD_MARKER.search(draft.answer):
        problem += f' If "{odd[0]}" is meant as a marker, write each number in its own brackets, like "[1][2]".'
    return problem


def marker_problems(draft: DraftAnswer) -> list[str]:
    numbers = [citation.number for citation in draft.citations]
    problems = [f"Citation number {n} is used twice." for n in sorted(set(numbers)) if numbers.count(n) > 1]
    problems += [f"Marker [{n}] has no citation." for n in sorted(used_markers(draft.answer) - set(numbers))]
    if grouped := GROUPED_MARKER.search(draft.answer):
        problems.append(f'Write each marker separately, like "[1][2][3]", not "{grouped[0]}".')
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


def figures_in(passages: list[SourcePassage]) -> set[str]:
    return set(FILING_FIGURE.findall("\n".join(passage.content for passage in passages)))


def misplaced_figures(answer: str, cited: dict[int, SourcePassage], skip: set[str]) -> list[str]:
    """A figure must be in a passage its own sentence cites, so [1] can't vouch for [2]'s number."""
    # shortcut: a figure from the wrong year's column of the same row still passes; match it to
    # the table header if hand-grading finds that happening. Unmarked sentences are only reported.
    problems = []
    for claim in SENTENCE_OR_LINE.split(MARKER_AFTER_STOP.sub(r"\2\1", answer)):
        own = [cited[number] for number in used_markers(claim) if number in cited]
        strays = sorted(set(FILING_FIGURE.findall(claim)) - figures_in(own) - skip)
        if own and strays:
            problems.append(
                f'In "{claim.strip()[:200]}", {", ".join(strays)} is in no passage this sentence cites. '
                "Cite the passage that states it, straight after the figure."
            )
    return problems


def figure(text: str, digits: str, scale: float = 1) -> Figure:
    decimals = len(digits.partition(".")[2])
    return Figure(text, float(digits.replace(",", "")) * scale, 0.5 * 10**-decimals * scale)


def amounts_in(text: str) -> list[Figure]:
    return [figure(m[0], m[1], UNIT[m[2].lower()]) for m in AMOUNT.finditer(text)]


def percents_in(text: str) -> list[Figure]:
    return [figure(m[0], m[1]) for m in PERCENT.finditer(text)]


def table_figures_in(text: str) -> list[Figure]:
    return [figure(found, found, TABLE_UNIT) for found in FILING_FIGURE.findall(text)]


def is_stated(claim: Figure, values: list[float]) -> bool:
    return any(abs(value - claim.value) <= claim.margin for value in values)


def is_sum_or_difference(claim: Figure, inputs: list[Figure]) -> bool:
    return any(
        abs(abs(a.value + sign * b.value) - claim.value) <= claim.margin + a.margin + b.margin
        for a, b in permutations(inputs, 2)
        for sign in (1, -1)
    )


def is_share_or_growth(claim: Figure, inputs: list[Figure]) -> bool:
    for a, b in permutations(inputs, 2):
        ratio = a.value / b.value
        margin = claim.margin + 100 * ratio * (a.margin / a.value + b.margin / b.value)
        if min(abs(ratio * 100 - claim.value), abs(abs(ratio - 1) * 100 - claim.value)) <= margin:
            return True
    return False


def ratios_in(text: str) -> list[Figure]:
    return [figure(m[0], m[1] or m[2]) for m in RATIO.finditer(text)]


def evaluate(node: ast.expr) -> float:
    """Plain arithmetic and bounded powers only. A name, call or anything else raises ValueError."""
    match node:
        case ast.Constant(value=int() | float() as value) if not isinstance(value, bool):
            return float(value)
        case ast.UnaryOp(op=ast.USub(), operand=operand):
            return -evaluate(operand)
        case ast.BinOp(left=left, op=op, right=right) if type(op) in ARITHMETIC:
            base, exponent = evaluate(left), evaluate(right)
            # A fractional power of a negative number is complex in Python, not an error.
            if isinstance(op, ast.Pow) and (abs(exponent) > MAX_EXPONENT or (base < 0 and not exponent.is_integer())):
                raise ValueError("power out of bounds")
            value = ARITHMETIC[type(op)](base, exponent)
            if not math.isfinite(value):
                raise ValueError("not finite")
            return value
    raise ValueError("not plain arithmetic")


def calculated(
    calculations: list[str], quotes: list[str]
) -> tuple[list[tuple[str, float]], list[float], list[str]]:
    """Each calculation with its result, every step's value, and the problems with the rest.

    Inputs must be numbers the cited quotes state, not just numbers somewhere in a passage: a
    passage has enough numbers to reach almost any result. FREE_CONSTANTS are the exception.
    Steps count because answers state them: the average inside "6,489 / ((253 + 282) / 2)".
    """
    quoted = {figure(n, n).value for quote in quotes for n in ANY_NUMBER.findall(quote)} | FREE_CONSTANTS
    results, steps, problems = [], [], []
    for calculation in calculations:
        # "expression = figure as the answer states it". The figure isn't an input; claim_problems
        # checks it (FinanceBench AMD once claimed a wrong "= 1.88x").
        calculation = calculation.split("=")[0].strip()
        label = f'Calculation "{calculation[:120]}"'
        if strays := [n for n in ANY_NUMBER.findall(calculation) if figure(n, n).value not in quoted]:
            problems.append(f"{label} uses {', '.join(strays)}, which no quote you cite states. Quote the row or sentence that states it.")
            continue
        try:
            if len(calculation) > MAX_CALCULATION_CHARS:
                raise ValueError("too long")
            tree = ast.parse(calculation.translate(CALCULATION_SYMBOLS), mode="eval").body
            value = evaluate(tree)
            steps += [evaluate(node) for node in ast.walk(tree) if isinstance(node, ast.BinOp)]
        except (SyntaxError, ValueError, ZeroDivisionError, OverflowError):
            problems.append(
                f"{label} isn't plain arithmetic. Use numbers from your quotes, + - * / ** and brackets only; "
                "for a growth rate over n years use (end / start) ** (1 / n) - 1."
            )
            continue
        results.append((calculation, value))
    return results, steps, problems


def claim_problems(calculations: list[str], results: Sequence[tuple[str, float]], answer: str) -> list[str]:
    """Tie each `expression = figure` to the answer: the answer must state that figure, and the
    figure, at the precision the answer writes it, must round to what code works out.

    The answer decides, not the claim: "= 0.3971x" for 0.39728 is fine when the answer says 39.7%.
    gpt-5.4's working gave Corning's DPO as 63.86 while its answer said 44.43 (entry 28), too far
    off for the near-miss check, but caught once the calculation names its figure.
    """
    values = dict(results)
    text = MARKER.sub("", answer)
    shown = [figure(n, n) for n in STANDALONE_NUMBER.findall(text)] + amounts_in(text)
    problems = []
    for calculation in calculations:
        expression, _, claimed = calculation.partition("=")
        found = ANY_NUMBER.findall(claimed.rpartition("=")[2])
        if not found or expression.strip() not in values:
            continue
        claim, result = figure(found[0], found[0]), abs(values[expression.strip()])
        label = f'Calculation "{expression.strip()[:120]}"'
        stated = [
            f for f in shown
            if any(abs(f.value - claim.value * s) <= max(f.margin, claim.margin * s) for s in CLAIM_SCALES)
        ]
        if not stated:
            problems.append(
                f"{label} = {claimed.strip()} isn't a figure your answer states. "
                "Write the answer's figure exactly as the calculation gives it."
            )
        elif not any(abs(f.value - result * s) <= f.margin for f in stated for s in (*RESULT_SCALES, 0.001)):
            problems.append(
                f"{label} gives {result:.6g}, but the answer says {stated[0].text}. "
                "State the figure your calculation gives, rounded as the question asks."
            )
    return problems


def misstated_results(
    answer: str, results: Sequence[tuple[str, float]], steps: Sequence[float], quotes: list[str]
) -> list[str]:
    """Figures within NEAR_MISS of a calculation's result that don't round to it, and nothing else states.

    The model writes `calculations` and the answer in one pass, so it never sees what code works out;
    a figure it copies wrong would otherwise pass whenever some other check happens to back it.
    """
    text = MARKER.sub("", answer)
    # Another step written as a percent (1.7% for 131 / 7,500), or a quote restated in billions
    # ($5.253 billion for 5,253) is a figure in its own right, not a mis-copy (replay, entry 27).
    quoted = [figure(n, n).value for quote in quotes for n in ANY_NUMBER.findall(quote)]
    backed = [abs(v) * s for v in [*steps, *quoted] for s in (1, 100, 0.001)]
    # Only a figure with a unit word can be a result restated one unit up, as $9.98 billion for 9,981.
    with_unit = {m[1] for m in AMOUNT.finditer(text)}
    problems = []
    for found in dict.fromkeys(STANDALONE_NUMBER.findall(text)):
        claim = figure(found, found)
        if YEAR.fullmatch(found) or not claim.value or is_stated(claim, backed):
            continue
        scales = (1, 100, 0.001) if found in with_unit else (1, 100)
        for calculation, result in results:
            targets = [abs(result) * scale for scale in scales if result]
            if any(abs(claim.value - t) <= claim.margin for t in targets):
                break
            if any(abs(claim.value - t) <= NEAR_MISS * t for t in targets):
                true = min(targets, key=lambda t: abs(claim.value - t))
                problems.append(
                    f'Calculation "{calculation[:120]}" gives {true:.6g}, but the answer says {found}. '
                    "State the figure your calculation gives, rounded as the question asks."
                )
                break
    return problems


def unsupported_figures(
    answer: str, passages: list[SourcePassage], absent: set[str], results: Sequence[float] = ()
) -> set[str]:
    """Figures in no cited passage that also aren't worked out from figures the answer shows.

    A calculation needs its inputs on the page, as the rules ask, so it can be checked. Limiting it
    to the answer's own figures matters: a passage has enough numbers to reach almost any result.
    `results` come from `calculated`, whose inputs are checked against the cited quotes.
    """
    source = "\n".join(passage.content for passage in passages)
    numbers = [figure(found, found).value for found in ANY_NUMBER.findall(source)]
    # shortcut: any matching number backs a percent, because table cells often drop the "%" sign.
    in_thousands = [
        figure(found, found, 1e3).value
        for passage in passages
        if THOUSANDS.search(passage.content)
        for found in ANY_NUMBER.findall(passage.content)
    ]
    amounts = [f.value for f in amounts_in(source)] + numbers + [n * TABLE_UNIT for n in numbers] + in_thousands
    inputs = [f for f in amounts_in(answer) + table_figures_in(answer) if f.value]
    percents = percents_in(answer)
    worked = [abs(result) * scale for result in results for scale in RESULT_SCALES]
    missing = {
        f.text
        for f in table_figures_in(answer)
        if f.text in absent and not is_sum_or_difference(f, inputs) and not is_stated(f, worked)
    }
    missing |= {
        f.text
        for f in amounts_in(answer)
        if "," not in f.text and not is_stated(f, amounts) and not is_sum_or_difference(f, inputs) and not is_stated(f, worked)
    }
    # No guessing from pairs here: a wrong "1.9x" matched $5.9B / $3.0B elsewhere in the answer.
    stated_ratios = [f.value for f in ratios_in(source)]
    missing |= {f.text for f in ratios_in(answer) if not is_stated(f, worked + stated_ratios)}
    return missing | {
        f.text
        for f in percents
        if not is_stated(f, numbers)
        and not is_share_or_growth(f, inputs)
        and not is_sum_or_difference(f, percents)
        and not is_stated(f, worked)
    }


def figure_problems(
    answer: str,
    cited: dict[int, SourcePassage],
    refusal: bool,
    results: Sequence[tuple[str, float]] = (),
    steps: Sequence[float] = (),
) -> tuple[list[str], set[str]]:
    """The problems, and the figures in no cited passage. `steps` back figures; `results` are reported."""
    absent = set(FILING_FIGURE.findall(answer)) - figures_in(list(cited.values()))
    problems = misplaced_figures(answer, cited, skip=absent)
    if missing := unsupported_figures(answer, list(cited.values()), absent, steps):
        listed = ", ".join(sorted(missing))
        fix = (
            "Search for the passage that states each one and cite it, or remove it and anything calculated from it. "
            "If you calculated it, put the working in `calculations`, using numbers copied from your quotes."
        )
        # Telling a refusal to search sent the model hunting for out-of-range years until the limit.
        if refusal:
            fix = (
                "This answer declares insufficient evidence, so remove them and anything calculated from them, "
                "or cite a passage you already have that states them. Do not search again for them."
            )
        # Code is the calculator, so giving the true result turns blind retries into one correction.
        if results:
            fix += " Your calculations give: " + "; ".join(f"{text} = {value:.6g}" for text, value in results) + "."
        problems.append(f"These figures are in no cited passage: {listed}. {fix}")
    return problems, missing


def without_sentences(answer: str, figures: frozenset[str]) -> str:
    """The answer minus every sentence that states one of the figures, keeping its line breaks."""
    lines = []
    for line in answer.splitlines():
        sentences = [s for s in re.split(r"(?<=[.!?])\s+", line) if not any(f in s for f in figures)]
        if kept := " ".join(sentences).strip():
            lines.append(kept)
    return "\n".join(lines) or NEUTRAL_REFUSAL


MAX_CHART_BARS = 12


def checked_chart(chart: Chart | None, citations: list[Citation]) -> Chart | None:
    """The chart if every bar's value is written in the quote it cites, else None.

    A chart is optional, so a bad one is dropped instead of failing an answer that is otherwise sound.
    """
    if chart is None or not 2 <= len(chart.bars) <= MAX_CHART_BARS:
        return None
    quotes = {citation.number: citation.quote for citation in citations}
    for bar in chart.bars:
        quote = quotes.get(bar.citation)
        if quote is None or bar.value < 0:
            return None
        written = {float(n.replace(",", "")) for n in ANY_NUMBER.findall(quote)}
        if not any(math.isclose(bar.value, value) for value in written):
            return None
    return chart


def validate(
    draft: DraftAnswer, ledger: dict[uuid.UUID, SourcePassage], searches_run: int
) -> GroundedAnswer:
    """Return the grounded answer, or raise with every problem so one retry can fix them all."""
    draft = draft.model_copy(update={"answer": standard_markers(draft.answer)})
    # A citation with no marker supports nothing the reader sees, so it's dropped, not an error.
    markers = used_markers(draft.answer)
    kept = [citation for citation in draft.citations if citation.number in markers]
    forgot_markers = bool(draft.citations) and not kept and not draft.insufficient_evidence
    problems = [] if draft.answer.strip() else ["The answer is empty."]
    if forgot_markers:
        problems.append(missing_marker_problem(draft))
    else:
        problems += evidence_problems(draft.model_copy(update={"citations": kept}), searches_run)
    draft = draft.model_copy(update={"citations": kept})
    problems += marker_problems(draft)
    for citation in kept:
        problems += citation_problems(citation, ledger)
    quotes = [citation.quote for citation in kept]
    results, steps, calculation_problems = calculated(draft.calculations, quotes)
    problems += calculation_problems + misstated_results(draft.answer, results, steps, quotes)
    problems += claim_problems(draft.calculations, results, draft.answer)
    found = {citation.number: find_passage(ledger, citation.chunk_id) for citation in kept}
    # With no markers the citations were just dropped, so every figure would look unsourced and
    # send the model off to search again when it only needs to add markers.
    missing: set[str] = set()
    if not forgot_markers:
        cited = {number: p for number, p in found.items() if p}
        figure_issues, missing = figure_problems(draft.answer, cited, draft.insufficient_evidence, results, steps)
        problems += figure_issues
    if problems:
        # One problem with figures missing means the unsourced-figure problem is the only one.
        only_figures = draft.insufficient_evidence and missing and len(problems) == 1
        raise GroundingError(problems, frozenset(missing) if only_figures else frozenset())

    passages = [find_passage(ledger, citation.chunk_id) for citation in kept]
    citations = [
        citation.model_copy(update={"chunk_id": str(passage.chunk_id)})
        for citation, passage in zip(kept, passages, strict=True)
    ]
    return GroundedAnswer(
        calculations=draft.calculations,
        answer=draft.answer,
        citations=citations,
        insufficient_evidence=draft.insufficient_evidence,
        chart=checked_chart(draft.chart, kept),
        cited_passages=list({passage.chunk_id: passage for passage in passages}.values()),
    )
