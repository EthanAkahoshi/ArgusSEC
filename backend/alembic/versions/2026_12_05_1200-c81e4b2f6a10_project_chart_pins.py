"""project chart pins

Revision ID: c81e4b2f6a10
Revises: a3f1c27b9d04
Create Date: 2026-12-05 12:00:00

"""

from collections.abc import Sequence

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

# revision identifiers, used by Alembic.
revision: str = "c81e4b2f6a10"
down_revision: str | Sequence[str] | None = "a3f1c27b9d04"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

RLS_POLICY = """create policy "chart pins in own projects" on project_chart_pins for all
   using (project_id in (select id from projects where user_id = auth.uid()))
   with check (project_id in (select id from projects where user_id = auth.uid()))"""


def upgrade() -> None:
    op.create_table(
        "project_chart_pins",
        sa.Column(
            "id", sa.Uuid(), server_default=sa.text("gen_random_uuid()"), nullable=False
        ),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("thread_id", sa.Uuid(), nullable=True),
        sa.Column("message_id", sa.Uuid(), nullable=True),
        sa.Column("chart", postgresql.JSONB(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["thread_id"], ["chat_threads.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["message_id"], ["chat_messages.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "project_id", "message_id", name="project_chart_pins_unique_message"
        ),
    )
    op.execute("alter table project_chart_pins enable row level security")
    op.execute(RLS_POLICY)


def downgrade() -> None:
    # Dropping the table drops its constraints and policy too.
    op.drop_table("project_chart_pins")
