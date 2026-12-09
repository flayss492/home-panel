
from datetime import date, timedelta
from decimal import Decimal
from html import escape
import logging

from aiogram.types import Message

from app.database.queries import get_expenses, get_user_expenses
from app.keyboards.categories import category_label
from app.utils.amounts import format_amount
from app.utils.telegram_text import answer_html_chunks


async def send_report(
    message: Message,
    owner_chat_id: str | None,
    start: date,
    end_exclusive: date,
):
    expenses = await get_expenses(
        owner_chat_id=owner_chat_id,
        start=start,
        end_exclusive=end_exclusive,
    )

    if not expenses:
        await message.answer(
            "📭 За выбранный период расходов нет."
        )
        return

    total = sum((row["total"] for row in expenses), Decimal(0))

    report_type = (
        "Личные расходы"
        if owner_chat_id is not None
        else "Общие расходы"
    )

    text = (
        f"📊 <b>{report_type}</b>\n\n"
        f"📅 {start.strftime('%d.%m.%Y')} — "
        f"{(end_exclusive - timedelta(days=1)).strftime('%d.%m.%Y')}\n\n"
        f"💰 <b>Всего потрачено: "
        f"{format_amount(total)}</b>\n\n"
        "<b>Расходы по категориям:</b>\n"
    )

    for row in expenses:
        category_code = row["category"]
        amount = row["total"]
        label = category_label(category_code)
        percentage = float(amount) / float(total) * 100

        text += (
            f"\n• {escape(str(label))}: "
            f"<b>{format_amount(amount)}</b> "
            f"({percentage:.1f}%)"
        )

    if owner_chat_id is None:
        users = await get_user_expenses(
            start=start,
            end_exclusive=end_exclusive,
        )

        text += "\n\n👥 <b>Расходы по пользователям:</b>\n"

        for row in users:
            chat_id_str = row["owner_chat_id"]
            amount = row["total"]

            if not chat_id_str or not chat_id_str.isdigit():
                display_name = escape(chat_id_str or "неизвестно")
            else:
                telegram_id = int(chat_id_str)
                username = None
                first_name = None

                try:
                    user = await message.bot.get_chat(telegram_id)
                    username = user.username
                    first_name = user.first_name
                except Exception:
                    logging.warning(
                        "Не удалось получить информацию о пользователе %s",
                        telegram_id,
                    )

                if username:
                    display_name = f"@{username}"
                elif first_name:
                    display_name = escape(first_name)
                else:
                    display_name = f"ID {telegram_id}"

            text += (
                f"\n• {display_name}: "
                f"<b>{format_amount(amount)}</b>"
            )

        users_total = sum(
            (row["total"] for row in users),
            Decimal(0),
        )

        text += (
            "\n\n"
            f"👥 <b>Всего пользователей: {len(users)}</b>\n"
            f"💰 <b>Общая сумма: "
            f"{format_amount(users_total)}</b>"
        )

    await answer_html_chunks(message, text)