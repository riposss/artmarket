from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext
from constants.styles import STYLES
from keyboards.styles import artist_styles_menu
from database.db import get_artist_stats
from database.db import toggle_availability
from database.db import delete_artist_profile
from keyboards.profile import delete_profile_menu
from secrets import token_hex

from states.profile import ArtistProfile

from keyboards.profile import (
    create_profile_menu,
    artist_profile_menu,
    cancel_menu
)

from database.db import add_user, add_artist, get_artist


router = Router()


# Открытие профиля
@router.message(F.text == "👤 Мой профиль")
async def show_profile(message: Message, state: FSMContext):

    await state.clear()

    artist = await get_artist(message.from_user.id)

    if artist is None:

        await message.answer(
            "👤 Мой профиль\n\n"
            "У вас пока нет профиля художника.\n"
            "Создайте его, чтобы получать заказы!",
            reply_markup=create_profile_menu
        )

    else:

        stats = await get_artist_stats(
            message.from_user.id
        )

        rating = (
            f"{stats['rating']}/5"
            if stats["rating"] is not None
            else "Пока нет оценок"
        )

        status = (
            "🟢 Принимает заказы"
            if artist["available"]
            else "🔴 Не принимает заказы"
        )

        await message.answer(
            f"🎨 {artist['nickname']}\n\n"
            f"⭐ Рейтинг: {rating}\n"
            f"📊 Отзывов: {stats['reviews_count']}\n"
            f"🏆 Выполнено заказов: {stats['completed']}\n\n"
            f"🖌 Стиль: {artist['style']}\n\n"
            f"📝 Описание:\n{artist['description']}\n\n"
            f"💰 Цена: от {artist['price']} ₽\n"
            f"⏳ Срок: {artist['deadline']}\n\n"
            f"{status}",
            reply_markup=artist_profile_menu
        )


# Начало заполнения анкеты
@router.callback_query(F.data == "create_artist")
async def create_profile(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()

    await add_user(
        callback.from_user.id,
        callback.from_user.username,
        callback.from_user.full_name
    )

    await state.clear()
    await state.set_state(ArtistProfile.nickname)

    await callback.message.answer(
        "🎨 Введите ваш псевдоним:",
        reply_markup=cancel_menu
    )


# Получение псевдонима
@router.message(ArtistProfile.nickname, F.text)
async def get_nickname(
    message: Message,
    state: FSMContext
):

    nickname = message.text.strip()

    if not 2 <= len(nickname) <= 30:
        await message.answer(
            "Псевдоним должен содержать от 2 до 30 символов."
        )
        return

    await state.update_data(
        nickname=nickname,
        selected_styles=[]
    )

    await state.set_state(ArtistProfile.style)

    await message.answer(
        "🎨 Выберите ваши стили рисования:\n\n"
        "Можно выбрать несколько вариантов.",
        reply_markup=artist_styles_menu()
    )




# Получение описания
@router.message(ArtistProfile.description, F.text)
async def get_description(
    message: Message,
    state: FSMContext
):

    description = message.text.strip()

    if not 1 <= len(description) <= 1000:
        await message.answer(
            "Описание должно содержать до 1000 символов."
        )
        return

    await state.update_data(description=description)
    await state.set_state(ArtistProfile.price)

    await message.answer(
        "💰 Укажите минимальную стоимость работы в рублях.\n\n"
        "Введите только число, например: 500",
        reply_markup=cancel_menu
    )


# Получение цены
@router.message(ArtistProfile.price, F.text)
async def get_price(
    message: Message,
    state: FSMContext
):

    try:
        price = int(message.text)

        if not 1 <= price <= 10000000:
            raise ValueError

    except ValueError:
        await message.answer(
            "❌ Введите целое число от 1 до 10 000 000."
        )
        return

    await state.update_data(price=price)
    await state.set_state(ArtistProfile.deadline)

    await message.answer(
        "⏳ Укажите примерный срок выполнения работы.\n\n"
        "Например: 3–7 дней.",
        reply_markup=cancel_menu
    )


# Получение срока и сохранение анкеты
@router.message(ArtistProfile.deadline, F.text)
async def get_deadline(
    message: Message,
    state: FSMContext
):

    deadline = message.text.strip()

    if not 1 <= len(deadline) <= 100:
        await message.answer("Укажите срок до 100 символов.")
        return

    await state.update_data(deadline=deadline)

    data = await state.get_data()

    await add_artist(
        user_id=message.from_user.id,
        nickname=data["nickname"],
        style=data["style"],
        description=data["description"],
        price=data["price"],
        deadline=data["deadline"]
    )

    await state.clear()

    await message.answer(
        "✅ Профиль художника успешно сохранён!\n\n"
        "Посмотреть его можно в разделе «Мой профиль»."
    )


# Отмена заполнения анкеты
@router.callback_query(F.data == "cancel_profile")
async def cancel_profile(
    callback: CallbackQuery,
    state: FSMContext
):

    current_state = await state.get_state()

    if current_state not in ArtistProfile.__all_states_names__:

        await callback.answer(
            "Эта анкета уже неактивна.",
            show_alert=True
        )
        return

    await state.clear()
    await callback.answer()

    await callback.message.edit_text(
        "❌ Заполнение анкеты отменено."
    )


# Если вместо текста отправили фото или другой файл
@router.message(ArtistProfile.nickname)
@router.message(ArtistProfile.description)
@router.message(ArtistProfile.price)
@router.message(ArtistProfile.deadline)
async def invalid_input(message: Message):

    await message.answer("Пожалуйста, отправьте текст.")
    
@router.message(ArtistProfile.style)
async def invalid_style_input(message: Message):

    await message.answer(
        "🎨 Пожалуйста, выберите стили "
        "с помощью кнопок выше."
    )


@router.callback_query(
    ArtistProfile.style,
    F.data.startswith("select_artist_style:")
)
async def toggle_artist_style(
    callback: CallbackQuery,
    state: FSMContext
):

    style_key = callback.data.split(":")[1]

    if style_key not in STYLES:
        await callback.answer("Стиль не найден.")
        return

    data = await state.get_data()

    selected = data.get("selected_styles", [])

    if style_key in selected:

        selected.remove(style_key)

    else:

        selected.append(style_key)

    await state.update_data(
        selected_styles=selected
    )

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=artist_styles_menu(selected)
    )

@router.callback_query(
    ArtistProfile.style,
    F.data == "confirm_artist_styles"
)
async def confirm_styles(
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

    style_names = [
        STYLES[key] for key in selected
    ]

    style_text = ", ".join(style_names)

    await state.update_data(
        style=style_text
    )

    await state.set_state(
        ArtistProfile.description
    )

    await callback.answer()

    await callback.message.edit_text(
        f"✅ Выбранные стили: {style_text}"
    )

    await callback.message.answer(
        "📝 Расскажите немного о себе и своих работах:",
        reply_markup=cancel_menu
    )

@router.callback_query(
    F.data == "toggle_availability"
)
async def change_availability(
    callback: CallbackQuery
):

    available = await toggle_availability(
        callback.from_user.id
    )

    if available is None:

        await callback.answer(
            "Сначала создайте профиль художника.",
            show_alert=True
        )
        return

    await callback.answer()

    if available:

        text = (
            "🟢 Вы принимаете заказы.\n\n"
            "Ваша анкета доступна в каталоге."
        )

    else:

        text = (
            "🔴 Вы не принимаете заказы.\n\n"
            "Ваша анкета временно скрыта из каталога."
        )

    await callback.message.answer(text)

@router.callback_query(
    F.data == "delete_artist_profile"
)
async def ask_delete_profile(
    callback: CallbackQuery,
    state: FSMContext
):

    artist = await get_artist(
        callback.from_user.id
    )

    if artist is None:

        await callback.answer(
            "У вас нет профиля художника.",
            show_alert=True
        )
        return

    token = token_hex(8)

    await state.update_data(
        delete_profile_token=token
    )

    await callback.answer()

    await callback.message.answer(

        "⚠️ Удаление профиля художника\n\n"

        "Ваша анкета исчезнет из каталога.\n"
        "Портфолио и лайки будут удалены.\n"
        "Ожидающие отклики будут закрыты.\n\n"

        "История сделок, рейтинг и отзывы "
        "сохранятся.\n\n"

        "При наличии активных сделок "
        "удаление невозможно.\n\n"

        "Вы уверены?",

        reply_markup=delete_profile_menu(token)
    )

@router.callback_query(
    F.data.startswith("confirm_delete_profile:")
)
async def confirm_delete_profile(
    callback: CallbackQuery,
    state: FSMContext
):

    token = callback.data.split(":")[1]

    data = await state.get_data()

    if data.get("delete_profile_token") != token:

        await callback.answer(
            "Подтверждение устарело. "
            "Запросите удаление заново.",
            show_alert=True
        )
        return

    await state.update_data(
        delete_profile_token=None
    )

    result = await delete_artist_profile(
        callback.from_user.id
    )

    if result == "active_deals":

        await callback.answer(
            "Сначала завершите или отмените "
            "активные сделки.",
            show_alert=True
        )
        return

    if result == "not_found":

        await callback.answer(
            "Профиль уже удалён.",
            show_alert=True
        )
        return

    current_state = await state.get_state()

    if current_state in ArtistProfile.__all_states_names__:

        await state.clear()

    await callback.answer(
        "Профиль удалён."
    )

    await callback.message.edit_text(

        "✅ Профиль художника успешно удалён.\n\n"

        "Вы можете продолжать пользоваться "
        "ArtMarket как заказчик или создать "
        "новую анкету художника.",

        reply_markup=create_profile_menu
    )

@router.callback_query(
    F.data.startswith("abort_delete_profile:")
)
async def abort_delete_profile(
    callback: CallbackQuery,
    state: FSMContext
):

    token = callback.data.split(":")[1]

    data = await state.get_data()

    if data.get("delete_profile_token") != token:

        await callback.answer(
            "Запрос уже неактуален.",
            show_alert=True
        )
        return

    await state.update_data(
        delete_profile_token=None
    )

    await callback.answer()

    await callback.message.edit_text(
        "✅ Удаление профиля отменено."
    )