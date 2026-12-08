from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ShoppingCreate(BaseModel):
    title: str
    quantity: str | None = None


class ShoppingUpdate(BaseModel):
    title: str | None = None
    quantity: str | None = None
    done: bool | None = None


class ShoppingRead(ShoppingCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    done: bool
    created_at: datetime
