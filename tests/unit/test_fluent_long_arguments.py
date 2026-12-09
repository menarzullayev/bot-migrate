"""fluent.runtime 0.4.0 turns an argument longer than 2500 characters into `{???}`.

The limit is lifted where the bundles are built (bot_migrate.i18n). This test fails without it.
"""

from bot_migrate.domain.locale import Locale
from bot_migrate.i18n import Translator


def test_six_thousand_character_argument_renders_complete() -> None:
    value = "ab" * 3000  # 6000 characters, above the library's 2500 default
    text = Translator()(
        Locale.UZ,
        "status",
        {"connections": value, "excluded": "1", "admins": "1", "length": "1"},
    )
    assert value in text
    assert "{???}" not in text
