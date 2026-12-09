import asyncio
import json
import logging
from collections.abc import Iterator
from pathlib import Path
from typing import Any
from unittest.mock import AsyncMock

import aiohttp
import pytest
import sentry_sdk

from bot_migrate.config import Settings
from bot_migrate.infrastructure.observability import heartbeat as hb
from bot_migrate.infrastructure.observability import probes
from bot_migrate.infrastructure.observability.errors import init_error_reporting, scrub
from bot_migrate.infrastructure.observability.logging import configure_logging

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
async def test_tick_pings_plain_when_ready_and_fail_when_not(
    monkeypatch: pytest.MonkeyPatch, healthy: bool, signal: str
) -> None:
    sent = AsyncMock()
    monkeypatch.setattr(hb, "ping", sent)
    session: Any = object()

    assert await hb.tick(session, "KEY", is_ready=lambda: healthy) is healthy
    sent.assert_awaited_once_with(session, "KEY", signal)


async def test_quiet_night_with_a_working_get_me_stays_ready(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Ten quiet minutes with no user traffic: getMe still refreshes the timestamp, so no /fail.
    now = [1000.0]
    monkeypatch.setattr("time.monotonic", lambda: now[0])
    last = hb.LastSuccess()
    sent = AsyncMock()
    monkeypatch.setattr(hb, "ping", sent)

    async def get_me() -> None:
        last.mark()

    session: Any = object()
    for _ in range(10):
        now[0] += 60
        await hb.tick(session, "KEY", is_ready=last.healthy, pulse=get_me)

    assert [call.args[2] for call in sent.await_args_list] == [""] * 10


async def test_get_me_failing_for_five_minutes_sends_fail(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    now = [1000.0]
    monkeypatch.setattr("time.monotonic", lambda: now[0])
    last = hb.LastSuccess()
    last.mark()
    sent = AsyncMock()
    monkeypatch.setattr(hb, "ping", sent)

    async def get_me() -> None:
        raise aiohttp.ClientError("telegram unreachable")

    session: Any = object()
    for _ in range(5):
        now[0] += 60
        await hb.tick(session, "KEY", is_ready=last.healthy, pulse=get_me)

    signals = [call.args[2] for call in sent.await_args_list]
    assert signals[:4] == [""] * 4  # still inside the five-minute window
    assert signals[-1] == "/fail"


async def test_a_broken_state_file_sends_fail(monkeypatch: pytest.MonkeyPatch) -> None:
    last = hb.LastSuccess()
    last.mark()
    sent = AsyncMock()
    monkeypatch.setattr(hb, "ping", sent)
    session: Any = object()

    await hb.tick(session, "KEY", is_ready=lambda: probes.is_ready(last, lambda: False))

    sent.assert_awaited_once_with(session, "KEY", "/fail")


async def test_without_a_key_the_loop_pulses_and_sends_nothing(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def forbidden(*args: object, **kwargs: object) -> None:
        raise AssertionError("no HTTP session without a ping key")

    monkeypatch.setattr(aiohttp, "ClientSession", forbidden)
    pulses: list[int] = []

    async def get_me() -> None:
        pulses.append(1)

    task = hb.start_heartbeat("", is_ready=lambda: True, pulse=get_me)
    await asyncio.sleep(0.05)
    await hb.stop_heartbeat(task)

    assert pulses  # the first getMe ran at once, without a key


async def test_with_a_key_start_then_the_first_pulse_and_ping_at_once(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    http = FakeHttp()
    monkeypatch.setattr(aiohttp, "ClientSession", lambda **kwargs: http)
    pulses: list[int] = []

    async def get_me() -> None:
        pulses.append(1)

    task = hb.start_heartbeat("KEY", is_ready=lambda: True, pulse=get_me)
    await asyncio.sleep(0.05)
    await hb.stop_heartbeat(task)

    assert pulses
    assert http.urls[:2] == [
        "https://hc-ping.com/KEY/bot-migrate-bot/start?create=1",
        "https://hc-ping.com/KEY/bot-migrate-bot?create=1",
    ]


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
