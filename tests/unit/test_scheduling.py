from datetime import date, datetime, timedelta, timezone

import pytest

from app.scheduling import compute_backfill_dates, is_in_window


@pytest.mark.unit
def test_is_in_window_true():
    ts = datetime.now(timezone.utc) - timedelta(minutes=5)
    assert is_in_window(ts, minutes=10)


@pytest.mark.unit
def test_is_in_window_false():
    ts = datetime.now(timezone.utc) - timedelta(minutes=30)
    assert not is_in_window(ts, minutes=10)


@pytest.mark.unit
def test_backfill_dates_basic():
    last_success = date(2024, 1, 1)
    today = date(2024, 1, 4)
    assert compute_backfill_dates(last_success, today) == [
        date(2024, 1, 2),
        date(2024, 1, 3),
    ]


@pytest.mark.unit
def test_backfill_dates_max_days():
    last_success = date(2024, 1, 1)
    today = date(2024, 1, 20)
    dates = compute_backfill_dates(last_success, today, max_days=5)
    assert len(dates) == 5
    assert dates[0] == date(2024, 1, 2)
