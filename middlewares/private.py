from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

class PrivateChatMiddleware(BaseMiddleware):
    async def __call__(self, handler, event, data):

        if isinstance(event, Message):
            if event.chat.type != "private":
                return

        elif isinstance(event, CallbackQuery):
            if event.message and event.message.chat.type != "private":
                return

        return await handler(event, data)