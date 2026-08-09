"""Extensible user-experience, language, and accessibility preferences."""

from __future__ import annotations

from typing import Any, Dict


# English is the canonical/default copy. Thai localizations are kept beside it
# so adding another interface language does not require changing persistence.
PREFERENCE_DEFINITIONS = {
    "language": {
        "title": "Language",
        "emoji": "🌐",
        "default": "english",
        "options": {
            "english": {
                "label": "English",
                "description": "Show generated lessons and explanations in English",
            },
            "thai": {
                "label": "Thai (ไทย)",
                "description": "Show generated lessons and explanations in Thai",
            },
        },
        "localizations": {
            "thai": {
                "title": "ภาษา",
                "options": {
                    "english": {
                        "label": "English (อังกฤษ)",
                        "description": "แสดงบทเรียนและคำอธิบายที่สร้างขึ้นเป็นภาษาอังกฤษ",
                    },
                    "thai": {
                        "label": "ภาษาไทย",
                        "description": "แสดงบทเรียนและคำอธิบายที่สร้างขึ้นเป็นภาษาไทย",
                    },
                },
            }
        },
    },
    "reading_mode": {
        "title": "Reading style",
        "emoji": "📖",
        "default": "simple",
        "options": {
            "simple": {
                "label": "Simple explanations",
                "description": "Shorter text and explained terms across lessons, reports, and answers",
            },
            "standard": {
                "label": "Standard detail",
                "description": "More detail and normal terminology across every learning screen",
            },
        },
        "localizations": {
            "thai": {
                "title": "ระดับการอ่าน",
                "options": {
                    "simple": {
                        "label": "ภาษาแบบง่าย",
                        "description": "ข้อความสั้นและอธิบายศัพท์ในบทเรียน รายงาน และคำตอบ",
                    },
                    "standard": {
                        "label": "รายละเอียดมาตรฐาน",
                        "description": "รายละเอียดมากขึ้นและใช้ศัพท์ปกติในทุกหน้าการเรียน",
                    },
                },
            }
        },
    },
    "visual_mode": {
        "title": "Display",
        "emoji": "🖼️",
        "default": "visual",
        "options": {
            "visual": {
                "label": "Text with charts",
                "description": "Show charts together with written explanations",
            },
            "text_only": {
                "label": "Text only",
                "description": "Skip chart images and explain the numbers in text",
            },
        },
        "localizations": {
            "thai": {
                "title": "การแสดงผล",
                "options": {
                    "visual": {
                        "label": "ข้อความพร้อมกราฟ",
                        "description": "แสดงกราฟพร้อมคำอธิบายเป็นข้อความ",
                    },
                    "text_only": {
                        "label": "ข้อความล้วน",
                        "description": "ไม่ส่งรูปกราฟและใช้ข้อมูลตัวเลขแทน",
                    },
                },
            }
        },
    },
    "privacy_mode": {
        "title": "Privacy",
        "emoji": "🔐",
        "default": "private",
        "options": {
            "public": {
                "label": "Show in the channel",
                "description": "Allow general information and profiles to be visible",
            },
            "private": {
                "label": "Only visible to me",
                "description": "Keep data, portfolio, and simulation replies private",
            },
        },
        "localizations": {
            "thai": {
                "title": "ความเป็นส่วนตัว",
                "options": {
                    "public": {
                        "label": "แสดงในช่องสนทนา",
                        "description": "ข้อมูลทั่วไปและโปรไฟล์แสดงให้สมาชิกเห็น",
                    },
                    "private": {
                        "label": "ตอบเฉพาะฉัน",
                        "description": "คำตอบข้อมูล พอร์ต และการจำลองเป็นข้อความส่วนตัว",
                    },
                },
            }
        },
    },
}


def default_preferences() -> Dict[str, str]:
    return {
        key: str(definition["default"])
        for key, definition in PREFERENCE_DEFINITIONS.items()
    }


def normalize_preferences(raw: Any) -> Dict[str, str]:
    source = raw if isinstance(raw, dict) else {}
    normalized = {}
    for key, definition in PREFERENCE_DEFINITIONS.items():
        value = str(source.get(key, definition["default"])).strip().lower()
        if value not in definition["options"]:
            value = str(definition["default"])
        normalized[key] = value
    return normalized


def validate_preference(key: str, value: str) -> str:
    definition = PREFERENCE_DEFINITIONS.get(key)
    if definition is None:
        raise ValueError(f"Unknown preference: {key}")
    normalized = str(value).strip().lower()
    if normalized not in definition["options"]:
        raise ValueError(f"Invalid value for {key}: {value}")
    return normalized


def preference_definition(
    key: str,
    language: str = "english",
) -> Dict[str, Any]:
    """Return display metadata localized for the active interface language."""
    if key not in PREFERENCE_DEFINITIONS:
        raise ValueError(f"Unknown preference: {key}")
    source = PREFERENCE_DEFINITIONS[key]
    language = "thai" if str(language).lower() == "thai" else "english"
    localized = source.get("localizations", {}).get(language, {})
    localized_options = localized.get("options", {})
    options = {
        value: {
            **option,
            **localized_options.get(value, {}),
        }
        for value, option in source["options"].items()
    }
    return {
        "title": localized.get("title", source["title"]),
        "emoji": source["emoji"],
        "default": source["default"],
        "options": options,
    }


def preference_option(
    key: str,
    value: str,
    language: str = "english",
) -> Dict[str, str]:
    normalized = validate_preference(key, value)
    definition = preference_definition(key, language)
    return dict(definition["options"][normalized])
