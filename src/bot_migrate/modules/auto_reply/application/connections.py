import logging
from typing import Literal

from bot_migrate.modules.auto_reply.application.ports import StateStore

log = logging.getLogger("migrate")

ChangeKind = Literal["connect", "settings_update", "disconnect"]


class Connections:
    """Business connections: an in-memory owner cache and the persisted enabled owners."""

    def __init__(self, state: StateStore) -> None:
        self._state = state
        # connection_id -> owner_user_id
        self.owners: dict[str, int] = {}

    def apply(self, connection_id: str, owner_id: int, *, enabled: bool) -> ChangeKind:
        state = self._state.load()
        enabled_owners: dict[str, str] = state.setdefault("enabled_owners", {})
        owner_key = str(owner_id)
        was_enabled = owner_key in enabled_owners

        if enabled:
            self.owners[connection_id] = owner_id
            enabled_owners[owner_key] = connection_id
            self._state.save(state)
            log.info(
                "business_connection ENABLED id=%s owner=%s was=%s",
                connection_id,
                owner_id,
                was_enabled,
            )
            return "settings_update" if was_enabled else "connect"

        self.owners.pop(connection_id, None)
        if was_enabled:
            enabled_owners.pop(owner_key, None)
            self._state.save(state)
        log.info("business_connection DISABLED id=%s owner=%s", connection_id, owner_id)
        return "disconnect"
