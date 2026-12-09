from __future__ import annotations

import logging
from pathlib import Path

import aiohttp

from app.config import BOT_TOKEN, DISCOUNT_CARDS_DIR, HUB_API_URL

CARDS_CACHE_DIR = DISCOUNT_CARDS_DIR
_TIMEOUT = aiohttp.ClientTimeout(total=60)


def _bot_headers(user_id: int) -> dict[str, str]:
    return {
        "X-Bot-Token": BOT_TOKEN,
        "X-Telegram-User-Id": str(user_id),
    }


def _api_base() -> str | None:
    if not HUB_API_URL or not BOT_TOKEN:
        return None
    return f"{HUB_API_URL.rstrip('/')}/api/discount-cards"


async def list_cards(user_id: int) -> list[tuple[int, str]]:
    base = _api_base()
    if not base:
        raise RuntimeError("HUB_API_URL или BOT_TOKEN не настроены")

    async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
        async with session.get(base, headers=_bot_headers(user_id)) as resp:
            if resp.status >= 400:
                body = await resp.text()
                raise RuntimeError(f"Хаб вернул {resp.status}: {body[:200]}")
            data = await resp.json()

    rows: list[tuple[int, str]] = []
    for item in data:
        rows.append((int(item["id"]), str(item["shop_name"])))
    return rows


async def upload_card(user_id: int, shop_name: str, image_path: Path) -> None:
    base = _api_base()
    if not base:
        raise RuntimeError("HUB_API_URL или BOT_TOKEN не настроены")

    CARDS_CACHE_DIR.mkdir(parents=True, exist_ok=True)

    form = aiohttp.FormData()
    form.add_field("shop_name", shop_name)
    form.add_field(
        "photo",
        image_path.read_bytes(),
        filename=image_path.name,
        content_type="image/jpeg",
    )

    async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
        async with session.post(base, headers=_bot_headers(user_id), data=form) as resp:
            if resp.status >= 400:
                body = await resp.text()
                raise RuntimeError(f"Хаб вернул {resp.status}: {body[:200]}")
            payload = await resp.json()

    card_id = int(payload["id"])
    cache_path = CARDS_CACHE_DIR / f"{card_id}.jpg"
    try:
        cache_path.write_bytes(image_path.read_bytes())
    except OSError:
        logging.exception("Не удалось положить карту %s в локальный кеш", card_id)


async def cached_photo_path(user_id: int, card_id: int) -> Path:
    CARDS_CACHE_DIR.mkdir(parents=True, exist_ok=True)
    for suffix in (".jpg", ".png", ".webp"):
        local = CARDS_CACHE_DIR / f"{card_id}{suffix}"
        if local.is_file():
            return local

    base = _api_base()
    if not base:
        raise RuntimeError("HUB_API_URL или BOT_TOKEN не настроены")

    url = f"{base}/{card_id}/photo"
    async with aiohttp.ClientSession(timeout=_TIMEOUT) as session:
        async with session.get(url, headers=_bot_headers(user_id)) as resp:
            if resp.status >= 400:
                body = await resp.text()
                raise RuntimeError(f"Хаб вернул {resp.status}: {body[:200]}")
            raw = await resp.read()
            content_type = (resp.headers.get("Content-Type") or "image/jpeg").split(";")[0].strip()

    ext = ".jpg"
    if "png" in content_type:
        ext = ".png"
    elif "webp" in content_type:
        ext = ".webp"

    target = CARDS_CACHE_DIR / f"{card_id}{ext}"
    target.write_bytes(raw)
    return target