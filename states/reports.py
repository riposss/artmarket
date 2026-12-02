from aiogram.fsm.state import State, StatesGroup


class CreateReport(StatesGroup):

    reason = State()