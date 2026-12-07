import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import aiohttp
import pytest
import sentry_sdk
from aiogram import Bot
from aiogram.methods import GetMe

from bot_migrate.config import Settings
from bot_migrate.infrastructure.observability import heartbeat as hb
from bot_migrate.infrastructure.observability.errors import init_error_reporting, scrub
from bot_migrate.infrastructure.observability.logging import configure_logging
from bot_migrate.presentation.bot.middlewares.last_success import TrackLastSuccess
from conftest import FakeSession

TOKEN = "1234567890:" + "A" * 35


class FakeHttp:
    def __init__(self, error: Exception | None = None) -> None:
        self.urls: list[str] = []
        self.error = error

    def get(self, url: str) -> FakeHttp:
        self.urls.append(url)
        return self

    async def __aenter__(self) -> FakeHttp:
        if self.error:
            raise self.error
        return self

    async def __aexit__(self, *_: object) -> None:
        return None

    def raise_for_status(self) -> None:
        return None


def test_monitoring_is_off_by_default(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    for name in ("BOT_TOKEN", "HC_PING_KEY", "SENTRY_DSN"):
        monkeypatch.delenv(name, raising=False)

    settings = Settings(_env_file=tmp_path / ".env")

    assert settings.hc_ping_key.get_secret_value() == ""
    assert settings.sentry_dsn.get_secret_value() == ""


def test_settings_read_env_file_and_environment_wins(
    monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    (tmp_path / ".env").write_text("BOT_TOKEN=from-file\nHC_PING_KEY=k\n", encoding="utf-8")
    monkeypatch.setenv("BOT_TOKEN", "from-env")
    monkeypatch.delenv("HC_PING_KEY", raising=False)

    settings = Settings(_env_file=tmp_path / ".env")

    assert settings.bot_token.get_secret_value() == "from-env"
    assert settings.hc_ping_key.get_secret_value() == "k"


def test_health_needs_a_recent_success(monkeypatch: pytest.MonkeyPatch) -> None:
    now = 1000.0
    monkeypatch.setattr("time.monotonic", lambda: now)
    last = hb.LastSuccess()
    assert not last.healthy()
    last.mark()
    assert last.healthy()
    now += hb.STALE_AFTER
    assert not last.healthy()


async def test_only_successful_api_calls_count() -> None:
    session = FakeSession()
    bot = Bot("42:TEST", session=session)
    last = hb.LastSuccess()
    middleware = TrackLastSuccess(last)

    with pytest.raises(RuntimeError):
        await middleware(AsyncMock(side_effect=RuntimeError), bot, GetMe())
    assert not last.healthy()

    await middleware(AsyncMock(), bot, GetMe())
    assert last.healthy()


async def test_ping_url_and_failure_without_the_key_in_the_log(
    caplog: pytest.LogCaptureFixture,
) -> None:
    http = FakeHttp()
    await hb.ping(http, "KEY", "/fail")  # type: ignore[arg-type]
    assert http.urls == ["https://hc-ping.com/KEY/bot-migrate-bot/fail?create=1"]

    broken = FakeHttp(aiohttp.ClientConnectionError("https://hc-ping.com/KEY"))
    await hb.ping(broken, "KEY")  # type: ignore[arg-type]
    assert "ClientConnectionError" in caplog.text
    assert "KEY" not in caplog.text


@pytest.mark.parametrize(("healthy", "signal"), [(True, ""), (False, "/fail")])
async def test_beat_reports_health(
    monkeypatch: pytest.MonkeyPatch, healthy: bool, signal: str
) -> None:
    class StopLoopError(Exception):
        pass

    sleep = AsyncMock(side_effect=[None, StopLoopError])
    monkeypatch.setattr("asyncio.sleep", sleep)
    sent = AsyncMock()
    monkeypatch.setattr(hb, "ping", sent)
    last = hb.LastSuccess()
    if healthy:
        last.mark()

    with pytest.raises(StopLoopError):
        await hb.beat_forever(None, "KEY", last)  # type: ignore[arg-type]

    sent.assert_awaited_once_with(None, "KEY", signal)
    sleep.assert_awaited_with(60.0)


async def test_heartbeat_sends_start_only_with_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    sent = AsyncMock()
    monkeypatch.setattr(hb, "ping", sent)

    async with hb.heartbeat("", hb.LastSuccess()):
        pass
    sent.assert_not_awaited()

    async with hb.heartbeat("KEY", hb.LastSuccess()):
        pass
    assert sent.await_args is not None
    assert sent.await_args.args[1:] == ("KEY", "/start")


@pytest.fixture
def sentry_off() -> Iterator[None]:
    yield
    sentry_sdk.get_client().close(timeout=0)
    sentry_sdk.get_global_scope().set_client(None)


def test_sentry_is_off_without_a_dsn() -> None:
    init_error_reporting("", "dev")

    assert not sentry_sdk.get_client().is_active()


def test_logged_error_reaches_sentry_without_ids_or_tokens(
    sentry_off: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    init_error_reporting("http://key@127.0.0.1:9/1", "dev")
    client = sentry_sdk.get_client()
    envelopes: list[Any] = []
    assert client.transport is not None
    monkeypatch.setattr(client.transport, "capture_envelope", envelopes.append)

    # Assembled at run time: Sentry sends source lines, which would otherwise contain it.
    user_id = int("987" + "654321")
    try:
        raise RuntimeError(f"cannot reach https://api.telegram.org/bot{TOKEN}/sendMessage")
    except RuntimeError:
        logging.getLogger("migrate").exception("reply failed user=%s", user_id)

    [event] = [e for envelope in envelopes if (e := envelope.get_event())]
    sent = json.dumps(event, default=str)
    assert event["logentry"] == {"message": "reply failed user=%s"}
    assert TOKEN not in sent
    assert str(user_id) not in sent
    assert "[token]" in sent


def test_scrub_keeps_events_without_log_entry() -> None:
    assert scrub({"message": "boom"}, {}) == {"message": "boom"}


def test_logs_are_json(capsys: pytest.CaptureFixture[str]) -> None:
    root = logging.getLogger()
    handlers, level = root.handlers[:], root.level
    try:
        configure_logging()
        logging.getLogger("migrate").info("replied user=%s", 7)
    finally:
        root.handlers, root.level = handlers, level

    record = json.loads(capsys.readouterr().out)
    assert (record["event"], record["logger"], record["level"]) == (
        "replied user=7",
        "migrate",
        "info",
    )
