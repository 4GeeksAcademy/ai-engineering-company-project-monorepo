"""Add business performance reporting tables.

Revision ID: 0005_reporting_pipeline
Revises: 0004_supply_expiry_date
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0005_reporting_pipeline"
down_revision: Union[str, Sequence[str], None] = "0004_supply_expiry_date"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.execute("CREATE SCHEMA IF NOT EXISTS reporting")
    op.create_table(
        "monthly_clinic_supply_performance",
        sa.Column("id", postgresql.UUID(as_uuid=True), nullable=False,
                  server_default=sa.text("gen_random_uuid()")),
        sa.Column("clinic_id", sa.Text(), nullable=False),
        sa.Column("country", sa.Text(), nullable=False),
        sa.Column("month_start", sa.Date(), nullable=False),
        sa.Column("total_supply_cost", sa.Numeric(),
                  nullable=False, server_default=sa.text("0")),
        sa.Column("supply_consumption_count", sa.Integer(),
                  nullable=False, server_default=sa.text("0")),
        sa.Column("critical_stockout_count", sa.Integer(),
                  nullable=False, server_default=sa.text("0")),
        sa.Column("expiry_risk_count", sa.Integer(),
                  nullable=False, server_default=sa.text("0")),
        sa.Column("currency", sa.Text(), nullable=False),
        sa.Column("computed_at", sa.DateTime(timezone=True),
                  nullable=False, server_default=sa.text("now()")),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("clinic_id", "month_start",
                            name="uq_monthly_clinic_supply_performance_clinic_month"),
        schema="reporting",
    )
    op.create_table(
        "pipeline_runs",
        sa.Column("run_id", postgresql.UUID(as_uuid=True),
                  nullable=False, server_default=sa.text("gen_random_uuid()")),
        sa.Column("started_at", sa.DateTime(timezone=True),
                  nullable=False, server_default=sa.text("now()")),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("window_end", sa.DateTime(timezone=True), nullable=False),
        sa.Column("status", sa.Text(), nullable=False),
        sa.Column("checkpoint", sa.Text(), nullable=False),
        sa.Column("records_processed", sa.Integer(),
                  nullable=False, server_default=sa.text("0")),
        sa.Column("rows_loaded", sa.Integer(), nullable=False,
                  server_default=sa.text("0")),
        sa.Column("deduplicated_event_count", sa.Integer(),
                  nullable=False, server_default=sa.text("0")),
        sa.Column("trigger_type", sa.Text(), nullable=False),
        sa.Column("error", sa.Text(), nullable=True),
        sa.PrimaryKeyConstraint("run_id"),
        schema="reporting",
    )


def downgrade() -> None:
    raise RuntimeError(
        "Downgrading reporting tables would discard board-performance audit data. Use a reviewed forward migration.")
