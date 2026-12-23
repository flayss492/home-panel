from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.core.deps import CurrentUser, current_user
from app.modules.events.models import Event
from app.modules.events.recurrence import (
    REPEAT_NONE,
    REPEAT_WEEKDAYS,
    dump_weekdays,
    next_occurrence,
    occurrences_between,
    parse_weekdays,
)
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


def _read_event(event: Event, starts_at: datetime | None = None) -> EventRead:
    payload = EventRead.model_validate(event)
    series = event.starts_at
    occurrence = starts_at if starts_at is not None else series
    return payload.model_copy(update={"starts_at": occurrence, "series_starts_at": series})


def _repeat_of(event: Event) -> str:
    return event.repeat or REPEAT_NONE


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
    rows = db.scalars(q.order_by(Event.starts_at, Event.id)).all()

    if from_date is not None and to_date is not None:
        start, _ = _msk_day_bounds_utc_naive(from_date)
        _, end = _msk_day_bounds_utc_naive(to_date)
        found: list[EventRead] = []
        for event in rows:
            for occurrence in occurrences_between(
                starts_at=event.starts_at,
                repeat=_repeat_of(event),
                weekdays=event.repeat_weekdays,
                until=event.repeat_until,
                range_start=start,
                range_end=end,
            ):
                found.append(_read_event(event, occurrence))
        found.sort(key=lambda item: (item.starts_at, item.id))
        return found

    if upcoming is False:
        return [_read_event(event) for event in rows]

    start, _ = _msk_day_bounds_utc_naive(datetime.now(MSK).date())
    found = []
    for event in rows:
        occurrence = next_occurrence(
            starts_at=event.starts_at,
            repeat=_repeat_of(event),
            weekdays=event.repeat_weekdays,
            until=event.repeat_until,
            range_start=start,
        )
        if occurrence is not None:
            found.append(_read_event(event, occurrence))
    found.sort(key=lambda item: (item.starts_at, item.id))
    return found


@router.post("", response_model=EventRead, status_code=201)
def create_event(data: EventCreate, user: CurrentUser, db: Session = Depends(get_db)):
    payload = data.model_dump()
    payload["owner_chat_id"] = user.chat_id
    payload["repeat_weekdays"] = dump_weekdays(payload.get("repeat_weekdays"))
    obj = Event(**payload)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return _read_event(obj)


@router.patch("/{event_id}", response_model=EventRead)
def update_event(event_id: int, data: EventUpdate, db: Session = Depends(get_db)):
    obj = crud.get_or_404(db, Event, event_id)
    payload = data.model_dump(exclude_unset=True)
    if "repeat_weekdays" in payload:
        payload["repeat_weekdays"] = dump_weekdays(payload["repeat_weekdays"])
    for field, value in payload.items():
        setattr(obj, field, value)

    repeat = obj.repeat or REPEAT_NONE
    weekdays = parse_weekdays(obj.repeat_weekdays)
    if repeat == REPEAT_WEEKDAYS and not weekdays:
        raise HTTPException(status_code=422, detail="Выберите хотя бы один день недели")
    if repeat != REPEAT_WEEKDAYS:
        obj.repeat_weekdays = "[]"
    if repeat == REPEAT_NONE:
        obj.repeat_until = None
    obj.repeat = repeat

    db.commit()
    db.refresh(obj)
    return _read_event(obj)


@router.delete("/{event_id}", status_code=204)
def delete_event(event_id: int, db: Session = Depends(get_db)):
    crud.remove(db, crud.get_or_404(db, Event, event_id))
