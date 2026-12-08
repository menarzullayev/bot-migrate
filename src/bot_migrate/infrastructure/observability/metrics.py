"""Prometheus metrics: fixed labels (Telegram method, outcome), never user or chat ids (0008.22)."""

from prometheus_client import CONTENT_TYPE_LATEST, Counter, generate_latest

TELEGRAM_CALLS = Counter(
    "migrate_telegram_calls_total",
    "Telegram Bot API calls, by method and outcome",
    ["method", "outcome"],
)


def render() -> tuple[bytes, str]:
    return generate_latest(), CONTENT_TYPE_LATEST
