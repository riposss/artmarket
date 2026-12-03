from datetime import datetime, timezone
from unittest.mock import AsyncMock

from aiogram.types import Message, Chat, User

from middlewares.private import PrivateChatMiddleware
from middlewares.navigation import NavigationMiddleware
from middlewares.antispam import AntiSpamMiddleware

from keyboards.main_menu import main_menu


def create_message(
    text="Тест",
    chat_type="private"
):

    return Message(
        message_id=1,
        date=datetime.now(timezone.utc),
        chat=Chat(
            id=1001,
            type=chat_type
        ),
        from_user=User(
            id=1001,
            is_bot=False,
            first_name="Test"
        ),
        text=text
    )


async def test_private_chat_allowed():

    middleware = PrivateChatMiddleware()

    handler = AsyncMock()

    event = create_message()

    await middleware(handler, event, {})

    handler.assert_awaited_once()


async def test_group_chat_blocked():

    middleware = PrivateChatMiddleware()

    handler = AsyncMock()

    event = create_message(
        chat_type="group"
    )

    await middleware(handler, event, {})

    handler.assert_not_awaited()


async def test_navigation_clears_state():

    middleware = NavigationMiddleware()

    handler = AsyncMock()

    state = AsyncMock()

    event = create_message(
        text=main_menu.keyboard[0][0].text
    )

    data = {
        "state": state,
        "raw_state": "ArtistProfile:nickname"
    }

    await middleware(
        handler,
        event,
        data
    )

    state.clear.assert_awaited_once()

    assert data["raw_state"] is None

    handler.assert_awaited_once()


async def test_normal_message_keeps_state():

    middleware = NavigationMiddleware()

    handler = AsyncMock()

    state = AsyncMock()

    event = create_message(
        text="Мой псевдоним"
    )

    data = {
        "state": state,
        "raw_state": "ArtistProfile:nickname"
    }

    await middleware(
        handler,
        event,
        data
    )

    state.clear.assert_not_awaited()

    assert data["raw_state"] == "ArtistProfile:nickname"


async def test_antispam():

    middleware = AntiSpamMiddleware(
        limit=3,
        interval=60
    )

    handler = AsyncMock()

    event = create_message()

    for _ in range(10):

        await middleware(
            handler,
            event,
            {}
        )

    assert handler.await_count == 3