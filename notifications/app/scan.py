"""Ищет дела, события и расписание питомца, по которым пора напомнить."""

from __future__ import annotations

import json
from datetime import datetime, timedelta

import psycopg2
from psycopg2.extras import RealDictCursor

from app.config import settings
from app.schedule import (
    MSK,
    UTC,
    Reminder,
    at_msk,
    event_occurrence,
    msk_day_bounds_utc_naive,
    procedure_on,
    reminders_for_flags,
    task_occurrence,
)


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


def collect(conn, now: datetime | None = None) -> list[Reminder]:
    now = now or datetime.now(MSK)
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
        SELECT id, title, due_date, due_time, notify_enabled, notify_24h, notify_1h, notify_5m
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
        found.extend(
            reminders_for_flags(
                now=now,
                occurrence=occurrence,
                kind="task",
                ident=str(row["id"]),
                title=row["title"],
                detail="",
                flags=row,
            )
        )
    return found


def _events(conn, now: datetime) -> list[Reminder]:
    utc_now = now.astimezone(UTC).replace(tzinfo=None)
    rows = _rows(
        conn,
        """
        SELECT id, title, starts_at, location, notify_enabled, notify_24h, notify_1h, notify_5m
        FROM events
        WHERE notify_enabled = TRUE
          AND starts_at > %s
          AND starts_at < %s
        """,
        (utc_now - timedelta(minutes=10), utc_now + timedelta(hours=26)),
    )
    found: list[Reminder] = []
    for row in rows:
        occurrence = event_occurrence(row["starts_at"])
        location = (row.get("location") or "").strip()
        found.extend(
            reminders_for_flags(
                now=now,
                occurrence=occurrence,
                kind="event",
                ident=str(row["id"]),
                title=row["title"],
                detail=location,
                flags=row,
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
        for offset in (0, 1):
            day = today + timedelta(days=offset)
            occurrence = at_msk(day, str(slot.get("time") or ""))
            if occurrence is None or occurrence <= now - timedelta(minutes=1):
                continue
            if (pet_id, kind, str(index), day.isoformat()) in done:
                continue
            found.extend(
                reminders_for_flags(
                    now=now,
                    occurrence=occurrence,
                    kind=kind,
                    ident=f"{pet_id}:{index}:{day.isoformat()}",
                    title=name,
                    detail=detail_of(slot),
                    flags={},
                    always=("1h", "5m"),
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
        description = str(proc.get("description") or "").strip()
        detail = name if not description else f"{name} · {description[:180]}"
        for offset in (0, 1):
            day = today + timedelta(days=offset)
            if not procedure_on(proc, day):
                continue
            occurrence = at_msk(day, str(proc.get("time") or ""))
            if occurrence is None or occurrence <= now - timedelta(minutes=1):
                continue
            if (pet_id, "procedure", proc_id, day.isoformat()) in done:
                continue
            found.extend(
                reminders_for_flags(
                    now=now,
                    occurrence=occurrence,
                    kind="procedure",
                    ident=f"{pet_id}:{proc_id}:{day.isoformat()}",
                    title=title,
                    detail=detail,
                    flags=proc,
                )
            )
    return found
