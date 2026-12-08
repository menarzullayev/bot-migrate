"""Probes: /health, /ready (state file and a recent Telegram call; no Telegram call), /metrics,
and the Telegram call counter in the middleware (0008.22)."""

import json
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest
from aiohttp.test_utils import TestClient, TestServer

from bot_migrate.infrastructure.observability import probes
from bot_migrate.infrastructure.observability.heartbeat import STALE_AFTER, LastSuccess
from bot_migrate.infrastructure.observability.metrics import TELEGRAM_CALLS
from bot_migrate.presentation.bot.middlewares.last_success import TrackLastSuccess


async def _client(last: LastSuccess, state_ok: bool) -> Any:
    client = TestClient(TestServer(probes.build_app(last, lambda: state_ok)))
    await client.start_server()
    return client


async def test_health_is_live() -> None:
    client = await _client(LastSuccess(), state_ok=False)
    try:
        response = await client.get("/health")
        assert response.status == 200
        assert await response.json() == {"status": "ok"}
    finally:
        await client.close()


async def test_ready_is_503_before_a_successful_telegram_call() -> None:
    client = await _client(LastSuccess(), state_ok=True)
    try:
        response = await client.get("/ready")
        assert response.status == 503
        assert (await response.json())["telegram_recent"] is False
    finally:
        await client.close()


async def test_ready_is_200_with_recent_telegram_and_state() -> None:
    last = LastSuccess()
    last.mark()
    client = await _client(last, state_ok=True)
    try:
        response = await client.get("/ready")
        assert response.status == 200
        assert (await response.json())["status"] == "ready"
    finally:
        await client.close()


async def test_ready_is_503_when_the_state_file_is_bad() -> None:
    last = LastSuccess()
    last.mark()
    client = await _client(last, state_ok=False)
    try:
        response = await client.get("/ready")
        assert response.status == 503
        assert (await response.json())["state"] is False
    finally:
        await client.close()


async def test_ready_is_503_when_the_last_call_is_stale(monkeypatch: pytest.MonkeyPatch) -> None:
    last = LastSuccess()
    last.mark()
    later = time.monotonic() + STALE_AFTER + 1
    monkeypatch.setattr(time, "monotonic", lambda: later)
    client = await _client(last, state_ok=True)
    try:
        response = await client.get("/ready")
        assert response.status == 503
    finally:
        await client.close()


async def test_metrics_have_no_user_or_chat_labels() -> None:
    TELEGRAM_CALLS.labels(method="GetMe", outcome="ok").inc()
    client = await _client(LastSuccess(), state_ok=True)
    try:
        response = await client.get("/metrics")
        body = await response.text()
        assert response.status == 200
        assert "migrate_telegram_calls_total" in body
        assert "chat_id" not in body
        assert "user_id" not in body
    finally:
        await client.close()


def test_port_and_state_file_helpers(tmp_path: Path) -> None:
    assert probes.port_from_env(None) == probes.DEFAULT_PORT
    assert probes.port_from_env("9010") == 9010
    assert probes.state_file_ok(tmp_path / "missing.json") is True
    (tmp_path / "bad.json").write_text("{", encoding="utf-8")
    assert probes.state_file_ok(tmp_path / "bad.json") is False
    (tmp_path / "ok.json").write_text(json.dumps({"a": 1}), encoding="utf-8")
    assert probes.state_file_ok(tmp_path / "ok.json") is True


class _Method:
    pass


async def test_middleware_counts_ok_and_error_calls() -> None:
    last = LastSuccess()
    middleware: Any = TrackLastSuccess(last)
    before_ok = TELEGRAM_CALLS.labels(method="_Method", outcome="ok")._value.get()
    before_err = TELEGRAM_CALLS.labels(method="_Method", outcome="error")._value.get()

    async def good(bot: Any, method: Any) -> str:
        return "ok"

    async def bad(bot: Any, method: Any) -> str:
        raise RuntimeError("telegram down")

    assert await middleware(good, SimpleNamespace(), _Method()) == "ok"
    assert last.healthy() is True
    with pytest.raises(RuntimeError):
        await middleware(bad, SimpleNamespace(), _Method())

    assert TELEGRAM_CALLS.labels(method="_Method", outcome="ok")._value.get() == before_ok + 1
    assert TELEGRAM_CALLS.labels(method="_Method", outcome="error")._value.get() == before_err + 1
