import pytest

from conftest import ADMIN, OWNER, STRANGER, Harness

REPLY = (
    "✅ Assalomu alaykum. Bu avto javob! "
    "Iltimos, barcha yangi xabarlaringizni @menarzullayev ga yuboring."
)


async def test_business_message_gets_the_auto_reply(harness: Harness) -> None:
    await harness.business_message()

    [sent] = harness.session.sent
    assert (sent.chat_id, sent.text, sent.business_connection_id) == (STRANGER, REPLY, "bc1")
    assert sent.parse_mode == "HTML"
    assert harness.config()["reply_text"] == REPLY  # a missing config.json is created


@pytest.mark.parametrize(
    "kwargs",
    [
        {"connection": None},
        {"chat_type": "group"},
        {"is_bot": True},
        {"sender": 987068604},
    ],
)
async def test_business_message_without_reply(harness: Harness, kwargs: dict[str, object]) -> None:
    await harness.business_message(**kwargs)  # type: ignore[arg-type]

    assert harness.texts == []


async def test_owner_is_not_answered(harness: Harness) -> None:
    await harness.connection()
    harness.session.sent.clear()

    await harness.business_message(OWNER)

    assert harness.texts == []


async def test_empty_reply_text_is_skipped(harness: Harness) -> None:
    (harness.root / "config.json").write_text('{"reply_text": " "}', encoding="utf-8")

    await harness.business_message()

    assert harness.texts == []


async def test_send_failure_is_logged_not_raised(
    harness: Harness, caplog: pytest.LogCaptureFixture
) -> None:
    harness.session.fail = True

    await harness.business_message()
    await harness.connection()

    assert "reply failed" in caplog.text
    assert "notify failed" in caplog.text


async def test_connect_update_disconnect(harness: Harness) -> None:
    await harness.connection()
    assert harness.state() == {"enabled_owners": {str(OWNER): "bc1"}}
    await harness.connection(connection="bc2")
    assert harness.state() == {"enabled_owners": {str(OWNER): "bc2"}}
    await harness.connection(enabled=False, connection="bc2")
    assert harness.state() == {"enabled_owners": {}}

    assert harness.texts == [
        "✅ Chat Automation ulandi: @hrstatusbot → @NarzullayevS",
        "ℹ️ Chat Automation sozlamalari yangilandi",
        "⛔ Chat Automation uzildi: @hrstatusbot ← @NarzullayevS",
    ]
    assert {m.chat_id for m in harness.session.sent} == {OWNER}


async def test_corrupt_state_counts_as_empty(harness: Harness) -> None:
    (harness.root / "state.json").write_text("{", encoding="utf-8")

    await harness.connection()

    assert harness.state() == {"enabled_owners": {str(OWNER): "bc1"}}


@pytest.mark.parametrize("command", ["/start", "/help"])
async def test_help_for_admin_and_stranger(harness: Harness, command: str) -> None:
    await harness.command(command)
    await harness.command(command, STRANGER)

    assert harness.texts[0].startswith("Migrate bot — admin buyruqlari:\n/status — holat\n")
    assert harness.texts[1] == "Bu bot faqat admin buyruqlari uchun."


@pytest.mark.parametrize("command", ["/status", "/gettext", "/settext a", "/exclude list"])
async def test_admin_commands_ignore_strangers(harness: Harness, command: str) -> None:
    await harness.command(command, STRANGER)

    assert harness.texts == []


async def test_status(harness: Harness) -> None:
    await harness.connection()
    harness.session.sent.clear()

    await harness.command("/status")

    assert harness.texts == [
        "Holat:\n"
        "• ulanishlar: 1\n"
        "• exclude: 3 ta\n"
        f"• adminlar: [{ADMIN}, 1808327630]\n"
        f"• matn uzunligi: {len(REPLY)} belgi\n"
        f"• connections: {{'bc1': {OWNER}}}"
    ]


async def test_gettext_and_settext(harness: Harness) -> None:
    await harness.command("/gettext")
    await harness.command("/settext")
    await harness.command("/settext Yangi matn")

    assert harness.texts == [
        f"Joriy matn:\n\n{REPLY}",
        "Ishlatish: /settext yangi matn shu yerda",
        "Matn yangilandi:\n\nYangi matn",
    ]
    assert harness.config()["reply_text"] == "Yangi matn"


async def test_exclude_list_add_del(harness: Harness) -> None:
    for command in (
        "/exclude",
        "/exclude add 7",
        "/exclude add 7",
        "/exclude del 7",
        "/exclude remove 7",
        "/exclude add x",
        "/exclude wipe 1",
    ):
        await harness.command(command)

    assert harness.texts == [
        "Exclude ro‘yxati:\n• `987068604`\n• `1461542923`\n• `142876399`",
        "Qo‘shildi: `7`",
        "Allaqachon bor: `7`",
        "Olib tashlandi: `7`",
        "Topilmadi: `7`",
        "ID butun son bo‘lishi kerak.",
        "Ishlatish:\n/exclude list\n/exclude add <id>\n/exclude del <id>",
    ]
    assert harness.config()["exclude_ids"] == [987068604, 1461542923, 142876399]
