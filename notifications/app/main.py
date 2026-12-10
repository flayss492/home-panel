import logging
import threading
import time

from app.config import settings
from app.deliver import deliver
from app.digest import DigestError, DigestJob, due_digests, request_family_digest
from app.scan import claim, collect, connect, ensure_schema, release
from app.utilities import ensure_schema as ensure_utility_schema
from app.utilities import sync_utilities

log = logging.getLogger("notifier")
_config_warned = False
_digest_retry_after: dict[str, float] = {}
_digest_inflight: set[str] = set()
_digest_lock = threading.Lock()


def run_once() -> None:
    global _config_warned
    if not settings.postgres_db or not settings.postgres_user:
        raise RuntimeError("Задайте POSTGRES_DB и POSTGRES_USER")
    if not settings.notify_chat_id or not settings.notify_token:
        if not _config_warned:
            log.warning("NOTIFY_CHAT_ID или NOTIFY_TOKEN пусты — напоминания и разбор трат не отправляются")
            _config_warned = True
        return
    conn = connect()
    try:
        ensure_schema(conn)
        ensure_utility_schema(conn)
        try:
            sync_utilities(conn)
        except Exception:
            log.exception("синхронизация коммунальных завершилась ошибкой")
        reminders = collect(conn)
        for reminder in reminders:
            if not claim(conn, reminder.dedupe_key):
                continue
            try:
                deliver(reminder)
            except Exception:
                release(conn, reminder.dedupe_key)
                log.exception("не удалось отправить %s", reminder.dedupe_key)
        _run_digests(conn)
    finally:
        conn.close()


def _finish_digest(job: DigestJob) -> None:
    try:
        request_family_digest(job.scope, job.as_of, settings.notify_chat_id)
        log.info("разбор трат отправлен %s", job.dedupe_key)
    except DigestError as exc:
        _retry_digest(job, exc.status)
        log.warning("разбор трат %s не отправлен (%s): %s", job.dedupe_key, exc.status, exc.body)
    except Exception:
        _retry_digest(job, 0)
        log.exception("разбор трат %s не отправлен", job.dedupe_key)
    finally:
        with _digest_lock:
            _digest_inflight.discard(job.dedupe_key)


def _retry_digest(job: DigestJob, status: int) -> None:
    conn = connect()
    try:
        release(conn, job.dedupe_key)
    finally:
        conn.close()
    delay = 300 if status in (401, 503) else 900
    with _digest_lock:
        _digest_retry_after[job.dedupe_key] = time.time() + delay


def _run_digests(conn) -> None:
    if not settings.expense_digest_enabled:
        return
    now_ts = time.time()
    for job in due_digests():
        with _digest_lock:
            if job.dedupe_key in _digest_inflight:
                continue
            if _digest_retry_after.get(job.dedupe_key, 0) > now_ts:
                continue
        if not claim(conn, job.dedupe_key):
            continue
        with _digest_lock:
            _digest_inflight.add(job.dedupe_key)
        threading.Thread(target=_finish_digest, args=(job,), daemon=True).start()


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
