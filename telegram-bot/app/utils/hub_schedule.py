from datetime import date, datetime, time, timedelta
from html import escape

from aiogram.types import Message

from app.database.queries import get_events_between, get_tasks_for_day
from app.keyboards.reports import get_tasks_week_keyboard
from app.utils.event_repeat import occurrences_between
from app.utils.pets import MSK, UTC, msk_day_bounds_utc_naive, today_msk
from app.utils.telegram_text import answer_html_chunks


def _msk_label(moment: datetime) -> str:
    """starts_at в базе — UTC без пояса."""
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=UTC)
    return moment.astimezone(MSK).strftime("%d.%m.%Y %H:%M")


def _task_time_label(due_time: time | None) -> str:
    if due_time is None:
        return "без времени"
    return due_time.strftime("%H:%M")


async def send_events_next_month(message: Message) -> None:
    today = today_msk()
    start_utc, _ = msk_day_bounds_utc_naive(today)
    _, end_utc = msk_day_bounds_utc_naive(today + timedelta(days=30))

    rows = await get_events_between(start_utc, end_utc, today)
    occurrences = []
    for row in rows:
        until = row.get("repeat_until")
        if isinstance(until, datetime):
            until = until.date()
        for starts_at in occurrences_between(
            starts_at=row["starts_at"],
            repeat=row.get("repeat"),
            weekdays=row.get("repeat_weekdays"),
            until=until,
            range_start=start_utc,
            range_end=end_utc,
        ):
            occurrences.append((starts_at, row))
    occurrences.sort(key=lambda item: item[0])
    if not occurrences:
        await message.answer(
            "📭 На ближайшие 30 дней событий нет."
        )
        return

    header = (
        "📅 <b>События на ближайший месяц</b>\n"
        f"{today.strftime('%d.%m.%Y')} — "
        f"{(today + timedelta(days=29)).strftime('%d.%m.%Y')}\n"
    )
    lines = [header]
    for starts_at, row in occurrences:
        title = escape(str(row["title"] or ""))
        when = _msk_label(starts_at)
        block = f"\n• <b>{title}</b>\n  🕐 {escape(when)}"
        location = (row.get("location") or "").strip()
        if location:
            block += f"\n  📍 {escape(location)}"
        description = (row.get("description") or "").strip()
        if description:
            short = description if len(description) <= 200 else f"{description[:197]}…"
            block += f"\n  {escape(short)}"
        lines.append(block)

    await answer_html_chunks(message, "".join(lines))


async def prompt_tasks_day(message: Message) -> None:
    await message.answer(
        "📋 <b>За какой день показать дела?</b>\n"
        "Выберите дату:",
        reply_markup=get_tasks_week_keyboard(),
    )


async def send_tasks_for_day(message: Message, day: date) -> None:
    rows = await get_tasks_for_day(day)
    if not rows:
        await message.answer(
            f"📭 На <b>{day.strftime('%d.%m.%Y')}</b> дел нет."
        )
        return

    lines = [
        f"📋 <b>Дела на {day.strftime('%d.%m.%Y')}</b>\n",
    ]
    for row in rows:
        title = escape(str(row["title"] or ""))
        clock = _task_time_label(row.get("due_time"))
        if row["done"]:
            lines.append(f"\n• ✅ <s>{title}</s> ({escape(clock)})")
        else:
            lines.append(f"\n• {title} ({escape(clock)})")

    await answer_html_chunks(message, "".join(lines))