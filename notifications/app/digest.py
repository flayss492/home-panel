"""Семейный разбор трат: воскресенье вечером и в последний день месяца. Считает backend."""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from dataclasses import dataclass
from datetime import datetime, time, timedelta
from zoneinfo import ZoneInfo

from app.config import settings

MSK = ZoneInfo("Europe/Moscow")
WEEKLY_FROM = time(21, 0)
CATCHUP_UNTIL = time(12, 0)


@dataclass(frozen=True)
class DigestJob:
    dedupe_key: str
    scope: str
    as_of: str


class DigestError(Exception):
    def __init__(self, status: int, body: str):
        self.status = status
        self.body = body
        super().__init__(f"{status}: {body}")


def _is_last_day(day) -> bool:
    return (day + timedelta(days=1)).month != day.month


def due_digests(now: datetime | None = None) -> list[DigestJob]:
    local = (now or datetime.now(MSK)).astimezone(MSK)
    jobs: list[DigestJob] = []

    sunday = None
    if local.weekday() == 6 and local.time() >= WEEKLY_FROM:
        sunday = local.date()
    elif local.weekday() == 0 and local.time() < CATCHUP_UNTIL:
        sunday = local.date() - timedelta(days=1)
    if sunday is not None:
        iso = sunday.isocalendar()
        jobs.append(DigestJob(f"spend:week:{iso.year}-W{iso.week:02d}", "week", sunday.isoformat()))

    month_day = None
    if _is_last_day(local.date()) and local.time() >= WEEKLY_FROM:
        month_day = local.date()
    elif local.day == 1 and local.time() < CATCHUP_UNTIL:
        month_day = local.date() - timedelta(days=1)
    if month_day is not None:
        jobs.append(
            DigestJob(
                f"spend:month:{month_day.year}-{month_day.month:02d}",
                "month",
                month_day.isoformat(),
            )
        )
    return jobs


def request_family_digest(scope: str, as_of: str, chat_id: str) -> None:
    if not settings.hub_api_url:
        raise DigestError(503, "HUB_API_URL не задан")
    if not settings.notify_token:
        raise DigestError(503, "NOTIFY_TOKEN не задан")
    payload = json.dumps(
        {"scope": scope, "as_of": as_of, "chat_id": str(chat_id)},
        ensure_ascii=False,
    ).encode()
    request = urllib.request.Request(
        f"{settings.hub_api_url}/api/internal/expense-digest",
        data=payload,
        headers={
            "Content-Type": "application/json",
            "X-Notify-Token": settings.notify_token,
        },
        method="POST",
    )
    try:
        with urllib.request.urlopen(request, timeout=150) as response:
            if response.status >= 300:
                raise DigestError(response.status, f"status {response.status}")
    except DigestError:
        raise
    except urllib.error.HTTPError as exc:
        body = exc.read().decode("utf-8", errors="replace")[:300]
        raise DigestError(exc.code, body) from exc
    except Exception as exc:
        raise DigestError(0, str(exc)[:300]) from exc
