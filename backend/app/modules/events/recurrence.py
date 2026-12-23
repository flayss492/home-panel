"""Повтор событий считается по календарю Москвы: то же местное время в каждый день серии."""

from __future__ import annotations

import json
from calendar import monthrange
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

MSK = ZoneInfo("Europe/Moscow")
UTC = ZoneInfo("UTC")

REPEAT_NONE = "none"
REPEAT_DAILY = "daily"
REPEAT_WEEKDAYS = "weekdays"
REPEAT_MONTHLY = "monthly"
REPEAT_YEARLY = "yearly"
ALLOWED_REPEATS = frozenset(
    {REPEAT_NONE, REPEAT_DAILY, REPEAT_WEEKDAYS, REPEAT_MONTHLY, REPEAT_YEARLY}
)
MAX_OCCURRENCES = 400
UPCOMING_HORIZON_DAYS = 366


def parse_weekdays(raw) -> list[int]:
    if raw is None or raw == "":
        return []
    if isinstance(raw, str):
        try:
            raw = json.loads(raw)
        except json.JSONDecodeError:
            return []
    if not isinstance(raw, (list, tuple)):
        return []
    days: list[int] = []
    for item in raw:
        try:
            day = int(item)
        except (TypeError, ValueError):
            continue
        if 0 <= day <= 6 and day not in days:
            days.append(day)
    return sorted(days)


def dump_weekdays(days: list[int] | None) -> str:
    return json.dumps(parse_weekdays(days or []))


def as_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


def as_msk(value: datetime) -> datetime:
    return as_utc(value).astimezone(MSK)


def naive_utc(value: datetime) -> datetime:
    return as_utc(value).replace(tzinfo=None)


def clamp_day(year: int, month: int, day: int) -> date:
    last = monthrange(year, month)[1]
    return date(year, month, min(day, last))


def occurrence_on(series_msk: datetime, day: date) -> datetime:
    return datetime(
        day.year,
        day.month,
        day.day,
        series_msk.hour,
        series_msk.minute,
        series_msk.second,
        tzinfo=MSK,
    )


def _matches(repeat: str, weekdays: list[int], series_day: date, day: date) -> bool:
    if day < series_day:
        return False
    if repeat == REPEAT_NONE:
        return day == series_day
    if repeat == REPEAT_DAILY:
        return True
    if repeat == REPEAT_WEEKDAYS:
        return day.weekday() in weekdays
    if repeat == REPEAT_MONTHLY:
        return day == clamp_day(day.year, day.month, series_day.day)
    if repeat == REPEAT_YEARLY:
        return day == clamp_day(day.year, series_day.month, series_day.day)
    return False


def occurrences_between(
    *,
    starts_at: datetime,
    repeat: str | None,
    weekdays,
    until: date | None,
    range_start: datetime,
    range_end: datetime,
) -> list[datetime]:
    """Начала вхождений в полуинтервале [range_start, range_end), naive UTC."""
    kind = repeat if repeat in ALLOWED_REPEATS else REPEAT_NONE
    days = parse_weekdays(weekdays)
    series_msk = as_msk(starts_at)
    series_day = series_msk.date()
    window_start = as_utc(range_start)
    window_end = as_utc(range_end)

    first = max(series_day, as_msk(range_start).date())
    last = as_msk(range_end - timedelta(microseconds=1)).date()
    if until is not None:
        last = min(last, until)
    if last < first:
        return []

    found: list[datetime] = []
    day = first
    while day <= last and len(found) < MAX_OCCURRENCES:
        if _matches(kind, days, series_day, day):
            moment = occurrence_on(series_msk, day)
            utc_moment = moment.astimezone(UTC)
            if window_start <= utc_moment < window_end and utc_moment >= as_utc(starts_at):
                found.append(utc_moment.replace(tzinfo=None))
        day += timedelta(days=1)
    return found


def next_occurrence(
    *,
    starts_at: datetime,
    repeat: str | None,
    weekdays,
    until: date | None,
    range_start: datetime,
    horizon_days: int = UPCOMING_HORIZON_DAYS,
) -> datetime | None:
    kind = repeat if repeat in ALLOWED_REPEATS else REPEAT_NONE
    if kind == REPEAT_NONE:
        start = naive_utc(starts_at)
        return start if start >= naive_utc(range_start) else None
    end = as_utc(range_start) + timedelta(days=horizon_days)
    found = occurrences_between(
        starts_at=starts_at,
        repeat=kind,
        weekdays=weekdays,
        until=until,
        range_start=range_start,
        range_end=end.replace(tzinfo=None),
    )
    return found[0] if found else None
