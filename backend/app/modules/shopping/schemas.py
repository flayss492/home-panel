from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, computed_field, field_validator


def list_display_name(list_id: int, name: str | None) -> str:
    if name and name.strip():
        return name.strip()
    return f"Список покупок № {list_id}"


class ShoppingListCreate(BaseModel):
    name: str | None = Field(default=None, max_length=200)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        return s or None


class ShoppingListUpdate(BaseModel):
    name: str | None = Field(default=None, max_length=200)

    @field_validator("name")
    @classmethod
    def normalize_name(cls, v: str | None) -> str | None:
        if v is None:
            return None
        s = v.strip()
        return s or None


class ShareCreate(BaseModel):
    chat_id: str = Field(min_length=1, max_length=32)


class ShoppingListRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    name: str | None
    owner_chat_id: str
    created_at: datetime
    open_count: int = 0

    @computed_field  # type: ignore[prop-decorator]
    @property
    def display_name(self) -> str:
        return list_display_name(self.id, self.name)


class ShoppingListDetail(ShoppingListRead):
    shared_with: list[str] = []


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
    list_id: int
    done: bool
    created_at: datetime


class OpenShoppingItem(ShoppingRead):
    list_display_name: str