from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from constants.rules import RULES_VERSION


rules_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🔐 Политика конфиденциальности",
                callback_data="show_privacy"
            )
        ],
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