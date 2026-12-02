from aiogram.fsm.state import State, StatesGroup


class AdminAction(StatesGroup):

    ban_id = State()
    ban_reason = State()
    unban_id = State()