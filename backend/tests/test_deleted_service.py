"""
A stylist can delete a service while a client is still filling in the form.
The client should be able to switch to another service and then submit.
"""
import pytest

from tests.test_api_flow import VALID_HAIR, _auth, _register, _service, _start


@pytest.fixture
def deleted(client):
    """An intake whose service was deleted before the client submitted."""
    stylist_token = _register(client)["access_token"]
    old_service = _service(client, stylist_token)
    intake = _start(client, "maya", old_service)
    assert client.delete(f"/services/{old_service}", headers=_auth(stylist_token)).status_code == 200
    return {"stylist_token": stylist_token, "intake": intake, "old_service": old_service}


def test_client_can_switch_service_and_submit(client, deleted):
    url = f"/intake/{deleted['intake']}"

    # Submitting explains the problem instead of crashing, and saves nothing.
    blocked = client.post(f"{url}/submit", json=VALID_HAIR)
    assert blocked.status_code == 409
    assert client.get(url).json()["submitted"] is False

    new_service = _service(client, deleted["stylist_token"])
    switched = client.put(f"{url}/service", json={"service_id": new_service})
    assert switched.status_code == 200
    assert switched.json()["id"] == new_service

    # The same answers now go through.
    assert client.post(f"{url}/submit", json=VALID_HAIR).status_code == 200


def test_cannot_switch_to_a_deleted_service(client, deleted):
    res = client.put(f"/intake/{deleted['intake']}/service", json={"service_id": deleted["old_service"]})
    assert res.status_code == 404


def test_cannot_switch_to_another_stylists_service(client, deleted):
    other = _register(client, slug="ama", email="ama@example.com")["access_token"]
    res = client.put(f"/intake/{deleted['intake']}/service", json={"service_id": _service(client, other)})
    assert res.status_code == 404


def test_cannot_switch_after_submitting(client):
    token = _register(client)["access_token"]
    first, second = _service(client, token), _service(client, token)
    intake = _start(client, "maya", first)
    assert client.post(f"/intake/{intake}/submit", json=VALID_HAIR).status_code == 200

    res = client.put(f"/intake/{intake}/service", json={"service_id": second})
    assert res.status_code == 400
