"""Accessibility journey helpers for Priority 20 mobile and screen-reader UX."""

from __future__ import annotations

from typing import Any, Iterable

from .Localization import normalize_language


STATUS_WORDS = {
    "up": {"english": "Up", "thai": "ขึ้น"},
    "down": {"english": "Down", "thai": "ลง"},
    "flat": {"english": "Flat", "thai": "ทรงตัว"},
    "complete": {"english": "Complete", "thai": "เสร็จแล้ว"},
    "incomplete": {"english": "Incomplete", "thai": "ยังไม่เสร็จ"},
    "selected": {"english": "Selected", "thai": "กำลังดู"},
    "available": {"english": "Available", "thai": "เลือกได้"},
    "healthy": {"english": "Healthy", "thai": "ปกติ"},
    "attention": {"english": "Needs attention", "thai": "ควรตรวจ"},
    "unhealthy": {"english": "Unhealthy", "thai": "มีปัญหา"},
}


def status_word(kind: str, language: object = "english") -> str:
    language = normalize_language(language)
    return STATUS_WORDS.get(str(kind), {}).get(language, str(kind))


def direction_status(change_pct: float, language: object = "english") -> str:
    if change_pct > 0.005:
        return status_word("up", language)
    if change_pct < -0.005:
        return status_word("down", language)
    return status_word("flat", language)


def page_indicator(
    current: int,
    total: int,
    language: object = "english",
    *,
    label: str | None = None,
) -> str:
    language = normalize_language(language)
    page = max(1, int(current))
    pages = max(1, int(total))
    if language == "thai":
        base = f"หน้า {page}/{pages}"
        return f"{label} • {base}" if label else base
    base = f"Page {page}/{pages}"
    return f"{label} • {base}" if label else base


def chart_short_alternative(
    *,
    company: str,
    trend: str,
    language: object = "english",
) -> str:
    language = normalize_language(language)
    trend_key = str(trend or "sideways").lower()
    trend_label = {
        "uptrend": ("ขาขึ้น", "uptrend"),
        "downtrend": ("ขาลง", "downtrend"),
        "sideways": ("ทรงตัว", "sideways"),
    }.get(trend_key, ("ทรงตัว", "sideways"))
    if language == "thai":
        return f"กราฟสั้น: {company} แนวโน้มก่อนเริ่มสถานการณ์คือ {trend_label[0]}."
    return f"Short chart alt: {company} pre-scenario trend is {trend_label[1]}."


def chart_extended_alternative(
    *,
    company: str,
    trend: str,
    language: object = "english",
    latest_close: float | None = None,
    change_pct: float | None = None,
) -> str:
    language = normalize_language(language)
    short = chart_short_alternative(company=company, trend=trend, language=language)
    extras = []
    if latest_close is not None:
        extras.append(
            f"ราคาล่าสุด ${float(latest_close):,.2f}"
            if language == "thai"
            else f"latest close ${float(latest_close):,.2f}"
        )
    if change_pct is not None:
        extras.append(
            f"เปลี่ยนแปลง {float(change_pct) * 100:+.2f}% ({direction_status(float(change_pct) * 100, language)})"
            if language == "thai"
            else f"change {float(change_pct) * 100:+.2f}% ({direction_status(float(change_pct) * 100, language)})"
        )
    extras.append(
        "เส้น Close เป็นเส้นทึบ SMA20 เป็นเส้นประ SMA50 เป็นจุดประ "
        "ป้าย FICTIONAL DATA อยู่บนกราฟ"
        if language == "thai"
        else "Close is a solid line, SMA20 is dashed, SMA50 is dotted, and a FICTIONAL DATA label sits on the chart."
    )
    joined = "; ".join(extras)
    return f"{short} {joined}"


def daily_path_table(
    daily_returns: Iterable[float],
    language: object = "english",
) -> str:
    language = normalize_language(language)
    rows = []
    for day, value in enumerate(list(daily_returns or []), start=1):
        pct = float(value) * 100.0
        word = direction_status(pct, language)
        if language == "thai":
            rows.append(f"D{day} | {pct:+.2f}% | {word}")
        else:
            rows.append(f"D{day} | {pct:+.2f}% | {word}")
    if not rows:
        return (
            "ยังไม่มีตารางเส้นทางรายวัน"
            if language == "thai"
            else "No daily path table is available."
        )
    header = (
        "วัน | ผลตอบแทน | ทิศทาง"
        if language == "thai"
        else "Day | Return | Direction"
    )
    return header + "\n" + "\n".join(rows)


def simplify_explanation(text: object, language: object = "english") -> str:
    """Produce a shorter plain-language restatement without inventing new facts."""
    language = normalize_language(language)
    value = " ".join(str(text or "").split())
    if not value:
        return (
            "ยังไม่มีข้อความให้อธิบายใหม่"
            if language == "thai"
            else "There is no explanation to simplify yet."
        )
    sentences = [
        part.strip()
        for part in value.replace("!", ".").replace("?", ".").split(".")
        if part.strip()
    ]
    kept = sentences[:2] if sentences else [value]
    shortened = ". ".join(kept)
    if len(shortened) > 420:
        shortened = shortened[:417].rsplit(" ", 1)[0].rstrip() + "…"
    prefix = (
        "อธิบายแบบง่าย: "
        if language == "thai"
        else "Simpler explanation: "
    )
    return prefix + shortened + ("." if not shortened.endswith((".", "…")) else "")


def limit_embed_fields(embed: Any, max_fields: int = 8) -> Any:
    """Keep the most important early fields for compact/mobile screens."""
    fields = list(getattr(embed, "fields", ()) or [])
    limit = max(1, int(max_fields))
    if len(fields) <= limit:
        return embed
    overflow = len(fields) - limit
    while len(embed.fields) > limit:
        embed.remove_field(limit)
    footer = str(getattr(getattr(embed, "footer", None), "text", "") or "")
    compact_note = f"Compact view: first {limit} fields shown ({overflow} hidden)."
    embed.set_footer(text=(footer + " • " if footer else "") + compact_note)
    return embed


def prefers_compact(preferences: dict | None) -> bool:
    prefs = preferences or {}
    return str(prefs.get("display_density", "standard")).lower() == "compact"


def prefers_reduced_motion(preferences: dict | None) -> bool:
    prefs = preferences or {}
    return str(prefs.get("motion_mode", "motion")).lower() == "reduced"


# High-contrast, colorblind-friendly series colors (Okabe–Ito inspired).
CHART_COLORS = {
    "close": "#000000",
    "sma20": "#0072B2",
    "sma50": "#E69F00",
    "historical": "#000000",
    "simulated": "#D55E00",
    "marker": "#009E73",
    "watermark": "#333333",
}
