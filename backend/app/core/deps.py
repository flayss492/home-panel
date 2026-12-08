from typing import Annotated

from fastapi import Depends, HTTPException, Request

from app.core.config import settings
from app.core.session_user import session_chat_id
from app.core.users import AppUser, get_user


def current_user(request: Request) -> AppUser:
    if not settings.telegram_bot_token:
        raise HTTPException(status_code=503, detail="Telegram auth не настроен")
    chat_id = session_chat_id(request)
    if not chat_id:
        raise HTTPException(status_code=401, detail="Требуется вход через Telegram")
    return get_user(chat_id)


CurrentUser = Annotated[AppUser, Depends(current_user)]