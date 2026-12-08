from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EventCreate(BaseModel):
    title: str
    starts_at: datetime
    location: str | None = None
    description: str | None = None


class EventUpdate(BaseModel):
    title: str | None = None
    starts_at: datetime | None = None
    location: str | None = None
    description: str | None = None


class EventRead(EventCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime
