"""Celery application shared by the API producer and independent workers."""

from __future__ import annotations

import os

from celery import Celery

REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")

app = Celery(
    "healthcore",
    broker=REDIS_URL,
    backend=REDIS_URL,
    include=["services.queue_tasks"],
)
app.conf.update(
    task_track_started=True,
    worker_send_task_events=True,
    task_send_sent_event=True,
    task_acks_late=True,
    task_reject_on_worker_lost=True,
    task_time_limit=900,
    task_soft_time_limit=840,
    result_expires=86400,
    worker_prefetch_multiplier=1,
    task_publish_retry=False,
    broker_connection_timeout=0.5,
    broker_transport_options={
        "visibility_timeout": 1800,
        "socket_connect_timeout": 0.5,
        "socket_timeout": 0.5,
    },
    task_routes={"healthcore.run_reporting_pipeline": {"queue": "celery"}},
)
