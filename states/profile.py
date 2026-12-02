from aiogram.fsm.state import State, StatesGroup


class ArtistProfile(StatesGroup):

    nickname = State()
    style = State()
    description = State()
    price = State()
    deadline = State()