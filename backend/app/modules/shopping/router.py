from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, WebSocket, WebSocketException
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.config import settings
from app.core.deps import current_user
from app.core.session_user import session_chat_id
from app.core.users import AppUser, get_user
from app.core.database import get_db
from app.modules.shopping import access
from app.modules.shopping.models import ShoppingItem, ShoppingList, ShoppingListShare
from app.modules.shopping.schemas import (
    OpenShoppingItem,
    ShareCreate,
    ShoppingCreate,
    ShoppingListCreate,
    ShoppingListDetail,
    ShoppingListRead,
    ShoppingListUpdate,
    ShoppingRead,
    ShoppingUpdate,
    list_display_name,
)
from app.modules.shopping.ws import shopping_ws, ws_listen_loop

router = APIRouter(prefix="/api/shopping", tags=["Список покупок"])


def _list_read(db: Session, shopping_list: ShoppingList) -> ShoppingListRead:
    open_count = db.scalar(
        select(func.count())
        .select_from(ShoppingItem)
        .where(ShoppingItem.list_id == shopping_list.id, ShoppingItem.done.is_(False))
    )
    return ShoppingListRead(
        id=shopping_list.id,
        name=shopping_list.name,
        owner_chat_id=shopping_list.owner_chat_id,
        created_at=shopping_list.created_at,
        open_count=open_count or 0,
    )


async def _notify(list_id: int) -> None:
    await shopping_ws.notify_list_updated(list_id)


async def _notify_lists_changed(chat_id: str) -> None:
    await shopping_ws.notify_lists_changed(chat_id)


def _schedule_notify(background_tasks: BackgroundTasks, list_id: int) -> None:
    background_tasks.add_task(_notify, list_id)


def _schedule_lists_changed(background_tasks: BackgroundTasks, chat_id: str) -> None:
    background_tasks.add_task(_notify_lists_changed, chat_id)


@router.get("/lists", response_model=list[ShoppingListRead])
def list_lists(
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    return [_list_read(db, lst) for lst in access.lists_visible_to(db, user)]


@router.post("/lists", response_model=ShoppingListRead, status_code=201)
def create_list(
    data: ShoppingListCreate,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = ShoppingList(name=data.name, owner_chat_id=user.chat_id)
    db.add(lst)
    db.commit()
    db.refresh(lst)
    return _list_read(db, lst)


@router.get("/lists/{list_id}", response_model=ShoppingListDetail)
def get_list(
    list_id: int,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_access(db, lst, user)
    base = _list_read(db, lst)
    return ShoppingListDetail(
        **base.model_dump(),
        shared_with=[s.chat_id for s in lst.shares],
    )


@router.patch("/lists/{list_id}", response_model=ShoppingListRead)
def update_list(
    list_id: int,
    data: ShoppingListUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_access(db, lst, user)
    lst = crud.update(db, lst, data)
    _schedule_notify(background_tasks, list_id)
    return _list_read(db, lst)


@router.delete("/lists/{list_id}", status_code=204)
def delete_list(
    list_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_owner(lst, user)
    shared_with = [s.chat_id for s in lst.shares]
    crud.remove(db, lst)
    for chat_id in shared_with:
        _schedule_lists_changed(background_tasks, chat_id)


@router.post("/lists/{list_id}/share", response_model=ShoppingListDetail)
def share_list(
    list_id: int,
    data: ShareCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_owner(lst, user)
    get_user(data.chat_id)  # только известные пользователи
    if data.chat_id == lst.owner_chat_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=400, detail="Владелец уже имеет доступ")
    existing = db.get(ShoppingListShare, {"list_id": list_id, "chat_id": data.chat_id})
    if existing is None:
        db.add(ShoppingListShare(list_id=list_id, chat_id=data.chat_id))
        db.commit()
        db.refresh(lst)
    _schedule_notify(background_tasks, list_id)
    _schedule_lists_changed(background_tasks, data.chat_id)
    base = _list_read(db, lst)
    return ShoppingListDetail(**base.model_dump(), shared_with=[s.chat_id for s in lst.shares])


@router.delete("/lists/{list_id}/share/{chat_id}", response_model=ShoppingListDetail)
def unshare_list(
    list_id: int,
    chat_id: str,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_owner(lst, user)
    share = db.get(ShoppingListShare, {"list_id": list_id, "chat_id": chat_id})
    if share:
        db.delete(share)
        db.commit()
        db.refresh(lst)
    _schedule_notify(background_tasks, list_id)
    _schedule_lists_changed(background_tasks, chat_id)
    base = _list_read(db, lst)
    return ShoppingListDetail(**base.model_dump(), shared_with=[s.chat_id for s in lst.shares])


@router.get("/lists/{list_id}/items", response_model=list[ShoppingRead])
def list_items(
    list_id: int,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_access(db, lst, user)
    q = select(ShoppingItem).where(ShoppingItem.list_id == list_id).order_by(ShoppingItem.done, ShoppingItem.id.desc())
    return db.scalars(q).all()


@router.post("/lists/{list_id}/items", response_model=ShoppingRead, status_code=201)
def create_item(
    list_id: int,
    data: ShoppingCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_access(db, lst, user)
    item = ShoppingItem(list_id=list_id, **data.model_dump())
    db.add(item)
    db.commit()
    db.refresh(item)
    _schedule_notify(background_tasks, list_id)
    return item


@router.delete("/lists/{list_id}/items/done/clear", status_code=204)
def clear_done(
    list_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_access(db, lst, user)
    db.execute(delete(ShoppingItem).where(ShoppingItem.list_id == list_id, ShoppingItem.done.is_(True)))
    db.commit()
    _schedule_notify(background_tasks, list_id)


@router.patch("/lists/{list_id}/items/{item_id}", response_model=ShoppingRead)
def update_item(
    list_id: int,
    item_id: int,
    data: ShoppingUpdate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_access(db, lst, user)
    item = crud.get_or_404(db, ShoppingItem, item_id)
    if item.list_id != list_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Запись не найдена")
    item = crud.update(db, item, data)
    _schedule_notify(background_tasks, list_id)
    return item


@router.delete("/lists/{list_id}/items/{item_id}", status_code=204)
def delete_item(
    list_id: int,
    item_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    lst = access.get_list_or_404(db, list_id)
    access.require_access(db, lst, user)
    item = crud.get_or_404(db, ShoppingItem, item_id)
    if item.list_id != list_id:
        from fastapi import HTTPException

        raise HTTPException(status_code=404, detail="Запись не найдена")
    crud.remove(db, item)
    _schedule_notify(background_tasks, list_id)


@router.get("/open", response_model=list[OpenShoppingItem])
def open_items(
    db: Session = Depends(get_db),
    user: AppUser = Depends(current_user),
):
    rows: list[OpenShoppingItem] = []
    for lst in access.lists_visible_to(db, user):
        q = (
            select(ShoppingItem)
            .where(ShoppingItem.list_id == lst.id, ShoppingItem.done.is_(False))
            .order_by(ShoppingItem.id.desc())
        )
        display = list_display_name(lst.id, lst.name)
        for item in db.scalars(q).all():
            rows.append(
                OpenShoppingItem(
                    id=item.id,
                    list_id=item.list_id,
                    title=item.title,
                    quantity=item.quantity,
                    done=item.done,
                    created_at=item.created_at,
                    list_display_name=display,
                )
            )
    return rows


@router.post("/lists/{list_id}/notify", status_code=204, include_in_schema=False)
async def notify_list_from_bot(
    list_id: int,
    x_bot_token: str | None = Header(None, alias="X-Bot-Token"),
    db: Session = Depends(get_db),
):
    """Push WebSocket после прямых записей в БД из Telegram-бота."""
    if not settings.telegram_bot_token or x_bot_token != settings.telegram_bot_token:
        raise HTTPException(status_code=403, detail="Недостаточно прав")
    lst = access.get_list_or_404(db, list_id)
    members = {lst.owner_chat_id, *(s.chat_id for s in lst.shares)}
    await shopping_ws.notify_list_updated_members(list_id, members)


@router.websocket("/ws/lists/{list_id}")
async def shopping_list_ws(websocket: WebSocket, list_id: int):
    from app.core.database import SessionLocal

    chat_id = session_chat_id(websocket)
    if not chat_id:
        raise WebSocketException(code=4401, reason="Требуется вход")

    db = SessionLocal()
    try:
        try:
            user = get_user(chat_id)
        except Exception:
            raise WebSocketException(code=4401, reason="Неизвестный пользователь") from None
        lst = access.get_list_or_404(db, list_id)
        if not access.can_access(db, lst, user):
            raise WebSocketException(code=4403, reason="Нет доступа")
    finally:
        db.close()

    await shopping_ws.connect(list_id, websocket)
    try:
        await ws_listen_loop(websocket)
    finally:
        await shopping_ws.disconnect(list_id, websocket)


@router.websocket("/ws/inbox")
async def shopping_inbox_ws(websocket: WebSocket):
    chat_id = session_chat_id(websocket)
    if not chat_id:
        raise WebSocketException(code=4401, reason="Требуется вход")
    try:
        get_user(chat_id)
    except Exception:
        raise WebSocketException(code=4401, reason="Неизвестный пользователь") from None

    await shopping_ws.connect_inbox(chat_id, websocket)
    try:
        await ws_listen_loop(websocket)
    finally:
        await shopping_ws.disconnect_inbox(chat_id, websocket)