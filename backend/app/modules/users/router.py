from fastapi import APIRouter, Depends

from app.core.deps import current_user
from app.core.users import AppUser, all_users

router = APIRouter(prefix="/api/users", tags=["Пользователи"])


@router.get("")
def list_users(_: AppUser = Depends(current_user)):
    return [{"name": u.name, "chat_id": u.chat_id} for u in all_users()]