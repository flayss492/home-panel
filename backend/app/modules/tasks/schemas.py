from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class TaskCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    due_date: date | None = None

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
    done: bool | None = None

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