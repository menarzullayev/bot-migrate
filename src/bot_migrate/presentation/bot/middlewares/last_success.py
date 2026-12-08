from aiogram import Bot
from aiogram.client.session.middlewares.base import (
    BaseRequestMiddleware,
    NextRequestMiddlewareType,
)
from aiogram.methods import Response, TelegramMethod
from aiogram.methods.base import TelegramType

from bot_migrate.infrastructure.observability import metrics
from bot_migrate.infrastructure.observability.heartbeat import LastSuccess


class TrackLastSuccess(BaseRequestMiddleware):
    def __init__(self, last: LastSuccess) -> None:
        self._last = last

    async def __call__(
        self,
        make_request: NextRequestMiddlewareType[TelegramType],
        bot: Bot,
        method: TelegramMethod[TelegramType],
    ) -> Response[TelegramType]:
        name = type(method).__name__
        try:
            response = await make_request(bot, method)
        except Exception:
            metrics.TELEGRAM_CALLS.labels(method=name, outcome="error").inc()
            raise
        self._last.mark()
        metrics.TELEGRAM_CALLS.labels(method=name, outcome="ok").inc()
        return response
