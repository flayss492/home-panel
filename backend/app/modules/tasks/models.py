from datetime import date, datetime, time

from sqlalchemy import Boolean, Date, DateTime, String, Time, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class Task(Base):
    __tablename__ = "tasks"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    due_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    due_time: Mapped[time | None] = mapped_column(Time, nullable=True)
    done: Mapped[bool] = mapped_column(Boolean, default=False)
    notify_enabled: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notify_24h: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notify_1h: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notify_5m: Mapped[bool] = mapped_column(Boolean, default=False, server_default="false")
    notify_all: Mapped[bool] = mapped_column(Boolean, default=False, server_default="true")
    owner_chat_id: Mapped[str | None] = mapped_column(String(32), nullable=True, index=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
