import logging

from aiogram import Router
from aiogram.filters import Command, CommandObject
from aiogram.types import Message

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


async def cmd_help(msg: Message, config: ConfigStore) -> None:
    if not _from_admin(msg, config):
        await msg.answer("Bu bot faqat admin buyruqlari uchun.")
        return
    await msg.answer(
        "Migrate bot — admin buyruqlari:\n"
        "/status — holat\n"
        "/gettext — joriy matn\n"
        "/settext <matn> — matnni o‘zgartirish\n"
        "/exclude list — exclude ro‘yxati\n"
        "/exclude add <id> — qo‘shish\n"
        "/exclude del <id> — olib tashlash\n"
        "\n"
        "Ulanish/uzilish xabari: kim ulasa — o‘shanga yuboriladi.\n"
        "Oldin botga /start yozgan bo‘lishingiz kerak.\n"
    )


async def cmd_status(msg: Message, config: ConfigStore, connections: Connections) -> None:
    if not _from_admin(msg, config):
        return
    cfg = config.load()
    await msg.answer(
        "Holat:\n"
        f"• ulanishlar: {len(connections.owners)}\n"
        f"• exclude: {len(cfg['exclude_ids'])} ta\n"
        f"• adminlar: {cfg['admin_ids']}\n"
        f"• matn uzunligi: {len(cfg['reply_text'])} belgi\n"
        f"• connections: {connections.owners}"
    )


async def cmd_gettext(msg: Message, config: ConfigStore) -> None:
    if not _from_admin(msg, config):
        return
    await msg.answer(f"Joriy matn:\n\n{config.load()['reply_text']}")


async def cmd_settext(msg: Message, command: CommandObject, config: ConfigStore) -> None:
    if not _from_admin(msg, config):
        return
    new_text = (command.args or "").strip()
    if not new_text:
        await msg.answer("Ishlatish: /settext yangi matn shu yerda")
        return
    set_reply_text(config, new_text)
    await msg.answer(f"Matn yangilandi:\n\n{new_text}")
    log.info("reply_text updated by %s", msg.from_user.id if msg.from_user else "?")


async def cmd_exclude(msg: Message, command: CommandObject, config: ConfigStore) -> None:
    if not _from_admin(msg, config):
        return
    args = (command.args or "").strip().split()

    if not args or args[0] == "list":
        ids = excluded_ids(config)
        await msg.answer(
            "Exclude ro‘yxati:\n" + ("\n".join(f"• `{i}`" for i in ids) or "• (bo‘sh)"),
            parse_mode="Markdown",
        )
        return

    action = args[0].lower()
    if action not in {"add", "del", "remove"} or len(args) < 2:
        await msg.answer("Ishlatish:\n/exclude list\n/exclude add <id>\n/exclude del <id>")
        return

    raw = args[1].replace(",", "").replace(" ", "")
    try:
        uid = int(raw)
    except ValueError:
        await msg.answer("ID butun son bo‘lishi kerak.")
        return

    adding = action == "add"
    if set_excluded(config, uid, excluded=adding):
        done = "Qo‘shildi" if adding else "Olib tashlandi"
    else:
        done = "Allaqachon bor" if adding else "Topilmadi"
    await msg.answer(f"{done}: `{uid}`", parse_mode="Markdown")


def create_router() -> Router:
    router = Router(name="admin")
    router.message.register(cmd_help, Command("start", "help"))
    router.message.register(cmd_status, Command("status"))
    router.message.register(cmd_gettext, Command("gettext"))
    router.message.register(cmd_settext, Command("settext"))
    router.message.register(cmd_exclude, Command("exclude"))
    return router
