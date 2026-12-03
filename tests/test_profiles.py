from database import db


async def create_test_artist():

    await db.add_user(
        1001,
        "artist_test",
        "Test Artist"
    )

    await db.add_artist(
        1001,
        "Kuro",
        "Аниме, Манхва",
        "Тестовый художник",
        1500,
        "5 дней"
    )


async def test_create_artist():

    await create_test_artist()

    artist = await db.get_artist(1001)

    assert artist is not None
    assert artist["nickname"] == "Kuro"
    assert artist["price"] == 1500


async def test_delete_artist():

    await create_test_artist()

    result = await db.delete_artist_profile(1001)

    assert result == "deleted"

    artist = await db.get_artist(1001)

    assert artist is None


async def test_restore_artist():

    await create_test_artist()

    await db.delete_artist_profile(1001)

    await create_test_artist()

    artist = await db.get_artist(1001)

    assert artist is not None
    assert artist["is_deleted"] == 0
    assert artist["available"] == 1


async def test_add_favorite():

    await create_test_artist()

    await db.add_user(
        2001,
        "customer_test",
        "Test Customer"
    )

    result = await db.add_favorite(
        2001,
        1001
    )

    assert result is True


async def test_duplicate_favorite():

    await create_test_artist()

    await db.add_user(
        2001,
        "customer_test",
        "Test Customer"
    )

    await db.add_favorite(2001, 1001)

    result = await db.add_favorite(
        2001,
        1001
    )

    assert result is False


async def test_favorite_deleted_artist():

    await create_test_artist()

    await db.add_user(
        2001,
        "customer_test",
        "Test Customer"
    )

    await db.delete_artist_profile(1001)

    result = await db.add_favorite(
        2001,
        1001
    )

    assert result is False