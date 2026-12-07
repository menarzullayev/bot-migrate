"""Supported languages. The order is the fallback order."""

from enum import StrEnum


class Locale(StrEnum):
    UZ = "uz"
    RU = "ru"
    EN = "en"

    @classmethod
    def from_code(cls, code: str | None) -> Locale:
        """Map a Telegram `language_code` such as `ru` or `en-US`; anything else is Uzbek."""
        prefix = (code or "").split("-")[0].lower()
        return cls(prefix) if prefix in cls else cls.UZ
