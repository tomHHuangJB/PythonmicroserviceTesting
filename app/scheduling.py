from datetime import date, datetime, timedelta, timezone


def is_in_window(ts: datetime, minutes: int) -> bool:
    now = datetime.now(timezone.utc)
    return (now - ts) <= timedelta(minutes=minutes)


def compute_backfill_dates(last_success: date, today: date, max_days: int = 7) -> list[date]:
    if last_success >= today:
        return []

    # Exclude today from backfill; only process fully missed days.
    days_missing = (today - last_success).days - 1
    if days_missing <= 0:
        return []
    days_to_process = min(days_missing, max_days)

    return [last_success + timedelta(days=offset) for offset in range(1, days_to_process + 1)]
