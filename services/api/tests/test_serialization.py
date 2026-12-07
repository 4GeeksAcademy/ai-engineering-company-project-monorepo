from __future__ import annotations

from conftest import auth_headers, login, register


def test_openapi_exposes_typed_sensitive_safe_contracts(client):
    spec = client.get("/openapi.json").json()

    schemas = spec["components"]["schemas"]
    assert "hashed_password" not in str(schemas)

    user_public = schemas["UserPublic"]
    assert set(user_public["properties"]) == {"id", "role"}

    me_schema = schemas["AuthMeResponse"]
    assert "email" in me_schema["properties"]
    assert "hashed_password" not in me_schema["properties"]

    token_schema = schemas["TokenResponse"]
    assert set(token_schema["properties"]) == {"access_token", "token_type"}

    incident_schema = schemas["IncidentAnalysisResponse"]
    assert set(incident_schema["properties"]) == {
        "source_name",
        "totals",
        "invalid_by_rule",
        "by_category",
        "by_status",
        "by_country",
        "satisfaction",
    }


def test_json_routes_have_openapi_response_schemas(client):
    spec = client.get("/openapi.json").json()

    json_statuses = {"200", "201", "202"}
    for path, path_item in spec["paths"].items():
        for method, operation in path_item.items():
            if method not in {"get", "post", "put", "patch", "delete"}:
                continue
            if path == "/api/incidents/results/export":
                assert operation["responses"]["200"].get(
                    "content", {}).get("text/csv")
                continue
            if method == "delete":
                assert "204" in operation["responses"]
                continue
            response_statuses = set(operation["responses"]) & json_statuses
            assert response_statuses, (method, path)
            for status in response_statuses:
                content = operation["responses"][status].get("content", {})
                assert "application/json" in content, (method, path, status)


def test_registration_and_user_routes_do_not_return_email_or_credentials(client):
    registered = register(client)
    assert set(registered) == {"id", "role"}
    assert "email" not in registered
    assert "hashed_password" not in registered

    headers = auth_headers(login(client))
    from database import update_user
    update_user(registered["id"], {"role": "admin"})

    listed = client.get("/users", headers=headers).json()
    assert listed
    assert "email" not in listed[0]
    assert "hashed_password" not in listed[0]


def test_incident_analysis_response_is_typed_and_aggregate_only(client):
    headers = auth_headers(login(client)) if register(client) else None
    response = client.post(
        "/api/incidents/analyze",
        headers=headers,
        files={"file": (
            "incidents.csv", b"clinic_id,incident_id,country,date,category,description,patient_id,status,satisfaction_score\n")},
    )
    assert response.status_code == 200
    payload = response.json()
    assert set(payload) == {
        "source_name",
        "totals",
        "invalid_by_rule",
        "by_category",
        "by_status",
        "by_country",
        "satisfaction",
    }
    assert "patient_id" not in payload
