from aiogram import Router, F, Bot
from aiogram.types import Message, CallbackQuery
from aiogram.fsm.context import FSMContext

from states.reviews import CreateReview

from keyboards.reviews import (
    rating_menu,
    review_comment_menu
)

from database.db import (
    get_deal,
    get_review,
    add_review,
    get_artist,
    get_artist_reviews,
    get_artist_stats
)

from handlers.applications import send_notification


router = Router()


@router.callback_query(
    F.data.startswith("write_review:")
)
async def start_review(
    callback: CallbackQuery,
    state: FSMContext
):

    order_id = int(callback.data.split(":")[1])

    deal = await get_deal(order_id)

    if (
        not deal
        or deal["user_id"] != callback.from_user.id
        or deal["status"] != "completed"
    ):

        await callback.answer(
            "Нельзя оставить отзыв.",
            show_alert=True
        )
        return

    review = await get_review(order_id)

    if review:

        await callback.answer(
            "Вы уже оставили отзыв.",
            show_alert=True
        )
        return

    await state.clear()

    await state.update_data(order_id=order_id)

    await state.set_state(CreateReview.rating)

    await callback.answer()

    await callback.message.answer(
        f"⭐ Оцените работу художника {deal['nickname']}.\n\n"
        "Выберите оценку от 1 до 5:",
        reply_markup=rating_menu
    )

@router.callback_query(
    CreateReview.rating,
    F.data.startswith("review_rating:")
)
async def select_rating(
    callback: CallbackQuery,
    state: FSMContext
):

    rating = int(callback.data.split(":")[1])

    if not 1 <= rating <= 5:

        await callback.answer("Недопустимая оценка.")
        return

    await state.update_data(rating=rating)

    await state.set_state(CreateReview.comment)

    await callback.answer()

    await callback.message.edit_text(
        f"Ваша оценка: {'⭐' * rating}"
    )

    await callback.message.answer(
        "📝 Расскажите о вашем опыте "
        "работы с художником.\n\n"
        "Или оставьте только оценку.",
        reply_markup=review_comment_menu
    )

async def save_review(
    message,
    state,
    customer_id,
    comment,
    bot
):

    data = await state.get_data()

    saved = await add_review(
        order_id=data["order_id"],
        customer_id=customer_id,
        rating=data["rating"],
        comment=comment
    )

    await state.clear()

    if not saved:

        await message.answer(
            "❌ Не удалось сохранить отзыв. "
            "Возможно, он уже существует."
        )
        return

    await message.answer(
        "✅ Спасибо за отзыв!\n\n"
        f"Ваша оценка: {'⭐' * data['rating']}\n\n"
        "Рейтинг художника обновлён."
    )

    deal = await get_deal(data["order_id"])

    stats = await get_artist_stats(
        deal["artist_id"]
    )

    await send_notification(
        bot,
        deal["artist_id"],

        "⭐ Вы получили новый отзыв!\n\n"
        f"Оценка: {data['rating']}/5\n"
        f"📝 Отзыв: {comment}\n\n"
        f"Ваш рейтинг: {stats['rating']}/5"
    )


@router.message(CreateReview.comment, F.text)
async def review_comment(
    message: Message,
    state: FSMContext,
    bot: Bot
):

    comment = message.text.strip()

    if not 1 <= len(comment) <= 1000:

        await message.answer(
            "Отзыв должен содержать до 1000 символов."
        )
        return

    await save_review(
        message,
        state,
        message.from_user.id,
        comment,
        bot
    )


@router.callback_query(
    CreateReview.comment,
    F.data == "skip_review_comment"
)
async def skip_comment(
    callback: CallbackQuery,
    state: FSMContext,
    bot: Bot
):

    await callback.answer()

    await callback.message.edit_reply_markup(
        reply_markup=None
    )

    await save_review(
        callback.message,
        state,
        callback.from_user.id,
        "Без комментария",
        bot
    )

@router.callback_query(
    F.data.startswith("artist_reviews:")
)
async def show_reviews(callback: CallbackQuery):

    artist_id = int(callback.data.split(":")[1])

    artist = await get_artist(artist_id)

    if not artist:

        await callback.answer(
            "Художник не найден.",
            show_alert=True
        )
        return

    stats = await get_artist_stats(artist_id)

    reviews = await get_artist_reviews(artist_id)

    if not reviews:

        await callback.answer(
            "У художника пока нет отзывов.",
            show_alert=True
        )
        return

    await callback.answer()

    await callback.message.answer(
        f"⭐ Отзывы о художнике {artist['nickname']}\n\n"
        f"Рейтинг: {stats['rating']}/5\n"
        f"Всего отзывов: {stats['reviews_count']}\n"
        f"Выполнено заказов: {stats['completed']}\n\n"
        "Последние 10 отзывов:"
    )

    for review in reviews:

        await callback.message.answer(
            f"{'⭐' * review['rating']}\n\n"
            f"📦 Заказ: {review['title']}\n\n"
            f"📝 {review['comment']}\n\n"
            f"📅 {review['created_at'][:10]}"
        )

@router.callback_query(
    CreateReview.rating,
    F.data == "cancel_review"
)
@router.callback_query(
    CreateReview.comment,
    F.data == "cancel_review"
)
async def cancel_review(
    callback: CallbackQuery,
    state: FSMContext
):

    await state.clear()

    await callback.answer()

    await callback.message.edit_text(
        "❌ Создание отзыва отменено."
    )


@router.message(CreateReview.rating)
async def invalid_rating(message: Message):

    await message.answer(
        "Выберите оценку с помощью кнопок."
    )


@router.message(CreateReview.comment)
async def invalid_comment(message: Message):

    await message.answer(
        "Пожалуйста, отправьте текст."
    )