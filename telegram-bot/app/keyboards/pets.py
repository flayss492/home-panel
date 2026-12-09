from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

_CALLBACK_LIMIT = 64


def _markup(text: str, data: str) -> InlineKeyboardMarkup | None:
    if len(data.encode()) > _CALLBACK_LIMIT:
        return None
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text=text, callback_data=data)]]
    )


def _day(action_day: str) -> str:
    return action_day.replace("-", "")


def feeding_done_keyboard(pet_id: str, slot: str, action_day: str) -> InlineKeyboardMarkup | None:
    return _markup("Выполнено", f"pf:{pet_id}:{slot}:{_day(action_day)}")


def procedure_done_keyboard(
    pet_id: str,
    procedure_id: str,
    action_day: str,
) -> InlineKeyboardMarkup | None:
    return _markup("Выполнено", f"pp:{pet_id}:{procedure_id}:{_day(action_day)}")


def walk_start_keyboard(pet_id: str, slot: str, action_day: str) -> InlineKeyboardMarkup | None:
    return _markup("Начать прогулку", f"ps:{pet_id}:{slot}:{_day(action_day)}")


def walk_finish_keyboard(activity_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="Закончить прогулку",
                    callback_data=f"pe:{activity_id}",
                )
            ]
        ]
    )
