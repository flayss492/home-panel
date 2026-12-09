from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

from app.database.queries import complete_task

router = Router()


@router.callback_query(F.data.startswith("taskdone:"))
async def task_done(callback: CallbackQuery):
    raw = (callback.data or "").split(":", 1)[-1]
    if not raw.isdigit():
        await callback.answer("Некорректное дело", show_alert=True)
        return

    status = await complete_task(int(raw))
    if status == "missing":
        await callback.answer("Дело уже удалено", show_alert=True)
        await _clear_button(callback)
        return

    await callback.answer("Дело уже выполнено" if status == "already" else "Дело выполнено")
    await _mark_message(callback)


async def _mark_message(callback: CallbackQuery) -> None:
    message = callback.message
    if message is None:
        return
    text = message.html_text or message.text or ""
    if "✅ Выполнено" not in text:
        text = f"{text}\n\n✅ Выполнено"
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
