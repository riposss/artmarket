from aiogram import Router, F, Bot
from aiogram.filters import Command
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.db import delete_artwork
from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)
from database.db import (
    add_admin_log,
    get_admin_logs
)

from config import ADMIN_ID
from states.admin import AdminAction

from keyboards.admin import (
    admin_menu,
    admin_report_menu
)

from database.db import (
    get_platform_stats,
    get_reports,
    get_report,
    resolve_report,
    get_target_owner,
    ban_user,
    unban_user,
    user_exists,
    get_artist,
    get_order,
    get_portfolio
)

from handlers.applications import send_notification


router = Router()

router.message.filter(F.from_user.id == ADMIN_ID)
router.callback_query.filter(F.from_user.id == ADMIN_ID)

async def stats_text():

    stats = await get_platform_stats()

    return (
        "🛡 ArtMarket | Админ-панель\n\n"

        f"👥 Пользователей: {stats['users']}\n"
        f"🎨 Художников: {stats['artists']}\n"
        f"🖼 Рисунков: {stats['artworks']}\n"
        f"📦 Заказов: {stats['orders']}\n"
        f"✅ Выполнено: {stats['completed']}\n"
        f"❤️ Лайков: {stats['likes']}\n"
        f"🚨 Новых жалоб: {stats['reports']}\n"
        f"🚫 Заблокировано: {stats['banned']}"
    )


@router.message(Command("admin"))
async def open_admin(
    message: Message,
    state: FSMContext
):

    await state.clear()

    await message.answer(
        await stats_text(),
        reply_markup=admin_menu()
    )


@router.callback_query(F.data == "admin_stats")
async def show_stats(callback: CallbackQuery):

    await callback.answer()

    await callback.message.answer(
        await stats_text(),
        reply_markup=admin_menu()
    )

@router.callback_query(F.data == "admin_reports")
async def show_reports(callback: CallbackQuery):

    reports = await get_reports()

    if not reports:

        await callback.answer(
            "Новых жалоб нет.",
            show_alert=True
        )
        return

    await callback.answer()

    types = {
        "artist": "Художник",
        "artwork": "Рисунок",
        "order": "Заказ"
    }

    for report in reports:

        target_type = types.get(
            report["target_type"],
            report["target_type"]
        )

        owner = await get_target_owner(
            report["target_type"],
            report["target_id"]
        )

        await callback.message.answer(
            f"🚨 Жалоба #{report['id']}\n\n"
            f"Тип: {target_type}\n"
            f"ID объекта: {report['target_id']}\n"
            f"ID нарушителя: {owner}\n"
            f"ID заявителя: {report['reporter_id']}\n\n"
            f"Причина:\n{report['reason']}\n\n"
            f"📅 {report['created_at']}",

            reply_markup=admin_report_menu(
                report["id"]
            )
        )

@router.callback_query(
    F.data.startswith("admin_inspect:")
)
async def inspect_report(callback: CallbackQuery):

    report_id = int(callback.data.split(":")[1])

    report = await get_report(report_id)

    if not report:

        await callback.answer("Жалоба не найдена.")
        return

    target_type = report["target_type"]
    target_id = report["target_id"]

    owner = await get_target_owner(
        target_type,
        target_id
    )

    if owner is None:

        await callback.answer(
            "Объект уже удалён.",
            show_alert=True
        )
        return

    await callback.answer()

    if target_type == "artist":

        artist = await get_artist(target_id)

        if artist:

            await callback.message.answer(
                f"🎨 {artist['nickname']}\n\n"
                f"Стили: {artist['style']}\n"
                f"Описание: {artist['description']}\n"
                f"Telegram ID: {owner}"
            )

    elif target_type == "artwork":

        works = await get_portfolio(owner)

        for work in works:

            if work["id"] == target_id:

                await callback.message.answer_photo(
                    photo=work["file_id"],
                    caption=(
                        f"ID рисунка: {target_id}\n"
                        f"ID автора: {owner}\n\n"
                        f"{work['description'][:500]}"
                    )
                )

                return

    elif target_type == "order":

        order = await get_order(target_id)

        if order:

            await callback.message.answer(
                f"📦 Заказ #{target_id}\n\n"
                f"{order['title']}\n\n"
                f"{order['description']}\n\n"
                f"Бюджет: {order['budget']} ₽"
            )

            if order["reference_id"]:

                await callback.message.answer_photo(
                    order["reference_id"]
                )

@router.callback_query(
    F.data.startswith("admin_report_ban:")
)
async def ban_report_user(
    callback: CallbackQuery,
    bot: Bot
):

    report_id = int(callback.data.split(":")[1])

    report = await get_report(report_id)

    if not report or report["status"] != "pending":

        await callback.answer(
            "Жалоба уже обработана.",
            show_alert=True
        )
        return

    owner = await get_target_owner(
        report["target_type"],
        report["target_id"]
    )

    if owner is None or owner == ADMIN_ID:

        await callback.answer(
            "Блокировка невозможна.",
            show_alert=True
        )
        return

    reason = f"Нарушение правил ArtMarket. Жалоба #{report_id}"

    await ban_user(owner, reason)
    await add_admin_log(
        callback.from_user.id,
        "ban",
        owner,
        reason
    )

    await resolve_report(
        report_id,
        "resolved"
    )

    await add_admin_log(
        callback.from_user.id,
        "report_resolved",
        report_id,
        "Нарушитель заблокирован"
    )

    await callback.answer(
        "Пользователь заблокирован."
    )

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        f"🚫 Пользователь {owner} заблокирован."
    )

    await send_notification(
        bot,
        owner,
        f"🚫 Ваш аккаунт заблокирован.\n\n{reason}"
    )

@router.callback_query(
    F.data.startswith("admin_resolve:")
)
@router.callback_query(
    F.data.startswith("admin_reject:")
)
async def finish_report(callback: CallbackQuery):

    action, report_id = callback.data.split(":")

    report_id = int(report_id)

    status = (
        "resolved"
        if action == "admin_resolve"
        else "rejected"
    )

    success = await resolve_report(
        report_id,
        status
    )

    if not success:

        await callback.answer(
            "Жалоба уже обработана."
        )
        return

    await add_admin_log(
        callback.from_user.id,
        f"report_{status}",
        report_id
    )

    await callback.answer("Готово!")

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "✅ Жалоба обработана."
        if status == "resolved"
        else "❌ Жалоба отклонена."
    )

@router.callback_query(F.data == "admin_ban")
async def start_ban(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.clear()
    await state.set_state(AdminAction.ban_id)

    await callback.answer()

    await callback.message.answer(
        "🚫 Введите Telegram ID пользователя:"
    )


@router.message(AdminAction.ban_id, F.text)
async def input_ban_id(
    message: Message,
    state: FSMContext
):

    try:

        user_id = int(message.text)

        if not 0 < user_id < 2**63:
            raise ValueError

    except ValueError:

        await message.answer("Введите корректный ID.")
        return

    if user_id == ADMIN_ID:

        await message.answer(
            "Нельзя заблокировать администратора."
        )
        return

    if not await user_exists(user_id):

        await message.answer(
            "Пользователь не зарегистрирован."
        )
        return

    await state.update_data(user_id=user_id)

    await state.set_state(AdminAction.ban_reason)

    await message.answer(
        "Введите причину блокировки:"
    )


@router.message(AdminAction.ban_reason, F.text)
async def input_ban_reason(
    message: Message,
    state: FSMContext,
    bot: Bot
):

    reason = message.text.strip()

    if not 3 <= len(reason) <= 500:

        await message.answer(
            "Введите причину от 3 до 500 символов."
        )
        return

    data = await state.get_data()

    user_id = data["user_id"]

    await ban_user(user_id, reason)
    await add_admin_log(
        message.from_user.id,
        "ban",
        user_id,
        reason
    )

    await state.clear()

    await message.answer(
        f"🚫 Пользователь {user_id} заблокирован.",
        reply_markup=admin_menu()
    )

    await send_notification(
        bot,
        user_id,
        f"🚫 Ваш аккаунт заблокирован.\n\nПричина: {reason}"
    )

@router.callback_query(F.data == "admin_unban")
async def start_unban(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.clear()

    await state.set_state(AdminAction.unban_id)

    await callback.answer()

    await callback.message.answer(
        "🔓 Введите Telegram ID пользователя:"
    )


@router.message(AdminAction.unban_id, F.text)
async def input_unban_id(
    message: Message,
    state: FSMContext,
    bot: Bot
):

    try:

        user_id = int(message.text)

        if not 0 < user_id < 2**63:
            raise ValueError

    except ValueError:

        await message.answer("Введите корректный ID.")
        return

    success = await unban_user(user_id)

    await state.clear()

    if not success:

        await message.answer(
            "Пользователь не был заблокирован."
        )
        return
    
    await add_admin_log(
        message.from_user.id,
        "unban",
        user_id
    )

    await message.answer(
        f"🔓 Пользователь {user_id} разблокирован.",
        reply_markup=admin_menu()
    )

    await send_notification(
        bot,
        user_id,
        "✅ Ваш доступ к ArtMarket восстановлен."
    )


@router.message(AdminAction.ban_id)
@router.message(AdminAction.ban_reason)
@router.message(AdminAction.unban_id)
async def invalid_admin_input(message: Message):

    await message.answer(
        "Пожалуйста, отправьте текст."
    )

@router.callback_query(
    F.data.startswith("admin_delete_artwork:")
)
async def confirm_delete_artwork(
    callback: CallbackQuery
):

    report_id = int(callback.data.split(":")[1])

    report = await get_report(report_id)

    if (
        not report
        or report["target_type"] != "artwork"
        or report["status"] != "pending"
    ):

        await callback.answer(
            "Эта жалоба недоступна "
            "или не относится к рисунку.",
            show_alert=True
        )
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="🗑 Да, удалить",
                    callback_data=f"admin_confirm_delete:{report_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="❌ Отмена",
                    callback_data="admin_cancel_delete"
                )
            ]
        ]
    )


    await callback.answer()

    await callback.message.answer(
        "⚠️ Вы действительно хотите удалить рисунок?\n\n"
        "Это действие нельзя отменить.",
        reply_markup=keyboard
    )

@router.callback_query(
    F.data.startswith("admin_confirm_delete:")
)
async def admin_delete_artwork(
    callback: CallbackQuery,
    bot: Bot
):

    report_id = int(callback.data.split(":")[1])

    report = await get_report(report_id)

    if (
        not report
        or report["target_type"] != "artwork"
        or report["status"] != "pending"
    ):

        await callback.answer(
            "Удаление недоступно.",
            show_alert=True
        )
        return

    artwork_id = report["target_id"]

    owner = await get_target_owner(
        "artwork",
        artwork_id
    )

    if owner is None:

        await callback.answer(
            "Рисунок уже удалён.",
            show_alert=True
        )
        return

    deleted = await delete_artwork(
        artwork_id,
        owner
    )

    if not deleted:

        await callback.answer(
            "Не удалось удалить рисунок.",
            show_alert=True
        )
        return

    await resolve_report(
        report_id,
        "resolved"
    )

    await add_admin_log(
        callback.from_user.id,
        "delete_artwork",
        artwork_id,
        f"Жалоба #{report_id}"
    )

    await add_admin_log(
        callback.from_user.id,
        "report_resolved",
        report_id,
        "Рисунок удалён"
    )

    await callback.answer("Рисунок удалён.")

    await callback.message.edit_text(
        f"✅ Рисунок #{artwork_id} удалён."
    )

    await send_notification(
        bot,
        owner,
        "🚨 Одна из ваших работ была удалена "
        "администрацией за нарушение правил ArtMarket."
    )


@router.callback_query(
    F.data == "admin_cancel_delete"
)
async def cancel_delete_artwork(
    callback: CallbackQuery
):

    await callback.answer()

    await callback.message.edit_text(
        "❌ Удаление отменено."
    )

@router.callback_query(F.data == "admin_logs")
async def show_admin_logs(callback: CallbackQuery):

    logs = await get_admin_logs()

    if not logs:

        await callback.answer(
            "Журнал пока пуст.",
            show_alert=True
        )
        return

    actions = {
        "ban": "🚫 Блокировка",
        "unban": "🔓 Разблокировка",
        "delete_artwork": "🗑 Удаление рисунка",
        "report_resolved": "✅ Жалоба обработана",
        "report_rejected": "❌ Жалоба отклонена"
    }

    await callback.answer()

    await callback.message.answer(
        "📋 Последние действия администрации"
    )

    for log in logs:

        action = actions.get(
            log["action"],
            log["action"]
        )

        await callback.message.answer(
            f"{action}\n\n"
            f"ID записи: {log['id']}\n"
            f"Администратор: {log['admin_id']}\n"
            f"ID объекта: {log['target_id']}\n"
            f"Причина: {log['details'] or 'Не указана'}\n"
            f"📅 {log['created_at']} UTC"
        )