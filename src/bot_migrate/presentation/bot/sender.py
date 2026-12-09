from typing import Any

from aiogram import Bot
from aiogram.enums import ParseMode

from bot_migrate.infrastructure.resilience.retry import external_retry
from bot_migrate.modules.auto_reply.domain.branding import ResolveEmojiId, brand_html


@external_retry()
async def send_branded(
    bot: Bot,
    chat_id: int,
    text: str,
    resolve_emoji_id: ResolveEmojiId | None,
    *,
    business_connection_id: str | None = None,
) -> None:
    kwargs: dict[str, Any] = {
        "chat_id": chat_id,
        "text": brand_html(text, resolve_emoji_id),
        "parse_mode": ParseMode.HTML,
    }
    if business_connection_id:
        kwargs["business_connection_id"] = business_connection_id
    await bot.send_message(**kwargs)
