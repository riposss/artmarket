from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from constants.rules import RULES_VERSION


rules_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✅ Принимаю правила",
                callback_data=f"accept_rules:{RULES_VERSION}"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ Не принимаю",
                callback_data="decline_rules"
            )
        ]
    ]
)