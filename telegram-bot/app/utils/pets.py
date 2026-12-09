import html
from datetime import date, datetime, timedelta
from zoneinfo import ZoneInfo

MSK = ZoneInfo("Europe/Moscow")
UTC = ZoneInfo("UTC")


def person_name(user) -> str:
    parts = [getattr(user, "first_name", None) or "", getattr(user, "last_name", None) or ""]
    name = " ".join(part for part in parts if part).strip()
    if name:
        return name[:80]
    username = getattr(user, "username", None)
    if username:
        return f"@{username}"[:80]
    return str(getattr(user, "id", ""))[:80]


def msk_day_bounds_utc_naive(day: date) -> tuple[datetime, datetime]:
    start = datetime(day.year, day.month, day.day, tzinfo=MSK)
    end = start + timedelta(days=1)
    return (
        start.astimezone(UTC).replace(tzinfo=None),
        end.astimezone(UTC).replace(tzinfo=None),
    )


def parse_compact_day(value: str) -> date | None:
    if len(value) != 8 or not value.isdigit():
        return None
    try:
        return date(int(value[0:4]), int(value[4:6]), int(value[6:8]))
    except ValueError:
        return None


def now_utc_naive() -> datetime:
    return datetime.now(UTC).replace(tzinfo=None)


def now_msk() -> datetime:
    return datetime.now(MSK)


def today_msk() -> date:
    """Календарная дата по Москве (траты и inline-календарь бота)."""
    return now_msk().date()


def clock_label(iso_value: str) -> str:
    moment = datetime.fromisoformat(iso_value)
    if moment.tzinfo is None:
        moment = moment.replace(tzinfo=MSK)
    return moment.astimezone(MSK).strftime("%H:%M")


def format_duration(seconds: int) -> str:
    seconds = max(0, int(seconds))
    hours, rem = divmod(seconds, 3600)
    minutes, secs = divmod(rem, 60)
    if hours:
        if minutes:
            return f"{hours} ч {minutes} мин"
        return f"{hours} ч"
    if minutes:
        if secs:
            return f"{minutes} мин {secs} сек"
        return f"{minutes} мин"
    return f"{secs} сек"


def with_status(source: str, status_html: str) -> str:
    base = source
    for marker in ("\n\n🚶", "\n\n✅"):
        if marker in base:
            base = base.split(marker, 1)[0]
    return f"{base}\n\n{status_html}"


def done_status(name: str) -> str:
    return f"✅ Выполнено · {html.escape(name)}"


def walk_started_status(started_at: str) -> str:
    return f"🚶 Началась в {html.escape(clock_label(started_at))}"


def walk_finished_status(started_at: str, ended_at: str, duration_sec: int, walker: str) -> str:
    span = format_duration(duration_sec)
    return (
        f"🚶 С {html.escape(clock_label(started_at))} до {html.escape(clock_label(ended_at))}"
        f" · {html.escape(span)}\n"
        f"Гулял: {html.escape(walker)}"
    )
