from datetime import datetime, time

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.modules.events.models import Event
from app.modules.events.schemas import EventCreate, EventRead, EventUpdate

router = APIRouter(prefix="/api/events", tags=["События"])


@router.get("", response_model=list[EventRead])
def list_events(upcoming: bool = Query(True), db: Session = Depends(get_db)):
    q = select(Event)
    if upcoming:
        q = q.where(Event.starts_at >= datetime.combine(datetime.now().date(), time.min))
    return db.scalars(q.order_by(Event.starts_at)).all()


@router.post("", response_model=EventRead, status_code=201)
def create_event(data: EventCreate, db: Session = Depends(get_db)):
    return crud.create(db, Event, data)


@router.patch("/{event_id}", response_model=EventRead)
def update_event(event_id: int, data: EventUpdate, db: Session = Depends(get_db)):
    return crud.update(db, crud.get_or_404(db, Event, event_id), data)


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    crud.remove(db, crud.get_or_404(db, Event, event_id))
