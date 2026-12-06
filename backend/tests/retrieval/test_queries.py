import asyncio
import uuid

import pytest
from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.database.models import DocumentChunk
from app.retrieval import queries
from app.retrieval.bm25 import CorpusStats
from app.retrieval.queries import (
    SourcePassage,
    _filtered,
    bm25_candidates,
    fetch_neighbors,
    fetch_passages,
    keyword_search,
    keyword_terms,
    or_tsquery,
    semantic_search,
)

ALICE = uuid.uuid4()
SHARED_ONLY = "WHERE source_documents.owner_id IS NULL"
SHARED_OR_OWN = "source_documents.owner_id IS NULL OR source_documents.owner_id = %(owner_id_1)s"


def compile_sql(statement) -> str:
    return str(
        statement.compile(
            dialect=postgresql.dialect(), compile_kwargs={"literal_binds": True}
        )
    )


def test_or_tsquery_swaps_and_for_or_on_the_stemmed_query():
    # Bound params: SQLAlchemy can't render a REGCONFIG ('english') literal inline.
    compiled = select(or_tsquery("Apple iPhone revenue")).compile(
        dialect=postgresql.dialect()
    )
    sql = str(compiled)
    assert "CAST(replace(CAST(plainto_tsquery(" in sql and "AS TSQUERY)" in sql
    assert list(compiled.params.values()) == [
        "english",
        "Apple iPhone revenue",
        "&",
        "|",
    ]


def test_filters_only_when_given():
    unfiltered = compile_sql(_filtered(select(DocumentChunk.id), None, None))
    assert "JOIN source_documents" in unfiltered
    # Only the access rule (without a user, the shared corpus) and the 10-Ks, never uploads.
    assert unfiltered.endswith(f"{SHARED_ONLY} AND source_documents.kind = 'sec_10k'")

    filtered = compile_sql(_filtered(select(DocumentChunk.id), ["NVDA"], [2024, 2025]))
    assert "source_documents.ticker IN ('NVDA')" in filtered
    assert "source_documents.fiscal_year IN (2024, 2025)" in filtered


def test_bm25_candidates_read_counts_from_the_tsvector():
    # Bound params, as above: REGCONFIG can't be rendered inline.
    sql = str(
        bm25_candidates("additions to property", ["MSFT"], [2024]).compile(
            dialect=postgresql.dialect()
        )
    )
    # Correlated: each subquery unnests the outer row's tsvector.
    assert sql.count("FROM unnest(document_chunks.search_vector) AS u") == 2
    assert "cardinality(" in sql
    assert "jsonb_object_agg(" in sql
    assert "tsvector_to_array(to_tsvector(" in sql
    assert sql.endswith("ORDER BY document_chunks.id")
    assert "source_documents.ticker IN" in sql
    assert "source_documents.fiscal_year IN" in sql

    unfiltered = str(
        bm25_candidates("additions", None, None).compile(dialect=postgresql.dialect())
    )
    assert "source_documents.ticker" not in unfiltered
    assert "source_documents.fiscal_year" not in unfiltered


def test_keyword_terms_drop_years_but_keep_product_names():
    terms = keyword_terms(
        "NVIDIA H100 demand from fiscal 2021-2025 (Microsoft 365)", filtered_by_year=True
    )
    assert terms.split() == [
        "NVIDIA",
        "H100",
        "demand",
        "from",
        "-",
        "(Microsoft",
        "365)",
    ]


def test_location_is_serialized_and_falls_back_to_the_section():
    fields = {
        "chunk_id": "00000000-0000-0000-0000-000000000001",
        "document_id": "00000000-0000-0000-0000-000000000002",
        "chunk_index": 1,
        "ticker": "GOOGL",
        "fiscal_year": 2024,
        "form": "10-K",
        "filing_date": "2025-02-04",
        "source_url": "https://www.sec.gov/x.htm",
        "content": "text",
    }
    paged = SourcePassage(**fields, section="Item 7.", page=23)
    unpaged = SourcePassage(**fields, section="Item 7.", page=None)
    bare = SourcePassage(**fields, section=None, page=None)
    assert paged.model_dump()["location"] == "p. 23"
    assert unpaged.model_dump()["location"] == "Item 7."
    assert bare.model_dump()["location"] == ""


@pytest.mark.parametrize(
    ("query", "by_ticker", "expected"),
    [
        ("additions to property and equipment fiscal 2024", False, "additions to property and equipment"),
        ("What were Microsoft's additions in fiscal year 2025?", True, "What were additions in ?"),
        ("Microsoft’s capital expenditures", True, "capital expenditures"),
        ("Microsoft capital expenditures", False, "Microsoft capital expenditures"),
        ("H100 export rules", True, "H100 export rules"),
        ("Google Cloud revenue", True, "Google Cloud revenue"),
        ("fiscal 2024", True, "fiscal 2024"),
        ("ASU 2023-07 adoption", False, "ASU 2023-07 adoption"),
        ("Section 301 tariffs", False, "Section 301 tariffs"),
        ("401(k) matching 2024", False, "401(k) matching"),
    ],
)
def test_keyword_terms_drops_words_the_filters_cover(query, by_ticker, expected):
    assert keyword_terms(query, filtered_by_ticker=by_ticker, filtered_by_year=True) == expected


@pytest.mark.parametrize(
    ("query", "expected"),
    [
        ("employees as of December 31, 2024", "employees as of December 31, 2024"),
        ("revenue fiscal year 2025", "revenue 2025"),
        ("fiscal 2024", "2024"),
    ],
)
def test_keyword_terms_keep_years_without_a_year_filter(query, expected):
    assert keyword_terms(query) == expected


class Recorder:
    """An AsyncConnection that records each statement's SQL and bound values and finds nothing."""

    def __init__(self) -> None:
        self.statements = []

    async def execute(self, statement):
        compiled = statement.compile(dialect=postgresql.dialect())
        self.statements.append((str(compiled), list(compiled.params.values())))
        return Nothing()

    scalars = execute


class Nothing:
    def all(self):
        return []

    def __iter__(self):
        return iter([])


def recorded(call) -> list[tuple[str, list]]:
    connection = Recorder()
    asyncio.run(call(connection))
    return [(sql, params) for sql, params in connection.statements if "source_documents" in sql]


@pytest.fixture
def stats(monkeypatch):
    monkeypatch.setattr(queries, "_stats", CorpusStats(10, 5.0, {}))


SEARCHES = {
    "semantic": lambda user: lambda c: semantic_search(c, [0.0] * 3, 5, None, None, user),
    "keyword": lambda user: lambda c: keyword_search(c, "revenue", 5, None, None, user),
    "passages": lambda user: lambda c: fetch_passages(c, [uuid.uuid4()], user),
    "neighbors": lambda user: lambda c: fetch_neighbors(c, uuid.uuid4(), 3, 3, user),
}


@pytest.mark.parametrize("path", SEARCHES)
def test_every_read_sees_the_shared_corpus_and_only_the_users_own(stats, path):
    # In the WHERE of the query itself, so it applies before ORDER BY ... LIMIT takes the top k.
    [(sql, params)] = recorded(SEARCHES[path](ALICE))
    assert SHARED_OR_OWN in sql and ALICE in params
    [(sql, params)] = recorded(SEARCHES[path](None))
    assert SHARED_ONLY in sql and "owner_id =" not in sql


def test_upload_search_covers_only_uploads_and_the_titles_asked_for(stats):
    sql = compile_sql(_filtered(select(DocumentChunk.id), None, None, ALICE, "upload", ["Lease 2024"]))
    assert "source_documents.kind = 'upload'" in sql
    assert "source_documents.title IN ('Lease 2024')" in sql
    assert SHARED_OR_OWN.replace("%(owner_id_1)s", f"'{ALICE}'") in sql.replace("::UUID", "")
    [(sql, params)] = recorded(lambda c: keyword_search(c, "rent", 5, None, None, ALICE, "upload", ["Lease 2024"]))
    assert "source_documents.kind = %(kind_1)s" in sql and "upload" in params and ALICE in params


def test_corpus_stats_leave_uploads_out():
    connection = Recorder()
    queries._stats = None
    try:
        asyncio.run(queries.corpus_stats(connection))
    except AttributeError:
        pass  # Recorder finds nothing; only the SQL matters here.
    finally:
        queries._stats = None
    frequencies, totals = (sql for sql, _ in connection.statements)
    assert "where document_id in (select id from source_documents where kind = ''sec_10k'')" in frequencies
    assert "where document_id in (select id from source_documents where kind = 'sec_10k')" in totals


def test_an_upload_passage_is_labelled_by_title_and_page():
    upload = SourcePassage(
        chunk_id=uuid.uuid4(), document_id=uuid.uuid4(), chunk_index=0, kind="upload", title="Lease 2024",
        ticker=None, fiscal_year=None, form=None, filing_date=None, section=None, page=3, source_url=None, content="x",
    )
    assert (upload.label, upload.location) == ('"Lease 2024"', "p. 3")
