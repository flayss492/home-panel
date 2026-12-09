from typing import Annotated

from fastapi import APIRouter, Depends, File, Form, Header, HTTPException, Request, UploadFile
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.session_user import session_chat_id
from app.core.users import get_user
from app.modules.discount_cards import service
from app.modules.discount_cards.schemas import DiscountCardRead
from app.modules.discount_cards.storage import delete_photo_file, photo_abs_path, save_upload

router = APIRouter(prefix="/api/discount-cards", tags=["Скидочные карты"])


def _user_id_from_chat(chat_id: str) -> int:
    if not chat_id.isdigit():
        raise HTTPException(status_code=400, detail="Некорректный идентификатор пользователя")
    return int(chat_id)


def current_discount_user_id(
    request: Request,
    x_bot_token: Annotated[str | None, Header(alias="X-Bot-Token")] = None,
    x_telegram_user_id: Annotated[str | None, Header(alias="X-Telegram-User-Id")] = None,
) -> int:
    if x_bot_token and settings.telegram_bot_token and x_bot_token == settings.telegram_bot_token:
        if not x_telegram_user_id:
            raise HTTPException(status_code=400, detail="Нужен заголовок X-Telegram-User-Id")
        user_id = _user_id_from_chat(x_telegram_user_id.strip())
        get_user(str(user_id))
        return user_id

    if not settings.telegram_bot_token:
        raise HTTPException(status_code=503, detail="Telegram auth не настроен")
    chat_id = session_chat_id(request)
    if not chat_id:
        raise HTTPException(status_code=401, detail="Требуется вход через Telegram")
    user = get_user(chat_id)
    return _user_id_from_chat(user.chat_id)


DiscountUserId = Annotated[int, Depends(current_discount_user_id)]


@router.get("", response_model=list[DiscountCardRead])
def list_discount_cards(
    user_id: DiscountUserId,
    db: Session = Depends(get_db),
):
    return service.list_cards(db, user_id)


@router.post("", response_model=DiscountCardRead, status_code=201)
async def upload_discount_card(
    user_id: DiscountUserId,
    shop_name: Annotated[str, Form()],
    photo: Annotated[UploadFile, File()],
    db: Session = Depends(get_db),
):
    shop = shop_name.strip()
    if not shop or len(shop) > 60:
        raise HTTPException(status_code=400, detail="Название магазина — от 1 до 60 символов")
    filename = await save_upload(photo)
    try:
        card = service.upsert_card(db, user_id=user_id, shop_name=shop, photo_filename=filename)
    except Exception:
        delete_photo_file(filename)
        raise
    return card


def _media_type_for(path) -> str:
    ext = path.suffix.lower()
    if ext == ".png":
        return "image/png"
    if ext == ".webp":
        return "image/webp"
    return "image/jpeg"


@router.get("/{card_id}/photo")
def get_discount_card_photo(
    card_id: int,
    user_id: DiscountUserId,
    db: Session = Depends(get_db),
):
    card = service.get_card_or_404(db, card_id, user_id)
    path = photo_abs_path(card.photo_path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Фотография не найдена")
    return FileResponse(path, media_type=_media_type_for(path), filename=path.name)