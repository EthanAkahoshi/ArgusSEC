"""projects and pins

Revision ID: a3f1c27b9d04
Revises: 5dc0d4a6fdf3
Create Date: 2026-11-04 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "a3f1c27b9d04"
down_revision: str | Sequence[str] | None = "5dc0d4a6fdf3"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RLS_POLICIES = [
    """create policy "own projects" on projects for all
       using (user_id = auth.uid()) with check (user_id = auth.uid())""",
    """create policy "pins in own projects" on project_pins for all
       using (project_id in (select id from projects where user_id = auth.uid()))
       with check (project_id in (select id from projects where user_id = auth.uid()))""",
]


def upgrade() -> None:
    op.create_table(
        "projects",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.Text(), nullable=False),
        sa.Column("notes", sa.Text(), server_default="", nullable=False),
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
        sa.ForeignKeyConstraint(["user_id"], ["profiles.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_projects_user_id", "projects", ["user_id"])

    op.create_table(
        "project_pins",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("chunk_id", sa.Uuid(), nullable=True),
        sa.Column("thread_id", sa.Uuid(), nullable=True),
        sa.Column("quote", sa.Text(), nullable=False),
        sa.Column("company", sa.Text(), nullable=False),
        sa.Column("filing", sa.Text(), nullable=False),
        sa.Column("location", sa.Text(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["chunk_id"], ["document_chunks.id"], ondelete="SET NULL"
        ),
        sa.ForeignKeyConstraint(["thread_id"], ["chat_threads.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "project_pins_unique_quote",
        "project_pins",
        ["project_id", "chunk_id", sa.text("md5(quote)")],
        unique=True,
    )

    op.add_column("chat_threads", sa.Column("project_id", sa.Uuid(), nullable=True))
    op.create_index("ix_chat_threads_project_id", "chat_threads", ["project_id"])
    op.create_foreign_key(
        "chat_threads_project_id_fkey",
        "chat_threads",
        "projects",
        ["project_id"],
        ["id"],
        ondelete="SET NULL",
    )

    for table in ["projects", "project_pins"]:
        op.execute(f"alter table {table} enable row level security")
    for policy in RLS_POLICIES:
        op.execute(policy)


def downgrade() -> None:
    op.drop_constraint("chat_threads_project_id_fkey", "chat_threads", type_="foreignkey")
    op.drop_index("ix_chat_threads_project_id", table_name="chat_threads")
    op.drop_column("chat_threads", "project_id")
    # Dropping the tables drops their indexes and policies too.
    op.drop_table("project_pins")
    op.drop_table("projects")
