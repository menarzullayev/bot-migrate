"""Healthchecks.io heartbeat (decision 0008.11).

/start at startup. Then once a minute: a getMe (the pulse, which refreshes the Telegram timestamp),
the readiness check, and one ping: plain while ready, /fail when not. Without a ping key nothing is
sent and no HTTP session is opened, but the minute loop still runs, so /ready answers true on a
working bot.
"""

import asyncio
import contextlib
import logging
import time
from collections.abc import Awaitable, Callable

import aiohttp

log = logging.getLogger("migrate")

SLUG = "bot-migrate-bot"
INTERVAL = 60.0
STALE_AFTER = 300.0

Check = Callable[[], bool]
Pulse = Callable[[], Awaitable[None]]


class LastSuccess:
    """When the last Telegram API call succeeded."""

    def __init__(self) -> None:
        self._at: float | None = None

    def mark(self) -> None:
        self._at = time.monotonic()

    def healthy(self) -> bool:
        return self._at is not None and time.monotonic() - self._at < STALE_AFTER


async def ping(session: aiohttp.ClientSession, key: str, signal: str = "") -> None:
    url = f"https://hc-ping.com/{key}/{SLUG}{signal}?create=1"
    try:
        async with session.get(url) as response:
            response.raise_for_status()
    except (aiohttp.ClientError, TimeoutError) as error:
        # The URL holds the ping key: log the error type only.
        log.warning("heartbeat failed: %s", type(error).__name__)


async def tick(
    session: aiohttp.ClientSession | None,
    key: str,
    *,
    is_ready: Check,
    pulse: Pulse | None = None,
) -> bool:
    """One minute: pulse, readiness, then the ping if there is a session. Returns the readiness."""
    if pulse is not None:
        try:
            await pulse()
        except Exception as error:  # a failed pulse leaves the Telegram timestamp stale
            log.warning("heartbeat pulse failed: %s", type(error).__name__)
    ready = is_ready()
    if session is not None:
        await ping(session, key, "" if ready else "/fail")
    return ready


async def _beat(
    session: aiohttp.ClientSession | None,
    key: str,
    is_ready: Check,
    pulse: Pulse | None,
) -> None:
    # Tick first, then sleep: the first pulse and check happen at once, not a minute later.
    while True:
        await tick(session, key, is_ready=is_ready, pulse=pulse)
        await asyncio.sleep(INTERVAL)


async def _run(key: str, is_ready: Check, pulse: Pulse | None) -> None:
    if not key:
        await _beat(None, key, is_ready, pulse)
        return
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
        await ping(session, key, "/start")
        await _beat(session, key, is_ready, pulse)


def start_heartbeat(key: str, *, is_ready: Check, pulse: Pulse | None = None) -> asyncio.Task[None]:
    """Start the minute loop. It always runs; the key only decides whether pings are sent."""
    return asyncio.create_task(_run(key, is_ready, pulse))


async def stop_heartbeat(task: asyncio.Task[None]) -> None:
    task.cancel()
    with contextlib.suppress(asyncio.CancelledError):
        await task
