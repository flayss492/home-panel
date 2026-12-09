from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.deps import current_user
from app.modules.utilities.models import UtilityBill
from app.modules.utilities.schemas import UtilityBillRead

router = APIRouter(
    prefix="/api/utilities",
    tags=["Коммунальные платежи"],
    dependencies=[Depends(current_user)],
)


@router.get("", response_model=list[UtilityBillRead])
def list_bills(db: Session = Depends(get_db)):
    q = select(UtilityBill).order_by(UtilityBill.year, UtilityBill.month, UtilityBill.id)
    return db.scalars(q).all()
