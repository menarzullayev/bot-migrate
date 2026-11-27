# migrate — akkaunt ko‘chish avto-javobi

`@hrstatusbot` orqali `@NarzullayevS` shaxsiy chatlariga avto-javob (Telegram **Chat Automation / Secretary Mode**).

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

```bash
cd /home/nsn/Telegram/migrate
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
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

## Log

```bash
journalctl --user -u migrate.service -f
```
