from datetime import date, datetime, time

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    due_date: date | None = None
    due_time: time | None = None
    notify_enabled: bool = False
    notify_24h: bool = False
    notify_1h: bool = False
    notify_5m: bool = False
    notify_all: bool = False

    @field_validator("title")
    @classmethod
    def normalize_title(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Название не может быть пустым")
        return s


class TaskUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    due_date: date | None = None
    due_time: time | None = None
    done: bool | None = None
    notify_enabled: bool | None = None
    notify_24h: bool | None = None
    notify_1h: bool | None = None
    notify_5m: bool | None = None
    notify_all: bool | None = None

    @field_validator("title")
    @classmethod
    def normalize_title(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        if not s:
            raise ValueError("Название не может быть пустым")
        return s


class TaskRead(TaskCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    done: bool
    owner_chat_id: str | None = None
    created_at: datetime