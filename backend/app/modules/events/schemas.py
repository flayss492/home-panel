from datetime import datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator

UTC = ZoneInfo("UTC")


def naive_utc(value: datetime) -> datetime:
    """В базе события хранятся как UTC без пояса."""
    if value.tzinfo is None:
        return value
    return value.astimezone(UTC).replace(tzinfo=None)


def aware_utc(value: datetime) -> datetime:
    if value.tzinfo is None:
        return value.replace(tzinfo=UTC)
    return value.astimezone(UTC)


ALLOWED_EVENT_COLORS = frozenset({"sky", "mint", "lavender", "coral", "amber", "rose", "slate"})


class EventCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    starts_at: datetime
    location: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    color: str = Field(default="sky", max_length=20)
    notify_enabled: bool = False
    notify_24h: bool = False
    notify_1h: bool = False
    notify_5m: bool = False
    notify_all: bool = False

    @field_validator("color")
    @classmethod
    def validate_color(cls, v: str) -> str:
        if v not in ALLOWED_EVENT_COLORS:
            return "sky"
        return v

    @field_validator("title")
    @classmethod
    def normalize_title(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Название не может быть пустым")
        return s

    @field_validator("location")
    @classmethod
    def normalize_location(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        return s or None

    @field_validator("description")
    @classmethod
    def normalize_description(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        return s or None

    @field_validator("starts_at")
    @classmethod
    def store_starts_at_utc(cls, v: datetime) -> datetime:
        return naive_utc(v)


class EventUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    starts_at: datetime | None = None
    location: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=4000)
    color: str | None = Field(default=None, max_length=20)
    notify_enabled: bool | None = None
    notify_24h: bool | None = None
    notify_1h: bool | None = None
    notify_5m: bool | None = None
    notify_all: bool | None = None

    @field_validator("color")
    @classmethod
    def validate_color(cls, v: str | None) -> str | None:
        if v is None:
            return None
        if v not in ALLOWED_EVENT_COLORS:
            return "sky"
        return v

    @field_validator("title")
    @classmethod
    def normalize_title(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        if not s:
            raise ValueError("Название не может быть пустым")
        return s

    @field_validator("location", "description")
    @classmethod
    def normalize_optional_text(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        return s or None

    @field_validator("starts_at")
    @classmethod
    def store_starts_at_utc(cls, v: datetime | None) -> datetime | None:
        if v is None:
            return None
        return naive_utc(v)


class EventRead(EventCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_chat_id: str | None = None
    created_at: datetime

    @field_serializer("starts_at", "created_at")
    def serialize_utc(self, value: datetime) -> datetime:
        return aware_utc(value)