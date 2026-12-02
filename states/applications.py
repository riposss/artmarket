from aiogram.fsm.state import State, StatesGroup


class CreateApplication(StatesGroup):

    price = State()
    deadline = State()
    message = State()