"""Long-polling process. config.json, state.json and .env live in the working directory."""

import asyncio
import logging
import os
from pathlib import Path

from aiogram import Bot

from bot_migrate.config import Settings
from bot_migrate.infrastructure.container import build_container
from bot_migrate.infrastructure.observability.errors import init_error_reporting
from bot_migrate.infrastructure.observability.heartbeat import LastSuccess, heartbeat
from bot_migrate.infrastructure.observability.logging import configure_logging
from bot_migrate.infrastructure.observability.probes import start_server, state_file_ok
from bot_migrate.presentation.bot.dispatcher import create_dispatcher
from bot_migrate.presentation.bot.middlewares.last_success import TrackLastSuccess

log = logging.getLogger("migrate")


async def main() -> None:
    data_dir = Path.cwd()
    settings = Settings(_env_file=data_dir / ".env")
    configure_logging()
    token = settings.bot_token.get_secret_value().strip()
    if not token:
        raise SystemExit("BOT_TOKEN .env da yo‘q")

    init_error_reporting(settings.sentry_dsn.get_secret_value(), settings.environment)
    bot = Bot(token=token)
    last_success = LastSuccess()
    bot.session.middleware(TrackLastSuccess(last_success))
    dp = create_dispatcher(build_container(data_dir))

    async with heartbeat(settings.hc_ping_key.get_secret_value(), last_success):
        me = await bot.get_me()
        probes = await start_server(
            last_success,
            lambda: state_file_ok(data_dir / "state.json"),
            port=None,
            env_port=os.environ.get("MIGRATE_HEALTH_PORT"),
        )
        log.info(
            "starting @%s id=%s can_connect_to_business=%s",
            me.username,
            me.id,
            getattr(me, "can_connect_to_business", None),
        )
        # Faqat kerakli update turlari
        try:
            await dp.start_polling(
                bot,
                allowed_updates=[
                    "message",
                    "business_connection",
                    "business_message",
                ],
            )
        finally:
            await probes.cleanup()


def run() -> None:
    asyncio.run(main())
