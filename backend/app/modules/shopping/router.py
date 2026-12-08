from fastapi import APIRouter, Depends
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.modules.shopping.models import ShoppingItem
from app.modules.shopping.schemas import ShoppingCreate, ShoppingRead, ShoppingUpdate

router = APIRouter(prefix="/api/shopping", tags=["Список покупок"])


@router.get("", response_model=list[ShoppingRead])
def list_items(db: Session = Depends(get_db)):
    q = select(ShoppingItem).order_by(ShoppingItem.done, ShoppingItem.id.desc())
    return db.scalars(q).all()


@router.post("", response_model=ShoppingRead, status_code=201)
def create_item(data: ShoppingCreate, db: Session = Depends(get_db)):
    return crud.create(db, ShoppingItem, data)


# важно: объявлен до /{item_id}
@router.delete("/done/clear", status_code=204)
def clear_done(db: Session = Depends(get_db)):
    db.execute(delete(ShoppingItem).where(ShoppingItem.done.is_(True)))
    db.commit()


@router.patch("/{item_id}", response_model=ShoppingRead)
def update_item(item_id: int, data: ShoppingUpdate, db: Session = Depends(get_db)):
    return crud.update(db, crud.get_or_404(db, ShoppingItem, item_id), data)


@router.delete("/{item_id}", status_code=204)
def delete_item(item_id: int, db: Session = Depends(get_db)):
    crud.remove(db, crud.get_or_404(db, ShoppingItem, item_id))
