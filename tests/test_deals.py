from database import db


async def create_test_application():

    # Создаём заказчика
    await db.add_user(
        2001,
        "customer",
        "Test Customer"
    )

    # Создаём художника
    await db.add_user(
        1001,
        "artist",
        "Test Artist"
    )

    await db.add_artist(
        1001,
        "Kuro",
        "Аниме",
        "Тестовый художник",
        1500,
        "5 дней"
    )

    # Создаём заказ
    order_id = await db.add_order(
        2001,
        "Портрет",
        "Нарисовать персонажа",
        "Аниме",
        2000,
        "5 дней",
        None
    )

    # Художник откликается
    application_id = await db.add_application(
        order_id,
        1001,
        1800,
        "4 дня",
        "Готов выполнить заказ"
    )

    return order_id, application_id


async def create_test_deal():

    order_id, application_id = (
        await create_test_application()
    )

    await db.accept_application(
        application_id,
        2001
    )

    return order_id

async def test_create_application():

    order_id, application_id = (
        await create_test_application()
    )

    assert order_id is not None
    assert application_id is not None


async def test_duplicate_application():

    order_id, _ = (
        await create_test_application()
    )

    result = await db.add_application(
        order_id,
        1001,
        1500,
        "3 дня",
        "Повторный отклик"
    )

    assert result is None


async def test_accept_application():

    order_id, application_id = (
        await create_test_application()
    )

    result = await db.accept_application(
        application_id,
        2001
    )

    assert result is True

    order = await db.get_order(order_id)

    assert order["status"] == "assigned"


async def test_accept_foreign_application():

    order_id, application_id = (
        await create_test_application()
    )

    result = await db.accept_application(
        application_id,
        9999
    )

    assert result is False

    order = await db.get_order(order_id)

    assert order["status"] == "open"

async def test_start_deal():

    order_id = await create_test_deal()

    result = await db.start_deal(
        order_id,
        1001
    )

    assert result is True

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"


async def test_customer_cannot_start_deal():

    order_id = await create_test_deal()

    result = await db.start_deal(
        order_id,
        2001
    )

    assert result is False


async def test_submit_deal():

    order_id = await create_test_deal()

    await db.start_deal(order_id, 1001)

    result = await db.submit_deal(
        order_id,
        1001
    )

    assert result is True

    deal = await db.get_deal(order_id)

    assert deal["status"] == "submitted"
    assert deal["ever_submitted"] == 1


async def test_complete_deal():

    order_id = await create_test_deal()

    await db.start_deal(order_id, 1001)

    await db.submit_deal(order_id, 1001)

    result = await db.complete_deal(
        order_id,
        2001
    )

    assert result is True

    deal = await db.get_deal(order_id)

    assert deal["status"] == "completed"


async def test_return_deal():

    order_id = await create_test_deal()

    await db.start_deal(order_id, 1001)

    await db.submit_deal(order_id, 1001)

    result = await db.return_deal(
        order_id,
        2001
    )

    assert result is True

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"
    assert deal["ever_submitted"] == 1

async def test_cancel_unstarted_deal():

    order_id = await create_test_deal()

    result = await db.cancel_unstarted_deal(
        order_id,
        2001
    )

    assert result is True

    deal = await db.get_deal(order_id)

    assert deal["status"] == "cancelled"


async def test_cannot_cancel_started_deal():

    order_id = await create_test_deal()

    await db.start_deal(order_id, 1001)

    result = await db.cancel_unstarted_deal(
        order_id,
        2001
    )

    assert result is False


async def test_cannot_delete_active_order():

    order_id = await create_test_deal()

    result = await db.delete_user_order(
        order_id,
        2001
    )

    assert result is None


async def test_cannot_delete_active_artist():

    await create_test_deal()

    result = await db.delete_artist_profile(
        1001
    )

    assert result == "active_deals"

    artist = await db.get_artist(1001)

    assert artist is not None