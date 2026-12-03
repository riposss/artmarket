import random
import heapq

from collections import defaultdict, OrderedDict
from secrets import token_hex
from time import monotonic

from database.db import (
    get_random_gallery_ids,
    get_random_gallery_work
)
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
    get_gallery_page,
    has_like,
    toggle_like,
    get_available_artist
)

from keyboards.gallery import (
    gallery_menu,
    gallery_styles_menu
)

from keyboards.catalog import search_result_menu
from handlers.catalog import artist_text


router = Router()

RANDOM_GALLERY_CACHE = OrderedDict()

GALLERY_TTL = 3600

MAX_GALLERY_SESSIONS = 200

def shuffle_artworks(rows):

    artists = defaultdict(list)

    for artwork_id, artist_id in rows:

        artists[artist_id].append(artwork_id)

    heap = []

    for artist_id, artworks in artists.items():

        random.shuffle(artworks)

        heapq.heappush(
            heap,
            (
                -len(artworks),
                random.random(),
                artist_id
            )
        )

    result = []

    previous = None

    while heap:

        _, _, artist_id = heapq.heappop(heap)

        result.append(
            artists[artist_id].pop()
        )

        if previous is not None:

            heapq.heappush(heap, previous)

        if artists[artist_id]:

            previous = (
                -len(artists[artist_id]),
                random.random(),
                artist_id
            )

        else:

            previous = None

    if previous is not None:

        artist_id = previous[2]

        result.extend(
            artists[artist_id]
        )

    return result

def create_random_session():

    session_id = "r_" + token_hex(6)

    RANDOM_GALLERY_CACHE[session_id] = {
        "created_at": monotonic(),
        "styles": {}
    }

    while len(RANDOM_GALLERY_CACHE) > MAX_GALLERY_SESSIONS:

        RANDOM_GALLERY_CACHE.popitem(last=False)

    return session_id

async def get_random_sequence(session_id, style):

    session = RANDOM_GALLERY_CACHE.get(
        session_id
    )

    if session is None:

        return None

    if monotonic() - session["created_at"] >= GALLERY_TTL:

        RANDOM_GALLERY_CACHE.pop(
            session_id,
            None
        )

        return None

    if style not in session["styles"]:

        style_name = STYLES.get(style)

        rows = await get_random_gallery_ids(
            style_name
        )

        session["styles"].setdefault(
            style,
            shuffle_artworks(rows)
        )

    return session["styles"][style]


async def load_gallery(
    sort,
    style,
    index=0,
    artwork_id=None
):

    # Случайный режим
    if sort.startswith("r_"):

        sequence = await get_random_sequence(
            sort,
            style
        )

        if sequence is None:

            return None, 0, index

        total = len(sequence)

        if artwork_id is not None:

            try:

                index = sequence.index(
                    artwork_id
                )

            except ValueError:

                return None, total, index

        if not 0 <= index < total:

            return None, total, index

        work = await get_random_gallery_work(
            sequence[index]
        )

        return work, total, index

    # Обычные режимы
    style_name = STYLES.get(style)

    return await get_gallery_page(
        index=index,
        sort=sort,
        style=style_name,
        artwork_id=artwork_id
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

    sort = create_random_session()

    work, total, index = await load_gallery(
        sort,
        "all"
    )

    if work is None:

        await message.answer(
            "🎨 Галерея пока пуста.\n\n"
            "Станьте первым художником, "
            "который добавит свои работы!"
        )

        return

    liked = await has_like(
        message.from_user.id,
        work["id"]
    )

    await message.answer_photo(

        photo=work["file_id"],

        caption=artwork_caption(work),

        reply_markup=gallery_menu(
            index,
            total,
            work,
            liked,
            sort,
            "all"
        )
    )
    
@router.callback_query(
    F.data.startswith("gallery:")
)
async def change_artwork(callback: CallbackQuery):

    _, sort, style, index = callback.data.split(":")

    index = int(index)

    if sort == "random":

        sort = create_random_session()

    work, total, index = await load_gallery(
        sort,
        style,
        index
    )

    if work is None:

        await callback.answer(
        "Страница недоступна или просмотр устарел. "
        "Нажмите «Случайное» либо откройте галерею заново.",
            show_alert=True
        )
        return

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
                total,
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
            "Нельзя оценить свою "
            "или недоступную работу.",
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

    work, total, index = await load_gallery(
        sort,
        style,
        artwork_id=artwork_id
    )

    if work is None:

        await callback.message.edit_reply_markup(
            reply_markup=None
        )

        return

    await callback.message.edit_caption(

        caption=artwork_caption(work),

        reply_markup=gallery_menu(
            index,
            total,
            work,
            liked,
            sort,
            style
        )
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

    artist = await get_available_artist(
        artist_id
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