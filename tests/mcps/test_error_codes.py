import httpx
import pytest

from mcps.brasaland import backend


@pytest.mark.parametrize("status,path,code", [
    (404, "/api/incidents/999999", "TICKET_NOT_FOUND"),
    (400, "/api/incidents", "VALIDATION_ERROR"),
    (422, "/api/incidents", "VALIDATION_ERROR"),
    (503, "/api/incidents/1", "UPSTREAM_UNAVAILABLE"),
])
def test_backend_error_codes(monkeypatch, status, path, code):
    monkeypatch.setattr(
        httpx, "request",
        lambda *args, **kwargs: httpx.Response(status)
    )

    with pytest.raises((ValueError, RuntimeError), match=code):
        backend.request_backend("GET", path)


def test_backend_timeout(monkeypatch):
    def timeout(*args, **kwargs):
        raise httpx.ReadTimeout("Timeout de prueba")

    monkeypatch.setattr(httpx, "request", timeout)

    with pytest.raises(RuntimeError, match="UPSTREAM_UNAVAILABLE"):
        backend.get_incident(1)
