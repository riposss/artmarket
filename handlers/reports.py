from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from states.reports import CreateReport

from keyboards.reports import (
    report_menu,
    REPORT_REASONS
)

from database.db import (
    add_report,
    get_target_owner
)

from handlers.applications import send_notification
from config import ADMIN_ID


router = Router()


@router.callback_query(
    F.data.startswith("report:")
)
async def start_report(
    callback: CallbackQuery,
    state: FSMContext
):

    _, target_type, target_id = callback.data.split(":")

    target_id = int(target_id)

    owner = await get_target_owner(
        target_type,
        target_id
    )

    if owner is None:

        await callback.answer(
            "Объект не найден.",
            show_alert=True
        )
        return

    if owner == callback.from_user.id:

        await callback.answer(
            "Нельзя жаловаться на себя.",
            show_alert=True
        )
        return

    await state.clear()

    await state.update_data(
        target_type=target_type,
        target_id=target_id
    )

    await state.set_state(CreateReport.reason)

    await callback.answer()

    await callback.message.answer(
        "🚨 Укажите причину жалобы:",
        reply_markup=report_menu()
    )


async def save_report(
    message,
    state,
    reporter_id,
    reason,
    bot
):

    data = await state.get_data()

    owner = await get_target_owner(
        data["target_type"],
        data["target_id"]
    )

    if owner is None or owner == reporter_id:

        await state.clear()
        await message.answer("Объект недоступен.")
        return

    report_id = await add_report(
        reporter_id,
        data["target_type"],
        data["target_id"],
        reason
    )

    await state.clear()

    if report_id is None:

        await message.answer(
            "Вы уже отправляли жалобу "
            "на этот объект."
        )
        return

    await message.answer(
        "✅ Жалоба отправлена администрации.\n\n"
        "Спасибо, что помогаете делать "
        "ArtMarket безопаснее."
    )

    await send_notification(
        bot,
        ADMIN_ID,

        f"🚨 Новая жалоба #{report_id}\n\n"
        f"Тип: {data['target_type']}\n"
        f"ID объекта: {data['target_id']}\n"
        f"Причина: {reason}\n\n"
        "Для рассмотрения откройте /admin"
    )


@router.callback_query(
    CreateReport.reason,
    F.data.startswith("report_reason:")
)
async def select_reason(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot
):

    key = callback.data.split(":")[1]

    reason = REPORT_REASONS.get(key)

    if not reason:

        await callback.answer(
            "Причина не найдена."
        )
        return

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await save_report(
        callback.message,
        state,
        callback.from_user.id,
        reason,
        bot
    )


@router.callback_query(
    CreateReport.reason,
    F.data == "report_custom"
)
async def custom_reason(
    callback: CallbackQuery
):

    await callback.answer()

    await callback.message.answer(
        "📝 Опишите причину жалобы:"
    )


@router.message(CreateReport.reason, F.text)
async def report_text(
    message: Message,
    state: FSMContext,
    bot: Bot
):

    reason = message.text.strip()

    if not 3 <= len(reason) <= 500:

        await message.answer(
            "Причина должна содержать "
            "от 3 до 500 символов."
        )
        return

    await save_report(
        message,
        state,
        message.from_user.id,
        reason,
        bot
    )


@router.callback_query(
    CreateReport.reason,
    F.data == "cancel_report"
)
async def cancel_report(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.clear()
    await callback.answer()

    await callback.message.edit_text(
        "❌ Жалоба отменена."
    )


@router.message(CreateReport.reason)
async def invalid_report(message: Message):

    await message.answer(
        "Пожалуйста, укажите причину жалобы."
    )