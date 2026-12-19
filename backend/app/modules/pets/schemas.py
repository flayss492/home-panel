from datetime import date, datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

PET_CATEGORIES = frozenset({"feeding", "walk", "vet", "groom", "note", "play", "procedure"})


class PetCreate(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    kind: str = Field(default="other", max_length=50)
    emoji: str = Field(default="🐾", max_length=8)
    birth_date: date | None = None
    notes: str | None = Field(default=None, max_length=2000)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Имя не может быть пустым")
        return s


class PetUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=100)
    kind: str | None = Field(default=None, max_length=50)
    emoji: str | None = Field(default=None, max_length=8)
    birth_date: date | None = None
    notes: str | None = Field(default=None, max_length=2000)


class PetRead(PetCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    created_at: datetime


class PetActivityCreate(BaseModel):
    category: str = Field(default="note", max_length=30)
    title: str = Field(min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    occurred_at: datetime

    @field_validator("title")
    @classmethod
    def normalize_title(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Название не может быть пустым")
        return s

    @field_validator("category")
    @classmethod
    def validate_category(cls, v: str) -> str:
        if v not in PET_CATEGORIES:
            return "note"
        return v


class PetActivityUpdate(BaseModel):
    category: str | None = Field(default=None, max_length=30)
    title: str | None = Field(default=None, min_length=1, max_length=200)
    notes: str | None = Field(default=None, max_length=2000)
    occurred_at: datetime | None = None


class PetActivityRead(PetActivityCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    pet_id: int
    created_at: datetime


class FeedingSlot(BaseModel):
    time: str
    grams: float | None = None
    slot_index: int = 0
    done: bool = False


class WalkSlot(BaseModel):
    time: str
    duration_min: int | None = None
    slot_index: int = 0
    done: bool = False
    in_progress: bool = False
    walker_name: str | None = None
    walked_min: int | None = None


class PetProcedure(BaseModel):
    id: str
    title: str
    description: str = ""
    schedule_type: Literal["daily", "weekly"] = "daily"
    weekdays: list[int] = Field(default_factory=list)
    time: str = "09:00"
    notify_enabled: bool = False
    notify_24h: bool = False
    notify_1h: bool = False
    notify_5m: bool = False


class PetProcedureToday(PetProcedure):
    done: bool = False


class PetDayStats(BaseModel):
    feedings_today: int = 0
    walks_today: int = 0
    care_done_today: int = 0
    activities_today: int = 0


class PetHomeRead(BaseModel):
    pet_id: int
    birth_date: date | None = None
    age_label: str | None = None
    weight_kg: float | None = None
    portion_weight_g: float | None = None
    feedings_per_day: int = 2
    walks_per_day: int = 2
    commands: list[str] = []
    feeding_slots: list[FeedingSlot] = []
    walk_slots: list[WalkSlot] = []
    procedures: list[PetProcedure] = []
    procedures_today: list[PetProcedureToday] = []
    stats: PetDayStats


class FeedingSlotInput(BaseModel):
    time: str
    grams: float | None = Field(default=None, gt=0, le=5000)


class WalkSlotInput(BaseModel):
    time: str
    duration_min: int | None = Field(default=None, ge=1, le=600)


class PetProcedureInput(BaseModel):
    id: str | None = None
    title: str = Field(min_length=1, max_length=120)
    description: str = Field(default="", max_length=2000)
    schedule_type: Literal["daily", "weekly"] = "daily"
    weekdays: list[int] = Field(default_factory=list)
    time: str = "09:00"
    notify_enabled: bool = False
    notify_24h: bool = False
    notify_1h: bool = False
    notify_5m: bool = False


class PetHomeUpdate(BaseModel):
    birth_date: date | None = None
    weight_kg: float | None = None
    portion_weight_g: float | None = None
    feedings_per_day: int | None = Field(default=None, ge=1, le=12)
    walks_per_day: int | None = Field(default=None, ge=0, le=12)
    commands: list[str] | None = None
    feeding_schedule: list[FeedingSlotInput] | None = None
    walk_schedule: list[WalkSlotInput] | None = None
    procedures: list[PetProcedureInput] | None = None


class PetQuickLog(BaseModel):
    category: str = Field(max_length=30)
    slot_index: int | None = Field(default=None, ge=0, le=11)
    procedure_id: str | None = Field(default=None, max_length=64)

    @field_validator("category")
    @classmethod
    def validate_quick_category(cls, v: str) -> str:
        if v not in {"feeding", "walk", "procedure"}:
            raise ValueError("Допустимы кормление, прогулка или процедура")
        return v