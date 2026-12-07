import logging

from aiogram import Bot, Router
from aiogram.types import BusinessConnection, Message

from bot_migrate.modules.auto_reply.application.auto_reply import reply_for
from bot_migrate.modules.auto_reply.application.connections import Connections
from bot_migrate.modules.auto_reply.application.ports import ConfigStore
from bot_migrate.modules.auto_reply.domain.branding import ResolveEmojiId
from bot_migrate.presentation.bot.sender import send_branded

log = logging.getLogger("migrate")


async def on_business_connection(
    bc: BusinessConnection,
    bot: Bot,
    config: ConfigStore,
    connections: Connections,
    resolve_emoji_id: ResolveEmojiId | None,
) -> None:
    """Ulagan odamga ulanish/uzilish/sozlama yangilanishi haqida xabar."""
    owner_id = bc.user.id if bc.user else 0
    notify_chat_id = getattr(bc, "user_chat_id", None) or owner_id
    cfg = config.load()
    kind = connections.apply(bc.id, owner_id, enabled=bc.is_enabled)
    text = (cfg.get(f"{kind}_text") or "").strip()

    if not text or not notify_chat_id:
        return
    try:
        await send_branded(bot, notify_chat_id, text, resolve_emoji_id)
        log.info("notified user=%s kind=%s", notify_chat_id, kind)
    except Exception:
        log.exception(
            "notify failed user=%s kind=%s (botga /start yozilganmi?)",
            notify_chat_id,
            kind,
        )


async def on_business_message(
    msg: Message,
    bot: Bot,
    config: ConfigStore,
    connections: Connections,
    resolve_emoji_id: ResolveEmojiId | None,
) -> None:
    """Har bir yangi shaxsiy Business DM ga avto-javob (exclude dan tashqari)."""
    if msg.chat is None or msg.chat.type != "private":
        return
    if not msg.business_connection_id:
        return
    if msg.from_user is None or msg.from_user.is_bot:
        return

    sender_id = msg.from_user.id
    text = reply_for(
        config,
        connections,
        connection_id=msg.business_connection_id,
        sender_id=sender_id,
        chat_id=msg.chat.id,
    )
    if text is None:
        return

    try:
        await send_branded(
            bot,
            msg.chat.id,
            text,
            resolve_emoji_id,
            business_connection_id=msg.business_connection_id,
        )
        log.info("replied user=%s chat=%s", sender_id, msg.chat.id)
    except Exception:
        log.exception("reply failed user=%s chat=%s", sender_id, msg.chat.id)


def create_router() -> Router:
    router = Router(name="business")
    router.business_connection.register(on_business_connection)
    router.business_message.register(on_business_message)
    return router
