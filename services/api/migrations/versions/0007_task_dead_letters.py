"""Persist terminal Celery task failures for the dead-letter queue."""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0007_task_dead_letters"
down_revision: Union[str, Sequence[str], None] = "0006_nightly_job_runs"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "task_dead_letters",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("task_id", sa.String(length=255),
                  nullable=False, unique=True),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=False),
        sa.Column(
            "failed_at", sa.DateTime(timezone=True), nullable=False,
            server_default=sa.text("now()"),
        ),
        sa.CheckConstraint(
            "attempt >= 1", name="ck_task_dead_letters_attempt"),
    )
    op.create_index("ix_task_dead_letters_failed_at",
                    "task_dead_letters", ["failed_at"])


def downgrade() -> None:
    op.drop_index("ix_task_dead_letters_failed_at",
                  table_name="task_dead_letters")
    op.drop_table("task_dead_letters")
