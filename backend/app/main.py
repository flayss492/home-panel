from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from starlette.middleware.sessions import SessionMiddleware

from app.core.config import settings
from app.core.cross_site import BlockCrossSiteWritesMiddleware
from app.core.database import Base, engine
from sqlalchemy import text
from app.modules import routers


@asynccontextmanager
async def lifespan(_: FastAPI):
    if not settings.telegram_bot_token or not settings.session_secret:
        raise RuntimeError(
            "Задайте TELEGRAM_BOT_TOKEN и SESSION_SECRET в .env (без них API закрыт)"
        )
    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        conn.execute(
            text(
                "ALTER TABLE events ADD COLUMN IF NOT EXISTS owner_chat_id VARCHAR(32)"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_events_owner_chat_id ON events (owner_chat_id)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS owner_chat_id VARCHAR(32)"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_tasks_owner_chat_id ON tasks (owner_chat_id)"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE expenses ADD COLUMN IF NOT EXISTS owner_chat_id VARCHAR(32)"
            )
        )
        conn.execute(
            text(
                "CREATE INDEX IF NOT EXISTS ix_expenses_owner_chat_id ON expenses (owner_chat_id)"
            )
        )
        conn.execute(
            text(
                "UPDATE expenses SET category = 'groceries' WHERE category = 'food'"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE pet_profiles ADD COLUMN IF NOT EXISTS feeding_schedule TEXT DEFAULT '[]'"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE pet_profiles ADD COLUMN IF NOT EXISTS walk_schedule TEXT DEFAULT '[]'"
            )
        )
        conn.execute(
            text(
                "ALTER TABLE pet_profiles ADD COLUMN IF NOT EXISTS procedures TEXT DEFAULT '[]'"
            )
        )
        conn.execute(
            text("ALTER TABLE pets ADD COLUMN IF NOT EXISTS birth_date DATE")
        )
        for statement in (
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS notify_enabled BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS notify_24h BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS notify_1h BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS notify_5m BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS due_time TIME",
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS notify_enabled BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS notify_24h BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS notify_1h BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS notify_5m BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE tasks ADD COLUMN IF NOT EXISTS notify_all BOOLEAN NOT NULL DEFAULT TRUE",
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS notify_all BOOLEAN NOT NULL DEFAULT TRUE",
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS repeat VARCHAR(20) NOT NULL DEFAULT 'none'",
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS repeat_weekdays TEXT NOT NULL DEFAULT '[]'",
            "ALTER TABLE events ADD COLUMN IF NOT EXISTS repeat_until DATE",
        ):
            conn.execute(text(statement))
    yield


app = FastAPI(title="Семейный хаб", lifespan=lifespan)

app.add_middleware(BlockCrossSiteWritesMiddleware)
app.add_middleware(
    SessionMiddleware,
    secret_key=settings.session_secret,
    session_cookie="family_hub_session",
    max_age=60 * 60 * 24 * 7,
    same_site="lax",
    https_only=settings.session_https_only,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in routers:
    app.include_router(r)


@app.get("/api/health", tags=["Служебное"])
def health():
    return {"status": "ok"}