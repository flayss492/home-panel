from collections.abc import Iterable

from aiogram.exceptions import TelegramBadRequest
from aiogram.types import Message

# Запас под закрывающие теги и служебные символы Telegram.
TELEGRAM_HTML_LIMIT = 4096
SAFE_CHUNK_SIZE = 3800


def chunk_html_text(text: str, limit: int = SAFE_CHUNK_SIZE) -> list[str]:
    if len(text) <= limit:
        return [text]

    chunks: list[str] = []
    current = ""
    for line in text.split("\n"):
        piece = line if not current else f"\n{line}"
        if len(current) + len(piece) <= limit:
            current += piece
            continue
        if current:
            chunks.append(current)
        if len(line) <= limit:
            current = line
            continue
        start = 0
        while start < len(line):
            chunks.append(line[start : start + limit])
            start += limit
        current = ""

    if current:
        chunks.append(current)
    return chunks


async def answer_html_chunks(
    message: Message,
    text: str,
    *,
    limit: int = SAFE_CHUNK_SIZE,
) -> None:
    for part in chunk_html_text(text, limit=limit):
        try:
            await message.answer(part)
        except TelegramBadRequest:
            for sub in _hard_split(part, limit):
                await message.answer(sub)


def _hard_split(text: str, limit: int) -> Iterable[str]:
    for start in range(0, len(text), limit):
        yield text[start : start + limit]