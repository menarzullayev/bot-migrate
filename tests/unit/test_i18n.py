import pytest

from bot_migrate.domain.locale import Locale
from bot_migrate.i18n import Translator
from conftest import STRANGER, Harness


@pytest.mark.parametrize(
    ("code", "locale"),
    [(None, Locale.UZ), ("ru", Locale.RU), ("en-US", Locale.EN), ("de", Locale.UZ)],
)
def test_locale_from_telegram_code(code: str | None, locale: Locale) -> None:
    assert Locale.from_code(code) is locale


@pytest.mark.parametrize(
    ("code", "expected"),
    [
        ("uz", "Bu bot faqat admin buyruqlari uchun."),
        ("ru", "Этот бот только для команд администратора."),
        ("en", "This bot only accepts admin commands."),
    ],
)
async def test_reply_follows_the_senders_language(
    harness: Harness, code: str, expected: str
) -> None:
    await harness.command("/start", STRANGER, language=code)

    assert harness.texts == [expected]


def test_numbers_are_not_grouped_and_nothing_is_isolated() -> None:
    translate = Translator()

    assert translate(Locale.EN, "exclude-added", {"id": "1461542923"}) == "Added: `1461542923`"


def test_help_has_the_same_commands_in_every_language() -> None:
    translate = Translator()

    commands = {
        locale: [
            line.split()[0] for line in translate(locale, "help").splitlines() if line[:1] == "/"
        ]
        for locale in Locale
    }

    assert commands[Locale.UZ] == commands[Locale.RU] == commands[Locale.EN]
    assert len(commands[Locale.UZ]) == 6
