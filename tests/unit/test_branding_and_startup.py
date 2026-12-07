from pathlib import Path
from unittest.mock import AsyncMock

import pytest
from aiogram import Bot, Dispatcher

from bot_migrate.modules.auto_reply.domain.branding import brand_html
from bot_migrate.modules.auto_reply.infrastructure.emoji_base import load_resolve_emoji_id
from bot_migrate.runtime.bot import main


def test_brand_html_escapes_without_emoji_base() -> None:
    assert brand_html("✅ <a>", None) == "✅ &lt;a&gt;"
    assert brand_html("", None) == ""


def test_brand_html_wraps_known_glyphs_longest_first() -> None:
    ids = {"✅": "1", "✅️": "2"}

    assert brand_html("✅️<✅", ids.get) == (
        '<tg-emoji emoji-id="2">✅️</tg-emoji>&lt;<tg-emoji emoji-id="1">✅</tg-emoji>'
    )
    assert brand_html("✅ &", lambda _: None) == "✅ &amp;"


def test_emoji_base_is_loaded_from_its_file(tmp_path: Path) -> None:
    module = tmp_path / "emoji_base.py"
    module.write_text("def resolve_emoji_id(glyph):\n    return '7'\n", encoding="utf-8")

    resolve = load_resolve_emoji_id(module)

    assert resolve is not None
    assert resolve("✅") == "7"
    assert load_resolve_emoji_id(tmp_path / "missing.py") is None


@pytest.fixture(autouse=True)
def _keep_pytest_logging(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("bot_migrate.runtime.bot.configure_logging", lambda: None)
    for name in ("HC_PING_KEY", "SENTRY_DSN"):
        monkeypatch.delenv(name, raising=False)


async def test_main_needs_a_token(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("BOT_TOKEN", " ")

    with pytest.raises(SystemExit):
        await main()


async def test_main_polls_only_the_needed_updates(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("BOT_TOKEN", "42:TEST")
    monkeypatch.setattr(Bot, "get_me", AsyncMock())
    polling = AsyncMock()
    monkeypatch.setattr(Dispatcher, "start_polling", polling)

    await main()

    assert polling.await_args is not None
    assert polling.await_args.kwargs["allowed_updates"] == [
        "message",
        "business_connection",
        "business_message",
    ]
