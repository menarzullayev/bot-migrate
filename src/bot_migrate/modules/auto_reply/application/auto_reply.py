import logging

from bot_migrate.modules.auto_reply.application.connections import Connections
from bot_migrate.modules.auto_reply.application.ports import ConfigStore

log = logging.getLogger("migrate")


def reply_for(
    config: ConfigStore,
    connections: Connections,
    *,
    connection_id: str,
    sender_id: int,
    chat_id: int,
) -> str | None:
    """The auto-reply for a business message, or None when it must stay unanswered."""
    cfg = config.load()

    # Akkount egasi o'zi yozgan xabarga javob bermaymiz
    owner_id = connections.owners.get(connection_id)
    if owner_id and sender_id == owner_id:
        return None

    if sender_id in set(cfg["exclude_ids"]):
        log.info("skip exclude user=%s chat=%s", sender_id, chat_id)
        return None

    text: str = (cfg.get("reply_text") or "").strip()
    if not text:
        log.warning("reply_text empty — skip")
        return None
    return text
