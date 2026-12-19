from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


CATEGORIES = {
    "restaurants": "☕ Кафе и рестораны",
    "groceries": "🛒 Продукты",
    "transport": "🚗 Транспорт",
    "fuel": "⛽ Бензин",
    "housing": "🏠 Жильё и коммунальные услуги",
    "clothing": "🛍 Покупки и одежда",
    "health": "💊 Здоровье и аптека",
    "sport": "🏃 Спорт",
    "household": "🏡 Бытовые товары для дома",
    "gadgets": "🔌 Гаджеты и бытовая техника",
    "entertainment": "🎮 Развлечения",
    "gifts": "🎁 Подарки",
    "travel": "✈️ Путешествия",
    "communication": "📱 Связь и интернет",
    "education": "📚 Образование",
    "pets": "🐶 Домашние животные",
    "subscriptions": "💳 Подписки",
    "finance": "💰 Переводы и финансы",
    "other": "📦 Другое",
}


def category_label(code: str) -> str:
    if code == "food":
        code = "groceries"
    return CATEGORIES.get(code, code)


def get_categories_keyboard() -> InlineKeyboardMarkup:
    buttons = [
        [
            InlineKeyboardButton(
                text=name,
                callback_data=f"category:{code}"
            )
        ]
        for code, name in CATEGORIES.items()
    ]

    return InlineKeyboardMarkup(inline_keyboard=buttons)