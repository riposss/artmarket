from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)


rating_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="1 ⭐",
                callback_data="review_rating:1"
            ),
            InlineKeyboardButton(
                text="2 ⭐",
                callback_data="review_rating:2"
            ),
            InlineKeyboardButton(
                text="3 ⭐",
                callback_data="review_rating:3"
            ),
            InlineKeyboardButton(
                text="4 ⭐",
                callback_data="review_rating:4"
            ),
            InlineKeyboardButton(
                text="5 ⭐",
                callback_data="review_rating:5"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_review"
            )
        ]
    ]
)


review_comment_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="⏩ Оставить только оценку",
                callback_data="skip_review_comment"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_review"
            )
        ]
    ]
)