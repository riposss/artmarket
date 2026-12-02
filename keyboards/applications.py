from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)


cancel_application_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_application"
            )
        ]
    ]
)


def application_menu(application_id, artist_id, status):

    buttons = [
        [
            InlineKeyboardButton(
                text="🖼 Портфолио художника",
                callback_data=f"application_portfolio:{application_id}"
            )
        ]
    ]

    if status == "pending":

        buttons.append([
            InlineKeyboardButton(
                text="✅ Принять",
                callback_data=f"accept_application:{application_id}"
            ),
            InlineKeyboardButton(
                text="❌ Отклонить",
                callback_data=f"reject_application:{application_id}"
            )
        ])

    return InlineKeyboardMarkup(
        inline_keyboard=buttons
    )