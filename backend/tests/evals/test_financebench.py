import uuid
from collections import Counter

from app.retrieval import bm25
from evals.financebench import (
    Store,
    evidence_pages,
    hits_evidence,
    instructions,
    keyword_ranking,
    phrase_text,
    words,
)


def store_with(texts: dict[str, str]) -> tuple[Store, dict[str, uuid.UUID]]:
    ids = {name: uuid.uuid4() for name in texts}
    tokens = {ids[name]: words(text) for name, text in texts.items()}
    counts = {chunk_id: Counter(t) for chunk_id, t in tokens.items()}
    lengths = [len(t) for t in tokens.values()]
    frequency = Counter(word for c in counts.values() for word in c)
    store = Store(
        passages={}, doc_of={ids[n]: "DOC" for n in texts}, pages={ids[n]: [i + 1] for i, n in enumerate(texts)},
        order={"DOC": list(ids.values())}, titles={}, vectors={}, counts=counts,
        joined={ids[name]: phrase_text(text) for name, text in texts.items()},
        stats=bm25.CorpusStats(len(lengths), sum(lengths) / len(lengths), dict(frequency)),
    )
    return store, ids


def test_instructions_drop_the_five_company_rule():
    text = instructions()
    assert "Search once for a company outside these five" not in text
    assert "search_filings" not in text
    assert "`document`" in text


def test_keyword_ranking_puts_the_phrase_first():
    store, ids = store_with({
        "scattered": "capital and other spending on property, plus capital leases",
        "phrase": "Capital spending | (4,625) | (4,240)",
        "unrelated": "dividends paid to shareholders",
    })
    ranking = keyword_ranking(store, "capital spending", list(ids.values()))
    assert ranking[0] == ids["phrase"]
    assert ids["unrelated"] not in ranking


def test_evidence_pages_are_one_based():
    wanted = evidence_pages({"evidence": [{"doc_name": "DOC", "evidence_page_num": 0}]})
    assert wanted == {("DOC", 1)}
    store, ids = store_with({"first": "a b", "second": "c d"})
    assert hits_evidence(store, [ids["first"]], wanted)
    assert not hits_evidence(store, [ids["second"]], wanted)

