from datetime import datetime

from pydantic import BaseModel, Field


class DiscountCardRead(BaseModel):
    id: int
    shop_name: str
    created_at: datetime

    model_config = {"from_attributes": True}


class DiscountCardUpload(BaseModel):
    shop_name: str = Field(min_length=1, max_length=60)