import types

import pytest

from tests.utils.retry import request_with_retry


class FakeResponse:
    def __init__(self, status_code):
        self.status_code = status_code


@pytest.mark.unit
def test_request_with_retry_succeeds_after_server_error(monkeypatch):
    calls = {"count": 0}
    sleeps = []

    def fake_sleep(value):
        sleeps.append(value)

    monkeypatch.setattr("tests.utils.retry.time.sleep", fake_sleep)

    def request_fn():
        calls["count"] += 1
        if calls["count"] < 2:
            return FakeResponse(503)
        return FakeResponse(200)

    resp = request_with_retry(request_fn, retries=3, base_delay=1.0)
    assert resp.status_code == 200
    assert calls["count"] == 2
    assert sleeps == [1.0]


@pytest.mark.unit
def test_request_with_retry_raises_on_exception(monkeypatch):
    sleeps = []

    def fake_sleep(value):
        sleeps.append(value)

    monkeypatch.setattr("tests.utils.retry.time.sleep", fake_sleep)

    def request_fn():
        raise RuntimeError("network")

    with pytest.raises(RuntimeError):
        request_with_retry(request_fn, retries=2, base_delay=0.5)

    assert sleeps == [0.5]
