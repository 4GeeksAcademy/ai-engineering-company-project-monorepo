"""Endpoint tests for the LangGraph HealthCore agent."""

from uuid import UUID, uuid4

from conftest import auth_headers, login, register


def test_agent_endpoint_requires_authentication(client):
    response = client.post(
        "/agent/query", json={"question": "What is a cancellation fee?"})

    assert response.status_code == 401


def test_agent_endpoint_returns_answer_and_trace(client, monkeypatch):
    import routes.agent as agent_route

    monkeypatch.setattr(agent_route, "run_agent_graph", lambda question, **_kwargs: {
        "run_id": "trace-123",
        "conversation_id": "conversation-123",
        "answer": "Generated grounded answer.",
        "error": "",
        "memory_proposal": None,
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
    assert response.json()["conversation_id"] == "conversation-123"
    assert response.json()["answer"] == "Generated grounded answer."
    assert [event["node"] for event in response.json()["trace"]] == [
        "receive", "retrieve", "generate"]


def test_agent_endpoint_scopes_memory_to_user_and_conversation(client, monkeypatch):
    import routes.agent as agent_route

    captured = {}
    proposal = {
        "proposal_id": "proposal-123",
        "key": "clinic-procedure.manchester-referrals",
        "fact_type": "clinic_procedure",
        "fact": "Internal referrals route through the coordinator.",
        "reason": "A reusable clinic procedure was corrected.",
    }

    def run(question, **kwargs):
        captured.update(kwargs)
        return {
            "run_id": "trace-memory-123",
            "conversation_id": kwargs["conversation_id"],
            "answer": "Would you like me to remember this?",
            "error": "",
            "trace": [],
            "memory_proposal": proposal,
        }

    monkeypatch.setattr(agent_route, "run_agent_graph", run)
    register(client)
    conversation_id = str(uuid4())

    response = client.post(
        "/agent/query",
        json={"question": "At Manchester, referrals now go via the coordinator.",
              "conversation_id": conversation_id},
        headers=auth_headers(login(client)),
    )

    assert response.status_code == 200
    assert UUID(captured["owner_user_uuid"])
    assert captured["conversation_id"] == conversation_id
    assert response.json()["conversation_id"] == conversation_id
    assert response.json()["memory_proposal"]["key"] == proposal["key"]


def test_agent_endpoint_hides_graph_failures(client, monkeypatch):
    import routes.agent as agent_route

    def fail(_question, **_kwargs):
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
