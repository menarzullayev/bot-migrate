"""Long-polling process. config.json, state.json and .env live in the working directory."""

import asyncio
import logging
import os
from pathlib import Path

from aiogram import Bot
from dotenv import load_dotenv

from bot_migrate.infrastructure.container import build_container
from bot_migrate.presentation.bot.dispatcher import create_dispatcher

log = logging.getLogger("migrate")


async def main() -> None:
    data_dir = Path.cwd()
    load_dotenv(data_dir / ".env")
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("BOT_TOKEN .env da yo‘q")

    bot = Bot(token=token)
    dp = create_dispatcher(build_container(data_dir))

    me = await bot.get_me()
    log.info(
        "starting @%s id=%s can_connect_to_business=%s",
        me.username,
        me.id,
        getattr(me, "can_connect_to_business", None),
    )
    # Faqat kerakli update turlari
    await dp.start_polling(
        bot,
        allowed_updates=[
            "message",
            "business_connection",
            "business_message",
        ],
    )


def run() -> None:
    asyncio.run(main())
