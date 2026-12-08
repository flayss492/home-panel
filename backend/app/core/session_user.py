"""Идентификация пользователя из сессии (после Telegram auth)."""

from starlette.requests import HTTPConnection


def session_chat_id(conn: HTTPConnection) -> str | None:
    session = conn.scope.get("session")
    if not session:
        return None
    chat_id = session.get("chat_id")
    if chat_id is None:
        return None
    return str(chat_id)


def set_session_chat_id(conn: HTTPConnection, chat_id: str) -> None:
    session = conn.scope["session"]
    session.clear()
    session["chat_id"] = chat_id