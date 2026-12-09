"""Fluent translations: i18n/locales/<language>/*.ftl, falling back uz -> ru -> en."""

from collections.abc import Mapping
from pathlib import Path

from fluent.runtime import FluentLocalization, FluentResourceLoader
from fluent.runtime import resolver

from bot_migrate.domain.locale import Locale

# fluent.runtime 0.4.0 caps an argument at 2500 characters; longer ones render as {???}.
resolver.MAX_PART_LENGTH = 1_000_000
LOCALES = Path(__file__).parent / "locales"
FILES = ["common.ftl", "bot.ftl"]


class Translator:
    def __init__(self) -> None:
        loader = FluentResourceLoader(str(LOCALES / "{locale}"))
        self._bundles = {
            locale: FluentLocalization(
                [locale.value, *(other.value for other in Locale if other != locale)],
                FILES,
                loader,
            )
            for locale in Locale
        }

    def __call__(self, locale: Locale, key: str, args: Mapping[str, str] | None = None) -> str:
        return str(self._bundles[locale].format_value(key, dict(args or {})))
