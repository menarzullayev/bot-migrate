from collections.abc import Callable
from typing import Any


def default_config(text: Callable[[str], str]) -> dict[str, Any]:
    """The settings of a fresh install; `text` looks a default text up by its key."""
    return {
        "reply_text": text("default-reply-text"),
        "exclude_ids": [987068604, 1461542923, 142876399],
        "admin_ids": [1396503733, 1808327630],
        "connect_text": text("default-connect-text"),
        "disconnect_text": text("default-disconnect-text"),
        "settings_update_text": text("default-settings-update-text"),
    }
