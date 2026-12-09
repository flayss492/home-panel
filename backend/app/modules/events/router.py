from datetime import date, datetime, time

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.core.deps import CurrentUser, current_user
from app.modules.events.models import Event
from app.modules.events.schemas import EventCreate, EventRead, EventUpdate

router = APIRouter(prefix="/api/events", tags=["События"], dependencies=[Depends(current_user)])


@router.get("", response_model=list[EventRead])
def list_events(
    user: CurrentUser,
    db: Session = Depends(get_db),
    upcoming: bool | None = Query(None),
    from_date: date | None = Query(None),
    to_date: date | None = Query(None),
    all_users: bool = Query(False, description="Показать события всей семьи"),
):
    q = select(Event)
    if not all_users:
        q = q.where(Event.owner_chat_id == user.chat_id)
    if from_date is not None and to_date is not None:
        start = datetime.combine(from_date, time.min)
        end = datetime.combine(to_date, time.max)
        q = q.where(Event.starts_at >= start, Event.starts_at <= end)
    elif upcoming is not False:
        q = q.where(Event.starts_at >= datetime.combine(datetime.now().date(), time.min))
    return db.scalars(q.order_by(Event.starts_at)).all()


@router.post("", response_model=EventRead, status_code=201)
def create_event(data: EventCreate, user: CurrentUser, db: Session = Depends(get_db)):
    payload = data.model_dump()
    payload["owner_chat_id"] = user.chat_id
    obj = Event(**payload)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{event_id}", response_model=EventRead)
def update_event(event_id: int, data: EventUpdate, db: Session = Depends(get_db)):
    return crud.update(db, crud.get_or_404(db, Event, event_id), data)


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    crud.remove(db, crud.get_or_404(db, Event, event_id))