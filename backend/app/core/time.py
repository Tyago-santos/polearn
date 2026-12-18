from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo


def utcnow() -> datetime:
    return datetime.now(UTC)


def to_iso(value: datetime) -> str:
    if value.tzinfo is None:
        value = value.replace(tzinfo=UTC)
    return value.astimezone(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def parse_iso(value: str) -> datetime:
    return datetime.fromisoformat(value.replace("Z", "+00:00"))


def local_now(dt: datetime, tz_name: str) -> datetime:
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(ZoneInfo(tz_name))


def date_key(dt: datetime, tz_name: str) -> str:
    return local_now(dt, tz_name).date().isoformat()


def month_key(dt: datetime, tz_name: str) -> str:
    local = local_now(dt, tz_name)
    return f"{local.year:04d}-{local.month:02d}"


def week_key(dt: datetime, tz_name: str) -> str:
    iso = local_now(dt, tz_name).isocalendar()
    return f"{iso.year:04d}-W{iso.week:02d}"


def previous_date_key(day: str) -> str:
    return (date.fromisoformat(day) - timedelta(days=1)).isoformat()


def is_yesterday(previous_day: str | None, today: str) -> bool:
    return previous_day == previous_date_key(today)
