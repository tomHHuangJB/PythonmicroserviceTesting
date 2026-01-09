import pytest


@pytest.mark.e2e
@pytest.mark.smoke
def test_health_endpoint(client):
    # Basic smoke test against deployed service.
    response = client.get("/health")
    assert response.status_code == 200
    payload = response.json()
    assert payload["status"] == "ok"
    assert payload["service"] == "orders-service"
