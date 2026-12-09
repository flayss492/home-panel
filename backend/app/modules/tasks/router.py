from datetime import datetime
from typing import Literal
from zoneinfo import ZoneInfo

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, delete, or_, select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.core.deps import CurrentUser, current_user
from app.modules.tasks.models import Task
from app.modules.tasks.schemas import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["Список дел"], dependencies=[Depends(current_user)])

MSK = ZoneInfo("Europe/Moscow")
UTC = ZoneInfo("UTC")


def purge_stale_tasks(db: Session, now: datetime | None = None) -> None:
    """Дела прошлого дня не переносятся: в полночь по Москве список пустой."""
    now = now or datetime.now(MSK)
    today = now.date()
    start = datetime(today.year, today.month, today.day, tzinfo=MSK)
    cutoff = start.astimezone(UTC).replace(tzinfo=None)
    db.execute(
        delete(Task).where(
            or_(
                and_(Task.due_date.is_not(None), Task.due_date < today),
                and_(Task.due_date.is_(None), Task.created_at < cutoff),
            )
        )
    )
    db.commit()


@router.get("", response_model=list[TaskRead])
def list_tasks(
    user: CurrentUser,
    db: Session = Depends(get_db),
    scope: Literal["today", "all"] = Query("all"),
    all_users: bool = Query(False, description="Показать дела всей семьи"),
):
    purge_stale_tasks(db)
    today = datetime.now(MSK).date()
    q = select(Task)
    if not all_users:
        q = q.where(Task.owner_chat_id == user.chat_id)
    if scope == "today":
        q = q.where(Task.due_date == today)
    q = q.order_by(Task.done, Task.due_date.nulls_last(), Task.id.desc())
    return db.scalars(q).all()


@router.post("", response_model=TaskRead, status_code=201)
def create_task(data: TaskCreate, user: CurrentUser, db: Session = Depends(get_db)):
    payload = data.model_dump()
    payload["owner_chat_id"] = user.chat_id
    obj = Task(**payload)
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(task_id: int, data: TaskUpdate, db: Session = Depends(get_db)):
    return crud.update(db, crud.get_or_404(db, Task, task_id), data)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    crud.remove(db, crud.get_or_404(db, Task, task_id))
