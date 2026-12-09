"""Коммунальные платежи: таблица Google Sheets → база → счёт в общий чат.

Вкладка месяца называется «MM.YY» (ноябрь 2026 — «11.26»). Смотрим предыдущий
месяц: 10 декабря ищем «11.26». В базу попадает только закрытый лист: итог
в E16 больше нуля, все стоимости E9–E14 — числа, электричество больше нуля
и хотя бы одна строка воды больше нуля. Ноль в строке допустим, если расход
тоже ноль. Уже записанный месяц не перезаписываем. Чужой формат пропускаем.

С 10-го числа в 09:00 по Москве лист скачивается целиком. Если счёт прошлого
месяца ещё не готов, проверка повторяется раз в час, пока он не появится.
После уведомления слежка за этим месяцем останавливается.
"""

from __future__ import annotations

import io
import json
import logging
import re
import urllib.request
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal, ROUND_HALF_UP
from html import escape

from openpyxl import load_workbook
from psycopg2.extras import Json

from app.config import settings
from app.deliver import deliver_utility
from app.schedule import MSK

log = logging.getLogger("notifier")

SHEET_NAME = re.compile(r"^(\d{2})\.(\d{2})$")
WATCH_EVERY = timedelta(hours=1)
BOOTSTRAP_RETRY = timedelta(minutes=15)
NOTIFY_RETRY = timedelta(minutes=10)
WATCH_START_HOUR = 9


def watch_active(now: datetime) -> bool:
    """Мониторинг прошлого месяца: с 10-го числа 09:00 МСК до уведомления."""
    if now.day > 10:
        return True
    if now.day == 10:
        return now.hour >= WATCH_START_HOUR
    return False

# Строки как в выгрузке xlsx без заголовка: Excel-строка N → индекс N-1.
TARIFF_LABELS = ("ХВ", "ГВ", "водоотведение", "электричество", "интернет")
READING_LABELS = (
    "кухня ХВ",
    "кухня ГВ",
    "С/У ХВ",
    "С/У ГВ",
    "водоотведение",
    "электричество",
)
MONTHS = (
    "январь",
    "февраль",
    "март",
    "апрель",
    "май",
    "июнь",
    "июль",
    "август",
    "сентябрь",
    "октябрь",
    "ноябрь",
    "декабрь",
)

BILLS_SCHEMA = """
CREATE TABLE IF NOT EXISTS utility_bills (
    id BIGSERIAL PRIMARY KEY,
    sheet_name VARCHAR(8) NOT NULL UNIQUE,
    year INTEGER NOT NULL,
    month INTEGER NOT NULL,
    tariffs JSONB NOT NULL,
    readings JSONB NOT NULL,
    total NUMERIC(12, 2) NOT NULL,
    paid BOOLEAN NOT NULL DEFAULT FALSE,
    paid_at TIMESTAMPTZ,
    notified_at TIMESTAMPTZ,
    created_at TIMESTAMPTZ NOT NULL DEFAULT NOW()
);
CREATE TABLE IF NOT EXISTS utility_sync_state (
    id INTEGER PRIMARY KEY,
    bootstrapped BOOLEAN NOT NULL DEFAULT FALSE,
    last_fetch_at TIMESTAMPTZ,
    fetch_target VARCHAR(8),
    notify_not_before TIMESTAMPTZ
);
INSERT INTO utility_sync_state (id, bootstrapped)
VALUES (1, FALSE)
ON CONFLICT (id) DO NOTHING;
"""


@dataclass(frozen=True)
class ParsedBill:
    sheet_name: str
    year: int
    month: int
    tariffs: dict[str, float]
    readings: list[dict]
    total: Decimal


@dataclass(frozen=True)
class SyncState:
    bootstrapped: bool
    last_fetch_at: datetime | None
    fetch_target: str | None
    notify_not_before: datetime | None


def ensure_schema(conn) -> None:
    with conn.cursor() as cur:
        cur.execute(BILLS_SCHEMA)
    conn.commit()


def previous_sheet(day: date) -> str:
    """Лист прошлого месяца: декабрь 2026 → «11.26»."""
    year = day.year
    month = day.month - 1
    if month == 0:
        month = 12
        year -= 1
    return f"{month:02d}.{year % 100:02d}"


def _norm(value) -> str:
    return " ".join(str(value or "").replace("\xa0", " ").strip().lower().split())


def _decimal(value) -> Decimal | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, Decimal):
        number = value
    elif isinstance(value, (int, float)):
        if isinstance(value, float) and (value != value or value in (float("inf"), float("-inf"))):
            return None
        number = Decimal(str(value))
    elif isinstance(value, str):
        text = value.strip().replace("\xa0", "").replace(" ", "").replace(",", ".")
        if not text:
            return None
        try:
            number = Decimal(text)
        except Exception:
            return None
    else:
        return None
    return number


def _money(number: Decimal) -> Decimal:
    return number.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def _qty(number: Decimal | None) -> float | None:
    if number is None:
        return None
    quantized = number.quantize(Decimal("0.001"), rounding=ROUND_HALF_UP)
    return float(quantized)


def _cell(rows: list[list], row: int, col: int):
    if row < 0 or row >= len(rows):
        return None
    line = rows[row]
    if col < 0 or col >= len(line):
        return None
    return line[col]


def _bill_ready(costs: list[Decimal | None], usage: list[Decimal | None], total: Decimal | None) -> bool:
    """Итог и все стоимости — числа. Ноль допустим только при нулевом расходе.

    Если вся вода нулевая, показания ещё не внесли: электричество уже считается,
    а счётчики воды стоят как в прошлом месяце. Такой лист не закрываем.
    """
    if total is None or total <= 0 or len(costs) != len(READING_LABELS):
        return False
    for cost, used in zip(costs, usage):
        if cost is None or cost < 0:
            return False
        if cost == 0 and used is not None and used > 0:
            return False
    electricity = costs[-1]
    if electricity is None or electricity <= 0:
        return False
    water = costs[:-1]
    return any(item is not None and item > 0 for item in water)


def parse_sheet(name: str, rows: list[list]) -> tuple[str, ParsedBill | None]:
    """Возвращает (ignore|invalid|incomplete|ready, счёт)."""
    title = (name or "").strip()
    match = SHEET_NAME.fullmatch(title)
    if match is None:
        return "ignore", None
    month = int(match.group(1))
    year = 2000 + int(match.group(2))
    if not 1 <= month <= 12 or not 2000 <= year <= 2100:
        return "invalid", None

    if _norm(_cell(rows, 0, 0)) != "стоимость за единицу":
        return "invalid", None
    if "показан" not in _norm(_cell(rows, 7, 0)):
        return "invalid", None
    headers = (_cell(rows, 7, 2), _cell(rows, 7, 3), _cell(rows, 7, 4))
    if tuple(_norm(item) for item in headers) != ("прошлые", "расход", "стоимость"):
        return "invalid", None
    total_label = _norm(_cell(rows, 15, 0))
    if total_label != "итого":
        total_label = _norm(_cell(rows, 15, 3))
    if total_label != "итого":
        return "invalid", None

    tariffs: dict[str, float] = {}
    for offset, label in enumerate(TARIFF_LABELS):
        if _norm(_cell(rows, 1 + offset, 0)) != _norm(label):
            return "invalid", None
        price = _decimal(_cell(rows, 1 + offset, 1))
        if price is None:
            return "invalid", None
        tariffs[label] = float(_money(price))

    readings: list[dict] = []
    parsed_costs: list[Decimal | None] = []
    parsed_usage: list[Decimal | None] = []
    for offset, label in enumerate(READING_LABELS):
        excel_row = 8 + offset
        if _norm(_cell(rows, excel_row, 0)) != _norm(label):
            return "invalid", None
        current = _decimal(_cell(rows, excel_row, 1))
        previous = _decimal(_cell(rows, excel_row, 2))
        usage = _decimal(_cell(rows, excel_row, 3))
        raw_cost = _cell(rows, excel_row, 4)
        if isinstance(raw_cost, str) and raw_cost.strip() and _decimal(raw_cost) is None:
            return "invalid", None
        cost = _decimal(raw_cost)
        parsed_costs.append(cost)
        parsed_usage.append(usage)
        readings.append(
            {
                "name": label,
                "current": _qty(current),
                "previous": _qty(previous),
                "usage": _qty(usage),
                "cost": float(_money(cost)) if cost is not None else 0.0,
            }
        )

    total = _decimal(_cell(rows, 15, 4))
    if not _bill_ready(parsed_costs, parsed_usage, total):
        return "incomplete", None
    return "ready", ParsedBill(
        sheet_name=title,
        year=year,
        month=month,
        tariffs=tariffs,
        readings=readings,
        total=_money(total),
    )


def sheet_rows(ws) -> list[list]:
    return [[ws.cell(row=r, column=c).value for c in range(1, 6)] for r in range(1, 17)]


def download_workbook(spreadsheet_id: str):
    url = f"https://docs.google.com/spreadsheets/d/{spreadsheet_id}/export?format=xlsx"
    request = urllib.request.Request(url, headers={"User-Agent": "family-hub"})
    with urllib.request.urlopen(request, timeout=30) as response:
        payload = response.read()
    return load_workbook(io.BytesIO(payload), data_only=True)


def _aware(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    if value.tzinfo is None:
        return value.replace(tzinfo=MSK)
    return value.astimezone(MSK)


def _load_state(conn) -> SyncState:
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT bootstrapped, last_fetch_at, fetch_target, notify_not_before
            FROM utility_sync_state
            WHERE id = 1
            """
        )
        row = cur.fetchone()
    if row is None:
        return SyncState(False, None, None, None)
    return SyncState(bool(row[0]), _aware(row[1]), row[2], _aware(row[3]))


def _save_fetch(conn, now: datetime, *, bootstrapped: bool | None, fetch_target: str | None) -> None:
    with conn.cursor() as cur:
        if bootstrapped is None:
            cur.execute(
                """
                UPDATE utility_sync_state
                SET last_fetch_at = %s, fetch_target = %s
                WHERE id = 1
                """,
                (now, fetch_target),
            )
        else:
            cur.execute(
                """
                UPDATE utility_sync_state
                SET last_fetch_at = %s, fetch_target = %s, bootstrapped = %s
                WHERE id = 1
                """,
                (now, fetch_target, bootstrapped),
            )
    conn.commit()


def _known_sheets(conn) -> set[str]:
    with conn.cursor() as cur:
        cur.execute("SELECT sheet_name FROM utility_bills")
        return {row[0] for row in cur.fetchall()}


def _insert_bill(conn, bill: ParsedBill) -> int | None:
    with conn.cursor() as cur:
        cur.execute(
            """
            INSERT INTO utility_bills (sheet_name, year, month, tariffs, readings, total)
            VALUES (%s, %s, %s, %s, %s, %s)
            ON CONFLICT (sheet_name) DO NOTHING
            RETURNING id
            """,
            (
                bill.sheet_name,
                bill.year,
                bill.month,
                Json(bill.tariffs),
                Json(bill.readings),
                bill.total,
            ),
        )
        row = cur.fetchone()
    conn.commit()
    return None if row is None else int(row[0])


def _bill_row(conn, sheet_name: str):
    with conn.cursor() as cur:
        cur.execute(
            """
            SELECT id, notified_at, tariffs, readings, total, year, month
            FROM utility_bills
            WHERE sheet_name = %s
            """,
            (sheet_name,),
        )
        return cur.fetchone()


def _mark_notified(conn, bill_id: int, now: datetime) -> None:
    with conn.cursor() as cur:
        cur.execute(
            """
            UPDATE utility_bills
            SET notified_at = %s
            WHERE id = %s AND notified_at IS NULL
            """,
            (now, bill_id),
        )
    conn.commit()


def _hold_notify(conn, when: datetime) -> None:
    with conn.cursor() as cur:
        cur.execute(
            "UPDATE utility_sync_state SET notify_not_before = %s WHERE id = 1",
            (when,),
        )
    conn.commit()


def ingest(conn, workbook, target: str) -> None:
    known = _known_sheets(conn)
    for name in workbook.sheetnames:
        try:
            status, bill = parse_sheet(name, sheet_rows(workbook[name]))
        except Exception:
            log.warning("вкладка %s пропущена: не удалось прочитать", name)
            continue
        if status == "ignore":
            continue
        if status == "invalid":
            log.warning("вкладка %s пропущена: формат не совпал с шаблоном", name.strip())
            continue
        if status != "ready" or bill is None:
            if name.strip() == target:
                log.info("вкладка %s ещё не заполнена", target)
            continue
        if bill.sheet_name in known:
            continue
        inserted = _insert_bill(conn, bill)
        if inserted is not None:
            known.add(bill.sheet_name)
            log.info("записан счёт %s на %s", bill.sheet_name, bill.total)


def rub(amount) -> str:
    number = _money(Decimal(str(amount)))
    text = f"{number:,.2f}".replace(",", " ").replace(".", ",")
    return f"{text} ₽"


def _loaded(value):
    if isinstance(value, str):
        try:
            return json.loads(value)
        except json.JSONDecodeError:
            return None
    return value


def bill_text(year: int, month: int, tariffs, readings, total) -> str:
    lines = [
        "<b>Коммунальные платежи</b>",
        f"{MONTHS[month - 1].capitalize()} {year}",
        "",
    ]
    items = _loaded(readings)
    if not isinstance(items, list):
        items = []
    for item in items:
        if not isinstance(item, dict):
            continue
        cost = item.get("cost") or 0
        if not cost:
            continue
        name = escape(str(item.get("name") or "Платёж"))
        lines.append(f"{name}: {rub(cost)}")
    prices = _loaded(tariffs)
    internet = prices.get("интернет") if isinstance(prices, dict) else None
    if internet:
        lines.append(f"интернет: {rub(internet)}")
    lines.append("")
    lines.append(f"<b>Итого: {rub(total)}</b>")
    return "\n".join(lines)


def _fetch_due(state: SyncState, now: datetime, target: str, need_watch: bool) -> bool:
    last = state.last_fetch_at
    if not state.bootstrapped:
        return last is None or now - last >= BOOTSTRAP_RETRY
    if not need_watch:
        return False
    if state.fetch_target != target:
        return True
    return last is None or now - last >= WATCH_EVERY


def sync_utilities(conn, now: datetime | None = None) -> None:
    if not settings.utilities_spreadsheet_id:
        return
    now = now or datetime.now(MSK)
    if now.tzinfo is None:
        now = now.replace(tzinfo=MSK)
    target = previous_sheet(now.date())
    state = _load_state(conn)
    existing = _bill_row(conn, target)
    already_notified = existing is not None and existing[1] is not None
    need_watch = watch_active(now) and not already_notified

    if _fetch_due(state, now, target, need_watch):
        watched = target if need_watch else state.fetch_target
        try:
            workbook = download_workbook(settings.utilities_spreadsheet_id)
            ingest(conn, workbook, target)
            _save_fetch(conn, now, bootstrapped=True, fetch_target=watched)
        except Exception:
            log.exception("не удалось скачать таблицу коммунальных")
            _save_fetch(conn, now, bootstrapped=None, fetch_target=watched)
        existing = _bill_row(conn, target)
        already_notified = existing is not None and existing[1] is not None
        need_watch = watch_active(now) and not already_notified

    if not need_watch or existing is None:
        return
    state = _load_state(conn)
    if state.notify_not_before is not None and now < state.notify_not_before:
        return
    bill_id, _notified, tariffs, readings, total, year, month = existing
    try:
        deliver_utility(
            int(bill_id),
            bill_text(int(year), int(month), tariffs, readings, total),
        )
    except Exception:
        log.exception("не удалось отправить счёт %s", target)
        _hold_notify(conn, now + NOTIFY_RETRY)
        return
    _mark_notified(conn, int(bill_id), now)
    _hold_notify(conn, None)
    log.info("счёт %s отправлен в общий чат", target)
