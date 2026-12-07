"""Composition root: the only place that picks concrete implementations."""

from dataclasses import dataclass
from functools import partial
from pathlib import Path

from bot_migrate.domain.locale import Locale
from bot_migrate.i18n import Translator
from bot_migrate.modules.auto_reply.application.connections import Connections
from bot_migrate.modules.auto_reply.application.ports import ConfigStore
from bot_migrate.modules.auto_reply.domain.branding import ResolveEmojiId
from bot_migrate.modules.auto_reply.domain.settings import default_config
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
    translate: Translator


def build_container(data_dir: Path) -> Container:
    translate = Translator()
    defaults = partial(default_config, partial(translate, Locale.UZ))
    return Container(
        translate=translate,
        config=JsonConfigStore(data_dir / "config.json", defaults),
        connections=Connections(JsonStateStore(data_dir / "state.json")),
        resolve_emoji_id=load_resolve_emoji_id(),
    )
