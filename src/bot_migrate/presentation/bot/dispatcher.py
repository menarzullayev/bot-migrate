from aiogram import Dispatcher

from bot_migrate.infrastructure.container import Container
from bot_migrate.presentation.bot.handlers import admin, business


def create_dispatcher(container: Container) -> Dispatcher:
    """New routers each time: an aiogram router can be attached to one parent only."""
    dispatcher = Dispatcher(
        config=container.config,
        connections=container.connections,
        resolve_emoji_id=container.resolve_emoji_id,
        translate=container.translate,
    )
    dispatcher.include_routers(business.create_router(), admin.create_router())
    return dispatcher
