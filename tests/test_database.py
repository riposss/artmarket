from database import db


async def test_database_creation():

    async with db.get_db() as connection:

        async with connection.execute("""
            SELECT name
            FROM sqlite_master
            WHERE type = 'table'
        """) as cursor:

            rows = await cursor.fetchall()

    tables = {
        row[0] for row in rows
    }

    required_tables = {
        "users",
        "artists",
        "portfolio",
        "orders",
        "applications",
        "favorites",
        "reviews",
        "likes",
        "reports",
        "banned_users",
        "user_agreements",
        "cancellation_requests"
    }

    assert required_tables.issubset(tables)


async def test_foreign_keys():

    async with db.get_db() as connection:

        async with connection.execute(
            "PRAGMA foreign_keys"
        ) as cursor:

            result = await cursor.fetchone()

    assert result[0] == 1


async def test_database_integrity():

    async with db.get_db() as connection:

        async with connection.execute(
            "PRAGMA integrity_check"
        ) as cursor:

            result = await cursor.fetchone()

    assert result[0] == "ok"


async def test_add_user():

    await db.add_user(
        1001,
        "test_user",
        "Test User"
    )

    async with db.get_db() as connection:

        async with connection.execute("""
            SELECT username, full_name
            FROM users
            WHERE id = ?
        """, (1001,)) as cursor:

            user = await cursor.fetchone()

    assert user is not None
    assert user[0] == "test_user"
    assert user[1] == "Test User"


async def test_update_user():

    await db.add_user(
        1001,
        "old_name",
        "Old Name"
    )

    await db.add_user(
        1001,
        "new_name",
        "New Name"
    )

    async with db.get_db() as connection:

        async with connection.execute("""
            SELECT username, full_name
            FROM users
            WHERE id = ?
        """, (1001,)) as cursor:

            user = await cursor.fetchone()

    assert user[0] == "new_name"
    assert user[1] == "New Name"