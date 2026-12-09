from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict


class UtilityReading(BaseModel):
    name: str
    current: float | None = None
    previous: float | None = None
    usage: float | None = None
    cost: float


class UtilityBillRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    sheet_name: str
    year: int
    month: int
    tariffs: dict[str, float]
    readings: list[UtilityReading]
    total: Decimal
    paid: bool
    paid_at: datetime | None
    created_at: datetime
