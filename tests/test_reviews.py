from database import db

from tests.test_deals import create_test_deal


async def create_completed_deal():

    order_id = await create_test_deal()

    assert await db.start_deal(
        order_id, 1001
    )

    assert await db.submit_deal(
        order_id, 1001
    )

    assert await db.complete_deal(
        order_id, 2001
    )

    return order_id


async def test_add_review():

    order_id = await create_completed_deal()

    result = await db.add_review(
        order_id,
        2001,
        5,
        "Отличная работа!"
    )

    assert result is True

    review = await db.get_review(order_id)

    assert review["rating"] == 5
    assert review["comment"] == "Отличная работа!"


async def test_duplicate_review():

    order_id = await create_completed_deal()

    await db.add_review(
        order_id, 2001, 5, "Отлично"
    )

    result = await db.add_review(
        order_id, 2001, 1, "Повторный отзыв"
    )

    assert result is False


async def test_review_before_completion():

    order_id = await create_test_deal()

    result = await db.add_review(
        order_id, 2001, 5, "Отзыв"
    )

    assert result is False


async def test_foreign_user_cannot_review():

    order_id = await create_completed_deal()

    result = await db.add_review(
        order_id, 9999, 5, "Чужой отзыв"
    )

    assert result is False


async def test_invalid_rating():

    order_id = await create_completed_deal()

    result = await db.add_review(
        order_id, 2001, 10, "Неверная оценка"
    )

    assert result is False


async def test_artist_rating():

    order_id = await create_completed_deal()

    await db.add_review(
        order_id, 2001, 5, "Отличная работа"
    )

    stats = await db.get_artist_stats(1001)

    assert stats["rating"] == 5.0
    assert stats["reviews_count"] == 1
    assert stats["completed"] == 1


async def test_rating_survives_profile_deletion():

    order_id = await create_completed_deal()

    await db.add_review(
        order_id, 2001, 4, "Хорошая работа"
    )

    result = await db.delete_artist_profile(1001)

    assert result == "deleted"

    stats = await db.get_artist_stats(1001)

    assert stats["rating"] == 4.0
    assert stats["reviews_count"] == 1
    