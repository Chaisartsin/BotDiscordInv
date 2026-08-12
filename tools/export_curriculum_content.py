"""Export current in-Python curriculum into versioned content files."""

from __future__ import annotations

import json
from pathlib import Path

from bot.Curriculum import (
    CURRICULUM_GROUPS,
    LEGACY_COMPLETION_SUCCESSORS,
    LESSONS,
)
from bot.Learning_Assessment import CAPSTONE_QUESTIONS
from bot.Learning_Content import LEARNING_GOALS

ROOT = Path(__file__).resolve().parents[1]
CONTENT = ROOT / "content" / "curriculum"
CORE_SLUGS = (
    "saving_vs_investing",
    "emergency_funds",
    "time_horizons",
    "compounding",
    "risk_capacity_tolerance",
    "stocks",
    "bonds",
    "diversification",
    "asset_allocation",
    "fees_costs",
    "measuring_performance",
    "building_first_portfolio",
    "quality_vs_price",
    "scams_misinformation",
    "overconfidence",
)


def main() -> None:
    modules_dir = CONTENT / "modules"
    modules_dir.mkdir(parents=True, exist_ok=True)
    (CONTENT / "capstone").mkdir(parents=True, exist_ok=True)

    available = {lesson["slug"] for lesson in LESSONS}
    missing = [slug for slug in CORE_SLUGS if slug not in available]
    if missing:
        print("WARNING missing core slugs:", missing)
        print("available sample:", sorted(available)[:20])

    order = [lesson["slug"] for lesson in LESSONS]
    manifest = {
        "schema_version": 1,
        "content_version": "1.0.0",
        "lesson_order": order,
        "legacy_completion_successors": list(LEGACY_COMPLETION_SUCCESSORS),
        "core_slugs": [slug for slug in CORE_SLUGS if slug in available],
        "groups": {
            group_id: dict(meta)
            for group_id, meta in CURRICULUM_GROUPS.items()
        },
        "goals": {
            goal_id: {
                "english": meta["english"],
                "thai": meta["thai"],
                "related_slugs": list(meta.get("related_slugs", meta.get("lessons", ()))),
            }
            if False
            else meta
            for goal_id, meta in LEARNING_GOALS.items()
        },
    }
    # Normalize goals export from actual structure
    goals_export = {}
    for goal_id, meta in LEARNING_GOALS.items():
        goals_export[goal_id] = {
            key: value
            for key, value in meta.items()
            if key != "related" or True
        }
    # Use Learning_Content structure as-is via related helper
    from bot.Learning_Content import goal_related_lessons, LEARNING_GOALS as GOALS

    goals_export = {}
    for goal_id, meta in GOALS.items():
        related = []
        # related lessons are by number via goal_related_lessons; store slugs
        numbers = goal_related_lessons(goal_id)
        for number in numbers:
            if 1 <= number <= len(LESSONS):
                related.append(LESSONS[number - 1]["slug"])
        goals_export[goal_id] = {
            "english": meta.get("english") or meta.get("label_en") or goal_id,
            "thai": meta.get("thai") or meta.get("label_th") or goal_id,
            "related_slugs": related,
            "raw": {k: v for k, v in meta.items() if k not in {"english", "thai"}},
        }
    # Simpler: dump goals yaml-like from LEARNING_GOALS directly
    manifest["goals"] = {
        goal_id: dict(meta) for goal_id, meta in LEARNING_GOALS.items()
    }

    (CONTENT / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (CONTENT / "capstone" / "v1.json").write_text(
        json.dumps({"schema_version": 1, "questions": list(CAPSTONE_QUESTIONS)}, ensure_ascii=False, indent=2),
        encoding="utf-8",
    )

    for lesson in LESSONS:
        slug = lesson["slug"]
        tier = "core" if slug in CORE_SLUGS else "supporting"
        payload = {
            "schema_version": 1,
            "slug": slug,
            "group": lesson["group"],
            "tier": tier,
            "module_version": "1.0.0" if tier == "supporting" else "1.0.0",
            "title": {"english": lesson["title_en"], "thai": lesson["title"]},
            "objective": {
                "english": lesson["objective_en"],
                "thai": lesson["objective"],
            },
            "body": {"english": lesson["body_en"], "thai": lesson["body"]},
            "why_it_matters": {
                "english": lesson["why_it_matters_en"],
                "thai": lesson["why_it_matters"],
            },
            "terms": {
                "english": lesson["terms_en"],
                "thai": lesson["terms"],
            },
            "legacy_quiz": {
                "question": {
                    "english": lesson["question_en"],
                    "thai": lesson["question"],
                },
                "options": {
                    "english": list(lesson["options_en"]),
                    "thai": list(lesson["options"]),
                },
                "explanation": {
                    "english": lesson["explanation_en"],
                    "thai": lesson["explanation"],
                },
                "correct": lesson["correct"],
            },
            "question_bank": list(lesson["question_bank"]),
        }
        path = modules_dir / f"{slug}.json"
        path.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
        print("wrote", path.relative_to(ROOT), "tier=", tier)

    print("exported", len(LESSONS), "modules")
    print("core count", sum(1 for lesson in LESSONS if lesson["slug"] in CORE_SLUGS))


if __name__ == "__main__":
    main()
