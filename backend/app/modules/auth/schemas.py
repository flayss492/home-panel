from pydantic import BaseModel, ConfigDict, Field


class TelegramAuthBody(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    init_data: str = Field(alias="initData")


class UserBrief(BaseModel):
    name: str
    chat_id: str