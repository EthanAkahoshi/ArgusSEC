from sqlalchemy import select
from sqlalchemy.dialects import postgresql

from app.database.models import DocumentChunk
from app.retrieval.queries import _filtered, keyword_terms, or_tsquery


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


def test_keyword_terms_drop_standalone_numbers_but_keep_product_names():
    terms = keyword_terms("NVIDIA H100 demand from fiscal 2021-2025 (Microsoft 365)")
    assert terms.split() == [
        "NVIDIA",
        "H100",
        "demand",
        "from",
        "fiscal",
        "-",
        "(Microsoft",
        ")",
    ]
