from datetime import date, timedelta

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core import crud
from app.core.database import get_db
from app.core.deps import current_user
from app.modules.expenses.models import Expense
from app.modules.expenses.schemas import ExpenseCreate, ExpenseRead, ExpenseUpdate

router = APIRouter(prefix="/api/expenses", tags=["Траты"], dependencies=[Depends(current_user)])


@router.get("", response_model=list[ExpenseRead])
def list_expenses(
    days: int = Query(30, ge=1, le=3650),
    day: date | None = Query(None),
    db: Session = Depends(get_db),
):
    q = select(Expense)
    if day is not None:
        q = q.where(Expense.spent_at == day)
    else:
        since = date.today() - timedelta(days=days)
        q = q.where(Expense.spent_at >= since)
    q = q.order_by(Expense.spent_at.desc(), Expense.id.desc())
    return db.scalars(q).all()


@router.post("", response_model=ExpenseRead, status_code=201)
def create_expense(data: ExpenseCreate, db: Session = Depends(get_db)):
    payload = data.model_copy(update={"spent_at": data.spent_at or date.today()})
    return crud.create(db, Expense, payload)


@router.patch("/{expense_id}", response_model=ExpenseRead)
def update_expense(expense_id: int, data: ExpenseUpdate, db: Session = Depends(get_db)):
    return crud.update(db, crud.get_or_404(db, Expense, expense_id), data)


@router.delete("/{expense_id}", status_code=204)
def delete_expense(expense_id: int, db: Session = Depends(get_db)):
    crud.remove(db, crud.get_or_404(db, Expense, expense_id))
