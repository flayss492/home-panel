
import logging
import uuid

from aiogram import Router, F
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import Message, CallbackQuery, FSInputFile
from app.config import DISCOUNT_CARDS_DIR
from app.states.discount_cards import DiscountCardState
from app.utils.hub_discount_cards import list_cards, upload_card, cached_photo_path
from app.keyboards.discount_cards import get_discount_cards_keyboard


router = Router()

CARDS_DIR = DISCOUNT_CARDS_DIR


@router.message(Command("add_discount_card"))
async def add_discount_card_start(
    message: Message,
    state: FSMContext
):
    await state.clear()
    await state.set_state(DiscountCardState.waiting_shop_name)

    await message.answer(
        "🏪 Введи название магазина для скидочной карты:"
    )


@router.message(DiscountCardState.waiting_shop_name)
async def discount_card_shop_handler(
    message: Message,
    state: FSMContext
):
    shop_name = (message.text or "").strip()

    if not shop_name or shop_name.startswith("/"):
        await message.answer("Введи корректное название магазина.")
        return

    if len(shop_name) > 60:
        await message.answer("Название магазина должно быть не длиннее 60 символов.")
        return

    await state.update_data(shop_name=shop_name)
    await state.set_state(DiscountCardState.waiting_photo)

    await message.answer(
        f"🏪 Магазин: <b>{shop_name}</b>\n\n"
        "Теперь отправь фотографию скидочной карты."
    )


@router.message(DiscountCardState.waiting_photo, F.photo)
async def discount_card_photo_handler(
    message: Message,
    state: FSMContext
):
    data = await state.get_data()
    shop_name = data.get("shop_name")

    if not shop_name:
        await state.clear()
        await message.answer("Не удалось определить магазин. Начни заново командой /add_discount_card.")
        return

    CARDS_DIR.mkdir(parents=True, exist_ok=True)

    filename = f"upload_{message.from_user.id}_{uuid.uuid4().hex}.jpg"
    file_path = CARDS_DIR / filename

    try:
        photo = message.photo[-1]
        telegram_file = await message.bot.get_file(photo.file_id)

        await message.bot.download_file(
            telegram_file.file_path,
            destination=file_path
        )

        await upload_card(
            user_id=message.from_user.id,
            shop_name=shop_name,
            image_path=file_path,
        )

        await state.clear()

        await message.answer(
            f"✅ Скидочная карта магазина <b>{shop_name}</b> сохранена."
        )

    except Exception:
        logging.exception("Ошибка сохранения скидочной карты")
        await message.answer(
            "Не удалось сохранить фотографию. Попробуй отправить её ещё раз."
        )
    finally:
        file_path.unlink(missing_ok=True)


@router.message(DiscountCardState.waiting_photo)
async def discount_card_wrong_photo_handler(message: Message):
    await message.answer(
        "Пожалуйста, отправь именно фотографию скидочной карты."
    )


@router.message(F.text == "💳 Скидочные карты")
async def discount_cards_handler(
    message: Message,
    state: FSMContext
):
    await state.clear()

    try:
        cards = await list_cards(message.from_user.id)
    except Exception:
        logging.exception("Не удалось загрузить список карт из хаба")
        await message.answer("Сейчас не получается открыть карты. Попробуй позже.")
        return

    if not cards:
        await message.answer(
            "У тебя пока нет сохранённых скидочных карт.\n\n"
            "Добавить карту можно командой /add_discount_card."
        )
        return

    await message.answer(
        "💳 <b>Выбери магазин:</b>",
        reply_markup=get_discount_cards_keyboard(cards)
    )


@router.callback_query(F.data.startswith("discount:view:"))
async def discount_card_view_handler(callback: CallbackQuery):
    card_id = int(callback.data.split(":")[2])
    user_id = callback.from_user.id

    try:
        cards = await list_cards(user_id)
    except Exception:
        logging.exception("Не удалось проверить карту в хабе")
        await callback.answer("Сервис карт недоступен.", show_alert=True)
        return

    shop_name = next((name for cid, name in cards if cid == card_id), None)
    if not shop_name:
        await callback.answer(
            "Карта не найдена.",
            show_alert=True
        )
        return

    try:
        photo_path = await cached_photo_path(user_id, card_id)
    except Exception:
        logging.exception("Не удалось загрузить фото карты %s", card_id)
        await callback.answer(
            "Фотография карты не найдена.",
            show_alert=True
        )
        return

    await callback.message.answer_photo(
        photo=FSInputFile(photo_path),
        caption=f"💳 Скидочная карта: <b>{shop_name}</b>"
    )

    await callback.answer()