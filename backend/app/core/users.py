from dataclasses import dataclass

from fastapi import HTTPException

from app.core.config import settings


@dataclass(frozen=True)
class AppUser:
    name: str
    chat_id: str


def parse_users(raw: str) -> list[AppUser]:
    users: list[AppUser] = []
    for chunk in raw.split(","):
        piece = chunk.strip()
        if not piece:
            continue
        if ":" not in piece:
            continue
        name, chat_id = piece.split(":", 1)
        name = name.strip()
        chat_id = chat_id.strip()
        if name and chat_id:
            users.append(AppUser(name=name, chat_id=chat_id))
    return users


def all_users() -> list[AppUser]:
    return parse_users(settings.users)


def get_user(chat_id: str) -> AppUser:
    for user in all_users():
        if user.chat_id == chat_id:
            return user
    raise HTTPException(status_code=401, detail="Неизвестный пользователь")