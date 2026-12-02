from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from states.portfolio import Artwork

from keyboards.portfolio import (
    portfolio_menu,
    artwork_menu,
    cancel_upload_menu
)

from database.db import (
    get_artist,
    add_artwork,
    get_portfolio,
    delete_artwork
)


router = Router()


# Открытие портфолио
@router.callback_query(F.data == "portfolio")
async def show_portfolio(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()

    artist = await get_artist(callback.from_user.id)

    if artist is None:
        await callback.message.answer(
            "Сначала создайте профиль художника."
        )
        return

    await state.clear()

    works = await get_portfolio(callback.from_user.id)

    await callback.message.answer(
        "🎨 Моё портфолио\n\n"
        f"Количество работ: {len(works)}/10\n\n"
        "Здесь вы можете управлять своими рисунками.",
        reply_markup=portfolio_menu
    )


# Начало загрузки рисунка
@router.callback_query(F.data == "add_artwork")
async def upload_artwork(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()

    artist = await get_artist(callback.from_user.id)

    if artist is None:
        await callback.message.answer(
            "Сначала создайте профиль художника."
        )
        return

    works = await get_portfolio(callback.from_user.id)

    if len(works) >= 10:

        await callback.message.answer(
            "❌ Достигнут лимит портфолио."
        )
        return

    await state.clear()
    await state.set_state(Artwork.photo)

    await callback.message.answer(
        "🖼 Отправьте ваш рисунок как фотографию.\n\n"
        "Описание можете указать в подписи к фотографии.",
        reply_markup=cancel_upload_menu
    )


# Получение и сохранение фотографии
@router.message(Artwork.photo, F.photo)
async def save_artwork(
    message: Message,
    state: FSMContext
):

    print("1. Фотография получена")

    file_id = message.photo[-1].file_id
    description = message.caption or "Без описания"

    print("2. Получен file_id")

    saved = await add_artwork(
        message.from_user.id,
        file_id,
        description
    )

    print("3. Результат сохранения:", saved)

    await state.clear()

    if not saved:
        await message.answer(
            "❌ Не удалось добавить работу."
        )
        return

    await message.answer(
        "✅ Работа успешно добавлена в портфолио!",
        reply_markup=portfolio_menu
    )

    print("4. Сообщение отправлено")
    
# Просмотр всех работ
@router.callback_query(F.data == "my_artworks")
async def show_artworks(
    callback: CallbackQuery,
    state: FSMContext
):

    await callback.answer()
    await state.clear()

    works = await get_portfolio(callback.from_user.id)

    if not works:

        await callback.message.answer(
            "Ваше портфолио пока пустое."
        )
        return

    for work in works:

        await callback.message.answer_photo(
            photo=work["file_id"],
            caption=work["description"],
            reply_markup=artwork_menu(work["id"])
        )


# Удаление рисунка
@router.callback_query(F.data.startswith("delete_artwork:"))
async def remove_artwork(callback: CallbackQuery):

    artwork_id = int(callback.data.split(":")[1])

    deleted = await delete_artwork(
        artwork_id,
        callback.from_user.id
    )

    if not deleted:

        await callback.answer(
            "Работа не найдена.",
            show_alert=True
        )
        return

    await callback.answer("Работа удалена!")

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await callback.message.answer(
        "🗑 Рисунок удалён из портфолио."
    )


# Отмена загрузки
@router.callback_query(
    Artwork.photo,
    F.data == "cancel_artwork"
)
async def cancel_upload(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.clear()
    await callback.answer()

    await callback.message.answer(
        "Загрузка отменена.",
        reply_markup=portfolio_menu
    )


# Проверка типа сообщения
@router.message(Artwork.photo)
async def invalid_photo(message: Message):

    await message.answer(
        "❌ Пожалуйста, отправьте изображение "
        "как фотографию."
    )