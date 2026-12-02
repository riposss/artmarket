from aiogram.utils.keyboard import InlineKeyboardBuilder
from aiogram.types import InlineKeyboardButton


REPORT_REASONS = {
    "fraud": "Мошенничество",
    "spam": "Спам",
    "stolen": "Украденная работа",
    "abuse": "Оскорбления",
    "content": "Запрещённый контент"
}


def report_menu():

    builder = InlineKeyboardBuilder()

    for key, reason in REPORT_REASONS.items():

        builder.row(
            InlineKeyboardButton(
                text=reason,
                callback_data=f"report_reason:{key}"
            )
        )

    builder.row(
        InlineKeyboardButton(
            text="📝 Другая причина",
            callback_data="report_custom"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text="❌ Отмена",
            callback_data="cancel_report"
        )
    )

    return builder.as_markup()