from datetime import datetime, timezone

from fastapi import APIRouter, Depends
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
    day_stats,
    dump_commands,
    get_or_create_home_pet,
    parse_commands,
)

router = APIRouter(prefix="/api/pets", tags=["Домашний питомец"], dependencies=[Depends(current_user)])

_QUICK_TITLES = {"feeding": "Кормление", "walk": "Прогулка"}


def _home_payload(pet: Pet, profile, db: Session) -> PetHomeRead:
    stats = day_stats(db, pet.id)
    return PetHomeRead(
        pet_id=pet.id,
        weight_kg=profile.weight_kg,
        portion_weight_g=profile.portion_weight_g,
        feedings_per_day=profile.feedings_per_day,
        walks_per_day=profile.walks_per_day,
        commands=parse_commands(profile.commands),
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
    if "commands" in payload and payload["commands"] is not None:
        payload["commands"] = dump_commands(payload["commands"])
    for field, value in payload.items():
        setattr(profile, field, value)
    db.commit()
    db.refresh(profile)
    return _home_payload(pet, profile, db)


@router.post("/home/log", response_model=PetActivityRead, status_code=201)
def log_home_activity(data: PetQuickLog, db: Session = Depends(get_db)):
    pet, _profile = get_or_create_home_pet(db)
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    row = PetActivity(
        pet_id=pet.id,
        category=data.category,
        title=_QUICK_TITLES[data.category],
        notes=None,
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
    db: Session = Depends(get_db),
):
    row = crud.get_or_404(db, PetActivity, activity_id)
    if row.pet_id != pet_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Запись не найдена")
    return crud.update(db, row, data)


@router.delete("/{pet_id}/activities/{activity_id}", status_code=204)
def delete_activity(pet_id: int, activity_id: int, db: Session = Depends(get_db)):
    row = crud.get_or_404(db, PetActivity, activity_id)
    if row.pet_id != pet_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Запись не найдена")
    crud.remove(db, row)