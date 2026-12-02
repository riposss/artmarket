import asyncio
import logging

from utils.logger import setup_logging
from aiogram import Bot, Dispatcher

from aiogram.fsm.storage.memory import (
    MemoryStorage,
    SimpleEventIsolation
)

from config import BOT_TOKEN

from middlewares.access import AccessMiddleware
from middlewares.antispam import AntiSpamMiddleware
from middlewares.rules import RulesMiddleware

from handlers import (
    start,
    profile,
    portfolio,
    catalog,
    favorites,
    orders,
    applications,
    deals,
    reviews,
    gallery,
    admin,
    reports,
    rules
)

from database.db import init_db


async def main():

    setup_logging()

    bot = Bot(token=BOT_TOKEN)

    dp = Dispatcher(
        storage=MemoryStorage(),
        events_isolation=SimpleEventIsolation()
    )

    await init_db()

    # Защита от спама
    antispam = AntiSpamMiddleware(
        limit=8,
        interval=5
    )

    dp.message.outer_middleware(antispam)
    dp.callback_query.outer_middleware(antispam)

    # Проверка блокировки
    dp.message.outer_middleware(
        AccessMiddleware()
    )

    dp.callback_query.outer_middleware(
        AccessMiddleware()
    )

    # Проверка принятия правил
    dp.message.outer_middleware(
        RulesMiddleware()
    )

    dp.callback_query.outer_middleware(
        RulesMiddleware()
    )

    # Подключение обработчиков
    dp.include_router(rules.router)
    dp.include_router(admin.router)
    dp.include_router(start.router)
    dp.include_router(profile.router)
    dp.include_router(portfolio.router)
    dp.include_router(catalog.router)
    dp.include_router(favorites.router)
    dp.include_router(orders.router)
    dp.include_router(applications.router)
    dp.include_router(deals.router)
    dp.include_router(reviews.router)
    dp.include_router(gallery.router)
    dp.include_router(reports.router)

    logging.info("ArtMarket успешно запущен!")

    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())