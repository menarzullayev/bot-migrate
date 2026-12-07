#!/usr/bin/env python3
"""@hrstatusbot — account migration auto-reply via Telegram Chat Automation (Secretary Mode)."""

from __future__ import annotations

import html
import importlib.util
import json
import logging
import os
from collections.abc import Callable
from pathlib import Path
from typing import Any

from aiogram import Bot, Dispatcher, Router
from aiogram.enums import ParseMode
from aiogram.filters import Command, CommandObject
from aiogram.types import BusinessConnection, Message
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
STATE_PATH = ROOT / "state.json"
ENV_PATH = ROOT / ".env"
EMOJI_BASE_PY = Path("/home/nsn/Telegram/tezkinobot/platform/backend/app/tgbot/emoji_base.py")

load_dotenv(ENV_PATH)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s %(levelname)s %(name)s: %(message)s",
)
log = logging.getLogger("migrate")

router = Router(name="migrate")

# In-memory cache of business connections: connection_id -> owner_user_id
_connections: dict[str, int] = {}


def _default_config() -> dict[str, Any]:
    return {
        "reply_text": (
            "✅ Assalomu alaykum. Bu avto javob! "
            "Iltimos, barcha yangi xabarlaringizni @menarzullayev ga yuboring."
        ),
        "exclude_ids": [987068604, 1461542923, 142876399],
        "admin_ids": [1396503733, 1808327630],
        "connect_text": "✅ Chat Automation ulandi: @hrstatusbot → @NarzullayevS",
        "disconnect_text": "⛔ Chat Automation uzildi: @hrstatusbot ← @NarzullayevS",
        "settings_update_text": "ℹ️ Chat Automation sozlamalari yangilandi",
    }


def load_state() -> dict[str, Any]:
    if not STATE_PATH.exists():
        return {"enabled_owners": {}}
    try:
        with STATE_PATH.open(encoding="utf-8") as f:
            data = json.load(f)
        owners = data.get("enabled_owners") or {}
        return {"enabled_owners": {str(k): str(v) for k, v in owners.items()}}
    except Exception:
        log.exception("state.json o‘qib bo‘lmadi")
        return {"enabled_owners": {}}


def save_state(state: dict[str, Any]) -> None:
    tmp = STATE_PATH.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp.replace(STATE_PATH)


def load_config() -> dict[str, Any]:
    if not CONFIG_PATH.exists():
        cfg = _default_config()
        save_config(cfg)
        return cfg
    with CONFIG_PATH.open(encoding="utf-8") as f:
        data = json.load(f)
    base = _default_config()
    base.update(data)
    base["exclude_ids"] = [int(x) for x in base.get("exclude_ids", [])]
    base["admin_ids"] = [int(x) for x in base.get("admin_ids", [])]
    return base


def save_config(cfg: dict[str, Any]) -> None:
    tmp = CONFIG_PATH.with_suffix(".json.tmp")
    with tmp.open("w", encoding="utf-8") as f:
        json.dump(cfg, f, ensure_ascii=False, indent=2)
        f.write("\n")
    tmp.replace(CONFIG_PATH)


def is_admin(user_id: int | None) -> bool:
    if user_id is None:
        return False
    return user_id in set(load_config()["admin_ids"])


def _load_resolve_emoji_id() -> Callable[[str], str | None] | None:
    """tezkinobot emoji_base.resolve_emoji_id — yo‘q bo‘lsa None."""
    try:
        spec = importlib.util.spec_from_file_location("migrate_emoji_base", EMOJI_BASE_PY)
        if spec is None or spec.loader is None:
            return None
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return getattr(mod, "resolve_emoji_id", None)
    except Exception:
        log.exception("emoji_base yuklanmadi")
        return None


_resolve_emoji_id = _load_resolve_emoji_id()

# Avto-javob/test matnlaridagi premium glyphlar (VS16 variantlari bilan)
_BRAND_PREFIXES = ("✅️", "✅", "ℹ️", "ℹ", "⛔️", "⛔", "❌", "⚠️", "⚠")


def brand_html(text: str) -> str:
    """Oddiy matndagi boshidagi (va matndagi) tanilgan emoji → <tg-emoji> HTML."""
    if not text:
        return text
    if _resolve_emoji_id is None:
        return html.escape(text)

    # Eng uzun glyph birinchi (✅️ > ✅)
    glyphs = sorted(
        {g for g in _BRAND_PREFIXES if _resolve_emoji_id(g)},
        key=len,
        reverse=True,
    )
    if not glyphs:
        return html.escape(text)

    out: list[str] = []
    i = 0
    while i < len(text):
        matched = None
        for g in glyphs:
            if text.startswith(g, i):
                matched = g
                break
        if matched:
            eid = _resolve_emoji_id(matched)
            out.append(f'<tg-emoji emoji-id="{eid}">{html.escape(matched)}</tg-emoji>')
            i += len(matched)
        else:
            # oddiy belgi — escape
            out.append(html.escape(text[i]))
            i += 1
    return "".join(out)


async def send_branded(
    bot: Bot,
    chat_id: int,
    text: str,
    *,
    business_connection_id: str | None = None,
) -> None:
    kwargs: dict[str, Any] = {
        "chat_id": chat_id,
        "text": brand_html(text),
        "parse_mode": ParseMode.HTML,
    }
    if business_connection_id:
        kwargs["business_connection_id"] = business_connection_id
    await bot.send_message(**kwargs)


@router.business_connection()
async def on_business_connection(bc: BusinessConnection, bot: Bot) -> None:
    """Ulagan odamga ulanish/uzilish/sozlama yangilanishi haqida xabar."""
    owner_id = bc.user.id if bc.user else 0
    notify_chat_id = getattr(bc, "user_chat_id", None) or owner_id
    cfg = load_config()
    state = load_state()
    enabled_owners: dict[str, str] = state.setdefault("enabled_owners", {})
    owner_key = str(owner_id)
    was_enabled = owner_key in enabled_owners

    if bc.is_enabled:
        _connections[bc.id] = owner_id
        # Eski connection_id larni shu egadan tozalab, yangisini yozamiz
        for k, conn_id in list(enabled_owners.items()):
            if k == owner_key or conn_id == bc.id:
                pass
        enabled_owners[owner_key] = bc.id
        save_state(state)
        log.info("business_connection ENABLED id=%s owner=%s was=%s", bc.id, owner_id, was_enabled)
        if was_enabled:
            text = (cfg.get("settings_update_text") or "").strip()
            kind = "settings_update"
        else:
            text = (cfg.get("connect_text") or "").strip()
            kind = "connect"
    else:
        _connections.pop(bc.id, None)
        if enabled_owners.get(owner_key) == bc.id or owner_key in enabled_owners:
            enabled_owners.pop(owner_key, None)
            save_state(state)
        log.info("business_connection DISABLED id=%s owner=%s", bc.id, owner_id)
        text = (cfg.get("disconnect_text") or "").strip()
        kind = "disconnect"

    if not text or not notify_chat_id:
        return
    try:
        await send_branded(bot, notify_chat_id, text)
        log.info("notified user=%s kind=%s", notify_chat_id, kind)
    except Exception:
        log.exception(
            "notify failed user=%s kind=%s (botga /start yozilganmi?)",
            notify_chat_id,
            kind,
        )


@router.business_message()
async def on_business_message(msg: Message, bot: Bot) -> None:
    """Har bir yangi shaxsiy Business DM ga avto-javob (exclude dan tashqari)."""
    if msg.chat is None or msg.chat.type != "private":
        return
    if not msg.business_connection_id:
        return
    if msg.from_user is None or msg.from_user.is_bot:
        return

    sender_id = msg.from_user.id
    cfg = load_config()

    # Akkount egasi o'zi yozgan xabarga javob bermaymiz
    owner_id = _connections.get(msg.business_connection_id)
    if owner_id and sender_id == owner_id:
        return

    if sender_id in set(cfg["exclude_ids"]):
        log.info("skip exclude user=%s chat=%s", sender_id, msg.chat.id)
        return

    text = (cfg.get("reply_text") or "").strip()
    if not text:
        log.warning("reply_text empty — skip")
        return

    try:
        await send_branded(
            bot,
            msg.chat.id,
            text,
            business_connection_id=msg.business_connection_id,
        )
        log.info("replied user=%s chat=%s", sender_id, msg.chat.id)
    except Exception:
        log.exception("reply failed user=%s chat=%s", sender_id, msg.chat.id)


@router.message(Command("start", "help"))
async def cmd_help(msg: Message) -> None:
    if not is_admin(msg.from_user.id if msg.from_user else None):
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


@router.message(Command("status"))
async def cmd_status(msg: Message) -> None:
    if not is_admin(msg.from_user.id if msg.from_user else None):
        return
    cfg = load_config()
    await msg.answer(
        "Holat:\n"
        f"• ulanishlar: {len(_connections)}\n"
        f"• exclude: {len(cfg['exclude_ids'])} ta\n"
        f"• adminlar: {cfg['admin_ids']}\n"
        f"• matn uzunligi: {len(cfg['reply_text'])} belgi\n"
        f"• connections: {_connections}"
    )


@router.message(Command("gettext"))
async def cmd_gettext(msg: Message) -> None:
    if not is_admin(msg.from_user.id if msg.from_user else None):
        return
    cfg = load_config()
    await msg.answer(f"Joriy matn:\n\n{cfg['reply_text']}")


@router.message(Command("settext"))
async def cmd_settext(msg: Message, command: CommandObject) -> None:
    if not is_admin(msg.from_user.id if msg.from_user else None):
        return
    new_text = (command.args or "").strip()
    if not new_text:
        await msg.answer("Ishlatish: /settext yangi matn shu yerda")
        return
    cfg = load_config()
    cfg["reply_text"] = new_text
    save_config(cfg)
    await msg.answer(f"Matn yangilandi:\n\n{new_text}")
    log.info("reply_text updated by %s", msg.from_user.id if msg.from_user else "?")


@router.message(Command("exclude"))
async def cmd_exclude(msg: Message, command: CommandObject) -> None:
    if not is_admin(msg.from_user.id if msg.from_user else None):
        return
    args = (command.args or "").strip().split()
    cfg = load_config()
    ids = [int(x) for x in cfg["exclude_ids"]]

    if not args or args[0] == "list":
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

    if action == "add":
        if uid not in ids:
            ids.append(uid)
            cfg["exclude_ids"] = ids
            save_config(cfg)
            await msg.answer(f"Qo‘shildi: `{uid}`", parse_mode="Markdown")
        else:
            await msg.answer(f"Allaqachon bor: `{uid}`", parse_mode="Markdown")
        return

    # del / remove
    if uid in ids:
        ids = [x for x in ids if x != uid]
        cfg["exclude_ids"] = ids
        save_config(cfg)
        await msg.answer(f"Olib tashlandi: `{uid}`", parse_mode="Markdown")
    else:
        await msg.answer(f"Topilmadi: `{uid}`", parse_mode="Markdown")


async def main() -> None:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise SystemExit("BOT_TOKEN .env da yo‘q")

    bot = Bot(token=token)
    dp = Dispatcher()
    dp.include_router(router)

    me = await bot.get_me()
    log.info(
        "starting @%s id=%s can_connect_to_business=%s",
        me.username,
        me.id,
        getattr(me, "can_connect_to_business", None),
    )
    # Faqat kerakli update turlari
    await dp.start_polling(
        bot,
        allowed_updates=[
            "message",
            "business_connection",
            "business_message",
        ],
    )


if __name__ == "__main__":
    import asyncio

    asyncio.run(main())
