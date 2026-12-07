"""Admin changes to the settings."""

from bot_migrate.modules.auto_reply.application.ports import ConfigStore


def is_admin(config: ConfigStore, user_id: int | None) -> bool:
    if user_id is None:
        return False
    return user_id in set(config.load()["admin_ids"])


def set_reply_text(config: ConfigStore, text: str) -> None:
    cfg = config.load()
    cfg["reply_text"] = text
    config.save(cfg)


def excluded_ids(config: ConfigStore) -> list[int]:
    return [int(x) for x in config.load()["exclude_ids"]]


def set_excluded(config: ConfigStore, user_id: int, *, excluded: bool) -> bool:
    """Add or remove an id; False when there was nothing to change."""
    cfg = config.load()
    ids = [int(x) for x in cfg["exclude_ids"]]
    if (user_id in ids) is excluded:
        return False
    cfg["exclude_ids"] = [*ids, user_id] if excluded else [x for x in ids if x != user_id]
    config.save(cfg)
    return True
