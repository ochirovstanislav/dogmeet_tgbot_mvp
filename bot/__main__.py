"""
Точка входа: long polling (aiogram) + PostgreSQL.

Запуск из корня репозитория:
  python -m bot
"""

from __future__ import annotations

import asyncio
import logging
import sys

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.fsm.storage.memory import MemoryStorage

from bot.config import get_bot_token, get_database_url
from bot.db.pool import close_pool, create_pool
from bot.db.schema import ensure_schema
from bot.handlers import register_handlers
from bot.middlewares.db import DbPoolMiddleware

log = logging.getLogger(__name__)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)


async def _run() -> None:
    token = get_bot_token()
    dsn = get_database_url()
    pool = None
    try:
        try:
            pool = await create_pool(dsn)
            await ensure_schema(pool)
        except Exception as e:
            log.exception(
                "Не удалось подключиться к PostgreSQL или применить схему. "
                "Проверьте DATABASE_URL (сервис Postgres в том же проекте Railway, "
                "ссылка по private/public network) и логи ниже."
            )
            raise SystemExit(1) from e

        bot = Bot(
            token=token,
            default=DefaultBotProperties(parse_mode=ParseMode.HTML),
        )
        dp = Dispatcher(storage=MemoryStorage())
        dp.update.middleware(DbPoolMiddleware(pool))
        register_handlers(dp)

        await dp.start_polling(bot)
    finally:
        if pool is not None:
            await close_pool(pool)


def main() -> None:
    try:
        asyncio.run(_run())
    except KeyboardInterrupt:
        sys.exit(0)


if __name__ == "__main__":
    main()
