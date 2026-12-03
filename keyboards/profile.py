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
        ],
        [
            InlineKeyboardButton(
                text="🗑 Удалить профиль",
                callback_data="delete_artist_profile"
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

def delete_profile_menu(token):

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗑 Да, удалить профиль",
                    callback_data=f"confirm_delete_profile:{token}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Отмена",
                    callback_data=f"abort_delete_profile:{token}"
                )
            ]
        ]
    )