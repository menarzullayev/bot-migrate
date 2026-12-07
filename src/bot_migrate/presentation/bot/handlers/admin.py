import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

from bot_migrate.domain.locale import Locale
from bot_migrate.i18n import Translator
from bot_migrate.modules.auto_reply.application.connections import Connections
from bot_migrate.modules.auto_reply.application.ports import ConfigStore
from bot_migrate.modules.auto_reply.application.settings import (
    excluded_ids,
    is_admin,
    set_excluded,
    set_reply_text,
)

log = logging.getLogger("migrate")


def _from_admin(msg: Message, config: ConfigStore) -> bool:
    return is_admin(config, msg.from_user.id if msg.from_user else None)


def _locale(msg: Message) -> Locale:
    return Locale.from_code(msg.from_user.language_code if msg.from_user else None)


async def cmd_help(msg: Message, config: ConfigStore, translate: Translator) -> None:
    key = "help" if _from_admin(msg, config) else "admin-only"
    await msg.answer(translate(_locale(msg), key))


async def cmd_status(
    msg: Message, config: ConfigStore, connections: Connections, translate: Translator
) -> None:
    if not _from_admin(msg, config):
        return
    cfg = config.load()
    # Strings only: Fluent would group the digits of numbers.
    values = {
        "connections": str(len(connections.owners)),
        "excluded": str(len(cfg["exclude_ids"])),
        "admins": str(cfg["admin_ids"]),
        "length": str(len(cfg["reply_text"])),
        "details": str(connections.owners),
    }
    await msg.answer(translate(_locale(msg), "status", values))


async def cmd_gettext(msg: Message, config: ConfigStore, translate: Translator) -> None:
    if not _from_admin(msg, config):
        return
    values = {"text": str(config.load()["reply_text"])}
    await msg.answer(translate(_locale(msg), "gettext-current", values))


async def cmd_settext(
    msg: Message, command: CommandObject, config: ConfigStore, translate: Translator
) -> None:
    if not _from_admin(msg, config):
        return
    new_text = (command.args or "").strip()
    if not new_text:
        await msg.answer(translate(_locale(msg), "settext-usage"))
        return
    set_reply_text(config, new_text)
    await msg.answer(translate(_locale(msg), "settext-done", {"text": new_text}))
    log.info("reply_text updated by %s", msg.from_user.id if msg.from_user else "?")


async def cmd_exclude(
    msg: Message, command: CommandObject, config: ConfigStore, translate: Translator
) -> None:
    if not _from_admin(msg, config):
        return
    locale = _locale(msg)
    args = (command.args or "").strip().split()

    if not args or args[0] == "list":
        items = "\n".join(f"• `{i}`" for i in excluded_ids(config))
        values = {"items": items or translate(locale, "exclude-empty")}
        await msg.answer(translate(locale, "exclude-list", values), parse_mode="Markdown")
        return

    action = args[0].lower()
    if action not in {"add", "del", "remove"} or len(args) < 2:
        await msg.answer(translate(locale, "exclude-usage"))
        return

    raw = args[1].replace(",", "").replace(" ", "")
    try:
        uid = int(raw)
    except ValueError:
        await msg.answer(translate(locale, "exclude-not-a-number"))
        return

    adding = action == "add"
    if set_excluded(config, uid, excluded=adding):
        key = "exclude-added" if adding else "exclude-removed"
    else:
        key = "exclude-exists" if adding else "exclude-missing"
    await msg.answer(translate(locale, key, {"id": str(uid)}), parse_mode="Markdown")


def create_router() -> Router:
    router = Router(name="admin")
    router.message.register(cmd_help, Command("start", "help"))
    router.message.register(cmd_status, Command("status"))
    router.message.register(cmd_gettext, Command("gettext"))
    router.message.register(cmd_settext, Command("settext"))
    router.message.register(cmd_exclude, Command("exclude"))
    return router
