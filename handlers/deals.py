from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.db import (
    get_deals,
    get_deal,
    get_review,
    submit_deal,
    complete_deal,
    return_deal
)

from database.db import (
    start_deal,
    cancel_unstarted_deal
)

from aiogram.types import (
    InlineKeyboardMarkup,
    InlineKeyboardButton
)

from keyboards.deals import deal_menu
from handlers.applications import send_notification


router = Router()

DEAL_STATUSES = {
    "assigned": "🤝 Исполнитель выбран",
    "in_progress": "🟡 Работа начата",
    "submitted": "🔵 Ожидает подтверждения",
    "completed": "✅ Выполнен",
    "cancelled": "❌ Сделка отменена"
}

def deal_text(deal):

    status = DEAL_STATUSES.get(
        deal["status"],
        "Неизвестный статус"
    )

    return (
        f"📦 Заказ #{deal['id']}\n\n"
        f"🎨 {deal['title']}\n\n"
        f"👤 Исполнитель: {deal['nickname']}\n"
        f"💰 Согласованная цена: {deal['agreed_price']} ₽\n"
        f"⏳ Срок: {deal['agreed_deadline']}\n\n"
        f"{status}"
    )


@router.message(F.text == "🤝 Мои сделки")
async def show_deals(
    message: Message,
    state: FSMContext
):

    await state.clear()

    user_id = message.from_user.id

    deals = await get_deals(user_id)

    if not deals:

        await message.answer(
            "У вас пока нет сделок."
        )
        return

    await message.answer(
        f"🤝 Ваши сделки: {len(deals)}"
    )

    for deal in deals:

        review = await get_review(deal["id"])

        if deal["user_id"] == user_id:

            role = "👤 Вы заказчик"
            username = deal["artist_username"]

        else:

            role = "🎨 Вы исполнитель"
            username = deal["customer_username"]

        contact = (
            f"\n💬 Контакт: @{username}"
            if username else
            "\n💬 Username не указан"
        )

        await message.answer(
            deal_text(deal)
            + "\n\n" + role
            + contact,

            reply_markup=deal_menu(
                deal,
                user_id,
                reviewed=review is not None
            )
        )
@router.callback_query(
    F.data.startswith("submit_deal:")
)
async def submit_work(
    callback: CallbackQuery,
    bot: Bot
):

    order_id = int(callback.data.split(":")[1])

    success = await submit_deal(
        order_id,
        callback.from_user.id
    )

    if not success:

        await callback.answer(
            "Действие недоступно.",
            show_alert=True
        )
        return

    deal = await get_deal(order_id)

    await callback.answer(
        "Работа отправлена на подтверждение!"
    )

    await callback.message.edit_text(
        deal_text(deal)
    )

    await send_notification(
        bot,
        deal["user_id"],

        "🎨 Художник отметил работу выполненной!\n\n"
        + deal_text(deal),

        deal_menu(deal, deal["user_id"])
    )

@router.callback_query(
    F.data.startswith("complete_deal:")
)
async def confirm_work(
    callback: CallbackQuery,
    bot: Bot
):

    order_id = int(callback.data.split(":")[1])

    success = await complete_deal(
        order_id,
        callback.from_user.id
    )

    if not success:

        await callback.answer(
            "Невозможно подтвердить заказ.",
            show_alert=True
        )
        return

    deal = await get_deal(order_id)

    await callback.answer(
        "Заказ успешно завершён!"
    )

    await callback.message.edit_text(
        deal_text(deal),

        reply_markup=deal_menu(
            deal,
            callback.from_user.id
        )
    )

    await send_notification(
        bot,
        deal["artist_id"],

        "🎉 Поздравляем!\n\n"
        "Заказчик подтвердил выполнение работы.\n\n"
        + deal_text(deal)
    )

@router.callback_query(
    F.data.startswith("return_deal:")
)
async def return_work(
    callback: CallbackQuery,
    bot: Bot
):

    order_id = int(callback.data.split(":")[1])

    success = await return_deal(
        order_id,
        callback.from_user.id
    )

    if not success:

        await callback.answer(
            "Действие недоступно.",
            show_alert=True
        )
        return

    deal = await get_deal(order_id)

    await callback.answer(
        "Заказ отправлен на доработку."
    )

    await callback.message.edit_text(
        deal_text(deal)
    )

    await send_notification(
        bot,
        deal["artist_id"],

        "🔄 Заказчик запросил доработку.\n\n"
        + deal_text(deal),

        deal_menu(deal, deal["artist_id"])
    )

@router.callback_query(
    F.data.startswith("start_deal:")
)
async def begin_work(
    callback: CallbackQuery,
    bot: Bot
):

    order_id = int(callback.data.split(":")[1])

    success = await start_deal(
        order_id,
        callback.from_user.id
    )

    if not success:

        await callback.answer(
            "Невозможно начать работу.",
            show_alert=True
        )
        return

    deal = await get_deal(order_id)

    await callback.answer(
        "Работа начата!"
    )

    await callback.message.edit_text(
        deal_text(deal),

        reply_markup=deal_menu(
            deal,
            callback.from_user.id
        )
    )

    await send_notification(
        bot,
        deal["user_id"],

        "🎨 Художник приступил к выполнению "
        "вашего заказа!\n\n"
        + deal_text(deal),

        deal_menu(
            deal,
            deal["user_id"]
        )
    )

@router.callback_query(
    F.data.startswith("cancel_unstarted:")
)
async def ask_cancel_unstarted(
    callback: CallbackQuery
):

    order_id = int(callback.data.split(":")[1])

    deal = await get_deal(order_id)

    if (
        not deal
        or deal["status"] != "assigned"
        or callback.from_user.id not in (
            deal["user_id"],
            deal["artist_id"]
        )
    ):

        await callback.answer(
            "Отмена недоступна.",
            show_alert=True
        )
        return

    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text="✅ Да, отменить сделку",
                    callback_data=f"confirm_unstarted:{order_id}"
                )
            ],
            [
                InlineKeyboardButton(
                    text="⬅️ Назад",
                    callback_data="abort_unstarted"
                )
            ]
        ]
    )

    await callback.answer()

    await callback.message.answer(
        f"⚠️ Отмена сделки #{order_id}\n\n"
        "Работа ещё не начата, поэтому "
        "согласие второго участника не требуется.\n\n"
        "Отмена не означает автоматический "
        "возврат денег.\n\n"
        "Вы уверены?",
        reply_markup=keyboard
    )

@router.callback_query(
    F.data.startswith("confirm_unstarted:")
)
async def confirm_cancel_unstarted(
    callback: CallbackQuery,
    bot: Bot
):

    order_id = int(callback.data.split(":")[1])

    user_id = callback.from_user.id

    success = await cancel_unstarted_deal(
        order_id,
        user_id
    )

    if not success:

        await callback.answer(
            "Сделка уже начата или недоступна.",
            show_alert=True
        )
        return

    deal = await get_deal(order_id)

    other_user = (
        deal["artist_id"]
        if user_id == deal["user_id"]
        else deal["user_id"]
    )

    await callback.answer(
        "Сделка отменена."
    )

    await callback.message.edit_text(
        "✅ Сделка успешно отменена.\n\n"
        + deal_text(deal)
    )

    await send_notification(
        bot,
        other_user,

        f"❌ Сделка #{order_id} отменена "
        "вторым участником до начала работы.\n\n"
        f"📢 Заказ: {deal['title']}"
    )

@router.callback_query(
    F.data == "abort_unstarted"
)
async def abort_unstarted(
    callback: CallbackQuery
):

    await callback.answer()

    await callback.message.edit_text(
        "✅ Сделка не отменена."
    )