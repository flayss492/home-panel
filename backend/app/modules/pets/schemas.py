from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

PET_CATEGORIES = frozenset({"feeding", "walk", "vet", "groom", "note", "play"})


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


class PetDayStats(BaseModel):
    feedings_today: int = 0
    walks_today: int = 0
    care_done_today: int = 0
    activities_today: int = 0


class PetHomeRead(BaseModel):
    pet_id: int
    weight_kg: float | None = None
    portion_weight_g: float | None = None
    feedings_per_day: int = 2
    walks_per_day: int = 2
    commands: list[str] = []
    stats: PetDayStats


class PetHomeUpdate(BaseModel):
    weight_kg: float | None = None
    portion_weight_g: float | None = None
    feedings_per_day: int | None = Field(default=None, ge=1, le=12)
    walks_per_day: int | None = Field(default=None, ge=0, le=12)
    commands: list[str] | None = None


class PetQuickLog(BaseModel):
    category: str = Field(max_length=30)

    @field_validator("category")
    @classmethod
    def validate_quick_category(cls, v: str) -> str:
        if v not in {"feeding", "walk"}:
            raise ValueError("Допустимы только кормление или прогулка")
        return v