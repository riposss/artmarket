from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from aiogram.utils.keyboard import InlineKeyboardBuilder
from constants.styles import STYLES


cancel_order_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_order"
            )
        ]
    ]
)


reference_menu = InlineKeyboardMarkup(
    inline_keyboard=[
        [
            InlineKeyboardButton(
                text="⏩ Пропустить",
                callback_data="skip_reference"
            )
        ],
        [
            InlineKeyboardButton(
                text="❌ Отмена",
                callback_data="cancel_order"
            )
        ]
    ]
)


def order_styles_menu(selected=None):

    selected = selected or []

    builder = InlineKeyboardBuilder()

    for key, name in STYLES.items():

        icon = "✅" if key in selected else "⬜"

        builder.button(
            text=f"{icon} {name}",
            callback_data=f"order_style:{key}"
        )

    builder.adjust(2)

    builder.row(
        InlineKeyboardButton(
            text=f"✅ Подтвердить ({len(selected)})",
            callback_data="confirm_order_styles"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data="cancel_order"
        )
    )

    return builder.as_markup()


def order_menu(index, total, order):

    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="🤝 Откликнуться",
            callback_data=f"apply_order:{order['id']}"
        )
    )

    if order["reference_id"]:

        builder.row(
            InlineKeyboardButton(
                text="🖼 Посмотреть референс",
                callback_data=f"order_ref:{order['id']}"
            )
        )

    if order["username"]:

        builder.row(
            InlineKeyboardButton(
                text="💬 Связаться с заказчиком",
                url=f"https://t.me/{order['username']}"
            )
        )

    navigation = []

    if index > 0:

        navigation.append(
            InlineKeyboardButton(
                text="⬅️ Назад",
                callback_data=f"order_page:{index - 1}"
            )
        )

    navigation.append(
        InlineKeyboardButton(
            text=f"{index + 1}/{total}",
            callback_data="order_noop"
        )
    )

    if index < total - 1:

        navigation.append(
            InlineKeyboardButton(
                text="Далее ➡️",
                callback_data=f"order_page:{index + 1}"
            )
        )

    builder.row(*navigation)

    builder.row(
        InlineKeyboardButton(
            text="🚨 Пожаловаться",
            callback_data=f"report:order:{order['id']}"
        )
    )

    return builder.as_markup()


def my_order_menu(order_id, status="open"):

    buttons = [
        [
            InlineKeyboardButton(
                text="📨 Посмотреть отклики",
                callback_data=f"view_applications:{order_id}"
            )
        ]
    ]

    if status == "open":

        buttons.append([
            InlineKeyboardButton(
                text="🔒 Закрыть заказ",
                callback_data=f"close_order:{order_id}"
            )
        ])

    if status in ("open", "closed"):

        buttons.append([
            InlineKeyboardButton(
                text="🗑 Удалить заказ",
                callback_data=f"delete_order:{order_id}"
            )
        ])

    if status in ("completed", "cancelled"):

        buttons.append([
            InlineKeyboardButton(
                text="📁 Скрыть из списка",
                callback_data=f"delete_order:{order_id}"
            )
        ])

    return InlineKeyboardMarkup(
        inline_keyboard=buttons
    )

def delete_order_menu(order_id):

    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Подтвердить",
                    callback_data=(
                        f"confirm_delete_order:{order_id}"
                    )
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Отмена",
                    callback_data="abort_delete_order"
                )
            ]
        ]
    )