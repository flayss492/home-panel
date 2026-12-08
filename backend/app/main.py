from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import settings
from app.core.database import Base, engine
from app.modules import routers


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Для старта достаточно create_all. Когда схема начнёт меняться — подключите Alembic.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Семейный хаб", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_list,
    allow_methods=["*"],
    allow_headers=["*"],
)

for r in routers:
    app.include_router(r)


@app.get("/api/health", tags=["Служебное"])
def health():
    return {"status": "ok"}
