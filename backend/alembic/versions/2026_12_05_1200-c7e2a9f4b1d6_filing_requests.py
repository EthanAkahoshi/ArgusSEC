"""filing requests and company names

Revision ID: c7e2a9f4b1d6
Revises: c81e4b2f6a10
Create Date: 2026-12-05 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c7e2a9f4b1d6"
down_revision: str | Sequence[str] | None = "c81e4b2f6a10"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column("source_documents", sa.Column("company", sa.Text(), nullable=True))

    op.create_table(
        "filing_requests",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("ticker", sa.Text(), nullable=False),
        sa.Column("fiscal_year", sa.Integer(), nullable=False),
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
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_filing_requests_requested_by", "filing_requests", ["requested_by"])
    op.create_index(
        "filing_requests_one_active",
        "filing_requests",
        ["ticker", "fiscal_year"],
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
    op.drop_column("source_documents", "company")
