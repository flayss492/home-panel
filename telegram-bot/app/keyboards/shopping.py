
from html import escape

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton


def get_shopping_keyboard(items, list_id: int):
    buttons = []

    for item_id, title, done, _created_at in items:
        if done:
            continue

        button_name = title
        if len(button_name) > 35:
            button_name = button_name[:32] + "..."

        buttons.append([
            InlineKeyboardButton(
                text=f"☐ {button_name}",
                callback_data=f"shop:done:{list_id}:{item_id}"
            )
        ])

    # Дополнять можно, пока список не завершён.
    if any(not item[2] for item in items):  # done
        buttons.append([
            InlineKeyboardButton(
                text="➕ Дополнить список",
                callback_data=f"shop:add:{list_id}"
            )
        ])

        buttons.append([
            InlineKeyboardButton(
                text="👥 Поделиться этим списком",
                callback_data=f"shop:share:{list_id}"
            )
        ])

    if not buttons:
        return None

    return InlineKeyboardMarkup(inline_keyboard=buttons)


def format_shopping_list(items, list_id: int):
    total = len(items)
    completed = sum(1 for item in items if item[2])

    lines = [
        f"🛒 <b>Список покупок №{list_id}</b>",
        ""
    ]

    for _item_id, title, done, _created_at in items:
        mark = "✅" if done else "▫️"
        lines.append(f"{mark} {escape(title)}")

    lines.extend([
        "",
        f"Куплено: <b>{completed} из {total}</b>"
    ])

    if completed == total and total > 0:
        lines.extend([
            "",
            "🎉 <b>Все покупки собраны!</b>"
        ])

    return "\n".join(lines)

def format_share_user_label(
    user_id: int,
    username: str | None,
    first_name: str | None,
) -> str:
    if username:
        return f"@{username}"
    if first_name:
        return first_name
    return f"ID {user_id}"


def get_share_users_keyboard(users, list_id: int):
    buttons = []

    for user_id, username, first_name in users:
        title = format_share_user_label(user_id, username, first_name)

        buttons.append([
            InlineKeyboardButton(
                text=title[:60],
                callback_data=f"shop:invite:{list_id}:{user_id}"
            )
        ])

    buttons.append([
        InlineKeyboardButton(
            text="✖️ Отмена",
            callback_data=f"shop:cancel_share:{list_id}"
        )
    ])

    return InlineKeyboardMarkup(inline_keyboard=buttons)