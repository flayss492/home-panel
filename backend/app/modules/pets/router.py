import json
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.core.deps import current_user
from app.modules.pets.models import Pet, PetActivity
from app.modules.pets.schemas import (
    PetActivityCreate,
    PetActivityRead,
    PetActivityUpdate,
    PetCreate,
    PetDayStats,
    PetHomeRead,
    PetHomeUpdate,
    PetQuickLog,
    PetRead,
    PetUpdate,
)
from app.modules.pets.service import (
    build_home_care,
    day_stats,
    dump_commands,
    dump_feeding_schedule,
    dump_procedures,
    dump_walk_schedule,
    get_or_create_home_pet,
    parse_commands,
    parse_procedures,
    pet_age_label,
    sync_feeding_schedule,
    sync_walk_schedule,
    today_msk,
)

router = APIRouter(prefix="/api/pets", tags=["Домашний питомец"], dependencies=[Depends(current_user)])

_QUICK_TITLES = {"feeding": "Кормление", "walk": "Прогулка", "procedure": "Процедура"}


def _home_payload(pet: Pet, profile, db: Session) -> PetHomeRead:
    stats = day_stats(db, pet.id)
    care = build_home_care(db, pet, profile)
    return PetHomeRead(
        pet_id=pet.id,
        birth_date=pet.birth_date,
        age_label=pet_age_label(pet.birth_date),
        weight_kg=profile.weight_kg,
        portion_weight_g=profile.portion_weight_g,
        feedings_per_day=profile.feedings_per_day,
        walks_per_day=profile.walks_per_day,
        commands=parse_commands(profile.commands),
        feeding_slots=care["feeding_slots"],
        walk_slots=care["walk_slots"],
        procedures=care["procedures"],
        procedures_today=care["procedures_today"],
        stats=PetDayStats(**stats),
    )


@router.get("/home", response_model=PetHomeRead)
def get_home_pet(db: Session = Depends(get_db)):
    pet, profile = get_or_create_home_pet(db)
    return _home_payload(pet, profile, db)


@router.patch("/home", response_model=PetHomeRead)
def update_home_pet(data: PetHomeUpdate, db: Session = Depends(get_db)):
    pet, profile = get_or_create_home_pet(db)
    payload = data.model_dump(exclude_unset=True)

    if "birth_date" in payload:
        birth = payload.pop("birth_date")
        if birth is not None and birth > today_msk():
            raise HTTPException(status_code=400, detail="Дата рождения не может быть в будущем")
        pet.birth_date = birth

    if "commands" in payload and payload["commands"] is not None:
        payload["commands"] = dump_commands(payload["commands"])

    if "feeding_schedule" in payload and payload["feeding_schedule"] is not None:
        feedings = payload.get("feedings_per_day", profile.feedings_per_day)
        slots = [s if isinstance(s, dict) else s.model_dump() for s in payload["feeding_schedule"]]
        if len(slots) != feedings:
            raise HTTPException(
                status_code=400,
                detail=f"Нужно {feedings} кормлений в расписании",
            )
        payload["feeding_schedule"] = dump_feeding_schedule(slots)

    if "walk_schedule" in payload and payload["walk_schedule"] is not None:
        walks = payload.get("walks_per_day", profile.walks_per_day)
        slots = [s if isinstance(s, dict) else s.model_dump() for s in payload["walk_schedule"]]
        if len(slots) != walks:
            raise HTTPException(
                status_code=400,
                detail=f"Нужно {walks} прогулок в расписании",
            )
        payload["walk_schedule"] = dump_walk_schedule(slots)

    if "procedures" in payload and payload["procedures"] is not None:
        procs = [p if isinstance(p, dict) else p.model_dump() for p in payload["procedures"]]
        payload["procedures"] = dump_procedures(procs)

    for field, value in payload.items():
        setattr(profile, field, value)

    if "feedings_per_day" in payload and "feeding_schedule" not in payload:
        sync_feeding_schedule(profile)
    if "walks_per_day" in payload and "walk_schedule" not in payload:
        sync_walk_schedule(profile)

    db.commit()
    db.refresh(pet)
    db.refresh(profile)
    return _home_payload(pet, profile, db)


@router.post("/home/log", response_model=PetActivityRead, status_code=201)
def log_home_activity(data: PetQuickLog, db: Session = Depends(get_db)):
    pet, profile = get_or_create_home_pet(db)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    notes: str | None = None
    title = _QUICK_TITLES[data.category]

    if data.category == "procedure":
        if not data.procedure_id:
            raise HTTPException(status_code=400, detail="Укажите процедуру")
        procs = {p["id"]: p for p in parse_procedures(profile.procedures)}
        proc = procs.get(data.procedure_id)
        if proc is None:
            raise HTTPException(status_code=404, detail="Процедура не найдена")
        title = proc["title"]
        notes = json.dumps({"procedure_id": data.procedure_id}, ensure_ascii=False)
    elif data.slot_index is not None:
        if data.category == "feeding":
            slots = sync_feeding_schedule(profile)
        else:
            slots = sync_walk_schedule(profile)
        if data.slot_index < 0 or data.slot_index >= len(slots):
            raise HTTPException(status_code=400, detail="Неверный слот")
        slot = slots[data.slot_index]
        title = f"{title} {slot['time']}"
        notes = json.dumps({"slot": data.slot_index}, ensure_ascii=False)

    row = PetActivity(
        pet_id=pet.id,
        category=data.category,
        title=title,
        notes=notes,
        occurred_at=now,
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.get("", response_model=list[PetRead])
def list_pets(db: Session = Depends(get_db)):
    return db.scalars(select(Pet).order_by(Pet.id)).all()


@router.post("", response_model=PetRead, status_code=201)
def create_pet(data: PetCreate, db: Session = Depends(get_db)):
    return crud.create(db, Pet, data)


@router.patch("/{pet_id}", response_model=PetRead)
def update_pet(pet_id: int, data: PetUpdate, db: Session = Depends(get_db)):
    return crud.update(db, crud.get_or_404(db, Pet, pet_id), data)


@router.delete("/{pet_id}", status_code=204)
def delete_pet(pet_id: int, db: Session = Depends(get_db)):
    crud.remove(db, crud.get_or_404(db, Pet, pet_id))


@router.get("/{pet_id}/activities", response_model=list[PetActivityRead])
def list_activities(pet_id: int, db: Session = Depends(get_db)):
    crud.get_or_404(db, Pet, pet_id)
    q = select(PetActivity).where(PetActivity.pet_id == pet_id).order_by(PetActivity.occurred_at.desc())
    return db.scalars(q).all()


@router.post("/{pet_id}/activities", response_model=PetActivityRead, status_code=201)
def create_activity(pet_id: int, data: PetActivityCreate, db: Session = Depends(get_db)):
    crud.get_or_404(db, Pet, pet_id)
    row = PetActivity(pet_id=pet_id, **data.model_dump())
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


@router.patch("/{pet_id}/activities/{activity_id}", response_model=PetActivityRead)
def update_activity(
    pet_id: int,
    activity_id: int,
    data: PetActivityUpdate,
    db: Session = Depends(get_db)):
    row = crud.get_or_404(db, PetActivity, activity_id)
    if row.pet_id != pet_id:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    return crud.update(db, row, data)


@router.delete("/{pet_id}/activities/{activity_id}", status_code=204)
def delete_activity(pet_id: int, activity_id: int, db: Session = Depends(get_db)):
    row = crud.get_or_404(db, PetActivity, activity_id)
    if row.pet_id != pet_id:
        raise HTTPException(status_code=404, detail="Запись не найдена")
    crud.remove(db, row)