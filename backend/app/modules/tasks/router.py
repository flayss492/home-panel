from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.core.deps import CurrentUser, current_user
from app.modules.tasks.models import Task
from app.modules.tasks.schemas import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["Список дел"], dependencies=[Depends(current_user)])


@router.get("", response_model=list[TaskRead])
def list_tasks(
    user: CurrentUser,
    db: Session = Depends(get_db),
    scope: Literal["today", "all"] = Query("all"),
    all_users: bool = Query(False, description="Показать дела всей семьи"),
):
    q = select(Task)
    if not all_users:
        q = q.where(Task.owner_chat_id == user.chat_id)
    if scope == "today":
        today = date.today()
        # дела на сегодня + невыполненные просроченные
        q = q.where(
            or_(Task.due_date == today, and_(Task.due_date < today, Task.done.is_(False)))
        )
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
