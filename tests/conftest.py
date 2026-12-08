"""Drive the bot through a real Dispatcher; only the Telegram HTTP session is fake.

The tests see updates going in, API calls coming out and the two JSON files, so they stay the
same when the code moves; only this file knows where the code lives.
"""

import json
import os
from collections.abc import AsyncGenerator
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import pytest
from aiogram import Bot
from aiogram.client.session.base import BaseSession
from aiogram.methods import SendMessage, TelegramMethod
from aiogram.types import Chat, Message, Update, User
from hypothesis import HealthCheck, settings

from bot_migrate.infrastructure import container
from bot_migrate.presentation.bot.dispatcher import create_dispatcher

ADMIN = 1396503733
OWNER = 500
STRANGER = 600
NOW = datetime(2026, 1, 1, tzinfo=UTC)


class FakeSession(BaseSession):
    def __init__(self) -> None:
        super().__init__()
        self.sent: list[SendMessage] = []
        self.fail = False

    async def close(self) -> None:
        return None

    async def make_request(
        self, bot: Bot, method: TelegramMethod[Any], timeout: int | None = None
    ) -> Any:
        assert isinstance(method, SendMessage)
        if self.fail:
            raise RuntimeError("telegram is down")
        self.sent.append(method)
        return Message(message_id=1, date=NOW, chat=Chat(id=1, type="private"))

    async def stream_content(
        self,
        url: str,
        headers: dict[str, Any] | None = None,
        timeout: int = 30,
        chunk_size: int = 65536,
        raise_for_status: bool = True,
    ) -> AsyncGenerator[bytes]:
        yield b""


def user(user_id: int, *, is_bot: bool = False, language: str | None = None) -> User:
    return User(id=user_id, is_bot=is_bot, first_name="x", language_code=language)


class Harness:
    def __init__(self, root: Path) -> None:
        self.root = root
        self.session = FakeSession()
        self.bot = Bot("42:TEST", session=self.session)
        self.dp = create_dispatcher(container.build_container(root))

    @property
    def texts(self) -> list[str]:
        return [m.text for m in self.session.sent]

    def config(self) -> dict[str, Any]:
        data = json.loads((self.root / "config.json").read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        return data

    def state(self) -> dict[str, Any]:
        data = json.loads((self.root / "state.json").read_text(encoding="utf-8"))
        assert isinstance(data, dict)
        return data

    async def feed(self, **update: Any) -> None:
        await self.dp.feed_update(self.bot, Update(update_id=1, **update))

    async def command(self, text: str, sender: int = ADMIN, language: str | None = None) -> None:
        await self.feed(
            message=Message(
                message_id=1,
                date=NOW,
                chat=Chat(id=sender, type="private"),
                from_user=user(sender, language=language),
                text=text,
            )
        )

    async def business_message(
        self,
        sender: int = STRANGER,
        *,
        connection: str | None = "bc1",
        chat_type: str = "private",
        is_bot: bool = False,
    ) -> None:
        await self.feed(
            business_message=Message(
                message_id=1,
                date=NOW,
                chat=Chat(id=sender, type=chat_type),
                from_user=user(sender, is_bot=is_bot),
                business_connection_id=connection,
                text="salom",
            )
        )

    async def connection(self, *, enabled: bool = True, connection: str = "bc1") -> None:
        await self.feed(
            business_connection={
                "id": connection,
                "user": user(OWNER),
                "user_chat_id": OWNER,
                "date": NOW,
                "is_enabled": enabled,
            }
        )


@pytest.fixture
def harness(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Harness:
    monkeypatch.setattr(container, "load_resolve_emoji_id", lambda: None)
    return Harness(tmp_path)


settings.register_profile(
    "ci",
    max_examples=50,
    deadline=None,
    derandomize=True,
    suppress_health_check=[HealthCheck.too_slow],
)
settings.load_profile(os.environ.get("HYPOTHESIS_PROFILE", "ci"))
