
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from aiohttp import web

from app.config import BOT_TOKEN, NOTIFY_HTTP_PORT, NOTIFY_TOKEN, PROXY_URL
from app.database.db import init_db, close_db
from app.notify_api import create_notify_app

from app.handlers import (
    start,
    expenses,
    reports,
    calendar,
    shopping,
    discount_cards,
    tasks,
    events,
    pets,
    utilities,
)

from app.utils.access import AccessMiddleware


async def main():
    if not BOT_TOKEN:
        raise ValueError("BOT_TOKEN не указан в .env")

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(message)s"
    )

    session = AiohttpSession(proxy=PROXY_URL)

    if PROXY_URL:
        session._connector_init["ssl"] = False

    bot = Bot(
        token=BOT_TOKEN,
        session=session,
        default=DefaultBotProperties(
            parse_mode=ParseMode.HTML
        )
    )

    dp = Dispatcher()

    dp.message.outer_middleware(AccessMiddleware())
    dp.callback_query.outer_middleware(AccessMiddleware())

    dp.include_router(start.router)
    dp.include_router(expenses.router)
    dp.include_router(reports.router)
    dp.include_router(calendar.router)
    dp.include_router(shopping.router)
    dp.include_router(discount_cards.router)
    dp.include_router(events.router)
    dp.include_router(tasks.router)
    dp.include_router(pets.router)
    dp.include_router(utilities.router)

    runner = web.AppRunner(create_notify_app(bot))
    await runner.setup()
    site = web.TCPSite(runner, "0.0.0.0", NOTIFY_HTTP_PORT)

    try:
        await init_db()
        await site.start()

        logging.info("Bot started")
        logging.info("Notify HTTP: 0.0.0.0:%s", NOTIFY_HTTP_PORT)
        if not NOTIFY_TOKEN:
            logging.warning("NOTIFY_TOKEN пуст — ручка /notify будет отвечать 401")
        logging.info(
            "Proxy: %s",
            "enabled" if PROXY_URL else "disabled"
        )

        await dp.start_polling(bot)

    finally:
        await runner.cleanup()
        await bot.session.close()
        await close_db()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        pass
