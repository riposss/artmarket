from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton


def deal_menu(deal, user_id, reviewed=False):

    builder = InlineKeyboardBuilder()

    order_id = deal["id"]
    status = deal["status"]

    is_customer = deal["user_id"] == user_id
    is_artist = deal["artist_id"] == user_id

    if status == "in_progress" and is_artist:

        builder.row(
            InlineKeyboardButton(
                text="🎨 Работа выполнена",
                callback_data=f"submit_deal:{order_id}"
            )
        )

    if status == "submitted" and is_customer:

        builder.row(
            InlineKeyboardButton(
                text="✅ Подтвердить выполнение",
                callback_data=f"complete_deal:{order_id}"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text="🔄 Отправить на доработку",
                callback_data=f"return_deal:{order_id}"
            )
        )

    if status == "completed" and is_customer and not reviewed:

        builder.row(
            InlineKeyboardButton(
                text="⭐ Оставить отзыв",
                callback_data=f"write_review:{order_id}"
            )
        )

    if not builder.export():
        return None

    return builder.as_markup()