from unittest.mock import AsyncMock

import bot as app
import pytest
from aiogram import Bot, Dispatcher


def test_brand_html_escapes_without_emoji_base(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(app, "_resolve_emoji_id", None)

    assert app.brand_html("✅ <a>") == "✅ &lt;a&gt;"
    assert app.brand_html("") == ""


def test_brand_html_wraps_known_glyphs_longest_first(monkeypatch: pytest.MonkeyPatch) -> None:
    ids = {"✅": "1", "✅️": "2"}
    monkeypatch.setattr(app, "_resolve_emoji_id", ids.get)

    assert app.brand_html("✅️<✅") == (
        '<tg-emoji emoji-id="2">✅️</tg-emoji>&lt;<tg-emoji emoji-id="1">✅</tg-emoji>'
    )
    monkeypatch.setattr(app, "_resolve_emoji_id", lambda _: None)
    assert app.brand_html("✅ &") == "✅ &amp;"


async def test_main_needs_a_token(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", " ")

    with pytest.raises(SystemExit):
        await app.main()


async def test_main_polls_only_the_needed_updates(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("BOT_TOKEN", "42:TEST")
    monkeypatch.setattr(Bot, "get_me", AsyncMock())
    polling = AsyncMock()
    monkeypatch.setattr(Dispatcher, "start_polling", polling)
    monkeypatch.setattr(Dispatcher, "include_router", lambda *_: None)

    await app.main()

    assert polling.await_args is not None
    assert polling.await_args.kwargs["allowed_updates"] == [
        "message",
        "business_connection",
        "business_message",
    ]
