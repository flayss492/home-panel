from fastapi import HTTPException
from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.core.users import AppUser
from app.modules.shopping.models import ShoppingList, ShoppingListShare


def get_list_or_404(db: Session, list_id: int) -> ShoppingList:
    obj = db.get(ShoppingList, list_id)
    if obj is None:
        raise HTTPException(status_code=404, detail="Список не найден")
    return obj


def can_access(db: Session, shopping_list: ShoppingList, user: AppUser) -> bool:
    if shopping_list.owner_chat_id == user.chat_id:
        return True
    share = db.get(ShoppingListShare, {"list_id": shopping_list.id, "chat_id": user.chat_id})
    return share is not None


def require_access(db: Session, shopping_list: ShoppingList, user: AppUser) -> None:
    if not can_access(db, shopping_list, user):
        raise HTTPException(status_code=403, detail="Нет доступа к списку")


def require_owner(shopping_list: ShoppingList, user: AppUser) -> None:
    if shopping_list.owner_chat_id != user.chat_id:
        raise HTTPException(status_code=403, detail="Только владелец может это сделать")


def lists_visible_to(db: Session, user: AppUser) -> list[ShoppingList]:
    shared_ids = select(ShoppingListShare.list_id).where(ShoppingListShare.chat_id == user.chat_id)
    q = (
        select(ShoppingList)
        .where(or_(ShoppingList.owner_chat_id == user.chat_id, ShoppingList.id.in_(shared_ids)))
        .order_by(ShoppingList.id.desc())
    )
    return list(db.scalars(q).all())