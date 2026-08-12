"""Load versioned curriculum modules from content/curriculum."""

from __future__ import annotations

import json
from collections import OrderedDict
from copy import deepcopy
from pathlib import Path
from typing import Any

CONTENT_ROOT = Path(__file__).resolve().parents[1] / "content" / "curriculum"
CURRENT_CONTENT_SCHEMA = 1
CURRENT_CONTENT_VERSION = "1.1.0"

QUESTION_KINDS = (
    "concept",
    "term",
    "applied",
    "numerical",
    "document",
    "transfer",
)


def _read_json(path: Path) -> dict:
    return json.loads(path.read_text(encoding="utf-8"))


def _migrate_manifest(manifest: dict) -> dict:
    version = int(manifest.get("schema_version", 0) or 0)
    data = dict(manifest)
    if version < 1:
        data["schema_version"] = 1
        data.setdefault("content_version", "1.0.0")
        data.setdefault("lesson_order", [])
        data.setdefault("core_slugs", [])
        data.setdefault("groups", {})
        data.setdefault("goals", {})
        data.setdefault("legacy_completion_successors", [])
        version = 1
    # Future schema bumps go here (2, 3, ...).
    data["schema_version"] = CURRENT_CONTENT_SCHEMA
    return data


def _migrate_module(module: dict) -> dict:
    version = int(module.get("schema_version", 0) or 0)
    data = dict(module)
    if version < 1:
        data["schema_version"] = 1
        data.setdefault("tier", "supporting")
        data.setdefault("module_version", "1.0.0")
        version = 1
    bank = []
    for item in data.get("question_bank", []):
        question = dict(item)
        kind = str(question.get("kind") or "").strip().lower()
        if kind not in QUESTION_KINDS:
            if question.get("applied"):
                kind = "applied"
            elif str(question.get("id", "")).endswith("-term"):
                kind = "term"
            elif str(question.get("id", "")).endswith("-concept"):
                kind = "concept"
            else:
                kind = "applied"
        question["kind"] = kind
        question["applied"] = bool(
            question.get("applied")
            or kind in {"applied", "numerical", "document", "transfer"}
        )
        bank.append(question)
    data["question_bank"] = bank
    data["schema_version"] = CURRENT_CONTENT_SCHEMA
    return data


def _module_to_runtime(module: dict) -> dict:
    title = module["title"]
    objective = module["objective"]
    body = module["body"]
    why = module["why_it_matters"]
    terms = module["terms"]
    legacy = module.get("legacy_quiz") or {}
    legacy_question = legacy.get("question") or {
        "english": objective["english"],
        "thai": objective["thai"],
    }
    legacy_options = legacy.get("options") or {
        "english": [objective["english"], "Ignore the goal.", "Guarantee a profit."],
        "thai": [objective["thai"], "ไม่สนใจเป้าหมาย", "รับประกันกำไร"],
    }
    legacy_explanation = legacy.get("explanation") or {
        "english": why["english"],
        "thai": why["thai"],
    }
    return {
        "group": module["group"],
        "slug": module["slug"],
        "tier": module.get("tier", "supporting"),
        "module_version": module.get("module_version", "1.0.0"),
        "title": title["thai"],
        "title_en": title["english"],
        "short_title": title["english"],
        "objective": objective["thai"],
        "objective_en": objective["english"],
        "body": body["thai"],
        "body_en": body["english"],
        "why_it_matters": why["thai"],
        "why_it_matters_en": why["english"],
        "terms": terms["thai"],
        "terms_en": terms["english"],
        "question": legacy_question["thai"],
        "question_en": legacy_question["english"],
        "options": tuple(legacy_options["thai"]),
        "options_en": tuple(legacy_options["english"]),
        "explanation": legacy_explanation["thai"],
        "explanation_en": legacy_explanation["english"],
        "correct": int(legacy.get("correct", 0)),
        "question_bank": tuple(module["question_bank"]),
    }


def load_curriculum(
    content_root: Path | None = None,
) -> tuple[OrderedDict, list[dict], tuple[str, ...], dict, dict]:
    root = Path(content_root) if content_root else CONTENT_ROOT
    manifest = _migrate_manifest(_read_json(root / "manifest.json"))
    groups = OrderedDict(
        (group_id, dict(meta)) for group_id, meta in manifest["groups"].items()
    )
    lessons: list[dict] = []
    for slug in manifest["lesson_order"]:
        path = root / "modules" / f"{slug}.json"
        module = _migrate_module(_read_json(path))
        if slug in set(manifest.get("core_slugs", [])):
            module["tier"] = "core"
        lessons.append(_module_to_runtime(module))
    legacy = tuple(manifest.get("legacy_completion_successors") or ())
    goals = dict(manifest.get("goals") or {})
    return groups, lessons, legacy, goals, manifest


def _load_capstone_payload(content_root: Path | None = None) -> dict:
    root = Path(content_root) if content_root else CONTENT_ROOT
    path = root / "capstone" / "v1.json"
    if not path.exists():
        return {"schema_version": CURRENT_CONTENT_SCHEMA, "questions": [], "scoring": {}}
    payload = _read_json(path)
    version = int(payload.get("schema_version", 0) or 0)
    data = dict(payload)
    if version < 1:
        data["schema_version"] = 1
        data.setdefault("questions", [])
        data.setdefault(
            "scoring",
            {
                "demonstrated_requires": {
                    "min_correct_ratio": 0.75,
                    "min_applied_correct": 2,
                    "min_transfer_or_numerical_correct": 1,
                    "meaningful_reflection_chars": 15,
                },
                "first_demonstrated_bonus_xp": 100,
                "process_bonus_xp": 40,
            },
        )
    data["schema_version"] = CURRENT_CONTENT_SCHEMA
    return data


def load_capstone_questions(content_root: Path | None = None) -> tuple[dict, ...]:
    payload = _load_capstone_payload(content_root)
    migrated = []
    for item in payload.get("questions") or []:
        question = dict(item)
        question_id = str(question.get("id", ""))
        if "transfer" in question_id:
            default_kind = "transfer"
        elif "numerical" in question_id:
            default_kind = "numerical"
        elif "document" in question_id:
            default_kind = "document"
        elif "process" in question_id:
            default_kind = "process"
        else:
            default_kind = "applied"
        question.setdefault("kind", default_kind)
        if question["kind"] == "process":
            # Process items remain applied evidence for scoring.
            question["applied"] = True
        else:
            question["applied"] = True
        migrated.append(question)
    return tuple(migrated)


def load_capstone_scoring(content_root: Path | None = None) -> dict:
    payload = _load_capstone_payload(content_root)
    scoring = dict(payload.get("scoring") or {})
    scoring.setdefault(
        "demonstrated_requires",
        {
            "min_correct_ratio": 0.75,
            "min_applied_correct": 2,
            "min_transfer_or_numerical_correct": 1,
            "meaningful_reflection_chars": 15,
        },
    )
    scoring.setdefault("first_demonstrated_bonus_xp", 100)
    scoring.setdefault("process_bonus_xp", 40)
    return scoring


def content_health(content_root: Path | None = None) -> dict[str, Any]:
    root = Path(content_root) if content_root else CONTENT_ROOT
    groups, lessons, legacy, goals, manifest = load_curriculum(root)
    core = [lesson for lesson in lessons if lesson.get("tier") == "core"]
    return {
        "schema_version": manifest.get("schema_version"),
        "content_version": manifest.get("content_version"),
        "lesson_count": len(lessons),
        "core_count": len(core),
        "group_count": len(groups),
        "legacy_successors": len(legacy),
        "goal_count": len(goals),
        "capstone_count": len(load_capstone_questions(root)),
        "path": str(root),
    }
