"""Persistencia de checkpoints del agente."""

import os
import sqlite3
from pathlib import Path
from langgraph.checkpoint.sqlite import SqliteSaver


def create_checkpointer():
    path = Path(os.getenv(
        "AGENT_CHECKPOINT_DB",
        "data/runtime/agent_checkpoints.sqlite"
    ))

    path.parent.mkdir(parents=True, exist_ok=True)

    connection = sqlite3.connect(
        str(path),
        check_same_thread=False,
        timeout=30,
    )

    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA busy_timeout=30000")

    saver = SqliteSaver(connection)
    saver.setup()

    return saver
