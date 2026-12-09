from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from app.database.queries import complete_task
from app.utils.hub_schedule import prompt_tasks_day, send_tasks_for_day
from app.utils.pets import parse_compact_day

router = Router()


@router.message(F.text == "📋 Посмотреть дела")
async def view_tasks_handler(message: Message, state: FSMContext):
    await state.clear()
    await prompt_tasks_day(message)


@router.callback_query(F.data.startswith("tasksday:"))
async def tasks_day_handler(callback: CallbackQuery):
    raw = (callback.data or "").split(":", 1)[-1]
    day = parse_compact_day(raw)
    if day is None:
        await callback.answer("Некорректная дата", show_alert=True)
        return

    await callback.message.edit_text(
        f"📋 Формирую список дел на <b>{day.strftime('%d.%m.%Y')}</b>…"
    )
    await send_tasks_for_day(callback.message, day)
    await callback.answer()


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
