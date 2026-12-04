"""Add nightly orchestration job run records.

Revision ID: 0006_nightly_job_runs
Revises: 0005_reporting_pipeline
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0006_nightly_job_runs"
down_revision: Union[str, Sequence[str], None] = "0005_reporting_pipeline"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "job_runs",
        sa.Column("id", sa.Uuid(), nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("job_name", sa.Text(), nullable=False),
        sa.Column("target_date", sa.Date(), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False,
                  server_default=sa.text("now()")),
        sa.CheckConstraint(
            "status IN ('pending', 'processing', 'completed', 'failed')",
            name="ck_job_runs_status",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("job_name", "target_date",
                            name="uq_job_runs_job_name_target_date"),
    )
    op.create_index(
        "ix_job_runs_job_name_target_date",
        "job_runs",
        ["job_name", "target_date"],
    )


def downgrade() -> None:
    raise RuntimeError(
        "Nightly job audit records must not be discarded; use a reviewed "
        "forward migration instead of downgrading."
    )
