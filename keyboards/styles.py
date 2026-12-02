from aiogram.utils.keyboard import InlineKeyboardBuilder
from constants.styles import STYLES
from aiogram.types import InlineKeyboardButton

def styles_menu():

    builder = InlineKeyboardBuilder()

    for key, name in STYLES.items():

        builder.button(
            text=name,
            callback_data=f"filter_style:{key}"
        )

    builder.adjust(2)

    builder.button(
        text="❌ Отмена",
        callback_data="filter_style_cancel"
    )

    return builder.as_markup()

def artist_styles_menu(selected=None):

    selected = selected or []

    builder = InlineKeyboardBuilder()

    for key, name in STYLES.items():

        icon = "✅" if key in selected else "⬜"

        builder.button(
            text=f"{icon} {name}",
            callback_data=f"select_artist_style:{key}"
        )

    builder.adjust(2)

    builder.row(
        InlineKeyboardButton(
            text=f"✅ Подтвердить ({len(selected)})",
            callback_data="confirm_artist_styles"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data="cancel_profile"
        )
    )

    return builder.as_markup()