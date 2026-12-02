from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)


def favorite_menu(artist_id, username):

    buttons = [
        [
            InlineKeyboardButton(
                text="🖼 Портфолио",
                callback_data=f"view_portfolio:{artist_id}"
            )
        ],
        [
            InlineKeyboardButton(
                text="💔 Удалить из избранного",
                callback_data=f"favorite_remove:{artist_id}"
            )
        ]
    ]

    buttons.append([
        InlineKeyboardButton(
            text="⭐ Отзывы",
            callback_data=f"artist_reviews:{artist_id}"
        )
    ])

    if username:
        buttons.append([
            InlineKeyboardButton(
                text="💬 Связаться с художником",
                url=f"https://t.me/{username}"
            )
        ])

    return InlineKeyboardMarkup(
        inline_keyboard=buttons
    )