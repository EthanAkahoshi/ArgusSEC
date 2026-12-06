"""filing requests, company names, private filings and PDF uploads

Revision ID: c7e2a9f4b1d6
Revises: c81e4b2f6a10
Create Date: 2026-12-05 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# Before: every signed-in user could read every filing over Supabase's REST API.
OLD_READ_POLICIES = [
    """create policy "signed-in users read filings" on source_documents for select
       to authenticated using (true)""",
    """create policy "signed-in users read chunks" on document_chunks for select
       to authenticated using (true)""",
]
# Shared filings (owner_id null) plus the user's own; the same rule as app.retrieval.queries.visible_to.
READ_POLICIES = [
    """create policy "signed-in users read shared and own filings" on source_documents for select
       to authenticated using (owner_id is null or owner_id = auth.uid())""",
    """create policy "signed-in users read chunks of shared and own filings" on document_chunks
       for select to authenticated using (document_id in (
           select id from source_documents where owner_id is null or owner_id = auth.uid()))""",
]

# Required of every 10-K row; uploads leave them null (source_documents_sec_fields).
SEC_FIELDS = ("accession_number", "ticker", "cik", "form", "fiscal_year", "filing_date", "source_url")

# revision identifiers, used by Alembic.
revision: str = "c7e2a9f4b1d6"
down_revision: str | Sequence[str] | None = "c81e4b2f6a10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("source_documents", sa.Column("company", sa.Text(), nullable=True))
    # Filings users add belong to them; null is the shared corpus.
    op.add_column("source_documents", sa.Column("owner_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        "source_documents_owner_id_fkey",
        "source_documents",
        "profiles",
        ["owner_id"],
        ["id"],
        ondelete="CASCADE",
    )
    op.create_index("ix_source_documents_owner_id", "source_documents", ["owner_id"])
    # Uploaded PDFs share the table, so search, reads and citations stay one path.
    op.add_column("source_documents", sa.Column("kind", sa.Text(), server_default="sec_10k", nullable=False))
    op.add_column("source_documents", sa.Column("title", sa.Text(), nullable=True))
    op.add_column("source_documents", sa.Column("page_count", sa.Integer(), nullable=True))
    for field in SEC_FIELDS:
        op.alter_column("source_documents", field, nullable=True)
    op.create_check_constraint("source_documents_kind", "source_documents", "kind in ('sec_10k', 'upload')")
    op.create_check_constraint(
        "source_documents_sec_fields",
        "source_documents",
        "kind <> 'sec_10k' or (" + " and ".join(f"{field} is not null" for field in SEC_FIELDS) + ")",
    )
    op.create_check_constraint(
        "source_documents_upload_fields",
        "source_documents",
        "kind <> 'upload' or (owner_id is not null and title is not null and page_count is not null)",
    )
    # The same 10-K may exist once shared and once per user. Postgres 15+ (Supabase runs 15).
    # Partial: uploads have no accession number, and NULLS NOT DISTINCT would make them collide.
    op.drop_constraint("source_documents_accession_number_key", "source_documents", type_="unique")
    op.execute(
        "create unique index source_documents_accession_owner_key on source_documents"
        " (accession_number, owner_id) nulls not distinct where kind = 'sec_10k'"
    )
    op.execute('drop policy "signed-in users read filings" on source_documents')
    op.execute('drop policy "signed-in users read chunks" on document_chunks')
    for policy in READ_POLICIES:
        op.execute(policy)

    op.create_table(
        "filing_requests",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("kind", sa.Text(), server_default="sec_10k", nullable=False),
        sa.Column("ticker", sa.Text(), nullable=True),
        sa.Column("fiscal_year", sa.Integer(), nullable=True),
        # Uploads: the id the document gets when ingest succeeds; it also names the stored PDF.
        sa.Column("document_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.Text(), nullable=True),
        sa.Column("status", sa.Text(), server_default="queued", nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.Column("requested_by", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "updated_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "status in ('queued', 'running', 'done', 'failed')", name="filing_requests_status"
        ),
        sa.CheckConstraint(
            "(kind = 'sec_10k' and ticker is not null and fiscal_year is not null)"
            " or (kind = 'upload' and document_id is not null and title is not null)",
            name="filing_requests_kind_fields",
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_filing_requests_requested_by", "filing_requests", ["requested_by"])
    op.create_index(
        "filing_requests_one_active",
        "filing_requests",
        ["requested_by", "ticker", "fiscal_year"],
        unique=True,
        postgresql_where=sa.text("status in ('queued', 'running')"),
    )

    # The backend writes with the service role; signed-in users may only read their own requests.
    op.execute("alter table filing_requests enable row level security")
    op.execute(
        """create policy "own filing requests" on filing_requests for select
           using (requested_by = auth.uid())"""
    )


def downgrade() -> None:
    # Dropping the table drops its indexes and policy too.
    op.drop_table("filing_requests")
    op.execute('drop policy "signed-in users read shared and own filings" on source_documents')
    op.execute('drop policy "signed-in users read chunks of shared and own filings" on document_chunks')
    for policy in OLD_READ_POLICIES:
        op.execute(policy)
    # Private copies would break the old one-row-per-accession rule, so they go first. Every
    # upload is private, so this removes them too (their PDFs stay in UPLOADS_DIR).
    op.execute("delete from source_documents where owner_id is not null")
    op.drop_index("source_documents_accession_owner_key", "source_documents")
    op.create_unique_constraint(
        "source_documents_accession_number_key", "source_documents", ["accession_number"]
    )
    for name in ("source_documents_upload_fields", "source_documents_sec_fields", "source_documents_kind"):
        op.drop_constraint(name, "source_documents", type_="check")
    for field in SEC_FIELDS:
        op.alter_column("source_documents", field, nullable=False)
    op.drop_column("source_documents", "page_count")
    op.drop_column("source_documents", "title")
    op.drop_column("source_documents", "kind")
    op.drop_index("ix_source_documents_owner_id", "source_documents")
    op.drop_column("source_documents", "owner_id")
    op.drop_column("source_documents", "company")
