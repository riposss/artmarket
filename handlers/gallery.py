from aiogram.exceptions import TelegramBadRequest
from contextlib import suppress
from aiogram import Router, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InputMediaPhoto
)

from aiogram.fsm.context import FSMContext

from constants.styles import STYLES

from database.db import (
    add_user,
    get_gallery,
    has_like,
    toggle_like,
    get_artists
)

from keyboards.gallery import (
    gallery_menu,
    gallery_styles_menu
)

from keyboards.catalog import search_result_menu
from handlers.catalog import artist_text


router = Router()


async def load_gallery(sort, style):

    style_name = STYLES.get(style)

    return await get_gallery(
        sort=sort,
        style=style_name
    )


def artwork_caption(work):

    return (
        f"🎨 Автор: {work['nickname']}\n\n"
        f"🖌 Стили автора: {work['style']}\n\n"
        f"📝 {work['description'][:500]}\n\n"
        f"❤️ Лайков: {work['likes_count']}"
    )

@router.message(F.text == "🎨 Галерея работ")
async def open_gallery(
    message: Message,
    state: FSMContext
):

    await state.clear()

    await add_user(
        message.from_user.id,
        message.from_user.username,
        message.from_user.full_name
    )

    works = await load_gallery("new", "all")

    if not works:

        await message.answer(
            "🎨 Галерея пока пуста.\n\n"
            "Станьте первым художником, "
            "который добавит свои работы!"
        )
        return

    work = works[0]

    liked = await has_like(
        message.from_user.id,
        work["id"]
    )

    await message.answer_photo(
        photo=work["file_id"],
        caption=artwork_caption(work),

        reply_markup=gallery_menu(
            0,
            len(works),
            work,
            liked
        )
    )

@router.callback_query(
    F.data.startswith("gallery:")
)
async def change_artwork(callback: CallbackQuery):

    _, sort, style, index = callback.data.split(":")

    index = int(index)

    works = await load_gallery(sort, style)

    if not works:

        await callback.answer(
            "Рисунки не найдены.",
            show_alert=True
        )
        return

    if not 0 <= index < len(works):

        await callback.answer(
            "Эта страница недоступна.",
            show_alert=True
        )
        return

    work = works[index]

    liked = await has_like(
        callback.from_user.id,
        work["id"]
    )

    await callback.answer()

    try:

        await callback.message.edit_media(
            media=InputMediaPhoto(
                media=work["file_id"],
                caption=artwork_caption(work)
            ),

            reply_markup=gallery_menu(
                index,
                len(works),
                work,
                liked,
                sort,
                style
            )
        )

    except TelegramBadRequest as error:

        if "message is not modified" not in str(error).lower():
            raise

@router.callback_query(
    F.data.startswith("glike:")
)
async def like_artwork(callback: CallbackQuery):

    _, artwork_id, sort, style = callback.data.split(":")

    artwork_id = int(artwork_id)
    user_id = callback.from_user.id

    await add_user(
        user_id,
        callback.from_user.username,
        callback.from_user.full_name
    )

    liked = await toggle_like(
        user_id,
        artwork_id
    )

    if liked is None:

        await callback.answer(
            "Нельзя оценить свою или удалённую работу.",
            show_alert=True
        )
        return

    if liked:

        await callback.answer(
            "❤️ Вам понравилась работа!"
        )

    else:

        await callback.answer(
            "Лайк удалён."
        )

    works = await load_gallery(sort, style)

    for index, work in enumerate(works):

        if work["id"] == artwork_id:

            await callback.message.edit_caption(
                caption=artwork_caption(work),

                reply_markup=gallery_menu(
                    index,
                    len(works),
                    work,
                    liked,
                    sort,
                    style
                )
            )

            return

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

@router.callback_query(
    F.data.startswith("gallery_styles:")
)
async def select_gallery_style(
    callback: CallbackQuery
):

    sort = callback.data.split(":")[1]

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=gallery_styles_menu(sort)
    )


@router.callback_query(F.data == "gallery_noop")
async def gallery_page_number(
    callback: CallbackQuery
):

    await callback.answer()

@router.callback_query(
    F.data.startswith("gallery_artist:")
)
async def show_gallery_artist(
    callback: CallbackQuery
):

    artist_id = int(callback.data.split(":")[1])

    artists = await get_artists()

    artist = next(
        (
            item for item in artists
            if item["user_id"] == artist_id
        ),
        None
    )

    if artist is None:

        await callback.answer(
            "Анкета художника сейчас недоступна.",
            show_alert=True
        )
        return

    await callback.answer()

    await callback.message.answer(
        await artist_text(artist),

        reply_markup=search_result_menu(
            artist["user_id"],
            artist["username"]
        )
    )