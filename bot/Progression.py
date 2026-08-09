"""Pure definitions and calculations for missions and learning achievements."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

from .Curriculum import LESSONS
from .Localization import normalize_language, tr


BANGKOK_TIMEZONE = ZoneInfo("Asia/Bangkok")
MISSION_XP = 25
DAILY_COMPLETION_BONUS_XP = 75

MISSION_DEFINITIONS = (
    {
        "activity": "lesson",
        "field": "mission_lesson",
        "emoji": "📘",
        "title_key": "mission_lesson_title",
        "command": "/learn",
    },
    {
        "activity": "simulation",
        "field": "mission_practice",
        "emoji": "📈",
        "title_key": "mission_simulation_title",
        "command": "/simulate",
    },
    {
        "activity": "question",
        "field": "mission_question",
        "emoji": "💬",
        "title_key": "mission_question_title",
        "command": "/research",
    },
)


def bangkok_date_key(now: datetime | None = None) -> str:
    current = now or datetime.now(BANGKOK_TIMEZONE)
    if current.tzinfo is None:
        current = current.replace(tzinfo=BANGKOK_TIMEZONE)
    return current.astimezone(BANGKOK_TIMEZONE).date().isoformat()


def reset_daily_state(row: Dict[str, Any], date_key: str | None = None) -> bool:
    today = date_key or bangkok_date_key()
    if str(row.get("mission_date", "")) == today:
        return False

    row["mission_date"] = today
    for mission in MISSION_DEFINITIONS:
        row[mission["field"]] = 0
    row["mission_bonus_claimed"] = 0
    return True


def mission_snapshot(row: Dict[str, Any], language: str = "english") -> Dict[str, Any]:
    language = normalize_language(language)
    missions = []
    for mission in MISSION_DEFINITIONS:
        completed = bool(int(row.get(mission["field"], 0)))
        missions.append(
            {
                **mission,
                "title": tr(mission["title_key"], language),
                "completed": completed,
            }
        )
    completed_count = sum(item["completed"] for item in missions)
    return {
        "date": str(row.get("mission_date", "")),
        "missions": missions,
        "completed": completed_count,
        "total": len(missions),
        "all_completed": completed_count == len(missions),
        "bonus_claimed": bool(int(row.get("mission_bonus_claimed", 0))),
        "mission_days_completed": int(row.get("mission_days_completed", 0)),
        "language": language,
    }


def achievement_catalog(
    row: Dict[str, Any],
    lesson_goal: int | None = None,
    language: str = "english",
) -> List[Dict[str, Any]]:
    language = normalize_language(language)
    lesson_goal = len(LESSONS) if lesson_goal is None else max(1, int(lesson_goal))
    definitions = (
        (
            "welcome",
            "👋",
            "achievement_welcome_title",
            "achievement_welcome_description",
            int(row.get("onboarding_complete", 0)),
            1,
        ),
        (
            "first_lesson",
            "📘",
            "achievement_first_lesson_title",
            "achievement_first_lesson_description",
            int(row.get("lesson_progress", 0)),
            1,
        ),
        (
            "simulation_regular",
            "🔁",
            "achievement_simulation_regular_title",
            "achievement_simulation_regular_description",
            int(row.get("rounds", 0)),
            5,
        ),
        (
            "first_simulation",
            "📈",
            "achievement_first_simulation_title",
            "achievement_first_simulation_description",
            int(row.get("rounds", 0)),
            1,
        ),
        (
            "curious_learner",
            "🔎",
            "achievement_curious_learner_title",
            "achievement_curious_learner_description",
            int(row.get("rag_questions", 0)),
            5,
        ),
        (
            "foundation_graduate",
            "🎓",
            "achievement_foundation_graduate_title",
            "achievement_foundation_graduate_description",
            int(row.get("lesson_progress", 0)),
            lesson_goal,
        ),
        (
            "consistent_student",
            "🗓️",
            "achievement_consistent_student_title",
            "achievement_consistent_student_description",
            int(row.get("mission_days_completed", 0)),
            3,
        ),
        (
            "market_apprentice",
            "🧭",
            "achievement_market_apprentice_title",
            "achievement_market_apprentice_description",
            int(row.get("rounds", 0)),
            10,
        ),
    )
    return [
        {
            "id": badge_id,
            "emoji": emoji,
            "title": tr(title, language),
            "description": tr(description, language),
            "current": min(max(0, current), target),
            "target": target,
            "unlocked": current >= target,
        }
        for badge_id, emoji, title, description, current, target in definitions
    ]
