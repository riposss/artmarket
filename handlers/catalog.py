from collections import OrderedDict
from secrets import token_hex
from time import monotonic

from database.db import search_artists_page
from keyboards.catalog import search_page_menu
from keyboards.styles import styles_menu
from constants.styles import STYLES
from states.catalog import SearchArtist
from database.db import get_artist_stats
from database.db import get_ban

from keyboards.catalog import (
    search_menu,
    search_result_menu
)
from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.db import (
    get_artists_page,
    get_portfolio,
    get_artist,
    count_artists,
    get_ban
)
from keyboards.catalog import catalog_menu


router = Router()

SEARCH_CACHE = OrderedDict()

SEARCH_TTL = 3600

MAX_SEARCH_SESSIONS = 1000


def save_search(user_id, filters):

    search_id = token_hex(8)

    SEARCH_CACHE[search_id] = {
        "user_id": user_id,
        "filters": filters,
        "created_at": monotonic()
    }

    while len(SEARCH_CACHE) > MAX_SEARCH_SESSIONS:

        SEARCH_CACHE.popitem(last=False)

    return search_id


def get_search(search_id, user_id):

    search = SEARCH_CACHE.get(search_id)

    if search is None:
        return None

    if monotonic() - search["created_at"] >= SEARCH_TTL:

        SEARCH_CACHE.pop(search_id, None)

        return None

    if search["user_id"] != user_id:
        return None

    return search["filters"]


# Формирование текста анкеты
async def artist_text(artist):

    stats = await get_artist_stats(
        artist["user_id"]
    )

    rating = (
        f"{stats['rating']}/5"
        if stats["rating"] is not None
        else "Пока нет оценок"
    )

    return (
        f"🎨 {artist['nickname']}\n\n"
        f"⭐ Рейтинг: {rating}\n"
        f"📊 Отзывов: {stats['reviews_count']}\n"
        f"🏆 Выполнено заказов: {stats['completed']}\n\n"
        f"🖌 Стили: {artist['style']}\n\n"
        f"📝 О художнике:\n"
        f"{artist['description']}\n\n"
        f"💰 Цена: от {artist['price']} ₽\n"
        f"⏳ Срок: {artist['deadline']}\n\n"
        "🟢 Принимает заказы"
    )


# Открытие каталога
@router.message(F.text == "🔎 Найти художника")
async def open_catalog(
    message: Message,
    state: FSMContext
):

    await state.clear()

    await message.answer(
        "🔎 Выберите способ поиска художника:",
        reply_markup=search_menu
    )

    artist, total = await get_artists_page(0)

    if artist is None:

        await message.answer(
            "🎨 Пока нет доступных художников."
        )
        return

    await message.answer(
        "🎨 Каталог художников\n\n"
        f"Доступно анкет: {total}"
    )

    await message.answer(
        await artist_text(artist),

        reply_markup=catalog_menu(
            0,
            total,
            artist["user_id"],
            artist["username"]
        )
    )

# Переключение между художниками
@router.callback_query(F.data.startswith("artist:"))
async def change_artist(callback: CallbackQuery):

    index = int(callback.data.split(":")[1])

    artist, total = await get_artists_page(index)

    if artist is None:

        await callback.answer(
            "Анкета недоступна. "
            "Откройте каталог заново.",
            show_alert=True
        )
        return

    await callback.answer()

    await callback.message.edit_text(

        await artist_text(artist),

        reply_markup=catalog_menu(
            index,
            total,
            artist["user_id"],
            artist["username"]
        )
    )

# Просмотр чужого портфолио
@router.callback_query(
    F.data.startswith("view_portfolio:")
)
async def view_portfolio(callback: CallbackQuery):

    artist_id = int(callback.data.split(":")[1])

    if await get_ban(artist_id):

        await callback.answer(
            "Художник недоступен.",
            show_alert=True
        )
        return

    artist = await get_artist(artist_id)

    if not artist or not artist["available"]:
        await callback.answer(
            "Художник недоступен.",
            show_alert=True
        )
        return

    works = await get_portfolio(artist_id)

    if not works:

        await callback.answer(
            "Художник пока не добавил работы.",
            show_alert=True
        )
        return

    await callback.answer()

    await callback.message.answer(
        f"🖼 Портфолио: {artist['nickname']}\n"
        f"Количество работ: {len(works)}"
    )

    for work in works:

        await callback.message.answer_photo(
            photo=work["file_id"],
            caption=work["description"]
        )


# Нажатие на номер страницы
@router.callback_query(F.data == "catalog_page")
async def page_number(callback: CallbackQuery):

    await callback.answer()


# Информация о платформе
@router.message(F.text == "ℹ️ О платформе")
async def about_platform(message: Message):

    total = await count_artists()

    await message.answer(
        "🎨 ArtMarket\n\n"
        "Платформа для художников и заказчиков.\n\n"
        f"👥 Зарегистрировано художников: {total}\n\n"
        "Найдите своего художника или начните "
        "зарабатывать на творчестве!\n\n"
        "Версия: 0.1 Beta"
    )

# Поиск по псевдониму
@router.callback_query(F.data == "search_nickname")
async def search_by_nickname(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()
    await state.clear()

    await state.set_state(SearchArtist.nickname)

    await callback.message.answer(
        "👤 Введите псевдоним художника:"
    )


# Поиск по стилю
@router.callback_query(F.data == "search_style")
async def search_by_style(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()
    await state.clear()

    await callback.message.answer(
        "🎨 Выберите стиль рисования:",
        reply_markup=styles_menu()
    )

# Поиск по цене
@router.callback_query(F.data == "search_price")
async def search_by_price(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()
    await state.clear()

    await state.set_state(SearchArtist.price)

    await callback.message.answer(
        "💰 Укажите максимальную стоимость в рублях.\n\n"
        "Например: 1000"
    )


# Отображение результатов
async def show_search_results(
    message,
    user_id,
    **filters
):

    artist, total = await search_artists_page(
        index=0,
        **filters
    )

    if artist is None:

        await message.answer(
            "😔 Подходящие художники не найдены.",
            reply_markup=search_menu
        )

        return

    search_id = save_search(
        user_id,
        filters
    )

    await message.answer(

        f"🔎 Найдено художников: {total}\n\n"

        + await artist_text(artist),

        reply_markup=search_page_menu(
            0,
            total,
            artist["user_id"],
            artist["username"],
            search_id
        )
    )

# Получение псевдонима
@router.message(SearchArtist.nickname, F.text)
async def find_nickname(
    message: Message,
    state: FSMContext
):

    nickname = message.text.strip()

    if not nickname:

        await message.answer(
            "Введите псевдоним."
        )

        return

    if len(nickname) > 100:

        await message.answer(
            "Псевдоним слишком длинный."
        )

        return

    await state.clear()

    await show_search_results(
        message,
        message.from_user.id,
        nickname=nickname
    )


# Получение максимальной цены
@router.message(SearchArtist.price, F.text)
async def find_price(
    message: Message,
    state: FSMContext
):

    try:

        price = int(message.text)

        if not 1 <= price <= 10000000:

            raise ValueError

    except ValueError:

        await message.answer(
            "❌ Введите положительное целое число "
            "до 10 000 000."
        )

        return

    await state.clear()

    await show_search_results(
        message,
        message.from_user.id,
        max_price=price
    )


# Проверка неправильного формата сообщения
@router.message(SearchArtist.nickname)
@router.message(SearchArtist.price)
async def invalid_search_input(message: Message):

    await message.answer(
        "Пожалуйста, отправьте текст."
    )

@router.callback_query(
    F.data.startswith("filter_style:")
)
async def select_style(
    callback: CallbackQuery
):

    style_key = callback.data.split(":")[1]

    style = STYLES.get(style_key)

    if style is None:

        await callback.answer(
            "Стиль не найден.",
            show_alert=True
        )

        return

    await callback.answer()

    await callback.message.edit_text(
        f"🎨 Выбранный стиль: {style}"
    )

    await show_search_results(
        callback.message,
        callback.from_user.id,
        style=style
    )

@router.callback_query(F.data == "filter_style_cancel")
async def cancel_style_search(
    callback: CallbackQuery
):

    await callback.answer()

    await callback.message.edit_text(
        "❌ Поиск отменён."
    )

@router.callback_query(
    F.data.startswith("search_page:")
)
async def change_search_page(
    callback: CallbackQuery
):

    _, search_id, index = callback.data.split(":")

    index = int(index)

    filters = get_search(
        search_id,
        callback.from_user.id
    )

    if filters is None:

        await callback.answer(
            "Поиск устарел. Выполните новый поиск.",
            show_alert=True
        )

        return

    artist, total = await search_artists_page(
        index=index,
        **filters
    )

    if artist is None:

        await callback.answer(
            "Анкета недоступна. "
            "Выполните поиск заново.",
            show_alert=True
        )

        return

    await callback.answer()

    await callback.message.edit_text(

        f"🔎 Найдено художников: {total}\n\n"

        + await artist_text(artist),

        reply_markup=search_page_menu(
            index,
            total,
            artist["user_id"],
            artist["username"],
            search_id
        )
    )

@router.callback_query(
    F.data == "new_artist_search"
)
async def new_artist_search(
    callback: CallbackQuery
):

    await callback.answer()

    await callback.message.edit_text(

        "🔎 Выберите способ поиска художника:",

        reply_markup=search_menu
    )