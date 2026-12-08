"""Проверка initData из Telegram Mini App."""

from __future__ import annotations

import hashlib
import hmac
import json
import time
from urllib.parse import parse_qsl


def verify_telegram_init_data(init_data: str, bot_token: str, *, max_age: int = 3600) -> dict:
    """Возвращает объект user из проверенного initData."""
    if not init_data or not bot_token:
        raise ValueError("Missing authentication data")

    pairs = parse_qsl(init_data, keep_blank_values=True)
    if len(dict(pairs)) != len(pairs):
        raise ValueError("Duplicate initData fields")

    data = dict(pairs)
    received_hash = data.pop("hash", None)
    if not received_hash or len(received_hash) != 64:
        raise ValueError("Missing or invalid hash")

    data_check_string = "\n".join(f"{key}={value}" for key, value in sorted(data.items()))
    secret_key = hmac.new(b"WebAppData", bot_token.encode("utf-8"), hashlib.sha256).digest()
    calculated_hash = hmac.new(secret_key, data_check_string.encode("utf-8"), hashlib.sha256).hexdigest()
    if not hmac.compare_digest(calculated_hash, received_hash):
        raise ValueError("Invalid Telegram signature")

    auth_date = int(data.get("auth_date", 0))
    now = int(time.time())
    if auth_date <= 0 or auth_date > now + 30:
        raise ValueError("Invalid authentication date")
    if now - auth_date > max_age:
        raise ValueError("Authentication expired")

    user = json.loads(data.get("user", "{}"))
    if not isinstance(user, dict) or not user.get("id"):
        raise ValueError("Telegram user not found")
    return user