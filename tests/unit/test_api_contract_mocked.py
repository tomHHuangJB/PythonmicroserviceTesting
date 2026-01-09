from unittest.mock import Mock

import pytest

from tests.utils.schema import validate_schema


class ApiClient:
    def __init__(self, http):
        self.http = http

    def get_account(self, account_id: str) -> dict:
        resp = self.http.get(f"/v1/accounts/{account_id}")
        return resp.json()


@pytest.mark.unit
@pytest.mark.contract
def test_get_account_contract():
    http = Mock()
    http.get.return_value.json.return_value = {
        "id": "acc_123",
        "name": "Acme",
        "status": "ACTIVE",
        "created_at": "2024-01-01T00:00:00Z",
    }

    client = ApiClient(http)
    payload = client.get_account("acc_123")

    validate_schema(payload, "tests/schemas/account_response.json")
