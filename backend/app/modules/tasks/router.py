from datetime import date
from typing import Literal

from fastapi import APIRouter, Depends, Query
from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.core.deps import current_user
from app.modules.tasks.models import Task
from app.modules.tasks.schemas import TaskCreate, TaskRead, TaskUpdate

router = APIRouter(prefix="/api/tasks", tags=["Список дел"], dependencies=[Depends(current_user)])


@router.get("", response_model=list[TaskRead])
def list_tasks(
    scope: Literal["today", "all"] = Query("all"),
    db: Session = Depends(get_db),
):
    q = select(Task)
    if scope == "today":
        today = date.today()
        # дела на сегодня + невыполненные просроченные
        q = q.where(
            or_(Task.due_date == today, and_(Task.due_date < today, Task.done.is_(False)))
        )
    q = q.order_by(Task.done, Task.due_date.nulls_last(), Task.id.desc())
    return db.scalars(q).all()


@router.post("", response_model=TaskRead, status_code=201)
def create_task(data: TaskCreate, db: Session = Depends(get_db)):
    return crud.create(db, Task, data)


@router.patch("/{task_id}", response_model=TaskRead)
def update_task(task_id: int, data: TaskUpdate, db: Session = Depends(get_db)):
    return crud.update(db, crud.get_or_404(db, Task, task_id), data)


@router.delete("/{task_id}", status_code=204)
def delete_task(task_id: int, db: Session = Depends(get_db)):
    crud.remove(db, crud.get_or_404(db, Task, task_id))
