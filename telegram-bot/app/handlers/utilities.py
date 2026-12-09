from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

from app.database.queries import mark_utility_paid

router = Router()


@router.callback_query(F.data.startswith("utilpaid:"))
async def utility_paid(callback: CallbackQuery):
    raw = (callback.data or "").split(":", 1)[-1]
    if not raw.isdigit():
        await callback.answer("Некорректный счёт", show_alert=True)
        return

    status = await mark_utility_paid(int(raw))
    if status == "missing":
        await callback.answer("Счёт уже удалён", show_alert=True)
        await _clear_button(callback)
        return

    await callback.answer("Счёт уже закрыт" if status == "already" else "Счёт оплачен")
    await _mark_message(callback)


async def _mark_message(callback: CallbackQuery) -> None:
    message = callback.message
    if message is None:
        return
    text = message.html_text or message.text or ""
    if "✅ Оплачено" not in text:
        text = f"{text}\n\n✅ Оплачено"
    try:
        await message.edit_text(text, reply_markup=None)
    except TelegramBadRequest:
        await _clear_button(callback)


async def _clear_button(callback: CallbackQuery) -> None:
    message = callback.message
    if message is None:
        return
    try:
        await message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
