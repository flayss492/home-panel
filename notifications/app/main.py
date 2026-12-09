import logging
import time

from app.config import settings
from app.deliver import deliver
from app.scan import claim, collect, connect, ensure_schema, release

log = logging.getLogger("notifier")
_config_warned = False


def run_once() -> None:
    global _config_warned
    if not settings.postgres_db or not settings.postgres_user:
        raise RuntimeError("Задайте POSTGRES_DB и POSTGRES_USER")
    if not settings.notify_chat_id or not settings.notify_token:
        if not _config_warned:
            log.warning("NOTIFY_CHAT_ID или NOTIFY_TOKEN пусты — напоминания не отправляются")
            _config_warned = True
        return
    conn = connect()
    try:
        ensure_schema(conn)
        reminders = collect(conn)
        for reminder in reminders:
            if not claim(conn, reminder.dedupe_key):
                continue
            try:
                deliver(reminder)
            except Exception:
                release(conn, reminder.dedupe_key)
                log.exception("не удалось отправить %s", reminder.dedupe_key)
    finally:
        conn.close()


def main() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s",
    )
    log.info("notifier started, interval %ss", settings.poll_interval_seconds)
    while True:
        try:
            run_once()
        except Exception:
            log.exception("цикл напоминаний завершился ошибкой")
        time.sleep(max(5, settings.poll_interval_seconds))


if __name__ == "__main__":
    main()
