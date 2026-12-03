from database import db
from tests.test_deals import create_test_deal


async def create_started_deal():

    order_id = await create_test_deal()

    assert await db.start_deal(order_id, 1001)

    return order_id


async def create_cancel_request():

    order_id = await create_started_deal()

    request_id = await db.request_cancellation(
        order_id,
        2001,
        "Участник не отвечает"
    )

    assert request_id is not None

    return order_id, request_id

async def test_create_cancellation():

    order_id, request_id = await create_cancel_request()

    request = await db.get_cancellation(order_id)

    assert request is not None
    assert request["id"] == request_id
    assert request["status"] == "pending"
    assert request["requester_id"] == 2001


async def test_duplicate_cancellation():

    order_id, _ = await create_cancel_request()

    result = await db.request_cancellation(
        order_id,
        1001,
        "Повторный запрос"
    )

    assert result is None


async def test_accept_cancellation():

    order_id, request_id = await create_cancel_request()

    result = await db.resolve_cancellation(
        request_id,
        1001,
        "accepted"
    )

    assert result is not None

    deal = await db.get_deal(order_id)

    assert deal["status"] == "cancelled"

    assert await db.get_cancellation(order_id) is None


async def test_reject_cancellation():

    order_id, request_id = await create_cancel_request()

    result = await db.resolve_cancellation(
        request_id,
        1001,
        "rejected"
    )

    assert result is not None

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"

    assert await db.get_cancellation(order_id) is None


async def test_withdraw_cancellation():

    order_id, request_id = await create_cancel_request()

    result = await db.resolve_cancellation(
        request_id,
        2001,
        "withdrawn"
    )

    assert result is not None

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"

    assert await db.get_cancellation(order_id) is None

async def test_cannot_accept_own_request():

    order_id, request_id = await create_cancel_request()

    result = await db.resolve_cancellation(
        request_id,
        2001,
        "accepted"
    )

    assert result is None

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"


async def test_cannot_withdraw_foreign_request():

    order_id, request_id = await create_cancel_request()

    result = await db.resolve_cancellation(
        request_id,
        1001,
        "withdrawn"
    )

    assert result is None

    request = await db.get_cancellation(order_id)

    assert request is not None


async def test_outsider_cannot_cancel():

    order_id, request_id = await create_cancel_request()

    result = await db.resolve_cancellation(
        request_id,
        9999,
        "accepted"
    )

    assert result is None

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"


async def test_outsider_cannot_create_request():

    order_id = await create_started_deal()

    result = await db.request_cancellation(
        order_id,
        9999,
        "Чужая сделка"
    )

    assert result is None

async def change_request_time(
    request_id,
    hours
):

    async with db.get_db() as connection:

        await connection.execute("""
            UPDATE cancellation_requests

            SET created_at = datetime('now', ?)

            WHERE id = ?

        """, (
            f"-{hours} hours",
            request_id
        ))

        await connection.commit()


async def simulate_delivered_reminder(request_id):

    async with db.get_db() as connection:

        await connection.execute("""
            UPDATE cancellation_requests

            SET reminder_sent = 1,
                reminder_at = datetime('now', '-25 hours')

            WHERE id = ?

        """, (request_id,))

        await connection.commit()

async def test_reminder_before_24_hours():

    _, request_id = await create_cancel_request()

    await change_request_time(request_id, 23)

    requests = await db.get_due_reminders()

    assert len(requests) == 0


async def test_reminder_after_24_hours():

    _, request_id = await create_cancel_request()

    await change_request_time(request_id, 25)

    requests = await db.get_due_reminders()

    assert len(requests) == 1

    assert requests[0]["id"] == request_id


async def test_reminder_not_repeated():

    _, request_id = await create_cancel_request()

    await change_request_time(request_id, 25)

    await db.mark_cancellation_reminder(
        request_id,
        True
    )

    requests = await db.get_due_reminders()

    assert len(requests) == 0

async def test_no_early_auto_cancellation():

    order_id, request_id = await create_cancel_request()

    await change_request_time(request_id, 47)

    await simulate_delivered_reminder(request_id)

    results = await db.process_expired_cancellations()

    assert len(results) == 0

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"


async def test_automatic_cancellation():

    order_id, request_id = await create_cancel_request()

    await change_request_time(request_id, 49)

    await simulate_delivered_reminder(request_id)

    results = await db.process_expired_cancellations()

    assert len(results) == 1

    assert results[0]["auto_cancelled"] is True

    deal = await db.get_deal(order_id)

    assert deal["status"] == "cancelled"


async def test_no_reminder_no_auto_cancel():

    order_id, request_id = await create_cancel_request()

    await change_request_time(request_id, 49)

    results = await db.process_expired_cancellations()

    assert len(results) == 0

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"

    request = await db.get_cancellation(order_id)

    assert request is not None

    reminders = await db.get_due_reminders()

    assert reminders[0]["id"] == request_id

async def test_submitted_work_protected():

    order_id, request_id = await create_cancel_request()

    assert await db.submit_deal(order_id, 1001)

    await change_request_time(request_id, 49)

    await simulate_delivered_reminder(request_id)

    results = await db.process_expired_cancellations()

    assert len(results) == 1

    assert results[0]["auto_cancelled"] is False

    deal = await db.get_deal(order_id)

    assert deal["status"] == "submitted"


async def test_returned_work_protected():

    order_id, request_id = await create_cancel_request()

    assert await db.submit_deal(order_id, 1001)

    assert await db.return_deal(order_id, 2001)

    await change_request_time(request_id, 49)

    await simulate_delivered_reminder(request_id)

    results = await db.process_expired_cancellations()

    assert len(results) == 1

    assert results[0]["auto_cancelled"] is False

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"

    assert deal["ever_submitted"] == 1

async def test_completion_closes_cancellation():

    order_id, request_id = await create_cancel_request()

    assert await db.submit_deal(order_id, 1001)

    assert await db.complete_deal(order_id, 2001)

    deal = await db.get_deal(order_id)

    assert deal["status"] == "completed"

    assert await db.get_cancellation(order_id) is None

    await change_request_time(request_id, 49)

    results = await db.process_expired_cancellations()

    assert len(results) == 0

async def test_late_reminder_protection():

    order_id, request_id = await create_cancel_request()

    await change_request_time(request_id, 72)

    await db.mark_cancellation_reminder(
        request_id, True
    )

    results = await db.process_expired_cancellations()

    assert len(results) == 0

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"


async def test_failed_reminder_no_auto_cancel():

    order_id, request_id = await create_cancel_request()

    await change_request_time(request_id, 49)

    await db.mark_cancellation_reminder(
        request_id, False
    )

    results = await db.process_expired_cancellations()

    assert len(results) == 1

    assert results[0]["auto_cancelled"] is False

    deal = await db.get_deal(order_id)

    assert deal["status"] == "in_progress"