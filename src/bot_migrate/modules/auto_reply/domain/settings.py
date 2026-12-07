from typing import Any


def default_config() -> dict[str, Any]:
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
