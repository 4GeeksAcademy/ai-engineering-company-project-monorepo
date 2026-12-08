from routes import knowledge

from conftest import auth_headers, login, register


def test_knowledge_endpoint_returns_only_generated_answer(client, monkeypatch):
    monkeypatch.setattr(knowledge, "query_rag",
                        lambda question: "Generated answer.")
    user = register(client)
    headers = auth_headers(login(client))

    response = client.post(
        "/knowledge/query",
        json={"question": "What should a new patient bring?"},
        headers=headers,
    )

    assert response.status_code == 200
    assert response.json() == {"answer": "Generated answer."}


def test_knowledge_endpoint_requires_authentication(client):
    response = client.post("/knowledge/query", json={"question": "Policy?"})

    assert response.status_code == 401


def test_knowledge_validation_does_not_echo_question_text(client, admin_headers):
    question = "x" * 1001

    response = client.post(
        "/knowledge/query",
        json={"question": question},
        headers=admin_headers,
    )

    assert response.status_code == 422
    assert question not in response.text
