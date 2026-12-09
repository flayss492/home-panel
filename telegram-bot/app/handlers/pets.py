from aiogram import F, Router
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import CallbackQuery

from app.database.queries import complete_feeding, complete_procedure, finish_walk, start_walk
from app.keyboards.pets import walk_finish_keyboard
from app.utils.pets import (
    done_status,
    parse_compact_day,
    person_name,
    walk_finished_status,
    walk_started_status,
    with_status,
)

router = Router()


@router.callback_query(F.data.startswith("pf:"))
async def feeding_done(callback: CallbackQuery):
    parsed = _slot_callback(callback.data or "", "pf")
    if parsed is None:
        await callback.answer("Некорректное кормление", show_alert=True)
        return
    pet_id, slot, day = parsed
    status = await complete_feeding(pet_id, slot, day, str(callback.from_user.id), person_name(callback.from_user))
    await _answer_done(callback, status, missing="Кормление не найдено")


@router.callback_query(F.data.startswith("pp:"))
async def procedure_done(callback: CallbackQuery):
    parsed = _procedure_callback(callback.data or "")
    if parsed is None:
        await callback.answer("Некорректная процедура", show_alert=True)
        return
    pet_id, procedure_id, day = parsed
    status = await complete_procedure(
        pet_id,
        procedure_id,
        day,
        str(callback.from_user.id),
        person_name(callback.from_user),
    )
    await _answer_done(callback, status, missing="Процедура не найдена")


@router.callback_query(F.data.startswith("ps:"))
async def walk_start(callback: CallbackQuery):
    parsed = _slot_callback(callback.data or "", "ps")
    if parsed is None:
        await callback.answer("Некорректная прогулка", show_alert=True)
        return
    pet_id, slot, day = parsed
    result = await start_walk(pet_id, slot, day, str(callback.from_user.id), person_name(callback.from_user))
    status = result["status"]
    if status == "missing":
        await callback.answer("Прогулка не найдена", show_alert=True)
        return
    if status == "finished":
        await callback.answer("Прогулка уже завершена")
        await _show_finished(callback, result)
        return
    if not result.get("started_at") or result.get("activity_id") is None:
        await callback.answer("Не удалось начать прогулку", show_alert=True)
        return
    await callback.answer("Прогулка уже идёт" if status == "active" else "Прогулка началась")
    await _edit(
        callback,
        walk_started_status(result["started_at"]),
        walk_finish_keyboard(int(result["activity_id"])),
    )


@router.callback_query(F.data.startswith("pe:"))
async def walk_end(callback: CallbackQuery):
    raw = (callback.data or "").split(":", 1)[-1]
    if not raw.isdigit():
        await callback.answer("Некорректная прогулка", show_alert=True)
        return
    result = await finish_walk(int(raw), str(callback.from_user.id), person_name(callback.from_user))
    status = result["status"]
    if status == "missing":
        await callback.answer("Прогулка не найдена", show_alert=True)
        return
    if status == "finished":
        await callback.answer("Прогулка уже завершена")
    else:
        await callback.answer("Прогулка завершена")
    await _show_finished(callback, result)


def _slot_callback(data: str, prefix: str):
    parts = data.split(":")
    if len(parts) != 4 or parts[0] != prefix:
        return None
    if not parts[1].isdigit() or not parts[2].isdigit():
        return None
    day = parse_compact_day(parts[3])
    if day is None:
        return None
    return int(parts[1]), int(parts[2]), day


def _procedure_callback(data: str):
    parts = data.split(":")
    if len(parts) != 4 or parts[0] != "pp":
        return None
    procedure_id = parts[2]
    if not parts[1].isdigit() or not procedure_id or len(procedure_id) > 64:
        return None
    if not all(char.isalnum() or char in "-_" for char in procedure_id):
        return None
    day = parse_compact_day(parts[3])
    if day is None:
        return None
    return int(parts[1]), procedure_id, day


async def _answer_done(callback: CallbackQuery, status: str, missing: str) -> None:
    if status == "missing":
        await callback.answer(missing, show_alert=True)
        return
    if status == "already":
        await callback.answer("Уже отмечено")
        await _clear_button(callback)
        return
    await callback.answer("Выполнено")
    await _edit(callback, done_status(person_name(callback.from_user)), None)


async def _show_finished(callback: CallbackQuery, result: dict) -> None:
    started = result.get("started_at")
    ended = result.get("ended_at")
    walker = result.get("walker_name") or "—"
    duration = result.get("duration_sec")
    if not started or not ended or duration is None:
        await _clear_button(callback)
        return
    await _edit(
        callback,
        walk_finished_status(str(started), str(ended), int(duration), str(walker)),
        None,
    )


async def _edit(callback: CallbackQuery, status_html: str, keyboard) -> None:
    message = callback.message
    if message is None or not hasattr(message, "edit_text"):
        return
    text = with_status(message.html_text or message.text or "", status_html)
    try:
        await message.edit_text(text, reply_markup=keyboard)
    except TelegramBadRequest:
        await _clear_button(callback)


async def _clear_button(callback: CallbackQuery) -> None:
    message = callback.message
    if message is None or not hasattr(message, "edit_reply_markup"):
        return
    try:
        await message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass
