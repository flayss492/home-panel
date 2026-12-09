"""Окна напоминаний. Время дел и питомца — Москва, события в базе — UTC."""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

MSK = ZoneInfo("Europe/Moscow")
UTC = ZoneInfo("UTC")

OVERDUE_STEP = timedelta(minutes=30)

# Одно напоминание в момент срока и до конца этого дня по Москве.
DUE_LEAD = "due"

LEADS: dict[str, tuple[timedelta, timedelta]] = {
    "24h": (timedelta(hours=24), timedelta(hours=2)),
    "1h": (timedelta(hours=1), timedelta(minutes=30)),
    "5m": (timedelta(minutes=5), timedelta(minutes=5)),
}

MONTHS = (
    "января",
    "февраля",
    "марта",
    "апреля",
    "мая",
    "июня",
    "июля",
    "августа",
    "сентября",
    "октября",
    "ноября",
    "декабря",
)


@dataclass(frozen=True)
class Reminder:
    dedupe_key: str
    kind: str
    title: str
    when_label: str
    lead: str
    detail: str
    chat_id: str = ""
    task_id: str = ""
    pet_id: str = ""
    slot: str = ""
    procedure_id: str = ""
    action_day: str = ""


def overdue_slot(now: datetime, occurrence: datetime) -> datetime | None:
    """Текущие полчаса после дедлайна, до полуночи дня срока."""
    if now < occurrence:
        return None
    local = occurrence.astimezone(MSK)
    day_end = datetime(local.year, local.month, local.day, tzinfo=MSK) + timedelta(days=1)
    if now >= day_end:
        return None
    steps = int((now - occurrence).total_seconds() // OVERDUE_STEP.total_seconds())
    return occurrence + OVERDUE_STEP * steps


def lead_is_due(now: datetime, occurrence: datetime, lead: str) -> bool:
    if lead == DUE_LEAD:
        if now < occurrence:
            return False
        local = occurrence.astimezone(MSK)
        day_end = datetime(local.year, local.month, local.day, tzinfo=MSK) + timedelta(days=1)
        return now < day_end
    offset, catchup = LEADS[lead]
    start = occurrence - offset
    end = min(start + catchup, occurrence)
    return start <= now < end


def format_when(occurrence: datetime) -> str:
    local = occurrence.astimezone(MSK)
    return f"{local.day} {MONTHS[local.month - 1]}, {local:%H:%M}"


def dedupe_key(kind: str, ident: str, lead: str, occurrence: datetime) -> str:
    stamp = occurrence.astimezone(UTC).strftime("%Y%m%dT%H%M")
    return f"{kind}:{ident}:{lead}:{stamp}"


def at_msk(day: date, hhmm: str) -> datetime | None:
    parts = hhmm.split(":")
    if len(parts) != 2:
        return None
    try:
        hour = int(parts[0])
        minute = int(parts[1])
    except ValueError:
        return None
    if not (0 <= hour <= 23 and 0 <= minute <= 59):
        return None
    return datetime(day.year, day.month, day.day, hour, minute, tzinfo=MSK)


def task_occurrence(due: date, due_time: time | None) -> datetime:
    clock = due_time or time(9, 0)
    return datetime(due.year, due.month, due.day, clock.hour, clock.minute, tzinfo=MSK)


def event_occurrence(starts_at: datetime) -> datetime:
    if starts_at.tzinfo is None:
        return starts_at.replace(tzinfo=UTC)
    return starts_at


def msk_day_bounds_utc_naive(day: date) -> tuple[datetime, datetime]:
    start = datetime(day.year, day.month, day.day, tzinfo=MSK)
    end = start + timedelta(days=1)
    return (
        start.astimezone(UTC).replace(tzinfo=None),
        end.astimezone(UTC).replace(tzinfo=None),
    )


def _loads(raw: str | None) -> list:
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def _flag(item: dict, name: str) -> bool:
    return item.get(name) is True or item.get(name) == 1


def _selected_leads(flags: dict, *, always: tuple[str, ...] | None = None) -> list[str]:
    if always is not None:
        return list(always)
    if not _flag(flags, "notify_enabled"):
        return []
    return [lead for lead in ("24h", "1h", "5m") if _flag(flags, f"notify_{lead}")]


def reminders_for_flags(
    *,
    now: datetime,
    occurrence: datetime,
    kind: str,
    ident: str,
    title: str,
    detail: str,
    flags: dict,
    always: tuple[str, ...] | None = None,
    chat_id: str = "",
    task_id: str = "",
    pet_id: str = "",
    slot: str = "",
    procedure_id: str = "",
    action_day: str = "",
) -> list[Reminder]:
    found: list[Reminder] = []
    for lead in _selected_leads(flags, always=always):
        if not lead_is_due(now, occurrence, lead):
            continue
        found.append(
            Reminder(
                dedupe_key=dedupe_key(kind, ident, lead, occurrence),
                kind=kind,
                title=title,
                when_label=format_when(occurrence),
                lead=lead,
                detail=detail,
                chat_id=chat_id,
                task_id=task_id,
                pet_id=pet_id,
                slot=slot,
                procedure_id=procedure_id,
                action_day=action_day,
            )
        )
    return found


def procedure_on(proc: dict, day: date) -> bool:
    schedule = proc.get("schedule_type") or "daily"
    if schedule != "weekly":
        return True
    weekdays = []
    for item in proc.get("weekdays") or []:
        try:
            number = int(item)
        except (TypeError, ValueError):
            continue
        if 0 <= number <= 6:
            weekdays.append(number)
    return day.weekday() in weekdays
