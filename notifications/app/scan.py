"""Ищет дела, события и расписание питомца, по которым пора напомнить."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timedelta

import psycopg2
from psycopg2.extras import RealDictCursor

from app.config import settings
from app.event_repeat import occurrences_between
from app.schedule import (
    MSK,
    UTC,
    Reminder,
    at_msk,
    dedupe_key,
    event_occurrence,
    format_when,
    msk_day_bounds_utc_naive,
    overdue_slot,
    procedure_on,
    reminders_for_flags,
    task_occurrence,
)

log = logging.getLogger("notifier")


SCHEMA = """
CREATE TABLE IF NOT EXISTS notification_deliveries (
    id BIGSERIAL PRIMARY KEY,
    dedupe_key VARCHAR(200) NOT NULL UNIQUE,
    sent_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
"""


def connect():
    return psycopg2.connect(
        host=settings.postgres_host,
        port=settings.postgres_port,
        dbname=settings.postgres_db,
        user=settings.postgres_user,
        password=settings.postgres_password,
        options="-c timezone=UTC",
    )


def ensure_schema(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(SCHEMA)
        cur.execute(
            "DELETE FROM notification_deliveries WHERE sent_at < NOW() - INTERVAL '14 days'"
        )
    conn.commit()


def claim(conn, key: str) -> bool:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO notification_deliveries (dedupe_key)
            VALUES (%s)
            ON CONFLICT (dedupe_key) DO NOTHING
            RETURNING id
            """,
            (key,),
        )
        claimed = cur.fetchone() is not None
    conn.commit()
    return claimed


def release(conn, key: str) -> None:
    with conn.cursor() as cur:
        cur.execute("DELETE FROM notification_deliveries WHERE dedupe_key = %s", (key,))
    conn.commit()


def _rows(conn, sql: str, params: tuple) -> list[dict]:
    with conn.cursor(cursor_factory=RealDictCursor) as cur:
        cur.execute(sql, params)
        return [dict(row) for row in cur.fetchall()]


def target_chat(notify_all: bool, owner_chat_id: str | None) -> str:
    """Общий чат, если «уведомить всех», иначе личка владельца."""
    if notify_all:
        return settings.notify_chat_id
    owner = (owner_chat_id or "").strip()
    return owner or settings.notify_chat_id


def purge_tasks(conn, now: datetime | None = None) -> None:
    """В полночь по Москве список дел обнуляется: вчерашние не переносятся."""
    now = now or datetime.now(MSK)
    today = now.date()
    start = datetime(today.year, today.month, today.day, tzinfo=MSK)
    cutoff = start.astimezone(UTC).replace(tzinfo=None)
    with conn.cursor() as cur:
        cur.execute(
            """
            DELETE FROM tasks
            WHERE (due_date IS NOT NULL AND due_date < %s)
               OR (due_date IS NULL AND created_at < %s)
            """,
            (today, cutoff),
        )
        removed = cur.rowcount
    conn.commit()
    if removed:
        log.info("сброшено дел: %s", removed)


def collect(conn, now: datetime | None = None) -> list[Reminder]:
    now = now or datetime.now(MSK)
    purge_tasks(conn, now)
    today = now.date()
    reminders: list[Reminder] = []
    reminders.extend(_tasks(conn, now, today))
    reminders.extend(_events(conn, now))
    reminders.extend(_pets(conn, now, today))
    return reminders


def _tasks(conn, now: datetime, today) -> list[Reminder]:
    rows = _rows(
        conn,
        """
        SELECT id, title, due_date, due_time, owner_chat_id,
               notify_enabled, notify_24h, notify_1h, notify_5m, notify_all
        FROM tasks
        WHERE notify_enabled = TRUE
          AND done = FALSE
          AND due_date IS NOT NULL
          AND due_date BETWEEN %s AND %s
        """,
        (today - timedelta(days=1), today + timedelta(days=2)),
    )
    found: list[Reminder] = []
    for row in rows:
        occurrence = task_occurrence(row["due_date"], row["due_time"])
        task_id = str(row["id"])
        chat_id = target_chat(bool(row.get("notify_all")), row.get("owner_chat_id"))
        found.extend(
            reminders_for_flags(
                now=now,
                occurrence=occurrence,
                kind="task",
                ident=task_id,
                title=row["title"],
                detail="",
                flags=row,
                chat_id=chat_id,
                task_id=task_id,
            )
        )
        if row.get("due_time") is None:
            continue
        slot = overdue_slot(now, occurrence)
        if slot is None:
            continue
        found.append(
            Reminder(
                dedupe_key=dedupe_key("task", task_id, "late", slot),
                kind="task",
                title=row["title"],
                when_label=format_when(occurrence),
                lead="late",
                detail="",
                chat_id=chat_id,
                task_id=task_id,
            )
        )
    return found


def _events(conn, now: datetime) -> list[Reminder]:
    utc_now = now.astimezone(UTC).replace(tzinfo=None)
    window_start = utc_now - timedelta(minutes=10)
    window_end = utc_now + timedelta(hours=26)
    rows = _rows(
        conn,
        """
        SELECT id, title, starts_at, location, owner_chat_id,
               notify_enabled, notify_24h, notify_1h, notify_5m, notify_all,
               repeat, repeat_weekdays, repeat_until
        FROM events
        WHERE notify_enabled = TRUE
          AND starts_at < %s
          AND (
            COALESCE(repeat, 'none') = 'none'
            OR repeat_until IS NULL
            OR repeat_until >= %s
          )
        """,
        (window_end, now.astimezone(MSK).date()),
    )
    found: list[Reminder] = []
    for row in rows:
        location = (row.get("location") or "").strip()
        until = row.get("repeat_until")
        if isinstance(until, datetime):
            until = until.date()
        for starts_at in occurrences_between(
            starts_at=row["starts_at"],
            repeat=row.get("repeat"),
            weekdays=row.get("repeat_weekdays"),
            until=until,
            range_start=window_start,
            range_end=window_end,
        ):
            occurrence = event_occurrence(starts_at)
            found.extend(
                reminders_for_flags(
                    now=now,
                    occurrence=occurrence,
                    kind="event",
                    ident=str(row["id"]),
                    title=row["title"],
                    detail=location,
                    flags=row,
                    chat_id=target_chat(bool(row.get("notify_all")), row.get("owner_chat_id")),
                )
            )
    return found


def _done_keys(conn, today) -> set[tuple]:
    start, _ = msk_day_bounds_utc_naive(today)
    _, end = msk_day_bounds_utc_naive(today + timedelta(days=1))
    rows = _rows(
        conn,
        """
        SELECT pet_id, category, notes, occurred_at
        FROM pet_activities
        WHERE occurred_at >= %s AND occurred_at < %s
        """,
        (start, end),
    )
    keys: set[tuple] = set()
    for row in rows:
        occurred = row["occurred_at"]
        if occurred is None:
            continue
        if occurred.tzinfo is None:
            day = occurred.replace(tzinfo=UTC).astimezone(MSK).date()
        else:
            day = occurred.astimezone(MSK).date()
        try:
            meta = json.loads(row["notes"] or "{}")
        except json.JSONDecodeError:
            meta = {}
        if not isinstance(meta, dict):
            continue
        if row["category"] in {"feeding", "walk"} and "slot" in meta:
            if row["category"] == "walk" and _walk_still_going(meta):
                continue
            keys.add((row["pet_id"], row["category"], str(meta["slot"]), day.isoformat()))
        if row["category"] == "procedure" and meta.get("procedure_id"):
            keys.add((row["pet_id"], "procedure", str(meta["procedure_id"]), day.isoformat()))
    return keys


def _pets(conn, now: datetime, today) -> list[Reminder]:
    profiles = _rows(
        conn,
        """
        SELECT p.id, p.name, pr.feeding_schedule, pr.walk_schedule, pr.procedures
        FROM pets p
        JOIN pet_profiles pr ON pr.pet_id = p.id
        ORDER BY p.id
        """,
        (),
    )
    if not profiles:
        return []
    done = _done_keys(conn, today)
    found: list[Reminder] = []
    for profile in profiles:
        pet_id = profile["id"]
        name = profile["name"]
        found.extend(
            _slots(
                profile.get("feeding_schedule"),
                pet_id=pet_id,
                name=name,
                kind="feeding",
                now=now,
                today=today,
                done=done,
                detail_of=lambda slot: f"{int(_grams(slot))} г" if _grams(slot) else "",
            )
        )
        found.extend(
            _slots(
                profile.get("walk_schedule"),
                pet_id=pet_id,
                name=name,
                kind="walk",
                now=now,
                today=today,
                done=done,
                detail_of=lambda slot: f"{int(_minutes(slot))} мин" if _minutes(slot) else "",
            )
        )
        found.extend(_procedures(profile.get("procedures"), pet_id, name, now, today, done))
    return found


def _walk_still_going(meta: dict) -> bool:
    return meta.get("status") == "active" and not meta.get("ended_at")


def _grams(slot: dict):
    try:
        grams = float(slot.get("grams"))
    except (TypeError, ValueError):
        return None
    return grams if grams > 0 else None


def _minutes(slot: dict):
    try:
        minutes = int(slot.get("duration_min"))
    except (TypeError, ValueError):
        return None
    return minutes if minutes > 0 else None


def _slots(raw, *, pet_id, name, kind, now, today, done, detail_of) -> list[Reminder]:
    try:
        slots = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return []
    if not isinstance(slots, list):
        return []
    found: list[Reminder] = []
    for index, slot in enumerate(slots):
        if not isinstance(slot, dict):
            continue
        occurrence = at_msk(today, str(slot.get("time") or ""))
        if occurrence is None:
            continue
        if (pet_id, kind, str(index), today.isoformat()) in done:
            continue
        found.extend(
            reminders_for_flags(
                now=now,
                occurrence=occurrence,
                kind=kind,
                ident=f"{pet_id}:{index}:{today.isoformat()}",
                title=name,
                detail=detail_of(slot),
                flags={},
                always=("due",),
                pet_id=str(pet_id),
                slot=str(index),
                action_day=today.isoformat(),
            )
        )
    return found


def _procedures(raw, pet_id, name, now, today, done) -> list[Reminder]:
    try:
        procedures = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return []
    if not isinstance(procedures, list):
        return []
    found: list[Reminder] = []
    for proc in procedures:
        if not isinstance(proc, dict):
            continue
        title = str(proc.get("title") or "").strip()
        proc_id = str(proc.get("id") or "").strip()
        if not title or not proc_id:
            continue
        if proc.get("notify_enabled") is not True and proc.get("notify_enabled") != 1:
            continue
        description = str(proc.get("description") or "").strip()
        detail = name if not description else f"{name} · {description[:180]}"
        if not procedure_on(proc, today):
            continue
        occurrence = at_msk(today, str(proc.get("time") or ""))
        if occurrence is None:
            continue
        if (pet_id, "procedure", proc_id, today.isoformat()) in done:
            continue
        found.extend(
            reminders_for_flags(
                now=now,
                occurrence=occurrence,
                kind="procedure",
                ident=f"{pet_id}:{proc_id}:{today.isoformat()}",
                title=title,
                detail=detail,
                flags={},
                always=("due",),
                pet_id=str(pet_id),
                procedure_id=proc_id,
                action_day=today.isoformat(),
            )
        )
    return found
