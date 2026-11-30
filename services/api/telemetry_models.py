"""The `telemetry_events` table (Supabase Postgres): append-only store of telemetry events.

Eight columns. The fixed ones carry the analytical queries; `tags` holds the event's `properties`
(only the keys of its allowlist) so a new property never needs a migration. Rows are immutable facts:
nothing in the API updates or deletes them.

Envelope -> column: eventId -> event_id (unique: the idempotency key), timestamp -> timestamp,
event_type -> event_type, source -> service, userId -> user_id, sessionId -> session_id,
properties -> tags. `requestId` and `schemaVersion` are not stored.
"""

from datetime import datetime

from sqlalchemy import JSON, BigInteger, DateTime, Index, Integer
from sqlalchemy.dialects.postgresql import JSONB
from sqlmodel import Column, Field, SQLModel


class TelemetryEventRow(SQLModel, table=True):
    __tablename__ = "telemetry_events"
    __table_args__ = (
        Index("ix_telemetry_events_timestamp", "timestamp"),
        Index("ix_telemetry_events_event_type", "event_type"),
        # GIN lets `tags @> '{"office": "valencia"}'` use an index. Tests run on SQLite, where it is a plain index.
        Index("ix_telemetry_events_tags", "tags", postgresql_using="gin"),
    )

    id: int | None = Field(default=None, sa_column=Column(BigInteger().with_variant(Integer, "sqlite"), primary_key=True, autoincrement=True))
    event_id: str = Field(unique=True)
    timestamp: datetime = Field(sa_type=DateTime(timezone=True))
    event_type: str
    service: str
    user_id: str
    session_id: str
    tags: dict = Field(sa_column=Column(JSON().with_variant(JSONB, "postgresql"), nullable=False))
