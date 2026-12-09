from __future__ import annotations

import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

from app.core.config import settings

ALLOWED_CONTENT_TYPES = frozenset({"image/jpeg", "image/jpg", "image/png", "image/webp"})
MAX_PHOTO_BYTES = 8 * 1024 * 1024


def cards_dir() -> Path:
    path = settings.discount_cards_dir
    path.mkdir(parents=True, exist_ok=True)
    return path


def photo_abs_path(filename: str) -> Path:
    safe = Path(filename).name
    if safe != filename or not safe:
        raise HTTPException(status_code=404, detail="Фотография не найдена")
    return cards_dir() / safe


async def save_upload(photo: UploadFile) -> str:
    content_type = (photo.content_type or "").lower()
    if content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(status_code=400, detail="Нужно изображение (JPEG, PNG или WebP)")

    raw = await photo.read()
    if not raw:
        raise HTTPException(status_code=400, detail="Пустой файл")
    if len(raw) > MAX_PHOTO_BYTES:
        raise HTTPException(status_code=400, detail="Файл слишком большой (макс. 8 МБ)")

    ext = ".jpg"
    if content_type == "image/png":
        ext = ".png"
    elif content_type == "image/webp":
        ext = ".webp"

    filename = f"{uuid.uuid4().hex}{ext}"
    target = cards_dir() / filename
    target.write_bytes(raw)
    return filename


def save_bytes(data: bytes, *, content_type: str = "image/jpeg") -> str:
    if not data:
        raise HTTPException(status_code=400, detail="Пустой файл")
    if len(data) > MAX_PHOTO_BYTES:
        raise HTTPException(status_code=400, detail="Файл слишком большой (макс. 8 МБ)")

    ext = ".jpg"
    ct = content_type.lower()
    if ct == "image/png":
        ext = ".png"
    elif ct == "image/webp":
        ext = ".webp"

    filename = f"{uuid.uuid4().hex}{ext}"
    (cards_dir() / filename).write_bytes(data)
    return filename


def delete_photo_file(filename: str | None) -> None:
    if not filename:
        return
    try:
        photo_abs_path(filename).unlink(missing_ok=True)
    except OSError:
        pass