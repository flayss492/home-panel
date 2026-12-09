"""Семейный разбор трат по запросу notifier. Снаружи только с NOTIFY_TOKEN."""

import hmac
import re
from datetime import date
from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Header, HTTPException
from pydantic import BaseModel, field_validator
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.modules.expenses.analytics import AnalyticsError, run_family

router = APIRouter(prefix="/api/internal", tags=["Служебное"])

_CHAT_ID = re.compile(r"-?\d+")


class ExpenseDigestIn(BaseModel):
    scope: Literal["week", "month"]
    as_of: date
    chat_id: str

    @field_validator("chat_id")
    @classmethod
    def normalize_chat_id(cls, value: str) -> str:
        chat_id = value.strip()
        if not _CHAT_ID.fullmatch(chat_id):
            raise ValueError("chat_id")
        return chat_id


def require_notify_token(x_notify_token: Annotated[str, Header()] = "") -> None:
    expected = settings.notify_token.strip()
    if not expected:
        raise HTTPException(status_code=503, detail="NOTIFY_TOKEN не задан")
    provided = x_notify_token.strip()
    if not provided or not hmac.compare_digest(provided.encode(), expected.encode()):
        raise HTTPException(status_code=401, detail="unauthorized")


@router.post("/expense-digest", include_in_schema=False)
def expense_digest(
    data: ExpenseDigestIn,
    db: Session = Depends(get_db),
    _: None = Depends(require_notify_token),
):
    try:
        run_family(db, data.scope, data.as_of, data.chat_id)
    except AnalyticsError as exc:
        raise HTTPException(status_code=exc.status, detail=str(exc)) from exc
    return {"status": "sent"}
