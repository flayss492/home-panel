import os


def _int(name: str, default: int) -> int:
    raw = os.getenv(name, "").strip()
    if not raw:
        return default
    return int(raw)


class Settings:
    postgres_host = os.getenv("POSTGRES_HOST", "localhost")
    postgres_port = _int("POSTGRES_PORT", 5432)
    postgres_db = os.getenv("POSTGRES_DB", "")
    postgres_user = os.getenv("POSTGRES_USER", "")
    postgres_password = os.getenv("POSTGRES_PASSWORD", "")
    notify_chat_id = os.getenv("NOTIFY_CHAT_ID", "").strip()
    notify_token = os.getenv("NOTIFY_TOKEN", "").strip()
    bot_notify_url = os.getenv("BOT_NOTIFY_URL", "http://bot:8081/notify").strip()
    hub_api_url = os.getenv("HUB_API_URL", "http://backend:8000").strip().rstrip("/")
    poll_interval_seconds = _int("POLL_INTERVAL_SECONDS", 20)
    utilities_spreadsheet_id = os.getenv(
        "UTILITIES_SPREADSHEET_ID",
        "1sWOxdAQN3PH4o6xz2i1I4Z4lKDhAh1IXCBve5egTtDY",
    ).strip()


settings = Settings()
