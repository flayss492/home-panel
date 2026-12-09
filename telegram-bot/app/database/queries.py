from datetime import date
from decimal import Decimal

from app.database.db import get_pool


async def add_expense(
    owner_chat_id: str,
    title: str,
    category: str,
    amount: int,
    spent_at: date,
) -> None:
    await get_pool().execute(
        """
        INSERT INTO expenses (title, amount, category, spent_at, owner_chat_id)
        VALUES ($1, $2, $3, $4, $5)
        """,
        title,
        Decimal(amount),
        category,
        spent_at,
        owner_chat_id,
    )


async def get_expenses(
    owner_chat_id: str | None,
    start: date,
    end_exclusive: date,
):
    return await get_pool().fetch(
        """
        SELECT category, SUM(amount) AS total
        FROM expenses
        WHERE ($1::varchar IS NULL OR owner_chat_id = $1)
          AND spent_at >= $2
          AND spent_at < $3
        GROUP BY category
        ORDER BY total DESC
        """,
        owner_chat_id,
        start,
        end_exclusive,
    )


async def get_user_expenses(start: date, end_exclusive: date):
    return await get_pool().fetch(
        """
        SELECT owner_chat_id, SUM(amount) AS total
        FROM expenses
        WHERE spent_at >= $1
          AND spent_at < $2
        GROUP BY owner_chat_id
        ORDER BY total DESC
        """,
        start,
        end_exclusive,
    )