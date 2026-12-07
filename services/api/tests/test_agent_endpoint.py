"""Endpoint tests for the LangGraph HealthCore agent."""

from conftest import auth_headers, login, register


def test_agent_endpoint_requires_authentication(client):
    response = client.post("/agent/query", json={"question": "What is a cancellation fee?"})

    assert response.status_code == 401


def test_agent_endpoint_returns_answer_and_trace(client, monkeypatch):
    import routes.agent as agent_route

    monkeypatch.setattr(agent_route, "run_agent_graph", lambda question: {
        "run_id": "trace-123",
        "answer": "Generated grounded answer.",
        "error": "",
        "trace": [
            {"node": "receive", "produced": "valid question"},
            {"node": "retrieve", "produced": "retrieved 1 grounded chunk(s)"},
            {"node": "generate", "produced": "generated grounded answer"},
        ],
    })
    register(client)

    response = client.post(
        "/agent/query",
        json={"question": "What is a cancellation fee?"},
        headers=auth_headers(login(client)),
    )

    assert response.status_code == 200
    assert response.json()["run_id"] == "trace-123"
    assert response.json()["answer"] == "Generated grounded answer."
    assert [event["node"] for event in response.json()["trace"]] == ["receive", "retrieve", "generate"]


def test_agent_endpoint_hides_graph_failures(client, monkeypatch):
    import routes.agent as agent_route

    def fail(_question):
        raise agent_route.AgentGraphError("secret internal traceback")

    monkeypatch.setattr(agent_route, "run_agent_graph", fail)
    register(client)

    response = client.post(
        "/agent/query",
        json={"question": "Policy question"},
        headers=auth_headers(login(client)),
    )

    assert response.status_code == 503
    assert "secret internal traceback" not in response.text
