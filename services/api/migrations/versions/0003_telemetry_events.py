"""Add append-only telemetry event storage.

Revision ID: 0003_telemetry_events
Revises: 0002_incident_manager
Create Date: 2026-12-03
"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "0003_telemetry_events"
down_revision: Union[str, Sequence[str], None] = "0002_incident_manager"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "telemetry_events",
        sa.Column(
            "id",
            sa.Uuid(),
            server_default=sa.text("gen_random_uuid()"),
            nullable=False,
        ),
        sa.Column("timestamp", sa.DateTime(timezone=True), nullable=False),
        sa.Column("service", sa.Text(), nullable=False),
        sa.Column("event_type", sa.Text(), nullable=False),
        sa.Column("level", sa.Text(), server_default="info", nullable=False),
        sa.Column("value", sa.Numeric(), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
        sa.Column(
            "tags",
            postgresql.JSONB(astext_type=sa.Text()),
            server_default=sa.text("'{}'::jsonb"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_telemetry_events_timestamp",
                    "telemetry_events", ["timestamp"])
    op.create_index("ix_telemetry_events_event_type",
                    "telemetry_events", ["event_type"])
    op.create_index(
        "ix_telemetry_events_tags",
        "telemetry_events",
        ["tags"],
        postgresql_using="gin",
    )


def downgrade() -> None:
    raise RuntimeError(
        "Telemetry events are immutable; use a reviewed forward migration instead of dropping stored events."
    )
