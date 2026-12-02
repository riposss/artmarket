from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)


create_profile_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="🎨 Создать профиль художника",
                callback_data="create_artist"
            )
        ]
    ]
)


artist_profile_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="✏️ Редактировать профиль",
                callback_data="create_artist"
            )
        ],
        [
            InlineKeyboardButton(
                text="🖼 Моё портфолио",
                callback_data="portfolio"
            )
        ],
                [
            InlineKeyboardButton(
                text="🔄 Изменить статус занятости",
                callback_data="toggle_availability"
            )
        ]
    ]
)

cancel_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_profile"
            )
        ]
    ]
)