from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

from database.db import get_ban
from config import ADMIN_ID


class AccessMiddleware(BaseMiddleware):

    async def __call__(
        self,
        handler,
        event,
        data
    ):

        user = getattr(event, "from_user", None)

        if user is None:

            return await handler(event, data)

        if user.id == ADMIN_ID:

            return await handler(event, data)

        # НАЧАЛО НОВОГО КОДА

        if isinstance(event, Message):

            command = (event.text or "").split()

            if command and command[0].split("@")[0] in (
                "/support",
                "/privacy",
                "/rules"
            ):

                return await handler(event, data)

        # КОНЕЦ НОВОГО КОДА

        ban = await get_ban(user.id)

        if ban:

            text = (
                "🚫 Ваш аккаунт заблокирован.\n\n"
                f"Причина: {ban['reason']}"
            )

            if isinstance(event, Message):

                await event.answer(text)

            elif isinstance(event, CallbackQuery):

                await event.answer(
                    text[:200],
                    show_alert=True
                )

            return

        return await handler(event, data)