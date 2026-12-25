from fastapi.testclient import TestClient

import scheduler as scheduler_module


def _stylist_with_service(client):
    token = client.post("/auth/register", json={
        "name": "Rate Stylist", "email": "rate@example.com",
        "password": "Hunter22Pass", "slug": "rate",
    }).json()["access_token"]
    service = client.post(
        "/services",
        headers={"Authorization": f"Bearer {token}"},
        json={"name": "Silk press", "base_price": 90, "base_time_hours": 2},
    ).json()
    return service["id"]


def test_intake_start_is_rate_limited(client):
    service_id = _stylist_with_service(client)
    body = {"client_name": "Spam", "client_email": "spam@example.com", "service_id": service_id}

    statuses = [client.post("/intake/rate/start", json=body).status_code for _ in range(11)]

    assert statuses[:10] == [200] * 10
    assert statuses[10] == 429
    res = client.post("/intake/rate/start", json=body)
    assert "Too many requests" in res.json()["detail"]


def test_login_is_rate_limited(client):
    body = {"email": "nobody@example.com", "password": "WrongPass1"}
    statuses = [client.post("/auth/login", json=body).status_code for _ in range(11)]

    assert statuses[:10] == [401] * 10
    assert statuses[10] == 429


def _startup_calls(monkeypatch):
    calls = []
    monkeypatch.setattr(scheduler_module, "start_scheduler", lambda: calls.append(1))
    from main import app
    with TestClient(app):
        pass
    return calls


def test_scheduler_starts_by_default(monkeypatch):
    monkeypatch.delenv("RUN_SCHEDULER", raising=False)
    assert _startup_calls(monkeypatch) == [1]


def test_scheduler_can_be_disabled(monkeypatch):
    monkeypatch.setenv("RUN_SCHEDULER", "false")
    assert _startup_calls(monkeypatch) == []
