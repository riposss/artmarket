from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)


portfolio_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="➕ Добавить работу",
                callback_data="add_artwork"
            )
        ],
        [
            InlineKeyboardButton(
                text="🖼 Мои работы",
                callback_data="my_artworks"
            )
        ]
    ]
)


cancel_upload_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_artwork"
            )
        ]
    ]
)


def artwork_menu(artwork_id):

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗑 Удалить работу",
                    callback_data=f"delete_artwork:{artwork_id}"
                )
            ]
        ]
    )