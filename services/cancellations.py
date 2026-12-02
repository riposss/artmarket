import asyncio
import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from config import ADMIN_ID

from database.db import (
    get_due_reminders,
    mark_cancellation_reminder,
    process_expired_cancellations
)

from keyboards.cancellations import cancellation_menu

from handlers.applications import send_notification


CHECK_INTERVAL = 60


async def send_cancellation_reminders(bot: Bot):

    requests = await get_due_reminders()

    for request in requests:

        other_user = (
            request["artist_id"]

            if request["requester_id"]
            == request["customer_id"]

            else request["customer_id"]
        )

        try:

            await bot.send_message(

                chat_id=other_user,

                text=(
                    "⏰ Напоминание об отмене сделки\n\n"

                    f"📦 Сделка #{request['order_id']}\n"

                    f"📝 Причина: {request['reason']}\n\n"

                    "Вы ещё не ответили на запрос.\n\n"

                    "При отсутствии ответа сделка может "
                    "быть автоматически отменена не ранее "
                    "чем через 24 часа, если работа "
                    "ещё не передавалась через бота."
                ),

                reply_markup=cancellation_menu(
                    request["id"],
                    is_requester=False
                )
            )

        except TelegramAPIError as error:

            logging.warning(
                "Не удалось отправить напоминание "
                "для запроса %s: %s",
                request["id"],
                error
            )

            await mark_cancellation_reminder(
                request["id"],
                False
            )

        else:

            await mark_cancellation_reminder(
                request["id"],
                True
            )


async def handle_expired_cancellations(bot: Bot):

    results = await process_expired_cancellations()

    for request in results:

        order_id = request["order_id"]

        if request["auto_cancelled"]:

            text = (
                f"❌ Сделка #{order_id} "
                "автоматически отменена.\n\n"

                "Срок ожидания ответа истёк.\n\n"

                "Финансовые вопросы участники "
                "решают самостоятельно."
            )

        else:

            text = (
                f"⚠️ Срок ожидания ответа "
                f"по сделке #{order_id} истёк.\n\n"

                "Автоматическая отмена невозможна.\n"

                "Сделка остаётся активной.\n\n"

                "Администрация может проверить запрос "
                "по номеру сделки."
            )

            await send_notification(
                bot,
                ADMIN_ID,

                f"🚨 Требуется помощь со сделкой #{order_id}\n\n"

                f"Заказчик: {request['customer_id']}\n"

                f"Художник: {request['artist_id']}\n"

                f"Инициатор: {request['requester_id']}\n"

                f"Причина: {request['reason']}\n"

                f"Статус: {request['order_status']}\n"

                f"Работа передавалась: "
                f"{request['ever_submitted']}\n"

                f"Напоминание отправлено: "
                f"{request['reminder_sent']}"
            )

        await send_notification(
            bot,
            request["customer_id"],
            text
        )

        await send_notification(
            bot,
            request["artist_id"],
            text
        )

        logging.info(
            "Обработан истёкший запрос %s, "
            "автоматическая отмена: %s",
            request["id"],
            request["auto_cancelled"]
        )


async def cancellation_worker(bot: Bot):

    logging.info(
        "Сервис автоматической отмены запущен"
    )

    while True:

        try:

            await send_cancellation_reminders(bot)

            await handle_expired_cancellations(bot)

        except asyncio.CancelledError:
            raise

        except Exception:

            logging.exception(
                "Ошибка сервиса автоматической отмены"
            )

        await asyncio.sleep(CHECK_INTERVAL)