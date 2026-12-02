from aiogram import BaseMiddleware
from aiogram.types import Message, CallbackQuery

from constants.rules import RULES_VERSION, RULES_TEXT
from keyboards.rules import rules_menu

from database.db import has_accepted_rules
from config import ADMIN_ID


class RulesMiddleware(BaseMiddleware):

    async def __call__(self, handler, event, data):

        user = getattr(event, "from_user", None)

        if user is None or user.id == ADMIN_ID:

            return await handler(event, data)

        if isinstance(event, Message):

            if event.text in (
                "/rules",
                "📜 Правила"
            ):
                return await handler(event, data)

        if isinstance(event, CallbackQuery):

            callback_data = event.data or ""

            if (
                callback_data.startswith("accept_rules:")
                or callback_data == "decline_rules"
            ):

                return await handler(event, data)

        accepted = await has_accepted_rules(
            user.id,
            RULES_VERSION
        )

        if not accepted:

            if isinstance(event, Message):

                await event.answer(
                    RULES_TEXT,
                    reply_markup=rules_menu
                )

            elif isinstance(event, CallbackQuery):

                await event.answer(
                    "Сначала примите правила.",
                    show_alert=True
                )

                await event.message.answer(
                    RULES_TEXT,
                    reply_markup=rules_menu
                )

            return

        return await handler(event, data)