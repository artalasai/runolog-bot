"""
Bot entry point for runolog-bot.
"""

import asyncio
import logging
import socket
from aiohttp.resolver import AsyncResolver
from aiohttp.abc import AbstractResolver
from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram.enums import ParseMode

from config import config
from database import init_db

logger = logging.getLogger(__name__)


class TelegramDNSResolver(AbstractResolver):
    def __init__(self, ip: str):
        self._real = AsyncResolver()
        self._ip = ip

    async def resolve(self, host, port, family):
        if host == "api.telegram.org":
            return [{"hostname": host, "host": self._ip, "port": port,
                     "family": socket.AF_INET, "proto": 0}]
        return await self._real.resolve(host, port, family)

    async def close(self):
        await self._real.close()


def create_session():
    session = AiohttpSession()
    if config.telegram_api_ip:
        session._connector_init["resolver"] = TelegramDNSResolver(config.telegram_api_ip)
        session._connector_init["family"] = socket.AF_INET
        session._connector_init["force_close"] = True
    if config.proxy_url:
        from aiohttp_socks import ProxyConnector
        session._connector_type = lambda **kw: ProxyConnector.from_url(config.proxy_url)
    return session


async def main():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )
    logger.info("Starting runolog-bot...")

    bot = Bot(
        token=config.bot_token,
        default=DefaultBotProperties(parse_mode=ParseMode.MARKDOWN),
        session=create_session(),
    )
    dp = Dispatcher()

    # ─── Регистрация роутеров ────────────────────────────────────
    from handlers.start import start_router
    from handlers.cards import cards_router
    from handlers.spread import spread_router
    from handlers.learning import learning_router
    from handlers.games import games_router
    from handlers.daily import daily_router
    from handlers.profile import profile_router
    from handlers.premium import premium_router
    from handlers.masters import masters_router
    from handlers.admin import admin_router

    dp.include_routers(
        start_router,
        cards_router,
        spread_router,
        learning_router,
        games_router,
        daily_router,
        profile_router,
        premium_router,
        masters_router,
        admin_router,
    )

    await init_db()
    await bot.delete_webhook(drop_pending_updates=True)
    logger.info("Bot is running!")

    try:
        await dp.start_polling(bot, timeout=30, none_stop=True)
    finally:
        await bot.session.close()
        logger.info("Bot stopped.")


if __name__ == "__main__":
    asyncio.run(main())
