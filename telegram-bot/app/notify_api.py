"""HTTP-ручка: принять параметры уведомления и отправить сообщение в Telegram."""

import hmac
import html
import logging
import re

from aiohttp import web
from aiogram import Bot
from aiogram.exceptions import TelegramAPIError
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from app.config import NOTIFY_TOKEN
from app.keyboards.pets import feeding_done_keyboard, procedure_done_keyboard, walk_start_keyboard

log = logging.getLogger(__name__)

_CHAT_ID = re.compile(r"-?\d+")

_KIND_LABELS = {
    "task": "Дело",
    "event": "Событие",
    "feeding": "Кормление",
    "walk": "Прогулка",
    "procedure": "Процедура",
}

_LEAD_LABELS = {
    "24h": "за 24 часа",
    "1h": "за час",
    "5m": "за 5 минут",
    "late": "ещё не сделано",
    "due": "пора",
}

_PET_ID = re.compile(r"\d{1,12}")
_SLOT = re.compile(r"\d{1,2}")
_PROCEDURE_ID = re.compile(r"[A-Za-z0-9_-]{1,64}")
_DAY = re.compile(r"\d{4}-\d{2}-\d{2}")


def _authorized(request: web.Request) -> bool:
    if not NOTIFY_TOKEN:
        return False
    provided = request.headers.get("X-Notify-Token", "")
    if not provided:
        return False
    return hmac.compare_digest(provided.encode(), NOTIFY_TOKEN.encode())


def _chat_id(value) -> int:
    if isinstance(value, bool):
        raise ValueError("chat_id")
    if isinstance(value, int):
        return value
    if isinstance(value, str) and _CHAT_ID.fullmatch(value.strip()):
        return int(value.strip())
    raise ValueError("chat_id")


def _text_field(data: dict, name: str, limit: int, required: bool = True) -> str:
    raw = data.get(name, "")
    if raw is None:
        raw = ""
    if not isinstance(raw, str):
        raise ValueError(name)
    text = raw.strip()
    if required and not text:
        raise ValueError(name)
    return text[:limit]


def _task_id(data: dict) -> str | None:
    raw = data.get("task_id")
    if raw is None or raw == "":
        return None
    if isinstance(raw, bool):
        raise ValueError("task_id")
    if isinstance(raw, int):
        text = str(raw)
    elif isinstance(raw, str) and raw.strip().isdigit():
        text = str(int(raw.strip()))
    else:
        raise ValueError("task_id")
    if text == "0":
        raise ValueError("task_id")
    return text


def _optional(data: dict, name: str, pattern: re.Pattern[str]) -> str:
    raw = data.get(name, "")
    if raw is None or raw == "":
        return ""
    if isinstance(raw, bool):
        raise ValueError(name)
    if isinstance(raw, int):
        raw = str(raw)
    if not isinstance(raw, str):
        raise ValueError(name)
    text = raw.strip()
    if not text:
        return ""
    if pattern.fullmatch(text) is None:
        raise ValueError(name)
    return text


def task_done_keyboard(task_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Дело выполнено", callback_data=f"taskdone:{task_id}")]
        ]
    )


def utility_paid_keyboard(bill_id: str) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Оплачено", callback_data=f"utilpaid:{bill_id}")]
        ]
    )


def render_notification(data: dict) -> tuple[int, str, InlineKeyboardMarkup | None]:
    chat_id = _chat_id(data.get("chat_id"))
    if data.get("kind") == "digest":
        return chat_id, _text_field(data, "text", 4000), None
    if data.get("kind") == "utility":
        try:
            bill_id = _task_id({"task_id": data.get("bill_id")})
        except ValueError as exc:
            raise ValueError("bill_id") from exc
        if bill_id is None:
            raise ValueError("bill_id")
        return chat_id, _text_field(data, "text", 4000), utility_paid_keyboard(bill_id)
    kind = _text_field(data, "kind", 32)
    lead = _text_field(data, "lead", 16)
    title = _text_field(data, "title", 200)
    when_label = _text_field(data, "when_label", 80)
    detail = _text_field(data, "detail", 300, required=False)
    task_id = _task_id(data) if kind == "task" else None
    pet_id = _optional(data, "pet_id", _PET_ID)
    slot = _optional(data, "slot", _SLOT)
    procedure_id = _optional(data, "procedure_id", _PROCEDURE_ID)
    action_day = _optional(data, "action_day", _DAY)

    kind_label = _KIND_LABELS.get(kind, "Напоминание")
    lead_label = _LEAD_LABELS.get(lead, lead)
    lines = [
        f"<b>🔔 {html.escape(kind_label)} · {html.escape(lead_label)}</b>",
        html.escape(title),
    ]
    if detail:
        lines.append(html.escape(detail))
    lines.append(f"Когда: {html.escape(when_label)}")
    if lead == "late":
        lines.append("Напомню снова через 30 минут, пока дело не выполнено.")
    keyboard = _keyboard(kind, task_id, pet_id, slot, procedure_id, action_day)
    return chat_id, "\n".join(lines), keyboard


def _keyboard(kind, task_id, pet_id, slot, procedure_id, action_day):
    if task_id:
        return task_done_keyboard(task_id)
    if not pet_id or not action_day:
        return None
    if kind == "feeding" and slot != "":
        return feeding_done_keyboard(pet_id, slot, action_day)
    if kind == "procedure" and procedure_id:
        return procedure_done_keyboard(pet_id, procedure_id, action_day)
    if kind == "walk" and slot != "":
        return walk_start_keyboard(pet_id, slot, action_day)
    return None


async def send_notification(request: web.Request) -> web.Response:
    if not _authorized(request):
        return web.json_response({"detail": "unauthorized"}, status=401)
    try:
        data = await request.json()
    except Exception:
        return web.json_response({"detail": "invalid json"}, status=400)
    if not isinstance(data, dict):
        return web.json_response({"detail": "invalid json"}, status=400)
    try:
        chat_id, text, keyboard = render_notification(data)
    except ValueError as exc:
        return web.json_response({"detail": f"invalid {exc}"}, status=400)

    bot: Bot = request.app["bot"]
    try:
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=keyboard)
    except TelegramAPIError:
        log.exception("telegram send failed chat_id=%s kind=%s", chat_id, data.get("kind"))
        return web.json_response({"detail": "telegram"}, status=502)
    log.info("notification sent chat_id=%s kind=%s lead=%s", chat_id, data.get("kind"), data.get("lead"))
    return web.json_response({"status": "ok"})


async def health(_: web.Request) -> web.Response:
    return web.json_response({"status": "ok"})


def create_notify_app(bot: Bot) -> web.Application:
    app = web.Application(client_max_size=64 * 1024)
    app["bot"] = bot
    app.router.add_post("/notify", send_notification)
    app.router.add_get("/health", health)
    return app
