# migrate — akkaunt ko‘chish avto-javobi

`@hrstatusbot` orqali `@NarzullayevS` shaxsiy chatlariga avto-javob (Telegram **Chat Automation / Secretary Mode**).

Python 3.14, aiogram 3, uv. Hozir hech qayerda ishga tushirilmagan.
Qoidalar: [AGENTS.md](AGENTS.md), xavfsizlik: [SECURITY.md](SECURITY.md).

## Sozlamalar (siz tanlagan)

| | |
|---|---|
| Matn | `Assalomu alaykum. Bu avto javob! Iltimos, barcha yangi xabarlaringizni @menarzullayev ga yuboring.` |
| Qachon | Har bir yangi shaxsiy xabar |
| Scope | All Private Chats Except… |
| Exclude (bot) | `987068604`, `1461542923`, `142876399` |
| Adminlar | `1396503733`, `1808327630` |
| Service | `migrate.service` (systemd --user) |

## Admin buyruqlar (botga shaxsiy yozing)

```
/status
/gettext
/settext <yangi matn>
/exclude list
/exclude add <id>
/exclude del <id>
```

## Ishga tushirish

Avval `.env.example` dan `.env` yarating va `BOT_TOKEN` ni yozing.

```bash
cd /media/nsn/Shared/Linux/Telegram/migrate
# paket migrate.service ishlatadigan venv ga o‘rnatiladi
UV_PROJECT_ENVIRONMENT=$HOME/.local/share/migrate-bot/venv uv sync --frozen --no-dev
mkdir -p ~/.config/systemd/user && cp migrate.service ~/.config/systemd/user/
systemctl --user daemon-reload
systemctl --user enable --now migrate.service
systemctl --user status migrate.service
```

## Chat Automation ulash (@NarzullayevS)

1. `@NarzullayevS` akkauntida oching: **Settings → Chat Automation** (yoki Profile → Edit → Chat Automation).
2. Bot: `@hrstatusbot`
3. **Chats the bot can access:** `All Private Chats Except…`
4. **Exclude Chats:** ona, ota, boshliq va boshqalar (UI da ham qo‘shing — botga umuman kelmasin).
5. Ruxsatlar: **Reply to messages** (va kerak bo‘lsa Read) yoqilsin.
6. **Done / Save**.
7. Test: exclude bo‘lmagan boshqa akkauntdan `@NarzullayevS` ga yozing — avto-javob kelishi kerak.
8. Exclude ID ga yozib tekshiring — javob **kelmasligi** kerak.

`config.json`, `state.json` va `.env` joriy ish papkasidan o‘qiladi (`migrate.service` dagi `WorkingDirectory`).

## Monitoring (ixtiyoriy)

`.env` dagi o‘zgaruvchilar bo‘sh bo‘lsa, monitoring o‘chiq:

- `HC_PING_KEY` — Healthchecks.io heartbeat (`bot-migrate-bot`), har 60 soniyada.
- `SENTRY_DSN` — xatolar Sentry’ga yuboriladi (token, ID va xabar matnisiz).
- `ENVIRONMENT` — Sentry muhiti (standart `dev`).

## Log

Loglar JSON ko‘rinishida stdout’ga yoziladi.

```bash
journalctl --user -u migrate.service -f
```

## Ishlab chiqish

```bash
uv sync --locked
git config core.hooksPath .githooks
uv run ruff format .
uv run ruff check .
uv run mypy
uv run pytest
```
