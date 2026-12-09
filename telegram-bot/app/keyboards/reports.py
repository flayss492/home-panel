from datetime import timedelta

from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.utils.pets import today_msk


def get_expense_range_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="📆 За последние 30 дней",
                    callback_data="expense_range:month",
                )
            ],
            [
                InlineKeyboardButton(
                    text="📅 За период",
                    callback_data="expense_range:period",
                )
            ],
        ]
    )


def get_tasks_week_keyboard() -> InlineKeyboardMarkup:
    today = today_msk()
    buttons: list[list[InlineKeyboardButton]] = []
    row: list[InlineKeyboardButton] = []
    for offset in range(7):
        day = today + timedelta(days=offset)
        label = day.strftime("%d.%m.%Y")
        if offset == 0:
            label = f"Сегодня · {label}"
        row.append(
            InlineKeyboardButton(
                text=label,
                callback_data=f"tasksday:{day.strftime('%Y%m%d')}",
            )
        )
        if len(row) == 2:
            buttons.append(row)
            row = []
    if row:
        buttons.append(row)
    return InlineKeyboardMarkup(inline_keyboard=buttons)