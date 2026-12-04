"""Add supply expiry date for expiry telemetry.

Revision ID: 0004_supply_expiry_date
Revises: 0003_telemetry_events
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0004_supply_expiry_date"
down_revision: Union[str, Sequence[str], None] = "0003_telemetry_events"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.add_column(
        "medical_supplies",
        sa.Column("expiry_date", sa.Date(), nullable=True),
    )


def downgrade() -> None:
    raise RuntimeError(
        "Downgrading the expiry-date revision could discard supply compliance data. "
        "Use a reviewed forward migration."
    )
