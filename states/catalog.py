from aiogram.fsm.state import State, StatesGroup


class SearchArtist(StatesGroup):

    nickname = State()
    price = State()