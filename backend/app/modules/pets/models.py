from datetime import date, datetime

from sqlalchemy import Date, DateTime, Float, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.database import Base


class Pet(Base):
    __tablename__ = "pets"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(100))
    kind: Mapped[str] = mapped_column(String(50), default="other")
    emoji: Mapped[str] = mapped_column(String(8), default="🐾")
    birth_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    activities: Mapped[list["PetActivity"]] = relationship(
        back_populates="pet",
        cascade="all, delete-orphan",
        order_by="PetActivity.occurred_at.desc()",
    )
    profile: Mapped["PetProfile | None"] = relationship(
        back_populates="pet",
        cascade="all, delete-orphan",
        uselist=False,
    )


class PetProfile(Base):
    __tablename__ = "pet_profiles"

    id: Mapped[int] = mapped_column(primary_key=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id", ondelete="CASCADE"), unique=True, index=True)
    weight_kg: Mapped[float | None] = mapped_column(Float, nullable=True)
    portion_weight_g: Mapped[float | None] = mapped_column(Float, nullable=True)
    feedings_per_day: Mapped[int] = mapped_column(Integer, default=2)
    walks_per_day: Mapped[int] = mapped_column(Integer, default=2)
    commands: Mapped[str] = mapped_column(Text, default="[]")
    feeding_schedule: Mapped[str] = mapped_column(Text, default="[]")
    walk_schedule: Mapped[str] = mapped_column(Text, default="[]")
    procedures: Mapped[str] = mapped_column(Text, default="[]")
    updated_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now(), onupdate=func.now())

    pet: Mapped[Pet] = relationship(back_populates="profile")


class PetActivity(Base):
    __tablename__ = "pet_activities"

    id: Mapped[int] = mapped_column(primary_key=True)
    pet_id: Mapped[int] = mapped_column(ForeignKey("pets.id", ondelete="CASCADE"), index=True)
    category: Mapped[str] = mapped_column(String(30), default="note")
    title: Mapped[str] = mapped_column(String(200))
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    occurred_at: Mapped[datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())

    pet: Mapped[Pet] = relationship(back_populates="activities")