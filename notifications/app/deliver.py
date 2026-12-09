import json
import logging
import urllib.error
import urllib.request

from app.config import settings
from app.schedule import Reminder

log = logging.getLogger(__name__)


def deliver_utility(bill_id: int, text: str) -> None:
    if not settings.notify_chat_id:
        raise RuntimeError("NOTIFY_CHAT_ID не задан")
    if not settings.notify_token:
        raise RuntimeError("NOTIFY_TOKEN не задан")
    payload = {
        "chat_id": settings.notify_chat_id,
        "kind": "utility",
        "text": text,
        "bill_id": str(bill_id),
    }
    request = urllib.request.Request(
        settings.bot_notify_url,
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Notify-Token": settings.notify_token,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            if response.status >= 300:
                raise RuntimeError(f"bot notify status {response.status}")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"bot notify {exc.code}: {body}") from exc
    log.info("utility bill %s sent", bill_id)


def deliver(reminder: Reminder) -> None:
    chat_id = (reminder.chat_id or "").strip() or settings.notify_chat_id
    if not chat_id:
        raise RuntimeError("NOTIFY_CHAT_ID не задан")
    if not settings.notify_token:
        raise RuntimeError("NOTIFY_TOKEN не задан")
    payload = {
        "chat_id": chat_id,
        "kind": reminder.kind,
        "title": reminder.title,
        "when_label": reminder.when_label,
        "lead": reminder.lead,
        "detail": reminder.detail,
    }
    if reminder.task_id:
        payload["task_id"] = reminder.task_id
    for field in ("pet_id", "slot", "procedure_id", "action_day"):
        value = getattr(reminder, field)
        if value:
            payload[field] = value
    request = urllib.request.Request(
        settings.bot_notify_url,
        data=json.dumps(payload, ensure_ascii=False).encode(),
        headers={
            "Content-Type": "application/json",
            "X-Notify-Token": settings.notify_token,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=15) as response:
            if response.status >= 300:
                raise RuntimeError(f"bot notify status {response.status}")
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        raise RuntimeError(f"bot notify {exc.code}: {body}") from exc
    log.info("sent %s", reminder.dedupe_key)
