from aiogram.fsm.state import State, StatesGroup


class CreateReview(StatesGroup):

    rating = State()
    comment = State()