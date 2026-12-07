import html
from collections.abc import Callable

ResolveEmojiId = Callable[[str], str | None]

# Avto-javob/test matnlaridagi premium glyphlar (VS16 variantlari bilan)
_BRAND_PREFIXES = ("✅️", "✅", "ℹ️", "ℹ", "⛔️", "⛔", "❌", "⚠️", "⚠")


def brand_html(text: str, resolve_emoji_id: ResolveEmojiId | None) -> str:
    """Oddiy matndagi boshidagi (va matndagi) tanilgan emoji → <tg-emoji> HTML."""
    if not text:
        return text
    if resolve_emoji_id is None:
        return html.escape(text)

    # Eng uzun glyph birinchi (✅️ > ✅)
    glyphs = sorted(
        {g for g in _BRAND_PREFIXES if resolve_emoji_id(g)},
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
            eid = resolve_emoji_id(matched)
            out.append(f'<tg-emoji emoji-id="{eid}">{html.escape(matched)}</tg-emoji>')
            i += len(matched)
        else:
            # oddiy belgi — escape
            out.append(html.escape(text[i]))
            i += 1
    return "".join(out)
