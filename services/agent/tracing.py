"""Registro de ejecuciones del agente."""

import json
from time import perf_counter
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4

from services.agent.graph import agent_graph

TRACE_DIR = Path("data/eval/agent_traces")


def run_agent(question: str):
    started = perf_counter()
    run_id = str(uuid4())

    config = {
        "configurable": {
            "thread_id": run_id
        }
    }

    trace = {
        "run_id": run_id,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "steps": [],
        "status": "running",
    }

    TRACE_DIR.mkdir(parents=True, exist_ok=True)

    try:
        for event in agent_graph.stream(
            {"question": question},
            config=config,
            stream_mode="updates",
        ):
            for node, output in event.items():
                trace["steps"].append({
                    "node": node,
                    "output": output,
                })

        state = agent_graph.get_state(config)

        trace["answer"] = state.values.get("answer", "")
        trace["status"] = "completed"

        trace['total_duration_ms'] = round(
            (perf_counter() - started) * 1000, 3
        )

        return trace

    except Exception as exc:
        trace["status"] = "failed"
        trace["error"] = type(exc).__name__
        raise

    finally:
        path = TRACE_DIR / f"{run_id}.json"

        path.write_text(
            json.dumps(
                trace,
                ensure_ascii=False,
                indent=2,
            ),
            encoding="utf-8",
        )
