from __future__ import annotations

from datetime import datetime, timezone

from fastapi import HTTPException
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.modules.discount_cards.models import DiscountCard
from app.modules.discount_cards.storage import delete_photo_file


def list_cards(db: Session, user_id: int) -> list[DiscountCard]:
    q = (
        select(DiscountCard)
        .where(DiscountCard.user_id == user_id)
        .order_by(func.lower(DiscountCard.shop_name))
    )
    return list(db.scalars(q).all())


def get_card_or_404(db: Session, card_id: int, user_id: int) -> DiscountCard:
    card = db.get(DiscountCard, card_id)
    if not card or card.user_id != user_id:
        raise HTTPException(status_code=404, detail="Карта не найдена")
    return card


def upsert_card(db: Session, *, user_id: int, shop_name: str, photo_filename: str) -> DiscountCard:
    shop_name = shop_name.strip()
    if not shop_name:
        raise HTTPException(status_code=400, detail="Укажите название магазина")

    existing = db.scalar(
        select(DiscountCard).where(
            DiscountCard.user_id == user_id,
            func.lower(DiscountCard.shop_name) == shop_name.lower(),
        )
    )
    now = datetime.now(timezone.utc)

    if existing:
        old_photo = existing.photo_path
        existing.shop_name = shop_name
        existing.photo_path = photo_filename
        existing.created_at = now
        db.commit()
        db.refresh(existing)
        if old_photo and old_photo != photo_filename:
            delete_photo_file(old_photo)
        return existing

    card = DiscountCard(
        user_id=user_id,
        shop_name=shop_name,
        photo_path=photo_filename,
        created_at=now,
    )
    db.add(card)
    db.commit()
    db.refresh(card)
    return card