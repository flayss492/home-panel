from datetime import date, datetime

from pydantic import BaseModel, ConfigDict


class TaskCreate(BaseModel):
    title: str
    due_date: date | None = None


class TaskUpdate(BaseModel):
    title: str | None = None
    due_date: date | None = None
    done: bool | None = None


class TaskRead(TaskCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    done: bool
    created_at: datetime
