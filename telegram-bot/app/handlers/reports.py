
from datetime import date, timedelta

from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from aiogram.fsm.context import FSMContext

from app.database.models import telegram_chat_id
from app.keyboards.calendar import get_calendar
from app.keyboards.reports import get_expense_range_keyboard
from app.utils.pets import today_msk
from app.utils.reports import send_report
from app.states.expense import ExpenseState


router = Router()


def get_report_scope_keyboard(report_type: str):
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="👤 Мои расходы",
                    callback_data=f"report:{report_type}:personal"
                )
            ],
            [
                InlineKeyboardButton(
                    text="👥 Общие расходы",
                    callback_data=f"report:{report_type}:all"
                )
            ]
        ]
    )


_SCOPE_HINT = (
    "📊 <b>Какой отчёт показать?</b>\n\n"
    "👤 <b>Мои расходы</b> — только ваши траты.\n"
    "👥 <b>Общие расходы</b> — траты всех пользователей бота."
)


@router.message(F.text == "💰 Посмотреть траты")
async def expenses_menu_handler(
    message: Message,
    state: FSMContext,
):
    await state.clear()

    await message.answer(
        "📊 <b>За какой период показать траты?</b>",
        reply_markup=get_expense_range_keyboard(),
    )


@router.callback_query(F.data.startswith("expense_range:"))
async def expense_range_handler(
    callback: CallbackQuery,
    state: FSMContext,
):
    report_type = callback.data.split(":", 1)[1]
    if report_type not in ("month", "period"):
        await callback.answer("Неизвестный период.")
        return

    await state.clear()
    await state.update_data(report_type=report_type)

    if report_type == "period":
        await state.set_state(ExpenseState.waiting_report_scope)

    await callback.message.edit_text(
        _SCOPE_HINT,
        reply_markup=get_report_scope_keyboard(report_type),
    )
    await callback.answer()


@router.callback_query(F.data.startswith("report:"))
async def report_scope_handler(
    callback: CallbackQuery,
    state: FSMContext
):
    parts = callback.data.split(":")

    report_type = parts[1]
    scope = parts[2]

    if report_type not in ("month", "period"):
        await callback.answer("Неизвестный тип отчёта.")
        return

    if scope not in ("personal", "all"):
        await callback.answer("Неизвестный тип расходов.")
        return

    owner_chat_id = (
        telegram_chat_id(callback.from_user.id)
        if scope == "personal"
        else None
    )

    await state.update_data(
        report_scope=scope
    )

    if report_type == "month":
        await state.clear()

        today = today_msk()
        start = today - timedelta(days=30)
        end_exclusive = today + timedelta(days=1)

        await callback.message.edit_text(
            "📊 Формирую отчёт...\n\n"
            f"Тип: {'Личные расходы' if scope == 'personal' else 'Общие расходы'}"
        )

        await send_report(
            message=callback.message,
            owner_chat_id=owner_chat_id,
            start=start,
            end_exclusive=end_exclusive,
        )

        await callback.answer()
        return

    # Выбор периода
    await state.set_state(
        ExpenseState.waiting_period_start
    )

    today = today_msk()

    await callback.message.edit_text(
        "📅 <b>Выберите начало периода:</b>\n\n"
        f"Тип отчёта: {'Личные расходы' if scope == 'personal' else 'Общие расходы'}",
        reply_markup=get_calendar(
            today.year,
            today.month
        )
    )

    await callback.answer()
