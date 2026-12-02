from aiogram import Router, F
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from database.db import (
    add_user,
    get_artist,
    add_favorite,
    remove_favorite,
    get_favorites
)

from keyboards.favorites import favorite_menu


router = Router()


# Добавление художника в избранное
@router.callback_query(
    F.data.startswith("favorite_add:")
)
async def save_favorite(callback: CallbackQuery):

    artist_id = int(callback.data.split(":")[1])
    user_id = callback.from_user.id

    if artist_id == user_id:

        await callback.answer(
            "Нельзя добавить себя в избранное.",
            show_alert=True
        )
        return

    artist = await get_artist(artist_id)

    if artist is None:

        await callback.answer(
            "Художник не найден.",
            show_alert=True
        )
        return

    await add_user(
        user_id,
        callback.from_user.username,
        callback.from_user.full_name
    )

    added = await add_favorite(
        user_id,
        artist_id
    )

    if added:

        await callback.answer(
            "❤️ Художник добавлен в избранное!"
        )

    else:

        await callback.answer(
            "Художник уже есть в избранном.",
            show_alert=True
        )


# Просмотр избранного
@router.message(F.text == "❤️ Избранное")
async def show_favorites(
    message: Message,
    state: FSMContext
):

    await state.clear()

    artists = await get_favorites(
        message.from_user.id
    )

    if not artists:

        await message.answer(
            "❤️ Ваше избранное пока пустое.\n\n"
            "Добавляйте понравившихся художников "
            "из каталога."
        )
        return

    await message.answer(
        f"❤️ Избранные художники: {len(artists)}"
    )

    for artist in artists:

        status = (
            "🟢 Принимает заказы"
            if artist["available"]
            else "🔴 Не принимает заказы"
        )

        await message.answer(
            f"🎨 {artist['nickname']}\n\n"
            f"🖌 Стиль: {artist['style']}\n"
            f"💰 Цена: от {artist['price']} ₽\n"
            f"⏳ Срок: {artist['deadline']}\n\n"
            f"{status}",
            reply_markup=favorite_menu(
                artist["user_id"],
                artist["username"]
            )
        )


# Удаление из избранного
@router.callback_query(
    F.data.startswith("favorite_remove:")
)
async def delete_favorite(callback: CallbackQuery):

    artist_id = int(callback.data.split(":")[1])

    await remove_favorite(
        callback.from_user.id,
        artist_id
    )

    await callback.answer(
        "Художник удалён из избранного."
    )

    await callback.message.delete()