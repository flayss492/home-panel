import json

from fastapi import APIRouter, HTTPException, Request

from app.core.config import settings
from app.core.session_user import session_chat_id, set_session_chat_id
from app.core.telegram import verify_telegram_init_data
from app.core.users import AppUser, get_user
from app.modules.auth.schemas import TelegramAuthBody, UserBrief

router = APIRouter(prefix="/api/auth", tags=["Авторизация"])


def _require_bot_token() -> str:
    if not settings.telegram_bot_token:
        raise HTTPException(status_code=503, detail="Telegram auth не настроен")
    return settings.telegram_bot_token


@router.post("/telegram")
def telegram_auth(request: Request, body: TelegramAuthBody):
    bot_token = _require_bot_token()
    try:
        tg_user = verify_telegram_init_data(body.init_data, bot_token)
        telegram_id = str(int(tg_user["id"]))
        app_user = get_user(telegram_id)
    except HTTPException as exc:
        if exc.status_code == 401:
            raise HTTPException(status_code=403, detail="Нет доступа к приложению") from None
        raise
    except (ValueError, TypeError, KeyError, json.JSONDecodeError):
        raise HTTPException(status_code=401, detail="Неверные данные Telegram") from None

    set_session_chat_id(request, app_user.chat_id)
    return {"ok": True, "user": UserBrief(name=app_user.name, chat_id=app_user.chat_id)}


@router.get("/me", response_model=UserBrief)
def auth_me(request: Request):
    _require_bot_token()
    chat_id = session_chat_id(request)
    if not chat_id:
        raise HTTPException(status_code=401, detail="Требуется вход")
    user = get_user(chat_id)
    return UserBrief(name=user.name, chat_id=user.chat_id)


@router.post("/logout")
def logout(request: Request):
    session = request.scope.get("session")
    if session:
        session.clear()
    return {"ok": True}