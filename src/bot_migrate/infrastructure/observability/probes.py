"""HTTP probes on 127.0.0.1: /health (liveness), /ready (state file readable and the last
successful Telegram call under 5 minutes old), /metrics (0008.22).

/ready reads the time recorded by the Telegram middleware; it never calls Telegram.
"""

from collections.abc import Callable
from pathlib import Path

from aiohttp import web

from bot_migrate.infrastructure.observability.heartbeat import LastSuccess
from bot_migrate.infrastructure.observability.metrics import render

DEFAULT_PORT = 8083
HOST = "127.0.0.1"


def port_from_env(raw: str | None) -> int:
    value = (raw or "").strip()
    return int(value) if value else DEFAULT_PORT


def is_ready(last: LastSuccess, state_ok: Callable[[], bool]) -> bool:
    """The one readiness check: /ready and the heartbeat both use it (0008.11c)."""
    return bool(state_ok()) and last.healthy()


def build_app(last: LastSuccess, state_ok: Callable[[], bool]) -> web.Application:
    async def health(_: web.Request) -> web.Response:
        return web.json_response({"status": "ok"})

    async def ready(_: web.Request) -> web.Response:
        store = bool(state_ok())
        telegram = last.healthy()
        ok = is_ready(last, state_ok)
        body = {
            "status": "ready" if ok else "not_ready",
            "state": store,
            "telegram_recent": telegram,
        }
        return web.json_response(body, status=200 if ok else 503)

    async def prom(_: web.Request) -> web.Response:
        payload, content_type = render()
        return web.Response(body=payload, content_type=content_type.split(";")[0])

    app = web.Application()
    app.router.add_get("/health", health)
    app.router.add_get("/ready", ready)
    app.router.add_get("/metrics", prom)
    return app


async def start_server(
    last: LastSuccess, state_ok: Callable[[], bool], port: int | None, env_port: str | None
) -> web.AppRunner:
    runner = web.AppRunner(build_app(last, state_ok))
    await runner.setup()
    site = web.TCPSite(runner, HOST, port if port is not None else port_from_env(env_port))
    await site.start()
    return runner


def state_file_ok(path: Path) -> bool:
    """The state file is absent (first run) or parses as JSON."""
    import json

    if not path.exists():
        return True
    try:
        json.loads(path.read_text(encoding="utf-8"))
    except OSError, ValueError:
        return False
    return True
