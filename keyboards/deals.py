from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton
from config import SUPPORT_USERNAME

def deal_menu(deal, user_id, reviewed=False):

    builder = InlineKeyboardBuilder()

    order_id = deal["id"]
    status = deal["status"]

    is_customer = deal["user_id"] == user_id
    is_artist = deal["artist_id"] == user_id

    # До начала работы
    if status == "assigned":

        if is_artist:

            builder.row(
                InlineKeyboardButton(
                    text="▶️ Начать работу",
                    callback_data=f"start_deal:{order_id}"
                )
            )

        if is_customer or is_artist:

            builder.row(
                InlineKeyboardButton(
                    text="❌ Отменить сделку",
                    callback_data=f"cancel_unstarted:{order_id}"
                )
            )

    # Работа начата
    if status == "in_progress" and is_artist:

        builder.row(
            InlineKeyboardButton(
                text="🎨 Работа выполнена",
                callback_data=f"submit_deal:{order_id}"
            )
        )

    # Работа ожидает подтверждения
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

    # Работа завершена
    if status == "completed" and is_customer and not reviewed:

        builder.row(
            InlineKeyboardButton(
                text="⭐ Оставить отзыв",
                callback_data=f"write_review:{order_id}"
            )
        )

    if status in ("in_progress", "submitted"):

        if is_customer or is_artist:

            builder.row(
                InlineKeyboardButton(
                    text="⚠️ Отмена / управление запросом",
                    callback_data=f"request_cancel:{order_id}"
                )
            )

    if (
        SUPPORT_USERNAME
        and (is_customer or is_artist)
    ):

        builder.row(
            InlineKeyboardButton(
                text="🛡 Помощь со сделкой",
                url=f"https://t.me/{SUPPORT_USERNAME}"
            )
        )

    if not builder.export():
        return None

    return builder.as_markup()