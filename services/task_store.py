from datetime import datetime, timezone

from sqlalchemy import Column, DateTime, Integer, MetaData, String, Table, Text, UniqueConstraint, select
from sqlalchemy.exc import IntegrityError

from services.database import get_engine


metadata = MetaData()
task_requests = Table(
    "async_task_requests", metadata,
    Column("task_id", String(36), primary_key=True),
    Column("owner_id", String(255), nullable=False),
    Column("created_at", DateTime(timezone=True), nullable=False),
)
dead_letter_queue = Table(
    "async_task_dead_letters", metadata,
    Column("id", Integer, primary_key=True, autoincrement=True),
    Column("task_id", String(36), nullable=False),
    Column("attempt", Integer, nullable=False),
    Column("error_message", Text, nullable=False),
    Column("failed_at", DateTime(timezone=True), nullable=False),
    UniqueConstraint("task_id", "attempt",
                     name="uq_async_dead_letter_attempt"),
)


def register_task(task_id, owner_id):
    with get_engine().begin() as connection:
        connection.execute(task_requests.insert().values(
            task_id=task_id, owner_id=str(owner_id), created_at=datetime.now(timezone.utc),
        ))


def task_belongs_to(task_id, owner_id):
    with get_engine().connect() as connection:
        return connection.execute(select(task_requests.c.task_id).where(
            task_requests.c.task_id == task_id,
            task_requests.c.owner_id == str(owner_id),
        )).first() is not None


def record_dead_letter(task_id, attempt, error_message):
    try:
        with get_engine().begin() as connection:
            connection.execute(dead_letter_queue.insert().values(
                task_id=task_id, attempt=attempt, error_message=error_message,
                failed_at=datetime.now(timezone.utc),
            ))
    except IntegrityError:
        with get_engine().connect() as connection:
            existing = connection.execute(select(dead_letter_queue.c.task_id).where(
                dead_letter_queue.c.task_id == task_id,
                dead_letter_queue.c.attempt == attempt,
            )).first()
        if existing is None:
            raise
