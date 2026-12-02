from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton

from constants.cancellations import CANCEL_REASONS


def cancel_reasons_menu(order_id):

    builder = InlineKeyboardBuilder()

    for key, reason in CANCEL_REASONS.items():

        builder.row(
            InlineKeyboardButton(
                text=reason,
                callback_data=f"cancel_reason:{order_id}:{key}"
            )
        )

    builder.row(
        InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data="cancel_back"
        )
    )

    return builder.as_markup()


def cancellation_confirm_menu(order_id, reason_key):

    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="✅ Отправить запрос",
            callback_data=f"cancel_send:{order_id}:{reason_key}"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text="⬅️ Назад",
            callback_data=f"request_cancel:{order_id}"
        )
    )

    return builder.as_markup()


def cancellation_menu(request_id, is_requester):

    builder = InlineKeyboardBuilder()

    if is_requester:

        builder.row(
            InlineKeyboardButton(
                text="↩️ Отозвать запрос",
                callback_data=f"cancel_decision:{request_id}:withdrawn"
            )
        )

    else:

        builder.row(
            InlineKeyboardButton(
                text="✅ Согласиться на отмену",
                callback_data=f"cancel_decision:{request_id}:accepted"
            )
        )

        builder.row(
            InlineKeyboardButton(
                text="❌ Возразить",
                callback_data=f"cancel_decision:{request_id}:rejected"
            )
        )

    return builder.as_markup()