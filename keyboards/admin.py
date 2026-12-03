from aiogram.types import InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def admin_menu():

    builder = InlineKeyboardBuilder()

    builder.button(
        text="📊 Статистика",
        callback_data="admin_stats"
    )

    builder.button(
        text="🚨 Жалобы",
        callback_data="admin_reports"
    )

    builder.button(
        text="🚫 Заблокировать",
        callback_data="admin_ban"
    )

    builder.button(
        text="🔓 Разблокировать",
        callback_data="admin_unban"
    )

    builder.button(
        text="📋 Журнал действий",
        callback_data="admin_logs"
    )

    builder.adjust(2)

    return builder.as_markup()


def admin_report_menu(report_id):

    builder = InlineKeyboardBuilder()

    builder.row(
        InlineKeyboardButton(
            text="🔎 Посмотреть объект",
            callback_data=f"admin_inspect:{report_id}"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text="🚫 Заблокировать нарушителя",
            callback_data=f"admin_report_ban:{report_id}"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text="✅ Обработано",
            callback_data=f"admin_resolve:{report_id}"
        ),

        InlineKeyboardButton(
            text="❌ Отклонить",
            callback_data=f"admin_reject:{report_id}"
        )
    )

    builder.row(
        InlineKeyboardButton(
            text="🗑 Удалить рисунок",
            callback_data=f"admin_delete_artwork:{report_id}"
        )
    )

    return builder.as_markup()