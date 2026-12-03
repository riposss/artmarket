import logging

from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from aiogram.exceptions import TelegramAPIError
from database.db import get_ban

from states.applications import CreateApplication

from keyboards.applications import (
    cancel_application_menu,
    application_menu
)

from database.db import (
    get_artist,
    get_order,
    get_portfolio,
    add_application,
    get_application,
    get_order_applications,
    get_my_applications,
    accept_application,
    reject_application
)


router = Router()


APPLICATION_STATUSES = {
    "pending": "🟡 Ожидает решения",
    "accepted": "🟢 Принят",
    "rejected": "🔴 Отклонён"
}


def application_text(application):

    status = APPLICATION_STATUSES.get(
        application["status"],
        "Неизвестный статус"
    )

    return (
        f"📨 Отклик #{application['id']}\n\n"
        f"📢 Заказ: {application['order_title']}\n\n"
        f"🎨 Художник: {application['nickname']}\n"
        f"🖌 Стили: {application['style']}\n\n"
        f"💰 Цена: {application['price']} ₽\n"
        f"⏳ Срок: {application['deadline']}\n\n"
        f"💬 Сообщение:\n{application['message']}\n\n"
        f"{status}"
    )


async def send_notification(bot, user_id, text, keyboard=None):

    try:

        await bot.send_message(
            chat_id=user_id,
            text=text,
            reply_markup=keyboard
        )

    except TelegramAPIError as error:

        logging.warning(
            "Не удалось отправить уведомление: %s",
            error
        )

@router.callback_query(
    F.data.startswith("apply_order:")
)
async def apply_order(
    callback: CallbackQuery,
    state: FSMContext
):

    order_id = int(callback.data.split(":")[1])

    user_id = callback.from_user.id

    artist = await get_artist(user_id)

    if not artist:

        await callback.answer(
            "Сначала создайте профиль художника.",
            show_alert=True
        )
        return

    order = await get_order(order_id)

    if not order or order["status"] != "open":

        await callback.answer(
            "Заказ больше недоступен.",
            show_alert=True
        )
        return

    if await get_ban(order["user_id"]):

        await callback.answer(
            "Заказ недоступен.",
            show_alert=True
        )
        return

    if order["user_id"] == user_id:

        await callback.answer(
            "Нельзя откликаться на собственный заказ.",
            show_alert=True
        )
        return

    await state.clear()

    await state.update_data(order_id=order_id)

    await state.set_state(CreateApplication.price)

    await callback.answer()

    await callback.message.answer(
        "🤝 Отклик на заказ\n\n"
        f"📢 {order['title']}\n"
        f"💰 Бюджет заказчика: {order['budget']} ₽\n\n"
        "Укажите стоимость, за которую "
        "готовы выполнить работу:",
        reply_markup=cancel_application_menu
    )

@router.message(CreateApplication.price, F.text)
async def application_price(
    message: Message,
    state: FSMContext
):

    try:

        price = int(message.text)

        if not 1 <= price <= 10000000:
            raise ValueError

    except ValueError:

        await message.answer(
            "❌ Введите целое число "
            "от 1 до 10 000 000."
        )
        return

    await state.update_data(price=price)

    await state.set_state(CreateApplication.deadline)

    await message.answer(
        "⏳ За сколько дней вы сможете выполнить заказ?\n\n"
        "Например: 3–5 дней.",
        reply_markup=cancel_application_menu
    )


@router.message(CreateApplication.deadline, F.text)
async def application_deadline(
    message: Message,
    state: FSMContext
):

    deadline = message.text.strip()

    if not 1 <= len(deadline) <= 100:

        await message.answer(
            "Укажите срок до 100 символов."
        )
        return

    await state.update_data(deadline=deadline)

    await state.set_state(CreateApplication.message)

    await message.answer(
        "💬 Напишите сообщение заказчику.\n\n"
        "Расскажите, почему именно вам "
        "стоит поручить этот заказ.",
        reply_markup=cancel_application_menu
    )

@router.message(CreateApplication.message, F.text)
async def application_message(
    message: Message,
    state: FSMContext,
    bot: Bot
):

    text = message.text.strip()

    if not 1 <= len(text) <= 1000:

        await message.answer(
            "Сообщение должно содержать "
            "до 1000 символов."
        )
        return

    data = await state.get_data()

    application_id = await add_application(
        order_id=data["order_id"],
        artist_id=message.from_user.id,
        price=data["price"],
        deadline=data["deadline"],
        message=text
    )

    await state.clear()

    if application_id is None:

        await message.answer(
            "❌ Не удалось отправить отклик.\n\n"
            "Возможно, вы уже откликались "
            "или заказ был закрыт."
        )
        return

    application = await get_application(application_id)

    await message.answer(
        "✅ Ваш отклик успешно отправлен!\n\n"
        "Ожидайте решения заказчика."
    )

    await send_notification(
        bot,
        application["customer_id"],
        "🔔 Новый отклик на ваш заказ!\n\n"
        + application_text(application),

        application_menu(
            application_id,
            application["artist_id"],
            application["status"]
        )
    )

@router.callback_query(
    F.data.startswith("view_applications:")
)
async def view_applications(callback: CallbackQuery):

    order_id = int(callback.data.split(":")[1])

    applications = await get_order_applications(
        order_id,
        callback.from_user.id
    )

    if not applications:

        await callback.answer(
            "Доступных откликов пока нет.",
            show_alert=True
        )
        return

    await callback.answer()

    await callback.message.answer(
        f"📨 Количество откликов: {len(applications)}"
    )

    for application in applications:

        await callback.message.answer(
            application_text(application),

            reply_markup=application_menu(
                application["id"],
                application["artist_id"],
                application["status"]
            )
        )

@router.callback_query(
    F.data.startswith("application_portfolio:")
)
async def application_portfolio(callback: CallbackQuery):

    application_id = int(callback.data.split(":")[1])

    application = await get_application(application_id)

    if (
        not application
        or application["customer_id"] != callback.from_user.id
    ):

        await callback.answer(
            "Отклик недоступен.",
            show_alert=True
        )
        return

    artist_id = application["artist_id"]

    ban = await get_ban(artist_id)

    artist = await get_artist(artist_id)

    if ban or artist is None:

        await callback.answer(
            "Профиль художника недоступен.",
            show_alert=True
        )
        return

    works = await get_portfolio(artist_id)

    if not works:

        await callback.answer(
            "Портфолио пока пустое.",
            show_alert=True
        )
        return

    await callback.answer()

    for work in works:

        await callback.message.answer_photo(
            photo=work["file_id"],
            caption=work["description"]
        )

@router.callback_query(
    F.data.startswith("accept_application:")
)
async def accept_artist(
    callback: CallbackQuery,
    bot: Bot
):

    application_id = int(callback.data.split(":")[1])

    accepted = await accept_application(
        application_id,
        callback.from_user.id
    )

    if not accepted:

        await callback.answer(
            "Этот отклик больше недоступен.",
            show_alert=True
        )
        return

    application = await get_application(application_id)

    await callback.answer(
        "Исполнитель выбран!"
    )

    await callback.message.edit_text(
        application_text(application),

        reply_markup=application_menu(
            application_id,
            application["artist_id"],
            application["status"]
        )
    )

    await callback.message.answer(
        "✅ Вы успешно выбрали художника!\n\n"
        "Обсудите с ним детали заказа и условия оплаты.\n\n"
        "Художник сможет начать работу "
        "через раздел «🤝 Мои сделки»."
    )
    
    order = await get_order(application["order_id"])

    contact = ""

    if order["username"]:
        contact = f"\n\n💬 Заказчик: @{order['username']}"

    await send_notification(
        bot,
        application["artist_id"],

        "🎉 Ваш отклик принят!\n\n"
        f"📢 Заказ: {application['order_title']}\n"
        f"💰 Цена: {application['price']} ₽\n"
        f"⏳ Срок: {application['deadline']}"
        + contact
        + "\n\n"
        "Обсудите детали с заказчиком.\n"
        "Когда будете готовы приступить, "
        "откройте «🤝 Мои сделки» "
        "и нажмите «Начать работу»."
    )

@router.callback_query(
    F.data.startswith("reject_application:")
)
async def reject_artist(
    callback: CallbackQuery,
    bot: Bot
):

    application_id = int(callback.data.split(":")[1])

    rejected = await reject_application(
        application_id,
        callback.from_user.id
    )

    if not rejected:

        await callback.answer(
            "Отклик больше недоступен.",
            show_alert=True
        )
        return

    application = await get_application(application_id)

    await callback.answer("Отклик отклонён.")

    await callback.message.edit_text(
        application_text(application),

        reply_markup=application_menu(
            application_id,
            application["artist_id"],
            application["status"]
        )
    )

    await send_notification(
        bot,
        application["artist_id"],

        "📢 Заказчик отклонил ваше предложение.\n\n"
        f"Заказ: {application['order_title']}\n\n"
        "Вы можете откликнуться на другие заказы."
    )

@router.message(F.text == "📨 Мои отклики")
async def my_applications(
    message: Message,
    state: FSMContext
):

    await state.clear()

    applications = await get_my_applications(
        message.from_user.id
    )

    if not applications:

        await message.answer(
            "📨 Вы пока не отправляли отклики."
        )
        return

    await message.answer(
        f"📨 Ваши отклики: {len(applications)}"
    )

    for application in applications:

        status = APPLICATION_STATUSES.get(
            application["status"],
            "Неизвестно"
        )

        await message.answer(
            f"📢 Заказ #{application['order_id']}\n\n"
            f"🎨 {application['title']}\n"
            f"💰 Ваша цена: {application['price']} ₽\n"
            f"⏳ Срок: {application['deadline']}\n\n"
            f"{status}"
        )

@router.callback_query(
    F.data == "cancel_application"
)
async def cancel_application(
    callback: CallbackQuery,
    state: FSMContext
):

    current_state = await state.get_state()

    if current_state not in CreateApplication.__all_states_names__:

        await callback.answer(
            "Создание отклика уже завершено."
        )
        return

    await state.clear()

    await callback.answer()

    await callback.message.edit_text(
        "❌ Создание отклика отменено."
    )


@router.message(CreateApplication.price)
@router.message(CreateApplication.deadline)
@router.message(CreateApplication.message)
async def invalid_application_input(message: Message):

    await message.answer(
        "Пожалуйста, отправьте текст."
    )