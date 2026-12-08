from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator


class ShoppingCreate(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    quantity: str | None = Field(default=None, max_length=50)

    @field_validator("title")
    @classmethod
    def normalize_title(cls, v: str) -> str:
        s = v.strip()
        if not s:
            raise ValueError("Название не может быть пустым")
        return s

    @field_validator("quantity")
    @classmethod
    def normalize_quantity(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        return s or None


class ShoppingUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    quantity: str | None = Field(default=None, max_length=50)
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

    @field_validator("quantity")
    @classmethod
    def normalize_quantity(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        return s or None


class ShoppingRead(ShoppingCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    done: bool
    created_at: datetime