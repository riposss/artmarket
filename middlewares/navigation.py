from aiogram import BaseMiddleware
from aiogram.types import Message

from keyboards.main_menu import main_menu


class NavigationMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler,
        event,
        data
    ):

        if isinstance(event, Message):

            state = data.get("state")

            menu_buttons = {
                button.text
                for row in main_menu.keyboard
                for button in row
            }

            if state is not None and event.text in menu_buttons:

                await state.clear()

                data["raw_state"] = None

        return await handler(event, data)