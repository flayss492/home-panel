from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.core.deps import CurrentUser, current_user
from app.modules.events.models import Event
from app.modules.events.schemas import EventCreate, EventRead, EventUpdate

router = APIRouter(prefix="/api/events", tags=["События"], dependencies=[Depends(current_user)])

MSK = ZoneInfo("Europe/Moscow")
UTC = ZoneInfo("UTC")


def _msk_day_bounds_utc_naive(day: date) -> tuple[datetime, datetime]:
    start = datetime(day.year, day.month, day.day, tzinfo=MSK)
    end = start + timedelta(days=1)
    return (
        start.astimezone(UTC).replace(tzinfo=None),
        end.astimezone(UTC).replace(tzinfo=None),
    )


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
        start, _ = _msk_day_bounds_utc_naive(from_date)
        _, end = _msk_day_bounds_utc_naive(to_date)
        q = q.where(Event.starts_at >= start, Event.starts_at < end)
    elif upcoming is not False:
        start, _ = _msk_day_bounds_utc_naive(datetime.now(MSK).date())
        q = q.where(Event.starts_at >= start)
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