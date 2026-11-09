import pytest
from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.database.models import DocumentChunk
from app.retrieval.queries import (
    SourcePassage,
    _filtered,
    bm25_candidates,
    keyword_terms,
    or_tsquery,
)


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
    assert "WHERE" not in unfiltered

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
