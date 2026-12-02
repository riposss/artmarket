from aiogram.fsm.state import State, StatesGroup


class CreateOrder(StatesGroup):

    title = State()
    description = State()
    style = State()
    budget = State()
    deadline = State()
    reference = State()