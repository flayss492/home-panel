
from aiogram.types import (
    ReplyKeyboardMarkup,
    KeyboardButton
)


def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(text="💰 Посмотреть траты"),
                KeyboardButton(text="➕ Добавить трату"),
            ],
            [
                KeyboardButton(text="📅 Посмотреть события"),
                KeyboardButton(text="📋 Посмотреть дела"),
            ],
            [
                KeyboardButton(text="🛒 Список покупок"),
            ],
            [
                KeyboardButton(text="💳 Скидочные карты"),
            ],
        ],
        resize_keyboard=True,
    )
