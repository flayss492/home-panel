from datetime import date, datetime

from sqlalchemy import Boolean, Date, DateTime, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Event(Base):
    __tablename__ = "events"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    starts_at: Mapped[datetime] = mapped_column(DateTime)
    location: Mapped[str | None] = mapped_column(String(200), nullable=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    color: Mapped[str] = mapped_column(String(20), default="sky")
    notify_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notify_24h: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notify_1h: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notify_5m: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notify_all: Mapped[bool] = mapped_column(Boolean, default=False, server_default="true")
    repeat: Mapped[str] = mapped_column(String(20), default="none", server_default="none")
    repeat_weekdays: Mapped[str] = mapped_column(Text, default="[]", server_default="[]")
    repeat_until: Mapped[date | None] = mapped_column(Date, nullable=True)
    owner_chat_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
