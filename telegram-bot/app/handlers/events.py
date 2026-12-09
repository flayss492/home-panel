from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from app.utils.hub_schedule import send_events_next_month

router = Router()


@router.message(F.text == "📅 Посмотреть события")
async def view_events_handler(message: Message, state: FSMContext):
    await state.clear()
    await send_events_next_month(message)