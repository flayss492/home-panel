import json
from datetime import date, datetime

from decimal import Decimal

from app.database.db import get_pool
from app.utils.pets import MSK, msk_day_bounds_utc_naive, now_msk, now_utc_naive


async def add_expense(
    owner_chat_id: str,
    title: str,
    category: str,
    amount: int,
    spent_at: date,
) -> None:
    await get_pool().execute(
        """
        INSERT INTO expenses (title, amount, category, spent_at, owner_chat_id)
        VALUES ($1, $2, $3, $4, $5)
        """,
        title,
        Decimal(amount),
        category,
        spent_at,
        owner_chat_id,
    )


async def get_expenses(
    owner_chat_id: str | None,
    start: date,
    end_exclusive: date,
):
    return await get_pool().fetch(
        """
        SELECT category, SUM(amount) AS total
        FROM expenses
        WHERE ($1::varchar IS NULL OR owner_chat_id = $1)
          AND spent_at >= $2
          AND spent_at < $3
        GROUP BY category
        ORDER BY total DESC
        """,
        owner_chat_id,
        start,
        end_exclusive,
    )


async def complete_task(task_id: int) -> str:
    pool = get_pool()
    row = await pool.fetchrow("SELECT done FROM tasks WHERE id = $1", task_id)
    if row is None:
        return "missing"
    if row["done"]:
        return "already"
    await pool.execute(
        "UPDATE tasks SET done = TRUE WHERE id = $1 AND done = FALSE",
        task_id,
    )
    return "ok"


def _loads(raw) -> dict:
    if not raw:
        return {}
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _walk_open(meta: dict) -> bool:
    return meta.get("status") == "active" and not meta.get("ended_at")


async def _pet_exists(db, pet_id: int) -> bool:
    row = await db.fetchrow("SELECT id FROM pets WHERE id = $1", pet_id)
    return row is not None


async def _activities(db, pet_id: int, day: date, category: str):
    start, end = msk_day_bounds_utc_naive(day)
    return await db.fetch(
        """
        SELECT id, title, notes, occurred_at
        FROM pet_activities
        WHERE pet_id = $1
          AND category = $2
          AND occurred_at >= $3
          AND occurred_at < $4
        ORDER BY occurred_at DESC, id DESC
        """,
        pet_id,
        category,
        start,
        end,
    )


async def _profile(db, pet_id: int):
    return await db.fetchrow(
        """
        SELECT feeding_schedule, walk_schedule, procedures
        FROM pet_profiles
        WHERE pet_id = $1
        """,
        pet_id,
    )


def _schedule_item(raw, index: int) -> dict | None:
    try:
        items = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return None
    if not isinstance(items, list) or index < 0 or index >= len(items):
        return None
    item = items[index]
    return item if isinstance(item, dict) else None


def _procedure(raw, procedure_id: str) -> dict | None:
    try:
        items = json.loads(raw or "[]")
    except json.JSONDecodeError:
        return None
    if not isinstance(items, list):
        return None
    for item in items:
        if isinstance(item, dict) and str(item.get("id") or "") == procedure_id:
            return item
    return None


async def complete_feeding(pet_id: int, slot: int, day: date, by_chat_id: str, by_name: str) -> str:
    async with get_pool().acquire() as conn:
        async with conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock($1)", pet_id)
            return await _complete_feeding(conn, pet_id, slot, day, by_chat_id, by_name)


async def _complete_feeding(conn, pet_id: int, slot: int, day: date, by_chat_id: str, by_name: str) -> str:
    if not await _pet_exists(conn, pet_id):
        return "missing"
    profile = await _profile(conn, pet_id)
    if profile is None:
        return "missing"
    item = _schedule_item(profile["feeding_schedule"], slot)
    if item is None:
        return "missing"
    for row in await _activities(conn, pet_id, day, "feeding"):
        meta = _loads(row["notes"])
        if str(meta.get("slot")) == str(slot):
            return "already"
    clock = str(item.get("time") or "").strip()
    title = f"Кормление {clock}".strip()
    notes = json.dumps(
        {"slot": slot, "by_chat_id": by_chat_id, "by_name": by_name},
        ensure_ascii=False,
    )
    await conn.execute(
        """
        INSERT INTO pet_activities (pet_id, category, title, notes, occurred_at)
        VALUES ($1, 'feeding', $2, $3, $4)
        """,
        pet_id,
        title[:200],
        notes,
        now_utc_naive(),
    )
    return "ok"


async def complete_walk(pet_id: int, slot: int, day: date, by_chat_id: str, by_name: str) -> str:
    async with get_pool().acquire() as conn:
        async with conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock($1)", pet_id)
            return await _complete_walk(conn, pet_id, slot, day, by_chat_id, by_name)


async def _complete_walk(conn, pet_id: int, slot: int, day: date, by_chat_id: str, by_name: str) -> str:
    if not await _pet_exists(conn, pet_id):
        return "missing"
    profile = await _profile(conn, pet_id)
    if profile is None:
        return "missing"
    item = _schedule_item(profile["walk_schedule"], slot)
    if item is None:
        return "missing"
    open_row = None
    for row in await _activities(conn, pet_id, day, "walk"):
        meta = _loads(row["notes"])
        if str(meta.get("slot")) != str(slot):
            continue
        if _walk_open(meta):
            open_row = row
            break
        return "already"
    clock = str(item.get("time") or "").strip()
    notes: dict = {"slot": slot, "by_chat_id": by_chat_id, "by_name": by_name, "walker_name": by_name}
    try:
        minutes = int(item.get("duration_min"))
    except (TypeError, ValueError):
        minutes = 0
    if minutes > 0:
        notes["duration_sec"] = minutes * 60
    if open_row is not None:
        meta = _loads(open_row["notes"])
        meta.update(
            {
                "status": "done",
                "ended_at": now_msk().replace(microsecond=0).isoformat(),
                "walker_chat_id": by_chat_id,
                "walker_name": by_name,
            }
        )
        if not meta.get("duration_sec"):
            started_raw = meta.get("started_at")
            if started_raw:
                ended = now_msk().replace(microsecond=0)
                started = datetime.fromisoformat(str(started_raw))
                if started.tzinfo is None:
                    started = started.replace(tzinfo=MSK)
                meta["duration_sec"] = max(0, int((ended - started).total_seconds()))
            elif minutes > 0:
                meta["duration_sec"] = minutes * 60
        await conn.execute(
            """
            UPDATE pet_activities
            SET notes = $2
            WHERE id = $1
            """,
            open_row["id"],
            json.dumps(meta, ensure_ascii=False),
        )
        return "ok"
    title = f"Прогулка {clock}".strip()
    await conn.execute(
        """
        INSERT INTO pet_activities (pet_id, category, title, notes, occurred_at)
        VALUES ($1, 'walk', $2, $3, $4)
        """,
        pet_id,
        title[:200],
        json.dumps(notes, ensure_ascii=False),
        now_utc_naive(),
    )
    return "ok"


async def complete_procedure(
    pet_id: int,
    procedure_id: str,
    day: date,
    by_chat_id: str,
    by_name: str,
) -> str:
    async with get_pool().acquire() as conn:
        async with conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock($1)", pet_id)
            return await _complete_procedure(conn, pet_id, procedure_id, day, by_chat_id, by_name)


async def _complete_procedure(conn, pet_id, procedure_id, day, by_chat_id, by_name) -> str:
    if not await _pet_exists(conn, pet_id):
        return "missing"
    profile = await _profile(conn, pet_id)
    if profile is None:
        return "missing"
    proc = _procedure(profile["procedures"], procedure_id)
    if proc is None:
        return "missing"
    for row in await _activities(conn, pet_id, day, "procedure"):
        meta = _loads(row["notes"])
        if str(meta.get("procedure_id") or "") == procedure_id:
            return "already"
    title = str(proc.get("title") or "Процедура").strip() or "Процедура"
    notes = json.dumps(
        {
            "procedure_id": procedure_id,
            "by_chat_id": by_chat_id,
            "by_name": by_name,
        },
        ensure_ascii=False,
    )
    await conn.execute(
        """
        INSERT INTO pet_activities (pet_id, category, title, notes, occurred_at)
        VALUES ($1, 'procedure', $2, $3, $4)
        """,
        pet_id,
        title[:200],
        notes,
        now_utc_naive(),
    )
    return "ok"


def _walk_payload(row, status: str) -> dict:
    meta = _loads(row["notes"]) if row is not None else {}
    return {
        "status": status,
        "activity_id": None if row is None else row["id"],
        "started_at": meta.get("started_at"),
        "ended_at": meta.get("ended_at"),
        "duration_sec": meta.get("duration_sec"),
        "walker_name": meta.get("walker_name"),
    }


async def start_walk(pet_id: int, slot: int, day: date, by_chat_id: str, by_name: str) -> dict:
    async with get_pool().acquire() as conn:
        async with conn.transaction():
            await conn.execute("SELECT pg_advisory_xact_lock($1)", pet_id)
            return await _start_walk(conn, pet_id, slot, day, by_chat_id, by_name)


async def _start_walk(conn, pet_id: int, slot: int, day: date, by_chat_id: str, by_name: str) -> dict:
    if not await _pet_exists(conn, pet_id):
        return _walk_payload(None, "missing")
    profile = await _profile(conn, pet_id)
    if profile is None:
        return _walk_payload(None, "missing")
    item = _schedule_item(profile["walk_schedule"], slot)
    if item is None:
        return _walk_payload(None, "missing")

    active = None
    for row in await _activities(conn, pet_id, day, "walk"):
        meta = _loads(row["notes"])
        if str(meta.get("slot")) != str(slot):
            continue
        if _walk_open(meta):
            active = row
            break
        return _walk_payload(row, "finished")

    if active is not None:
        return _walk_payload(active, "active")

    started = now_msk().replace(microsecond=0)
    clock = str(item.get("time") or "").strip()
    title = f"Прогулка {clock}".strip()
    notes = json.dumps(
        {
            "slot": slot,
            "status": "active",
            "started_at": started.isoformat(),
            "started_by_chat_id": by_chat_id,
            "started_by_name": by_name,
        },
        ensure_ascii=False,
    )
    row = await conn.fetchrow(
        """
        INSERT INTO pet_activities (pet_id, category, title, notes, occurred_at)
        VALUES ($1, 'walk', $2, $3, $4)
        RETURNING id, title, notes, occurred_at
        """,
        pet_id,
        title[:200],
        notes,
        now_utc_naive(),
    )
    return _walk_payload(row, "started")


async def finish_walk(activity_id: int, by_chat_id: str, by_name: str) -> dict:
    async with get_pool().acquire() as conn:
        async with conn.transaction():
            row = await conn.fetchrow(
                """
                SELECT id, title, notes, occurred_at, category
                FROM pet_activities
                WHERE id = $1
                FOR UPDATE
                """,
                activity_id,
            )
            return await _finish_walk(conn, row, by_chat_id, by_name)


async def _finish_walk(conn, row, by_chat_id: str, by_name: str) -> dict:
    if row is None or row["category"] != "walk":
        return _walk_payload(None, "missing")
    meta = _loads(row["notes"])
    if not meta.get("started_at"):
        return _walk_payload(row, "missing")
    if meta.get("ended_at"):
        return _walk_payload(row, "finished")

    ended = now_msk().replace(microsecond=0)
    started = datetime.fromisoformat(str(meta["started_at"]))
    if started.tzinfo is None:
        started = started.replace(tzinfo=MSK)
    duration = max(0, int((ended - started).total_seconds()))
    meta.update(
        {
            "status": "done",
            "ended_at": ended.isoformat(),
            "duration_sec": duration,
            "walker_chat_id": by_chat_id,
            "walker_name": by_name,
        }
    )
    start_label = started.astimezone(ended.tzinfo).strftime("%H:%M")
    end_label = ended.strftime("%H:%M")
    title = f"Прогулка {start_label}–{end_label}"
    updated = await conn.fetchrow(
        """
        UPDATE pet_activities
        SET notes = $2, title = $3
        WHERE id = $1
        RETURNING id, title, notes, occurred_at
        """,
        row["id"],
        json.dumps(meta, ensure_ascii=False),
        title[:200],
    )
    return _walk_payload(updated, "finished_now")


async def mark_utility_paid(bill_id: int) -> str:
    row = await get_pool().fetchrow(
        "SELECT paid FROM utility_bills WHERE id = $1",
        bill_id,
    )
    if row is None:
        return "missing"
    if row["paid"]:
        return "already"
    await get_pool().execute(
        """
        UPDATE utility_bills
        SET paid = TRUE, paid_at = NOW()
        WHERE id = $1 AND paid = FALSE
        """,
        bill_id,
    )
    return "ok"


async def get_user_expenses(start: date, end_exclusive: date):
    return await get_pool().fetch(
        """
        SELECT owner_chat_id, SUM(amount) AS total
        FROM expenses
        WHERE spent_at >= $1
          AND spent_at < $2
        GROUP BY owner_chat_id
        ORDER BY total DESC
        """,
        start,
        end_exclusive,
    )


async def get_events_between(start_utc: datetime, end_utc: datetime, start_day: date):
    return await get_pool().fetch(
        """
        SELECT title, starts_at, location, description, repeat, repeat_weekdays, repeat_until
        FROM events
        WHERE starts_at < $2
          AND (
            (
              COALESCE(repeat, 'none') = 'none'
              AND starts_at >= $1
            )
            OR (
              COALESCE(repeat, 'none') <> 'none'
              AND (repeat_until IS NULL OR repeat_until >= $3)
            )
          )
        ORDER BY starts_at ASC, id ASC
        """,
        start_utc,
        end_utc,
        start_day,
    )


async def get_tasks_for_day(day: date):
    return await get_pool().fetch(
        """
        SELECT id, title, due_date, due_time, done
        FROM tasks
        WHERE due_date = $1
        ORDER BY done ASC, due_time NULLS LAST, title ASC, id ASC
        """,
        day,
    )