from database import db


async def create_test_order():

    await db.add_user(
        2001,
        "customer_test",
        "Test Customer"
    )

    return await db.add_order(
        2001,
        "Портрет персонажа",
        "Нарисовать персонажа",
        "Аниме",
        2000,
        "5 дней",
        None
    )


async def test_create_order():

    order_id = await create_test_order()

    assert order_id is not None

    order = await db.get_order(order_id)

    assert order["title"] == "Портрет персонажа"
    assert order["budget"] == 2000
    assert order["status"] == "open"


async def test_close_order():

    order_id = await create_test_order()

    result = await db.close_order(
        order_id,
        2001
    )

    assert result is True

    order = await db.get_order(order_id)

    assert order["status"] == "closed"


async def test_close_foreign_order():

    order_id = await create_test_order()

    result = await db.close_order(
        order_id,
        9999
    )

    assert result is False

    order = await db.get_order(order_id)

    assert order["status"] == "open"


async def test_delete_order():

    order_id = await create_test_order()

    result = await db.delete_user_order(
        order_id,
        2001
    )

    assert result is not None

    order = await db.get_order(order_id)

    assert order["status"] == "deleted"
    assert order["hidden_by_owner"] == 1


async def test_delete_foreign_order():

    order_id = await create_test_order()

    result = await db.delete_user_order(
        order_id,
        9999
    )

    assert result is None

    order = await db.get_order(order_id)

    assert order["status"] == "open"


async def test_hidden_order():

    order_id = await create_test_order()

    await db.delete_user_order(
        order_id,
        2001
    )

    orders = await db.get_my_orders(2001)

    assert len(orders) == 0


async def test_order_limit():

    for _ in range(5):

        result = await create_test_order()

        assert result is not None

    result = await create_test_order()

    assert result is None


async def test_orders_pagination():

    for _ in range(3):

        await create_test_order()

    first, total = await db.get_orders_page(0)

    second, _ = await db.get_orders_page(1)

    assert total == 3
    assert first is not None
    assert second is not None
    assert first["id"] != second["id"]


async def test_deleted_order_not_in_catalog():

    order_id = await create_test_order()

    await db.delete_user_order(
        order_id,
        2001
    )

    order, total = await db.get_orders_page(0)

    assert order is None
    assert total == 0