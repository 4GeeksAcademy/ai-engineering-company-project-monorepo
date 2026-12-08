"""Pruebas de ejecucion y persistencia del agente."""

from unittest.mock import patch
from langgraph.checkpoint.sqlite import SqliteSaver

from services.agent.graph import build_graph, NO_CONTEXT


def test_empty_question():
    graph = build_graph()

    with patch("services.agent.graph.retrieve") as retrieve:
        result = graph.invoke(
            {"question": "   "},
            config={"configurable": {"thread_id": "empty"}},
        )

    retrieve.assert_not_called()
    assert "vacia" in result["answer"]


def test_successful_generation():
    graph = build_graph()
    context = [{"text": "Nivel Oro: 50 puntos"}]

    with patch(
        "services.agent.graph.retrieve",
        return_value=context,
    ) as retrieve, patch(
        "services.agent.graph.generate_answer",
        return_value="Necesitas 50 puntos.",
    ) as generate:

        result = graph.invoke(
            {"question": "Nivel Oro"},
            config={"configurable": {"thread_id": "valid"}},
        )

    retrieve.assert_called_once()
    generate.assert_called_once_with("Nivel Oro", context)

    assert result["answer"] == "Necesitas 50 puntos."


def test_no_context():
    graph = build_graph()

    with patch(
        "services.agent.graph.retrieve",
        return_value=[],
    ), patch(
        "services.agent.graph.generate_answer",
    ) as generate:

        result = graph.invoke(
            {"question": "Pregunta desconocida"},
            config={"configurable": {"thread_id": "unknown"}},
        )

    generate.assert_not_called()
    assert result["answer"] == NO_CONTEXT


def test_persistent_checkpoints(tmp_path):
    db = str(tmp_path / "checkpoints.sqlite")
    config = {"configurable": {"thread_id": "persistent"}}

    with SqliteSaver.from_conn_string(db) as saver:
        graph = build_graph(saver)
        graph.invoke({"question": ""}, config=config)

    with SqliteSaver.from_conn_string(db) as saver:
        graph = build_graph(saver)
        history = list(graph.get_state_history(config))

        assert len(history) >= 2
        assert graph.get_state(config).values["answer"]


def test_node_metrics():
    graph = build_graph()
    config = {"configurable": {"thread_id": "metrics"}}

    events = list(graph.stream(
        {"question": ""},
        config=config,
        stream_mode="updates",
    ))

    assert events

    for event in events:
        for output in event.values():
            assert output["node_duration_ms"] >= 0
