"""
Схема PostgreSQL семейного хаба (backend: SQLAlchemy).

Траты и списки покупок — общие с веб-хабом. Таблицы создаёт backend при старте.
Бот пишет только в те же колонки; отдельно держит telegram-специфичные таблицы в db.py.
"""

from datetime import date, datetime
from decimal import Decimal
from typing import TypedDict


def telegram_chat_id(user_id: int) -> str:
    return str(user_id)


class ExpenseRow(TypedDict):
    id: int
    title: str
    amount: Decimal
    category: str
    spent_at: date
    owner_chat_id: str | None
    created_at: datetime


# expenses: id, title, amount (NUMERIC), category, spent_at, owner_chat_id, created_at

class ShoppingListRow(TypedDict):
    id: int
    name: str | None
    owner_chat_id: str
    created_at: datetime


# shopping_lists: id, name, owner_chat_id, created_at
# shopping_list_shares: list_id, chat_id (PK composite)
# shopping_items: id, list_id, title, quantity, done, created_at