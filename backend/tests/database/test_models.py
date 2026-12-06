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
        "projects",
        "project_pins",
        "project_chart_pins",
        "filing_requests",
    }


def test_deleting_a_project_keeps_threads_and_removes_pins() -> None:
    dialect = postgresql.dialect()
    threads = str(CreateTable(Base.metadata.tables["chat_threads"]).compile(dialect=dialect))
    pins = str(CreateTable(Base.metadata.tables["project_pins"]).compile(dialect=dialect))

    assert "FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE SET NULL" in threads
    assert "FOREIGN KEY(project_id) REFERENCES projects (id) ON DELETE CASCADE" in pins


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


def test_source_documents_are_shared_or_owned_once_per_user() -> None:
    table = Base.metadata.tables["source_documents"]
    dialect = postgresql.dialect()
    ddl = str(CreateTable(table).compile(dialect=dialect))
    indexes = " ".join(str(CreateIndex(i).compile(dialect=dialect)) for i in table.indexes)

    assert "owner_id UUID," in ddl
    assert "FOREIGN KEY(owner_id) REFERENCES profiles (id) ON DELETE CASCADE" in ddl
    # NULL owner is the shared corpus, so two shared copies must still collide.
    assert "UNIQUE NULLS NOT DISTINCT (accession_number, owner_id)" in ddl
    assert "UNIQUE (accession_number)" not in ddl
    assert "ON source_documents (owner_id)" in indexes
