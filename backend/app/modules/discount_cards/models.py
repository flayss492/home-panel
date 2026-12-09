from datetime import datetime

from sqlalchemy import BigInteger, DateTime, Index, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.core.database import Base


class DiscountCard(Base):
    __tablename__ = "discount_cards"
    __table_args__ = (
        Index(
            "idx_discount_cards_user_shop",
            "user_id",
            func.lower(shop_name),
            unique=True,
        ),
    )

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    user_id: Mapped[int] = mapped_column(BigInteger, index=True)
    shop_name: Mapped[str] = mapped_column(String(60))
    photo_path: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())