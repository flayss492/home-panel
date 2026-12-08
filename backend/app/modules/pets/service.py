"""Помощники для домашнего питомца: профиль и дневная статистика."""
from __future__ import annotations

import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.pets.models import Pet, PetActivity, PetProfile

MSK = ZoneInfo("Europe/Moscow")

DEFAULT_COMMANDS = ["Сидеть", "Лежать", "Ко мне", "Место", "Фу"]


def _msk_day_bounds_utc_naive() -> tuple[datetime, datetime]:
    now_msk = datetime.now(MSK)
    start_msk = now_msk.replace(hour=0, minute=0, second=0, microsecond=0)
    end_msk = start_msk + timedelta(days=1)
    start_utc = start_msk.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
    end_utc = end_msk.astimezone(ZoneInfo("UTC")).replace(tzinfo=None)
    return start_utc, end_utc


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


def get_or_create_home_pet(db: Session) -> tuple[Pet, PetProfile]:
    pet = db.scalar(select(Pet).order_by(Pet.id).limit(1))
    if pet is None:
        pet = Pet(name="Федя", kind="dog", emoji="🐕", notes=None)
        db.add(pet)
        db.flush()

    profile = db.scalar(select(PetProfile).where(PetProfile.pet_id == pet.id))
    if profile is None:
        profile = PetProfile(
            pet_id=pet.id,
            weight_kg=12.5,
            portion_weight_g=150.0,
            feedings_per_day=2,
            walks_per_day=2,
            commands=dump_commands(DEFAULT_COMMANDS),
        )
        db.add(profile)
        db.commit()
        db.refresh(pet)
        db.refresh(profile)
    return pet, profile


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
    feedings = counts.get("feeding", 0)
    walks = counts.get("walk", 0)
    total_logged = sum(counts.values())
    return {
        "feedings_today": feedings,
        "walks_today": walks,
        "activities_today": total_logged,
        "care_done_today": feedings + walks,
    }