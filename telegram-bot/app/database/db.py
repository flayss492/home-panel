import asyncpg

from app.config import (
    POSTGRES_HOST,
    POSTGRES_PORT,
    POSTGRES_DB,
    POSTGRES_USER,
    POSTGRES_PASSWORD,
    POSTGRES_SSL,
)

_pool: asyncpg.Pool | None = None

# Таблицы expenses, shopping_lists, shopping_items, shopping_list_shares
# создаёт backend (SQLAlchemy). Здесь — только сущности бота.
BOT_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id BIGINT PRIMARY KEY,
    username TEXT,
    first_name TEXT,
    updated_at TIMESTAMPTZ NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_users_username
    ON users (LOWER(username))
    WHERE username IS NOT NULL;

CREATE TABLE IF NOT EXISTS shopping_messages (
    id BIGSERIAL PRIMARY KEY,
    list_id BIGINT NOT NULL
        REFERENCES shopping_lists(id) ON DELETE CASCADE,
    user_id BIGINT NOT NULL,
    chat_id BIGINT NOT NULL,
    message_id BIGINT NOT NULL,
    is_pinned BOOLEAN NOT NULL DEFAULT FALSE,
    UNIQUE (list_id, user_id, chat_id)
);

CREATE TABLE IF NOT EXISTS discount_cards (
    id BIGSERIAL PRIMARY KEY,
    user_id BIGINT NOT NULL,
    shop_name TEXT NOT NULL,
    photo_path TEXT NOT NULL,
    created_at TIMESTAMPTZ NOT NULL
);

CREATE UNIQUE INDEX IF NOT EXISTS idx_discount_cards_user_shop
    ON discount_cards (user_id, LOWER(shop_name));
"""


def get_pool() -> asyncpg.Pool:
    if _pool is None:
        raise RuntimeError("БД не инициализирована: сначала вызовите init_db()")
    return _pool


async def init_db():
    global _pool

    _pool = await asyncpg.create_pool(
        host=POSTGRES_HOST,
        port=POSTGRES_PORT,
        database=POSTGRES_DB,
        user=POSTGRES_USER,
        password=POSTGRES_PASSWORD,
        ssl=POSTGRES_SSL or None,
        min_size=1,
        max_size=10,
    )

    async with _pool.acquire() as conn:
        hub_ok = await conn.fetchval("""
            SELECT EXISTS (
                SELECT 1 FROM information_schema.tables
                WHERE table_schema = 'public' AND table_name = 'expenses'
            )
        """)
        if not hub_ok:
            raise RuntimeError(
                "Таблицы хаба не найдены. Сначала запустите backend "
                "(он создаёт expenses, shopping_lists и др.)."
            )
        await conn.execute(BOT_SCHEMA)


async def close_db():
    global _pool

    if _pool is not None:
        await _pool.close()
        _pool = None