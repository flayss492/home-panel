from datetime import datetime, timezone

from app.database.db import get_pool
from app.database.models import telegram_chat_id

__all__ = ["telegram_chat_id"]


def now_utc() -> datetime:
    return datetime.now(timezone.utc)


async def save_user(
    user_id: int,
    username: str | None,
    first_name: str | None,
):
    await get_pool().execute(
        """
        INSERT INTO users (user_id, username, first_name, updated_at)
        VALUES ($1, $2, $3, $4)
        ON CONFLICT (user_id) DO UPDATE SET
            username = EXCLUDED.username,
            first_name = EXCLUDED.first_name,
            updated_at = EXCLUDED.updated_at
        """,
        user_id,
        username.lower() if username else None,
        first_name,
        now_utc(),
    )


async def find_user_by_username(username: str):
    username = username.strip().lstrip("@").lower()

    return await get_pool().fetchrow(
        """
        SELECT user_id, username, first_name
        FROM users
        WHERE username = $1
        """,
        username,
    )


async def get_user_by_id(user_id: int):
    return await get_pool().fetchrow(
        """
        SELECT user_id, username, first_name
        FROM users
        WHERE user_id = $1
        """,
        user_id,
    )


async def create_shopping_list(owner_chat_id: str, items: list[str]) -> int:
    async with get_pool().acquire() as conn:
        async with conn.transaction():
            list_id = await conn.fetchval(
                """
                INSERT INTO shopping_lists (name, owner_chat_id)
                VALUES (NULL, $1)
                RETURNING id
                """,
                owner_chat_id,
            )

            await conn.executemany(
                """
                INSERT INTO shopping_items (list_id, title, done)
                VALUES ($1, $2, FALSE)
                """,
                [(list_id, name) for name in items],
            )

    return list_id


async def get_shopping_items(list_id: int):
    return await get_pool().fetch(
        """
        SELECT id, title, done, created_at
        FROM shopping_items
        WHERE list_id = $1
        ORDER BY done ASC, id DESC
        """,
        list_id,
    )


async def is_list_member(list_id: int, user_id: int) -> bool:
    chat_id = telegram_chat_id(user_id)
    return await get_pool().fetchval(
        """
        SELECT EXISTS (
            SELECT 1
            FROM shopping_lists sl
            LEFT JOIN shopping_list_shares sh
                ON sh.list_id = sl.id AND sh.chat_id = $2
            WHERE sl.id = $1
              AND (sl.owner_chat_id = $2 OR sh.chat_id IS NOT NULL)
        )
        """,
        list_id,
        chat_id,
    )


async def mark_item_done(list_id: int, item_id: int) -> bool:
    async with get_pool().acquire() as conn:
        async with conn.transaction():
            await conn.execute(
                """
                UPDATE shopping_items
                SET done = TRUE
                WHERE id = $1 AND list_id = $2
                """,
                item_id,
                list_id,
            )

            remaining = await conn.fetchval(
                """
                SELECT COUNT(*)
                FROM shopping_items
                WHERE list_id = $1 AND done = FALSE
                """,
                list_id,
            )

    return remaining == 0


async def add_list_member(list_id: int, user_id: int):
    chat_id = telegram_chat_id(user_id)
    await get_pool().execute(
        """
        INSERT INTO shopping_list_shares (list_id, chat_id)
        VALUES ($1, $2)
        ON CONFLICT DO NOTHING
        """,
        list_id,
        chat_id,
    )


async def save_shopping_message(
    list_id: int,
    user_id: int,
    chat_id: int,
    message_id: int,
):
    await get_pool().execute(
        """
        INSERT INTO shopping_messages (
            list_id, user_id, chat_id, message_id, is_pinned
        )
        VALUES ($1, $2, $3, $4, FALSE)
        ON CONFLICT (list_id, user_id, chat_id)
        DO UPDATE SET
            message_id = EXCLUDED.message_id,
            is_pinned = FALSE
        """,
        list_id,
        user_id,
        chat_id,
        message_id,
    )


async def get_shopping_messages(list_id: int):
    return await get_pool().fetch(
        """
        SELECT user_id, chat_id, message_id, is_pinned
        FROM shopping_messages
        WHERE list_id = $1
        """,
        list_id,
    )


async def set_message_pinned(
    list_id: int,
    user_id: int,
    chat_id: int,
    is_pinned: bool,
):
    await get_pool().execute(
        """
        UPDATE shopping_messages
        SET is_pinned = $1
        WHERE list_id = $2
            AND user_id = $3
            AND chat_id = $4
        """,
        is_pinned,
        list_id,
        user_id,
        chat_id,
    )


async def get_shopping_list_info(list_id: int):
    return await get_pool().fetchrow(
        """
        SELECT
            sl.owner_chat_id,
            EXISTS (
                SELECT 1
                FROM shopping_items si
                WHERE si.list_id = sl.id AND si.done = FALSE
            ) AS has_open_items
        FROM shopping_lists sl
        WHERE sl.id = $1
        """,
        list_id,
    )


async def remove_list_member(list_id: int, user_id: int):
    chat_id = telegram_chat_id(user_id)
    await get_pool().execute(
        """
        DELETE FROM shopping_list_shares
        WHERE list_id = $1 AND chat_id = $2
        """,
        list_id,
        chat_id,
    )


async def get_share_candidates(exclude_user_id: int):
    return await get_pool().fetch(
        """
        SELECT user_id, username, first_name
        FROM users
        WHERE user_id != $1
        ORDER BY
            CASE WHEN username IS NULL OR username = '' THEN 1 ELSE 0 END,
            LOWER(username),
            LOWER(first_name)
        """,
        exclude_user_id,
    )


async def add_shopping_items(list_id: int, names: list[str]):
    async with get_pool().acquire() as conn:
        async with conn.transaction():
            await conn.executemany(
                """
                INSERT INTO shopping_items (list_id, title, done)
                VALUES ($1, $2, FALSE)
                """,
                [(list_id, name) for name in names],
            )


async def delete_shopping_message(
    list_id: int,
    user_id: int,
    chat_id: int,
):
    await get_pool().execute(
        """
        DELETE FROM shopping_messages
        WHERE list_id = $1 AND user_id = $2 AND chat_id = $3
        """,
        list_id,
        user_id,
        chat_id,
    )