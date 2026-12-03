from database import db

from tests.test_profiles import create_test_artist
from tests.test_gallery import create_test_artwork
from tests.test_orders import create_test_order
from tests.test_deals import create_test_application


async def test_ban_user():

    await create_test_artist()

    await db.ban_user(
        1001,
        "Нарушение правил"
    )

    ban = await db.get_ban(1001)

    assert ban is not None
    assert ban["reason"] == "Нарушение правил"


async def test_unban_user():

    await create_test_artist()

    await db.ban_user(
        1001, "Тестовая блокировка"
    )

    result = await db.unban_user(1001)

    assert result is True
    assert await db.get_ban(1001) is None


async def test_banned_artist_hidden():

    await create_test_artist()

    await db.ban_user(
        1001, "Нарушение правил"
    )

    artist, total = await db.get_artists_page(0)

    assert artist is None
    assert total == 0


async def test_banned_artist_gallery_hidden():

    await create_test_artwork()

    await db.ban_user(
        1001, "Нарушение правил"
    )

    work, total, _ = await db.get_gallery_page(0)

    assert work is None
    assert total == 0


async def test_cannot_like_banned_artist():

    artwork_id = await create_test_artwork()

    await db.ban_user(
        1001, "Нарушение правил"
    )

    result = await db.toggle_like(
        2001,
        artwork_id
    )

    assert result is None


async def test_banned_customer_orders_hidden():

    await create_test_order()

    await db.ban_user(
        2001, "Нарушение правил"
    )

    order, total = await db.get_orders_page(0)

    assert order is None
    assert total == 0


async def test_cannot_accept_banned_artist():

    order_id, application_id = (
        await create_test_application()
    )

    await db.ban_user(
        1001, "Нарушение правил"
    )

    result = await db.accept_application(
        application_id,
        2001
    )

    assert result is False

    order = await db.get_order(order_id)

    assert order["status"] == "open"

async def test_create_report():

    await create_test_artwork()

    report_id = await db.add_report(
        2001,
        "artist",
        1001,
        "Нарушение правил"
    )

    assert report_id is not None

    report = await db.get_report(report_id)

    assert report["status"] == "pending"


async def test_duplicate_report():

    await create_test_artwork()

    await db.add_report(
        2001, "artist", 1001, "Жалоба"
    )

    result = await db.add_report(
        2001, "artist", 1001, "Повторная жалоба"
    )

    assert result is None


async def test_resolve_report():

    await create_test_artwork()

    report_id = await db.add_report(
        2001, "artist", 1001, "Жалоба"
    )

    result = await db.resolve_report(
        report_id,
        "resolved"
    )

    assert result is True

    report = await db.get_report(report_id)

    assert report["status"] == "resolved"

async def test_rules_not_accepted():

    await db.add_user(
        1001, "test_user", "Test User"
    )

    result = await db.has_accepted_rules(
        1001, 2
    )

    assert result is False


async def test_accept_rules():

    await db.add_user(
        1001, "test_user", "Test User"
    )

    await db.accept_rules(1001, 2)

    assert await db.has_accepted_rules(
        1001, 2
    )


async def test_updated_rules_require_acceptance():

    await db.add_user(
        1001, "test_user", "Test User"
    )

    await db.accept_rules(1001, 1)

    assert await db.has_accepted_rules(
        1001, 1
    )

    assert not await db.has_accepted_rules(
        1001, 2
    )

    await db.accept_rules(1001, 2)

    assert await db.has_accepted_rules(
        1001, 2
    )

async def test_cannot_favorite_banned_artist():

    await create_test_artwork()

    await db.ban_user(
        1001,
        "Нарушение правил"
    )

    result = await db.add_favorite(
        2001,
        1001
    )

    assert result is False


async def test_banned_user_cannot_add_favorite():

    await create_test_artwork()

    await db.ban_user(
        2001,
        "Нарушение правил"
    )

    result = await db.add_favorite(
        2001,
        1001
    )

    assert result is False


async def test_deleted_artist_not_in_stats():

    await create_test_artist()

    stats = await db.get_platform_stats()

    assert stats["artists"] == 1

    await db.delete_artist_profile(1001)

    stats = await db.get_platform_stats()

    assert stats["artists"] == 0


async def test_deleted_order_not_in_stats():

    order_id = await create_test_order()

    stats = await db.get_platform_stats()

    assert stats["orders"] == 1

    await db.delete_user_order(
        order_id,
        2001
    )

    stats = await db.get_platform_stats()

    assert stats["orders"] == 0

async def test_admin_log():

    await db.add_admin_log(
        9999,
        "ban",
        1001,
        "Тестовая блокировка"
    )

    logs = await db.get_admin_logs()

    assert len(logs) == 1

    assert logs[0]["admin_id"] == 9999
    assert logs[0]["action"] == "ban"
    assert logs[0]["target_id"] == 1001


async def test_admin_logs_order():

    await db.add_admin_log(
        9999,
        "ban",
        1001
    )

    await db.add_admin_log(
        9999,
        "unban",
        1001
    )

    logs = await db.get_admin_logs()

    assert len(logs) == 2

    assert logs[0]["action"] == "unban"
    assert logs[1]["action"] == "ban"


async def test_admin_logs_limit():

    for i in range(15):

        await db.add_admin_log(
            9999,
            "ban",
            1000 + i
        )

    logs = await db.get_admin_logs()

    assert len(logs) == 10