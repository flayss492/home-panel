"""Помощники для домашнего питомца: профиль, расписание и дневная статистика."""
from __future__ import annotations

import json
import re
import uuid
from datetime import date, datetime, timedelta
from typing import Any
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.pets.models import Pet, PetActivity, PetProfile

MSK = ZoneInfo("Europe/Moscow")
_TIME_RE = re.compile(r"^([01]?\d|2[0-3]):([0-5]\d)$")

DEFAULT_COMMANDS = ["Сидеть", "Лежать", "Ко мне", "Место", "Фу"]


def _msk_day_bounds_utc_naive() -> tuple[datetime, datetime]:
    now_msk = datetime.now(MSK)
    start_msk = now_msk.replace(hour=0, minute=0, second=0, microsecond=0)
    end_msk = start_msk + timedelta(days=1)
    start_utc = start_msk.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
    end_utc = end_msk.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
    return start_utc, end_utc


def now_msk() -> datetime:
    return datetime.now(MSK)


def today_msk() -> date:
    return now_msk().date()


def _ru_plural(n: int, one: str, few: str, many: str) -> str:
    n = abs(int(n))
    if 11 <= n % 100 <= 14:
        return many
    rem = n % 10
    if rem == 1:
        return one
    if 2 <= rem <= 4:
        return few
    return many


def pet_age_label(birth_date: date | None, when: date | None = None) -> str | None:
    if birth_date is None:
        return None
    today = when or today_msk()
    if birth_date > today:
        return None
    total_days = (today - birth_date).days
    if total_days < 0:
        return None
    if total_days < 14:
        return f"{total_days} {_ru_plural(total_days, 'день', 'дня', 'дней')}"

    years = today.year - birth_date.year
    months = today.month - birth_date.month
    if today.day < birth_date.day:
        months -= 1
    if months < 0:
        years -= 1
        months += 12

    if years >= 1:
        y_part = f"{years} {_ru_plural(years, 'год', 'года', 'лет')}"
        if months > 0:
            return f"{y_part} {months} {_ru_plural(months, 'месяц', 'месяца', 'месяцев')}"
        return y_part
    if months >= 1:
        return f"{months} {_ru_plural(months, 'месяц', 'месяца', 'месяцев')}"
    return f"{total_days} {_ru_plural(total_days, 'день', 'дня', 'дней')}"


def parse_commands(raw: str | None) -> list[str]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    if not isinstance(data, list):
        return []
    out: list[str] = []
    for item in data:
        if isinstance(item, str):
            s = item.strip()
            if s:
                out.append(s)
    return out


def dump_commands(commands: list[str]) -> str:
    cleaned = [c.strip() for c in commands if c and c.strip()]
    return json.dumps(cleaned, ensure_ascii=False)


def _as_bool(value: Any) -> bool:
    return value is True or value == 1


def _notify_flags(item: dict[str, Any]) -> dict[str, bool]:
    return {
        "notify_enabled": _as_bool(item.get("notify_enabled")),
        "notify_24h": _as_bool(item.get("notify_24h")),
        "notify_1h": _as_bool(item.get("notify_1h")),
        "notify_5m": _as_bool(item.get("notify_5m")),
    }


def _normalize_time(value: str, default: str = "09:00") -> str:
    raw = (value or "").strip()
    m = _TIME_RE.match(raw)
    if not m:
        return default
    return f"{int(m.group(1)):02d}:{m.group(2)}"


def _parse_json_list(raw: str | None) -> list[dict[str, Any]]:
    if not raw:
        return []
    try:
        data = json.loads(raw)
    except json.JSONDecodeError:
        return []
    return data if isinstance(data, list) else []


def parse_feeding_schedule(raw: str | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in _parse_json_list(raw):
        if not isinstance(item, dict):
            continue
        grams = item.get("grams")
        try:
            grams_f = float(grams) if grams is not None else None
        except (TypeError, ValueError):
            grams_f = None
        out.append(
            {
                "time": _normalize_time(str(item.get("time", "09:00"))),
                "grams": grams_f,
            }
        )
    return out


def parse_walk_schedule(raw: str | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in _parse_json_list(raw):
        if not isinstance(item, dict):
            continue
        dur = item.get("duration_min")
        try:
            dur_i = int(dur) if dur is not None else None
            if dur_i is not None and dur_i < 1:
                dur_i = None
        except (TypeError, ValueError):
            dur_i = None
        out.append(
            {
                "time": _normalize_time(str(item.get("time", "09:00"))),
                "duration_min": dur_i,
            }
        )
    return out


def parse_procedures(raw: str | None) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []
    for item in _parse_json_list(raw):
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        proc_id = str(item.get("id") or "").strip() or str(uuid.uuid4())
        schedule_type = item.get("schedule_type", "daily")
        if schedule_type not in ("daily", "weekly"):
            schedule_type = "daily"
        weekdays: list[int] = []
        for w in item.get("weekdays") or []:
            try:
                n = int(w)
            except (TypeError, ValueError):
                continue
            if 0 <= n <= 6:
                weekdays.append(n)
        weekdays = sorted(set(weekdays))
        if schedule_type == "weekly" and not weekdays:
            weekdays = [0]
        out.append(
            {
                "id": proc_id,
                "title": title[:120],
                "description": str(item.get("description", ""))[:2000].strip(),
                "schedule_type": schedule_type,
                "weekdays": weekdays,
                "time": _normalize_time(str(item.get("time", "09:00"))),
                **_notify_flags(item),
            }
        )
    return out


def dump_feeding_schedule(slots: list[dict[str, Any]]) -> str:
    cleaned = []
    for item in slots:
        grams = item.get("grams")
        try:
            grams_f = float(grams) if grams is not None else None
        except (TypeError, ValueError):
            grams_f = None
        cleaned.append(
            {
                "time": _normalize_time(str(item.get("time", "09:00"))),
                "grams": grams_f,
            }
        )
    return json.dumps(cleaned, ensure_ascii=False)


def dump_walk_schedule(slots: list[dict[str, Any]]) -> str:
    cleaned = []
    for item in slots:
        dur = item.get("duration_min")
        try:
            dur_i = int(dur) if dur is not None else None
        except (TypeError, ValueError):
            dur_i = None
        cleaned.append(
            {
                "time": _normalize_time(str(item.get("time", "09:00"))),
                "duration_min": dur_i,
            }
        )
    return json.dumps(cleaned, ensure_ascii=False)


def dump_procedures(procedures: list[dict[str, Any]]) -> str:
    cleaned = []
    for item in procedures:
        title = str(item.get("title", "")).strip()
        if not title:
            continue
        proc_id = str(item.get("id") or "").strip() or str(uuid.uuid4())
        schedule_type = item.get("schedule_type", "daily")
        if schedule_type not in ("daily", "weekly"):
            schedule_type = "daily"
        weekdays = sorted(
            {int(w) for w in (item.get("weekdays") or []) if isinstance(w, (int, str)) and str(w).isdigit() and 0 <= int(w) <= 6}
        )
        if schedule_type == "weekly" and not weekdays:
            weekdays = [0]
        cleaned.append(
            {
                "id": proc_id,
                "title": title[:120],
                "description": str(item.get("description", ""))[:2000].strip(),
                "schedule_type": schedule_type,
                "weekdays": weekdays,
                "time": _normalize_time(str(item.get("time", "09:00"))),
                **_notify_flags(item),
            }
        )
    return json.dumps(cleaned, ensure_ascii=False)


def default_feeding_schedule(count: int, portion_g: float | None) -> list[dict[str, Any]]:
    count = max(1, min(count, 12))
    grams = portion_g if portion_g and portion_g > 0 else 150.0
    start_h = 8
    span = 12
    step = span / count if count > 1 else 0
    slots = []
    for i in range(count):
        h = start_h + int(step * i)
        m = int((step * i % 1) * 60) if count > 1 else 0
        slots.append({"time": f"{h:02d}:{m:02d}", "grams": grams})
    return slots


def default_walk_schedule(count: int) -> list[dict[str, Any]]:
    count = max(0, min(count, 12))
    if count == 0:
        return []
    defaults = [("07:30", 30), ("13:00", 20), ("18:30", 40), ("22:00", 15)]
    slots = []
    for i in range(count):
        t, d = defaults[i % len(defaults)]
        slots.append({"time": t, "duration_min": d})
    return slots


def sync_feeding_schedule(profile: PetProfile) -> list[dict[str, Any]]:
    slots = parse_feeding_schedule(profile.feeding_schedule)
    need = max(1, profile.feedings_per_day)
    if len(slots) != need:
        slots = default_feeding_schedule(need, profile.portion_weight_g)
        profile.feeding_schedule = dump_feeding_schedule(slots)
    return slots


def sync_walk_schedule(profile: PetProfile) -> list[dict[str, Any]]:
    slots = parse_walk_schedule(profile.walk_schedule)
    need = max(0, profile.walks_per_day)
    if len(slots) != need:
        slots = default_walk_schedule(need)
        profile.walk_schedule = dump_walk_schedule(slots)
    return slots


def _parse_activity_meta(notes: str | None) -> dict[str, Any]:
    if not notes:
        return {}
    try:
        data = json.loads(notes)
    except json.JSONDecodeError:
        return {}
    return data if isinstance(data, dict) else {}


def _today_activities(db: Session, pet_id: int) -> list[PetActivity]:
    start, end = _msk_day_bounds_utc_naive()
    q = (
        select(PetActivity)
        .where(
            PetActivity.pet_id == pet_id,
            PetActivity.occurred_at >= start,
            PetActivity.occurred_at < end,
        )
        .order_by(PetActivity.occurred_at.desc())
    )
    return list(db.scalars(q).all())


def _walk_open(meta: dict[str, Any]) -> bool:
    return meta.get("status") == "active" and not meta.get("ended_at")


def slots_with_status(
    activities: list[PetActivity],
    category: str,
    slots: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    done_indexes: set[int] = set()
    open_indexes: set[int] = set()
    finished_meta: dict[int, dict[str, Any]] = {}
    for row in activities:
        if row.category != category:
            continue
        meta = _parse_activity_meta(row.notes)
        if "slot" not in meta:
            continue
        try:
            index = int(meta["slot"])
        except (TypeError, ValueError):
            continue
        if category == "walk" and _walk_open(meta):
            open_indexes.add(index)
            continue
        done_indexes.add(index)
        finished_meta.setdefault(index, meta)
    result = []
    for i, slot in enumerate(slots):
        extra: dict[str, Any] = {}
        if category == "walk":
            meta = finished_meta.get(i) or {}
            name = meta.get("walker_name") or meta.get("by_name")
            extra["walker_name"] = name if isinstance(name, str) and name else None
            extra["walked_min"] = _walked_minutes(meta.get("duration_sec"))
            extra["in_progress"] = i in open_indexes and i not in done_indexes
        result.append({**slot, "slot_index": i, "done": i in done_indexes, **extra})
    return result


def _walked_minutes(raw: Any) -> int | None:
    try:
        seconds = int(raw)
    except (TypeError, ValueError):
        return None
    if seconds < 0:
        return None
    if seconds == 0:
        return 0
    return max(1, round(seconds / 60))


def procedures_today_status(
    procedures: list[dict[str, Any]],
    activities: list[PetActivity],
    when: datetime | None = None,
) -> list[dict[str, Any]]:
    now = when or now_msk()
    weekday = now.weekday()
    done_ids: set[str] = set()
    for row in activities:
        if row.category != "procedure":
            continue
        meta = _parse_activity_meta(row.notes)
        pid = meta.get("procedure_id")
        if isinstance(pid, str) and pid:
            done_ids.add(pid)

    out: list[dict[str, Any]] = []
    for proc in procedures:
        if proc["schedule_type"] == "daily" or weekday in proc.get("weekdays", []):
            out.append(
                {
                    **proc,
                    "done": proc["id"] in done_ids,
                }
            )
    out.sort(key=lambda p: p.get("time", "99:99"))
    return out


def day_stats(db: Session, pet_id: int) -> dict[str, int]:
    start, end = _msk_day_bounds_utc_naive()
    base = (
        select(PetActivity.category, func.count())
        .where(
            PetActivity.pet_id == pet_id,
            PetActivity.occurred_at >= start,
            PetActivity.occurred_at < end,
        )
        .group_by(PetActivity.category)
    )
    counts = {cat: int(n) for cat, n in db.execute(base).all()}
    open_walks = 0
    for row in _today_activities(db, pet_id):
        if row.category == "walk" and _walk_open(_parse_activity_meta(row.notes)):
            open_walks += 1
    feedings = counts.get("feeding", 0)
    walks = max(0, counts.get("walk", 0) - open_walks)
    total_logged = sum(counts.values())
    return {
        "feedings_today": feedings,
        "walks_today": walks,
        "activities_today": total_logged,
        "care_done_today": feedings + walks,
    }


def get_or_create_home_pet(db: Session) -> tuple[Pet, PetProfile]:
    pet = db.scalar(select(Pet).order_by(Pet.id).limit(1))
    if pet is None:
        pet = Pet(name="Федя", kind="dog", emoji="🐕", notes=None)
        db.add(pet)
        db.flush()

    profile = db.scalar(select(PetProfile).where(PetProfile.pet_id == pet.id))
    if profile is None:
        feeding = default_feeding_schedule(2, 150.0)
        walks = default_walk_schedule(2)
        profile = PetProfile(
            pet_id=pet.id,
            weight_kg=12.5,
            portion_weight_g=150.0,
            feedings_per_day=2,
            walks_per_day=2,
            commands=dump_commands(DEFAULT_COMMANDS),
            feeding_schedule=dump_feeding_schedule(feeding),
            walk_schedule=dump_walk_schedule(walks),
            procedures="[]",
        )
        db.add(profile)
        db.commit()
        db.refresh(pet)
        db.refresh(profile)
    else:
        changed = False
        if not profile.feeding_schedule or profile.feeding_schedule == "[]":
            profile.feeding_schedule = dump_feeding_schedule(
                default_feeding_schedule(profile.feedings_per_day, profile.portion_weight_g)
            )
            changed = True
        if not profile.walk_schedule or profile.walk_schedule == "[]":
            profile.walk_schedule = dump_walk_schedule(default_walk_schedule(profile.walks_per_day))
            changed = True
        if profile.procedures is None:
            profile.procedures = "[]"
            changed = True
        sync_feeding_schedule(profile)
        sync_walk_schedule(profile)
        if changed:
            db.commit()
            db.refresh(profile)
    return pet, profile


def build_home_care(db: Session, pet: Pet, profile: PetProfile) -> dict[str, Any]:
    feeding_slots = sync_feeding_schedule(profile)
    walk_slots = sync_walk_schedule(profile)
    procedures = parse_procedures(profile.procedures)
    activities = _today_activities(db, pet.id)
    return {
        "feeding_slots": slots_with_status(activities, "feeding", feeding_slots),
        "walk_slots": slots_with_status(activities, "walk", walk_slots),
        "procedures": procedures,
        "procedures_today": procedures_today_status(procedures, activities),
    }