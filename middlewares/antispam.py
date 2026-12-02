import time

from collections import deque
from aiogram import BaseMiddleware
from aiogram.types import CallbackQuery, Message


class AntiSpamMiddleware(BaseMiddleware):

    def __init__(self, limit=8, interval=5):

        self.limit = limit
        self.interval = interval
        self.requests = {}
        self.last_cleanup = time.monotonic()

    async def __call__(self, handler, event, data):

        user = getattr(event, "from_user", None)

        if user is None:
            return await handler(event, data)

        user_id = user.id
        now = time.monotonic()

        if now - self.last_cleanup >= 60:

            self.requests = {
                uid: history
                for uid, history in self.requests.items()
                if history and now - history[-1] < self.interval
            }

            self.last_cleanup = now

        history = self.requests.setdefault(
            user_id, deque()
        )

        while history and now - history[0] >= self.interval:
            history.popleft()

        if len(history) >= self.limit:

            if isinstance(event, CallbackQuery):

                await event.answer(
                    "Слишком много действий. Попробуйте чуть позже."
                )

            return

        history.append(now)

        return await handler(event, data)