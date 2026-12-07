"""Composition root: the only place that picks concrete implementations."""

from dataclasses import dataclass
from pathlib import Path

from bot_migrate.modules.auto_reply.application.connections import Connections
from bot_migrate.modules.auto_reply.application.ports import ConfigStore
from bot_migrate.modules.auto_reply.domain.branding import ResolveEmojiId
from bot_migrate.modules.auto_reply.infrastructure.emoji_base import load_resolve_emoji_id
from bot_migrate.modules.auto_reply.infrastructure.json_store import (
    JsonConfigStore,
    JsonStateStore,
)


@dataclass(frozen=True, slots=True)
class Container:
    config: ConfigStore
    connections: Connections
    resolve_emoji_id: ResolveEmojiId | None


def build_container(data_dir: Path) -> Container:
    return Container(
        config=JsonConfigStore(data_dir / "config.json"),
        connections=Connections(JsonStateStore(data_dir / "state.json")),
        resolve_emoji_id=load_resolve_emoji_id(),
    )
