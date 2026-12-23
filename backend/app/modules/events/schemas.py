from datetime import date, datetime
from zoneinfo import ZoneInfo

from pydantic import BaseModel, ConfigDict, Field, field_serializer, field_validator, model_validator

from app.modules.events.recurrence import (
    ALLOWED_REPEATS,
    REPEAT_NONE,
    REPEAT_WEEKDAYS,
    parse_weekdays,
)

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


def _normalize_repeat(v: str | None) -> str:
    if v is None or v == "":
        return REPEAT_NONE
    if v not in ALLOWED_REPEATS:
        raise ValueError("Неизвестный тип повтора")
    return v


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
    repeat: str = REPEAT_NONE
    repeat_weekdays: list[int] = Field(default_factory=list)
    repeat_until: date | None = None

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

    @field_validator("repeat")
    @classmethod
    def validate_repeat(cls, v: str) -> str:
        return _normalize_repeat(v)

    @field_validator("repeat_weekdays", mode="before")
    @classmethod
    def validate_weekdays(cls, v) -> list[int]:
        return parse_weekdays(v)

    @model_validator(mode="after")
    def validate_repeat_shape(self):
        if self.repeat == REPEAT_WEEKDAYS and not self.repeat_weekdays:
            raise ValueError("Выберите хотя бы один день недели")
        if self.repeat != REPEAT_WEEKDAYS:
            self.repeat_weekdays = []
        if self.repeat == REPEAT_NONE:
            self.repeat_until = None
        return self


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
    repeat: str | None = None
    repeat_weekdays: list[int] | None = None
    repeat_until: date | None = None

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

    @field_validator("repeat")
    @classmethod
    def validate_repeat(cls, v: str | None) -> str | None:
        if v is None:
            return None
        return _normalize_repeat(v)

    @field_validator("repeat_weekdays", mode="before")
    @classmethod
    def validate_weekdays(cls, v) -> list[int] | None:
        if v is None:
            return None
        return parse_weekdays(v)


class EventRead(EventCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    owner_chat_id: str | None = None
    created_at: datetime
    series_starts_at: datetime | None = None

    @field_validator("repeat_weekdays", mode="before")
    @classmethod
    def validate_weekdays(cls, v) -> list[int]:
        return parse_weekdays(v)

    @field_serializer("starts_at", "created_at", "series_starts_at")
    def serialize_utc(self, value: datetime | None) -> datetime | None:
        if value is None:
            return None
        return aware_utc(value)
