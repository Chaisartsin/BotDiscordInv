"""Reusable accessibility checks for Discord embeds and component views.

The functions use duck typing so the audit can inspect discord.py objects without
importing or starting the bot. They never write user data or contact Discord.
"""

from __future__ import annotations

import re
import unicodedata
from typing import Any, Iterable


DISCORD_EMBED_LIMITS = {
    "title": 256,
    "description": 4096,
    "field_name": 256,
    "field_value": 1024,
    "field_count": 25,
    "footer": 2048,
    "author": 256,
    "total": 6000,
}

# These are review targets, not Discord API limits. They keep key screens easier
# to scan on narrow phones without hiding information.
MOBILE_REVIEW_TARGETS = {
    "title": 80,
    "description": 1800,
    "field_count": 8,
    "button_label": 32,
    "select_placeholder": 50,
}


def _text(value: Any) -> str:
    return "" if value is None else str(value)


def is_emoji_only(value: Any) -> bool:
    """Return True when text communicates only symbols, emoji, or punctuation."""
    text = _text(value).strip()
    if not text:
        return False
    return not any(
        character.isalnum()
        or "THAI" in unicodedata.name(character, "")
        for character in text
    )


def audit_embed(embed: Any, *, mobile_targets: bool = True) -> list[str]:
    """Return human-readable Discord-limit and narrow-screen findings."""
    findings: list[str] = []
    title = _text(getattr(embed, "title", ""))
    description = _text(getattr(embed, "description", ""))
    footer = _text(getattr(getattr(embed, "footer", None), "text", ""))
    author = _text(getattr(getattr(embed, "author", None), "name", ""))
    fields: Iterable[Any] = getattr(embed, "fields", ()) or ()
    fields = list(fields)

    values = {
        "title": title,
        "description": description,
        "footer": footer,
        "author": author,
    }
    for key, value in values.items():
        limit = DISCORD_EMBED_LIMITS[key]
        if len(value) > limit:
            findings.append(f"ERROR: {key} is {len(value)} characters; Discord allows {limit}.")
    if len(fields) > DISCORD_EMBED_LIMITS["field_count"]:
        findings.append(
            f"ERROR: embed has {len(fields)} fields; Discord allows {DISCORD_EMBED_LIMITS['field_count']}."
        )
    total = sum(len(value) for value in values.values())
    for index, field in enumerate(fields, start=1):
        name = _text(getattr(field, "name", ""))
        value = _text(getattr(field, "value", ""))
        total += len(name) + len(value)
        if len(name) > DISCORD_EMBED_LIMITS["field_name"]:
            findings.append(f"ERROR: field {index} name is longer than 256 characters.")
        if len(value) > DISCORD_EMBED_LIMITS["field_value"]:
            findings.append(f"ERROR: field {index} value is longer than 1,024 characters.")
    if total > DISCORD_EMBED_LIMITS["total"]:
        findings.append(f"ERROR: embed text totals {total} characters; Discord allows 6,000.")

    if mobile_targets:
        if len(title) > MOBILE_REVIEW_TARGETS["title"]:
            findings.append(f"REVIEW: title is {len(title)} characters on a narrow screen.")
        if len(description) > MOBILE_REVIEW_TARGETS["description"]:
            findings.append(f"REVIEW: description is {len(description)} characters on a narrow screen.")
        if len(fields) > MOBILE_REVIEW_TARGETS["field_count"]:
            findings.append(f"REVIEW: {len(fields)} fields may require substantial mobile scrolling.")
    return findings


def audit_view(view: Any, *, mobile_targets: bool = True) -> list[str]:
    """Check that controls have text names and remain compact on mobile."""
    findings: list[str] = []
    children = list(getattr(view, "children", ()) or ())
    for index, item in enumerate(children, start=1):
        label = _text(getattr(item, "label", "")).strip()
        placeholder = _text(getattr(item, "placeholder", "")).strip()
        control_name = label or placeholder
        if not control_name:
            findings.append(f"ERROR: control {index} has no text label or placeholder.")
            continue
        if is_emoji_only(control_name):
            findings.append(f"ERROR: control {index} uses symbols or emoji as its only name.")
        if len(label) > 80:
            findings.append(f"ERROR: button label {index} is longer than Discord's 80-character limit.")
        if len(placeholder) > 150:
            findings.append(f"ERROR: select placeholder {index} is longer than Discord's 150-character limit.")
        if mobile_targets and label and len(label) > MOBILE_REVIEW_TARGETS["button_label"]:
            findings.append(f"REVIEW: button {index} label is {len(label)} characters on a narrow screen.")
        if mobile_targets and placeholder and len(placeholder) > MOBILE_REVIEW_TARGETS["select_placeholder"]:
            findings.append(f"REVIEW: select {index} placeholder is {len(placeholder)} characters on a narrow screen.")
    return findings


def source_has_chart_text_alternative(source: str) -> bool:
    """Recognize the explicit text alternatives used beside generated charts."""
    normalized = re.sub(r"\s+", " ", source).casefold()
    markers = (
        "chart in text",
        "chart text alternative",
        "short chart alt",
        "extended chart alt",
        "คำอธิบายกราฟแบบข้อความ",
        "กราฟสั้น",
        "กราฟแบบยาว",
        "เส้นทางผลตอบแทนรายวัน",
        "daily return path",
        "daily path table",
        "day | return | direction",
        "daily returns",
    )
    return any(marker.casefold() in normalized for marker in markers)

