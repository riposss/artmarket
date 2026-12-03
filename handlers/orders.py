from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from database.db import get_ban
from aiogram import Bot

from database.db import delete_user_order
from keyboards.orders import delete_order_menu
from handlers.applications import send_notification

from states.orders import CreateOrder
from constants.styles import STYLES

from keyboards.orders import (
    cancel_order_menu,
    order_styles_menu,
    reference_menu,
    order_menu,
    my_order_menu
)

from database.db import (
    add_user,
    add_order,
    get_orders_page,
    get_order,
    get_my_orders,
    close_order
)


router = Router()


@router.message(F.text == "📢 Создать заказ")
async def create_order(
    message: Message,
    state: FSMContext
):

    await state.clear()

    await add_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.full_name
    )

    await state.set_state(CreateOrder.title)

    await message.answer(
        "📢 Создание нового заказа\n\n"
        "Введите название заказа:",
        reply_markup=cancel_order_menu
    )


@router.message(CreateOrder.title, F.text)
async def order_title(
    message: Message,
    state: FSMContext
):

    title = message.text.strip()

    if not 3 <= len(title) <= 100:

        await message.answer(
            "Название должно содержать "
            "от 3 до 100 символов."
        )
        return

    await state.update_data(title=title)

    await state.set_state(CreateOrder.description)

    await message.answer(
        "📝 Подробно опишите ваш заказ:",
        reply_markup=cancel_order_menu
    )


@router.message(CreateOrder.description, F.text)
async def order_description(
    message: Message,
    state: FSMContext
):

    description = message.text.strip()

    if not 5 <= len(description) <= 1500:

        await message.answer(
            "Описание должно содержать "
            "от 5 до 1500 символов."
        )
        return

    await state.update_data(
        description=description,
        selected_styles=[]
    )

    await state.set_state(CreateOrder.style)

    await message.answer(
        "🎨 Выберите подходящие стили:",
        reply_markup=order_styles_menu()
    )

@router.callback_query(
    CreateOrder.style,
    F.data.startswith("order_style:")
)
async def toggle_order_style(
    callback: CallbackQuery,
    state: FSMContext
):

    key = callback.data.split(":")[1]

    if key not in STYLES:
        await callback.answer("Стиль не найден.")
        return

    data = await state.get_data()

    selected = data.get("selected_styles", [])

    if key in selected:

        selected.remove(key)

    else:

        selected.append(key)

    await state.update_data(
        selected_styles=selected
    )

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=order_styles_menu(selected)
    )


@router.callback_query(
    CreateOrder.style,
    F.data == "confirm_order_styles"
)
async def confirm_order_styles(
    callback: CallbackQuery,
    state: FSMContext
):

    data = await state.get_data()

    selected = data.get("selected_styles", [])

    if not selected:

        await callback.answer(
            "Выберите хотя бы один стиль!",
            show_alert=True
        )
        return

    styles = ", ".join(
        STYLES[key] for key in selected
    )

    await state.update_data(style=styles)

    await state.set_state(CreateOrder.budget)

    await callback.answer()

    await callback.message.edit_text(
        f"✅ Выбранные стили: {styles}"
    )

    await callback.message.answer(
        "💰 Укажите бюджет заказа в рублях.\n\n"
        "Например: 1500",
        reply_markup=cancel_order_menu
    )

@router.message(CreateOrder.budget, F.text)
async def order_budget(
    message: Message,
    state: FSMContext
):

    try:

        budget = int(message.text)

        if not 1 <= budget <= 10000000:
            raise ValueError

    except ValueError:

        await message.answer(
            "❌ Введите целое число "
            "от 1 до 10 000 000."
        )
        return

    await state.update_data(budget=budget)

    await state.set_state(CreateOrder.deadline)

    await message.answer(
        "⏳ Укажите желаемый срок выполнения.\n\n"
        "Например: 7 дней",
        reply_markup=cancel_order_menu
    )


@router.message(CreateOrder.deadline, F.text)
async def order_deadline(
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

    await state.set_state(CreateOrder.reference)

    await message.answer(
        "🖼 Отправьте фотографию-референс.\n\n"
        "Если референса нет, нажмите «Пропустить».",
        reply_markup=reference_menu
    )

async def publish_order(
    message: Message,
    state: FSMContext,
    user_id: int,
    reference_id=None
):

    data = await state.get_data()

    order_id = await add_order(
        user_id=user_id,
        title=data["title"],
        description=data["description"],
        style=data["style"],
        budget=data["budget"],
        deadline=data["deadline"],
        reference_id=reference_id
    )

    await state.clear()
    
    if order_id is None:

        await message.answer(
            "❌ Достигнут лимит открытых заказов.\n\n"
            "Вы можете иметь не более 5 "
            "одновременно открытых заказов."
        )

        return

    await message.answer(
        "✅ Заказ успешно опубликован!\n\n"
        f"📢 Номер заказа: #{order_id}\n"
        f"🎨 Название: {data['title']}\n"
        f"🖌 Стили: {data['style']}\n"
        f"💰 Бюджет: {data['budget']} ₽\n"
        f"⏳ Срок: {data['deadline']}\n\n"
        "Теперь художники могут найти ваш заказ."
    )


@router.message(CreateOrder.reference, F.photo)
async def order_reference(
    message: Message,
    state: FSMContext
):

    reference_id = message.photo[-1].file_id

    await publish_order(
        message,
        state,
        message.from_user.id,
        reference_id
    )


@router.callback_query(
    CreateOrder.reference,
    F.data == "skip_reference"
)
async def skip_reference(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await publish_order(
        callback.message,
        state,
        callback.from_user.id
    )

def order_text(order):

    statuses = {
        "open": "🟢 Заказ открыт",
        "assigned": "🤝 Исполнитель выбран",
        "in_progress": "🟡 Работа начата",
        "submitted": "🔵 Ожидает подтверждения",
        "completed": "✅ Выполнен",
        "closed": "🔴 Заказ закрыт",
        "cancelled": "❌ Сделка отменена",
        "deleted": "🗑 Заказ удалён",
    }

    status = statuses.get(
        order["status"],
        "Неизвестный статус"
    )

    return (
        f"📢 Заказ #{order['id']}\n\n"
        f"🎨 {order['title']}\n\n"
        f"🖌 Стили: {order['style']}\n\n"
        f"📝 Описание:\n{order['description']}\n\n"
        f"💰 Бюджет: {order['budget']} ₽\n"
        f"⏳ Срок: {order['deadline']}\n\n"
        f"{status}"
    )


@router.message(F.text == "📋 Найти заказ")
async def show_orders(
    message: Message,
    state: FSMContext
):

    await state.clear()

    order, total = await get_orders_page(0)

    if order is None:

        await message.answer(
            "📋 Пока нет открытых заказов."
        )
        return

    await message.answer(
        f"📋 Доступно заказов: {total}"
    )

    await message.answer(
        order_text(order),
        reply_markup=order_menu(
            0, total, order
        )
    )

@router.callback_query(
    F.data.startswith("order_page:")
)
async def change_order(callback: CallbackQuery):

    index = int(callback.data.split(":")[1])

    order, total = await get_orders_page(index)

    if order is None:

        await callback.answer(
            "Заказ недоступен. "
            "Откройте каталог заново.",
            show_alert=True
        )
        return

    await callback.answer()

    await callback.message.edit_text(

        order_text(order),

        reply_markup=order_menu(
            index,
            total,
            order
        )
    )

@router.callback_query(F.data == "order_noop")
async def order_page_number(callback: CallbackQuery):

    await callback.answer()

@router.callback_query(
    F.data.startswith("order_ref:")
)
async def show_reference(callback: CallbackQuery):

    order_id = int(callback.data.split(":")[1])

    order = await get_order(order_id)

    if not order or not order["reference_id"]:

        await callback.answer(
            "Референс не найден.",
            show_alert=True
        )
        return

    if await get_ban(order["user_id"]):

        await callback.answer(
            "Заказ недоступен.",
            show_alert=True
        )
        return

    if order["status"] != "open":

        if order["user_id"] != callback.from_user.id:

            await callback.answer(
                "Заказ закрыт.",
                show_alert=True
            )
            return

    await callback.answer()

    await callback.message.answer_photo(
        photo=order["reference_id"],
        caption=f"🖼 Референс заказа #{order_id}"
    )

@router.message(F.text == "📦 Мои заказы")
async def my_orders(
    message: Message,
    state: FSMContext
):

    await state.clear()

    orders = await get_my_orders(
        message.from_user.id
    )

    if not orders:

        await message.answer(
            "У вас пока нет заказов."
        )
        return

    await message.answer(
        f"📦 Ваши заказы: {len(orders)}"
    )

    for order in orders:

        keyboard = my_order_menu(
            order["id"],
            order["status"]
        )
        
        await message.answer(
            order_text(order),
            reply_markup=keyboard
        )


@router.callback_query(
    F.data.startswith("close_order:")
)
async def finish_order(callback: CallbackQuery):

    order_id = int(callback.data.split(":")[1])

    closed = await close_order(
        order_id,
        callback.from_user.id
    )

    if not closed:

        await callback.answer(
            "Не удалось закрыть заказ.",
            show_alert=True
        )
        return

    order = await get_order(order_id)

    await callback.answer("Заказ закрыт!")

    await callback.message.edit_text(
        order_text(order),

        reply_markup=my_order_menu(
            order_id,
            order["status"]
        )
    )

@router.callback_query(F.data == "cancel_order")
async def cancel_order(
    callback: CallbackQuery,
    state: FSMContext
):

    current_state = await state.get_state()

    if current_state not in CreateOrder.__all_states_names__:

        await callback.answer(
            "Создание заказа уже завершено."
        )
        return

    await state.clear()

    await callback.answer()

    await callback.message.edit_text(
        "❌ Создание заказа отменено."
    )


@router.message(CreateOrder.style)
async def invalid_order_style(message: Message):

    await message.answer(
        "Выберите стили с помощью кнопок."
    )


@router.message(CreateOrder.reference)
async def invalid_reference(message: Message):

    await message.answer(
        "Отправьте фотографию "
        "или нажмите «Пропустить»."
    )


@router.message(CreateOrder.title)
@router.message(CreateOrder.description)
@router.message(CreateOrder.budget)
@router.message(CreateOrder.deadline)
async def invalid_order_input(message: Message):

    await message.answer(
        "Пожалуйста, отправьте текст."
    )

@router.callback_query(
    F.data.startswith("delete_order:")
)
async def ask_delete_order(
    callback: CallbackQuery
):

    order_id = int(
        callback.data.split(":")[1]
    )

    order = await get_order(order_id)

    if (
        not order
        or order["user_id"] != callback.from_user.id
        or order["hidden_by_owner"]
    ):

        await callback.answer(
            "Заказ недоступен.",
            show_alert=True
        )
        return

    if order["status"] not in (
        "open",
        "closed",
        "completed",
        "cancelled"
    ):

        await callback.answer(
            "Сначала завершите или отмените сделку.",
            show_alert=True
        )
        return

    await callback.answer()

    if order["status"] in ("completed", "cancelled"):

        text = (
            f"📁 Скрыть заказ #{order_id}?\n\n"
            "История сделки сохранится."
        )

    else:

        text = (
            f"⚠️ Удаление заказа #{order_id}\n\n"

            f"🎨 {order['title']}\n\n"

            "Заказ исчезнет из каталога, "
            "а ожидающие отклики будут закрыты.\n\n"

            "Вы уверены?"
        )

    await callback.message.answer(
        text,
        reply_markup=delete_order_menu(order_id)
    )

@router.callback_query(
    F.data.startswith("confirm_delete_order:")
)
async def confirm_delete_order(
    callback: CallbackQuery,
    bot: Bot
):

    order_id = int(
        callback.data.split(":")[1]
    )

    result = await delete_user_order(
        order_id,
        callback.from_user.id
    )

    if result is None:

        await callback.answer(
            "Удаление заказа недоступно.",
            show_alert=True
        )
        return

    await callback.answer()

    if result["status"] in (
        "completed",
        "cancelled"
    ):

        text = (
            f"✅ Заказ #{order_id} скрыт.\n\n"
            "История сделки сохранена."
        )

    else:

        text = (
            f"✅ Заказ #{order_id} успешно удалён."
        )

    await callback.message.edit_text(text)

    for artist_id in result["artists"]:

        await send_notification(
            bot,
            artist_id,

            f"📢 Заказ #{order_id}, на который "
            "вы откликнулись, был удалён "
            "заказчиком.\n\n"

            "Ваш отклик закрыт."
        )

@router.callback_query(
    F.data == "abort_delete_order"
)
async def abort_delete_order(
    callback: CallbackQuery
):

    await callback.answer()

    await callback.message.edit_text(
        "✅ Заказ не удалён."
    )