"""Healthchecks.io heartbeat (decision 0008.11): ping while healthy, `/fail` when not."""

import asyncio
import contextlib
import logging
import time
from collections.abc import AsyncIterator

import aiohttp

log = logging.getLogger("migrate")

SLUG = "bot-migrate-bot"
INTERVAL = 60.0
STALE_AFTER = 300.0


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


async def beat_forever(session: aiohttp.ClientSession, key: str, last: LastSuccess) -> None:
    while True:
        await asyncio.sleep(INTERVAL)
        await ping(session, key, "" if last.healthy() else "/fail")


@contextlib.asynccontextmanager
async def heartbeat(key: str, last: LastSuccess) -> AsyncIterator[None]:
    if not key:
        yield
        return
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
        await ping(session, key, "/start")
        task = asyncio.create_task(beat_forever(session, key, last))
        try:
            yield
        finally:
            task.cancel()
            with contextlib.suppress(asyncio.CancelledError):
                await task
