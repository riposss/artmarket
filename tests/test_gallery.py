from database import db

from tests.test_profiles import create_test_artist


async def create_test_artwork():

    await create_test_artist()

    await db.add_user(
        2001,
        "customer",
        "Test Customer"
    )

    result = await db.add_artwork(
        1001,
        "test_photo_id",
        "Тестовый рисунок"
    )

    assert result is True

    portfolio = await db.get_portfolio(1001)

    return portfolio[0]["id"]


async def test_add_artwork():

    artwork_id = await create_test_artwork()

    portfolio = await db.get_portfolio(1001)

    assert len(portfolio) == 1
    assert portfolio[0]["id"] == artwork_id


async def test_portfolio_limit():

    await create_test_artist()

    for i in range(10):

        result = await db.add_artwork(
            1001,
            f"photo_{i}",
            f"Рисунок {i}"
        )

        assert result is True

    result = await db.add_artwork(
        1001,
        "extra_photo",
        "Лишний рисунок"
    )

    assert result is False


async def test_delete_artwork():

    artwork_id = await create_test_artwork()

    result = await db.delete_artwork(
        artwork_id,
        1001
    )

    assert result is True

    portfolio = await db.get_portfolio(1001)

    assert len(portfolio) == 0


async def test_cannot_delete_foreign_artwork():

    artwork_id = await create_test_artwork()

    result = await db.delete_artwork(
        artwork_id,
        2001
    )

    assert result is False


async def test_like_artwork():

    artwork_id = await create_test_artwork()

    result = await db.toggle_like(
        2001,
        artwork_id
    )

    assert result is True

    assert await db.has_like(
        2001,
        artwork_id
    )


async def test_remove_like():

    artwork_id = await create_test_artwork()

    await db.toggle_like(2001, artwork_id)

    result = await db.toggle_like(
        2001,
        artwork_id
    )

    assert result is False

    assert not await db.has_like(
        2001,
        artwork_id
    )


async def test_cannot_like_own_artwork():

    artwork_id = await create_test_artwork()

    result = await db.toggle_like(
        1001,
        artwork_id
    )

    assert result is None


async def test_gallery_page():

    artwork_id = await create_test_artwork()

    work, total, index = await db.get_gallery_page(0)

    assert total == 1
    assert index == 0
    assert work["id"] == artwork_id


async def test_gallery_like_count():

    artwork_id = await create_test_artwork()

    await db.toggle_like(2001, artwork_id)

    work, total, index = await db.get_gallery_page(0)

    assert work["likes_count"] == 1


async def test_gallery_style_filter():

    await create_test_artwork()

    work, total, _ = await db.get_gallery_page(
        style="Аниме"
    )

    assert total == 1
    assert work is not None

    work, total, _ = await db.get_gallery_page(
        style="Реализм"
    )

    assert total == 0
    assert work is None


async def test_deleted_profile_removes_gallery():

    await create_test_artwork()

    await db.delete_artist_profile(1001)

    work, total, _ = await db.get_gallery_page(0)

    assert total == 0
    assert work is None

from handlers.gallery import shuffle_artworks


def test_random_gallery_no_duplicates():

    rows = [
        (1, 1001),
        (2, 1001),
        (3, 1002),
        (4, 1002),
        (5, 1003),
        (6, 1003)
    ]

    result = shuffle_artworks(rows)

    assert len(result) == 6
    assert len(set(result)) == 6

    assert set(result) == {
        1, 2, 3, 4, 5, 6
    }


def test_random_gallery_alternating_artists():

    rows = [
        (1, 1001),
        (2, 1001),
        (3, 1002),
        (4, 1002),
        (5, 1003),
        (6, 1003)
    ]

    owners = dict(rows)

    result = shuffle_artworks(rows)

    for first, second in zip(
        result,
        result[1:]
    ):

        assert owners[first] != owners[second]


def test_random_gallery_single_artist():

    rows = [
        (1, 1001),
        (2, 1001),
        (3, 1001)
    ]

    result = shuffle_artworks(rows)

    assert len(result) == 3
    assert set(result) == {1, 2, 3}