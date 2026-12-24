"""
End-to-end API path a real stylist and client walk through, plus the input
validation that keeps bad values out of the estimator.
"""
import pytest

import auth


VALID_HAIR = {
    "length": "armpit", "density": "high", "porosity": "low",
    "thickness": "coarse", "condition": "dry",
    "last_relaxer": "never", "last_color": "lt_3mo", "last_heat": "rarely",
    "has_breakage": True,
    "is_washed": False, "is_detangled": True, "is_product_free": True,
}


def _register(client, slug="maya", email="maya@example.com"):
    res = client.post("/auth/register", json={
        "name": "Maya Stylist",
        "email": email,
        "password": "Hunter22Pass",
        "slug": slug,
    })
    assert res.status_code == 200, res.text
    return res.json()


def _auth(token):
    return {"Authorization": f"Bearer {token}"}


def _service(client, token):
    res = client.post("/services", headers=_auth(token), json={
        "name": "Knotless braids", "base_price": 200.0, "base_time_hours": 4.0,
    })
    assert res.status_code == 200, res.text
    return res.json()["id"]


def _start(client, slug, service_id):
    res = client.post(f"/intake/{slug}/start", json={
        "client_name": "Jordan Client",
        "client_email": "jordan@example.com",
        "service_id": service_id,
    })
    assert res.status_code == 200, res.text
    return res.json()["token"]


def test_full_intake_path(client, captured_emails):
    stylist = _register(client)
    assert stylist["role"] == "stylist"
    assert stylist["slug"] == "maya"
    token = stylist["access_token"]

    service_id = _service(client, token)

    public = client.get("/stylist/maya")
    assert public.status_code == 200
    assert [s["id"] for s in public.json()["services"]] == [service_id]

    intake_token = _start(client, "maya", service_id)
    session = client.get(f"/intake/{intake_token}").json()
    assert session["submitted"] is False

    submit = client.post(f"/intake/{intake_token}/submit", json=VALID_HAIR)
    assert submit.status_code == 200, submit.text
    estimate = submit.json()["estimate"]
    assert estimate["estimated_service_hours"] > 4.0
    assert estimate["prep_time_minutes"] == 20

    assert len(captured_emails) == 1
    assert captured_emails[0]["to"] == "maya@example.com"

    again = client.post(f"/intake/{intake_token}/submit", json=VALID_HAIR)
    assert again.status_code == 400

    listing = client.get("/dashboard/intakes", headers=_auth(token)).json()
    assert len(listing) == 1
    assert listing[0]["submitted"] is True
    assert listing[0]["status"] == "pending"

    decision = client.patch(
        f"/dashboard/intakes/{intake_token}/decision",
        headers=_auth(token),
        json={"status": "confirmed", "adjusted_price_min": 300, "adjusted_price_max": 340},
    )
    assert decision.status_code == 200, decision.text

    detail = client.get(f"/dashboard/intakes/{intake_token}", headers=_auth(token)).json()
    assert detail["status"] == "confirmed"
    assert detail["adjusted_price_min"] == 300
    assert detail["hair_profile"]["density"] == "high"

    assert len(captured_emails) == 2
    assert captured_emails[1]["to"] == "jordan@example.com"


def test_register_rejects_client_role(client):
    res = client.post("/auth/register", json={
        "name": "Not A Stylist",
        "email": "client@example.com",
        "password": "Hunter22Pass",
        "role": "client",
        "slug": "client",
    })
    assert res.status_code == 422


def test_register_requires_slug(client):
    res = client.post("/auth/register", json={
        "name": "No Slug",
        "email": "noslug@example.com",
        "password": "Hunter22Pass",
    })
    assert res.status_code == 422


@pytest.mark.parametrize("field,value", [
    ("density", "very_high"),
    ("length", "Shoulder"),
    ("last_heat", ""),
])
def test_submit_rejects_unknown_hair_values(client, field, value):
    token = _register(client)["access_token"]
    intake_token = _start(client, "maya", _service(client, token))

    res = client.post(f"/intake/{intake_token}/submit", json={**VALID_HAIR, field: value})
    assert res.status_code == 422

    assert client.get(f"/intake/{intake_token}").json()["submitted"] is False


def test_submit_accepts_unsure_porosity(client):
    token = _register(client)["access_token"]
    intake_token = _start(client, "maya", _service(client, token))

    res = client.post(f"/intake/{intake_token}/submit", json={**VALID_HAIR, "porosity": "unsure"})
    assert res.status_code == 200, res.text


def test_decision_rejects_unknown_status(client):
    token = _register(client)["access_token"]
    intake_token = _start(client, "maya", _service(client, token))
    client.post(f"/intake/{intake_token}/submit", json=VALID_HAIR)

    res = client.patch(
        f"/dashboard/intakes/{intake_token}/decision",
        headers=_auth(token),
        json={"status": "approved"},
    )
    assert res.status_code == 422


def test_service_rejects_non_positive_hours(client):
    token = _register(client)["access_token"]
    res = client.post("/services", headers=_auth(token), json={
        "name": "Free", "base_price": 0, "base_time_hours": 0,
    })
    assert res.status_code == 422


def test_secret_key_required_outside_development(monkeypatch):
    monkeypatch.delenv("SECRET_KEY", raising=False)

    monkeypatch.setenv("ENVIRONMENT", "development")
    assert auth.load_secret_key() == auth.DEV_SECRET_KEY

    monkeypatch.setenv("ENVIRONMENT", "production")
    with pytest.raises(RuntimeError):
        auth.load_secret_key()

    monkeypatch.setenv("SECRET_KEY", "real-secret")
    assert auth.load_secret_key() == "real-secret"
