import importlib.util
import logging
from pathlib import Path

from bot_migrate.modules.auto_reply.domain.branding import ResolveEmojiId

log = logging.getLogger("migrate")

EMOJI_BASE_PY = Path("/home/nsn/Telegram/tezkinobot/platform/backend/app/tgbot/emoji_base.py")


def load_resolve_emoji_id(path: Path = EMOJI_BASE_PY) -> ResolveEmojiId | None:
    """tezkinobot emoji_base.resolve_emoji_id — yo‘q bo‘lsa None."""
    try:
        spec = importlib.util.spec_from_file_location("migrate_emoji_base", path)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return getattr(mod, "resolve_emoji_id", None)
    except Exception:
        log.exception("emoji_base yuklanmadi")
        return None
