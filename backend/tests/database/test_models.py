from sqlalchemy.dialects import postgresql
from sqlalchemy.schema import CreateIndex, CreateTable

from app.database.models import Base


def test_all_tables_registered() -> None:
    assert set(Base.metadata.tables) == {
        "profiles",
        "chat_threads",
        "chat_messages",
        "message_citations",
        "source_documents",
        "document_chunks",
    }


def test_document_chunks_compiles_for_postgres() -> None:
    table = Base.metadata.tables["document_chunks"]
    dialect = postgresql.dialect()
    ddl = str(CreateTable(table).compile(dialect=dialect))
    indexes = " ".join(
        str(CreateIndex(i).compile(dialect=dialect)) for i in table.indexes
    )

    assert "VECTOR(1536)" in ddl
    assert "GENERATED ALWAYS AS (to_tsvector('english', content)) STORED" in ddl
    assert "USING hnsw (embedding vector_cosine_ops)" in indexes
    assert "USING gin (search_vector)" in indexes
