from aiogram import Router, F, Bot
from aiogram.types import CallbackQuery

from database.db import (
    get_deal,
    get_cancellation,
    request_cancellation,
    resolve_cancellation
)

from constants.cancellations import CANCEL_REASONS

from keyboards.cancellations import (
    cancel_reasons_menu,
    cancellation_confirm_menu,
    cancellation_menu
)

from handlers.applications import send_notification


router = Router()


def can_cancel(deal, user_id):

    return (
        deal is not None

        and deal["status"] in (
            "in_progress",
            "submitted"
        )

        and user_id in (
            deal["user_id"],
            deal["artist_id"]
        )
    )


def cancellation_text(request):

    return (
        f"⚠️ Запрос отмены сделки #{request['order_id']}\n\n"

        f"📝 Причина: {request['reason']}\n"

        f"📅 Создан: {request['created_at']} UTC\n\n"

        "🟠 Ожидается решение второго участника.\n\n"

        "⏰ Через 24 часа бот отправит напоминание.\n\n"

        "Если ответа не будет в течение 48 часов, "
        "сделка может быть автоматически отменена, "
        "если работа ещё не передавалась.\n\n"

        "Если работа уже передавалась, "
        "потребуется обращение в поддержку."
    )

@router.callback_query(
    F.data.startswith("request_cancel:")
)
async def open_cancellation(
    callback: CallbackQuery
):

    order_id = int(callback.data.split(":")[1])

    user_id = callback.from_user.id

    deal = await get_deal(order_id)

    if not can_cancel(deal, user_id):

        await callback.answer(
            "Отмена этой сделки недоступна.",
            show_alert=True
        )
        return

    request = await get_cancellation(order_id)

    await callback.answer()

    if request:

        await callback.message.answer(

            cancellation_text(request),

            reply_markup=cancellation_menu(
                request["id"],
                request["requester_id"] == user_id
            )
        )

        return

    await callback.message.answer(

        f"⚠️ Отмена сделки #{order_id}\n\n"

        "Почему вы хотите отменить сделку?",

        reply_markup=cancel_reasons_menu(order_id)
    )

@router.callback_query(
    F.data.startswith("cancel_reason:")
)
async def select_cancel_reason(
    callback: CallbackQuery
):

    _, order_id, reason_key = callback.data.split(":")

    order_id = int(order_id)

    deal = await get_deal(order_id)

    if not can_cancel(deal, callback.from_user.id):

        await callback.answer(
            "Сделка недоступна.",
            show_alert=True
        )
        return

    reason = CANCEL_REASONS.get(reason_key)

    if not reason:

        await callback.answer(
            "Неизвестная причина.",
            show_alert=True
        )
        return

    await callback.answer()

    await callback.message.edit_text(

        f"⚠️ Отмена сделки #{order_id}\n\n"

        f"📝 Причина: {reason}\n\n"

        "Второму участнику будет отправлен "
        "запрос отмены.\n\n"

        "Отмена сделки не означает "
        "автоматический возврат денег.\n\n"

        "⏳ При отсутствии ответа сделка может быть "
        "автоматически отменена через 48 часов, "
        "но только при соблюдении условий безопасности.\n\n"

        "Отправить запрос?",

        reply_markup=cancellation_confirm_menu(
            order_id,
            reason_key
        )
    )

@router.callback_query(
    F.data.startswith("cancel_send:")
)
async def send_cancellation(
    callback: CallbackQuery,
    bot: Bot
):

    _, order_id, reason_key = callback.data.split(":")

    order_id = int(order_id)

    user_id = callback.from_user.id

    reason = CANCEL_REASONS.get(reason_key)

    deal = await get_deal(order_id)

    if not reason or not can_cancel(deal, user_id):

        await callback.answer(
            "Действие недоступно.",
            show_alert=True
        )
        return

    request_id = await request_cancellation(
        order_id,
        user_id,
        reason
    )

    if request_id is None:

        await callback.answer(
            "Запрос уже существует или сделка недоступна.",
            show_alert=True
        )
        return

    other_user = (

        deal["artist_id"]

        if deal["user_id"] == user_id

        else deal["user_id"]
    )

    await callback.answer(
        "Запрос отправлен!"
    )

    await send_notification(

        bot,
        other_user,

        f"⚠️ Запрос отмены сделки #{order_id}\n\n"

        f"📦 Заказ: {deal['title']}\n\n"

        f"📝 Причина: {reason}\n\n"

        "Второй участник хочет отменить сделку.\n"
        "⏳ При отсутствии ответа сделка может быть "
        "автоматически отменена через 48 часов, "
        "но только при соблюдении условий безопасности.\n\n"
        "Вы согласны?",

        cancellation_menu(
            request_id,
            is_requester=False
        )
    )

    await callback.message.edit_text(

        "✅ Запрос отмены создан.\n\n"

        f"📦 Сделка #{order_id}\n"
        f"📝 Причина: {reason}\n\n"

        "Ожидается решение второго участника.",

        reply_markup=cancellation_menu(
            request_id,
            is_requester=True
        )
    )

@router.callback_query(
    F.data.startswith("cancel_decision:")
)
async def cancellation_decision(
    callback: CallbackQuery,
    bot: Bot
):

    _, request_id, action = callback.data.split(":")

    request_id = int(request_id)

    user_id = callback.from_user.id

    request = await resolve_cancellation(
        request_id,
        user_id,
        action
    )

    if not request:

        await callback.answer(
            "Запрос больше недоступен.",
            show_alert=True
        )
        return

    order_id = request["order_id"]

    other_user = (

        request["artist_id"]

        if user_id == request["customer_id"]

        else request["customer_id"]
    )

    if action == "accepted":

        text = (

            f"✅ Сделка #{order_id} отменена "
            "по взаимному согласию.\n\n"

            "Финансовые вопросы участники "
            "решают самостоятельно."
        )

    elif action == "rejected":

        text = (

            f"❌ Запрос отмены сделки "
            f"#{order_id} отклонён.\n\n"

            "Сделка остаётся активной."
        )

    else:

        text = (

            f"↩️ Запрос отмены сделки "
            f"#{order_id} отозван.\n\n"

            "Сделка остаётся активной."
        )

    await callback.answer()

    await send_notification(
        bot,
        other_user,
        text
    )

    await callback.message.edit_text(text)

@router.callback_query(
    F.data == "cancel_back"
)
async def cancel_back(
    callback: CallbackQuery
):

    await callback.answer()

    await callback.message.edit_text(
        "Запрос отмены не отправлен."
    )