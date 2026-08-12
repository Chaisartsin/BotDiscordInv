"""Safe community learning boards (Priority 33).

Server-local activity only, private by default, anti-gaming scores, and no
public balances or holdings.
"""

from __future__ import annotations

import math
from typing import Any, Iterable

from .Progression import bangkok_date_key


MIN_BOARD_PARTICIPANTS = 3

LEADERBOARD_CATEGORIES = {
    "learning": {
        "label": "Learning progress",
        "thai": "ความก้าวหน้าการเรียน",
        "emoji": "🎓",
        "field": "learning_score",
    },
    "lessons": {
        "label": "Lesson completion",
        "thai": "การจบบทเรียน",
        "emoji": "📚",
        "field": "lesson_score",
    },
    "reflection": {
        "label": "Reflection quality",
        "thai": "คุณภาพการทบทวน",
        "emoji": "🧠",
        "field": "reflection_score",
    },
    "risk_planning": {
        "label": "Risk planning",
        "thai": "การวางแผนความเสี่ยง",
        "emoji": "🛡️",
        "field": "risk_planning_score",
    },
    "participation": {
        "label": "Consistent participation",
        "thai": "การมีส่วนร่วมสม่ำเสมอ",
        "emoji": "📅",
        "field": "participation_score",
    },
}


def default_community_activity() -> dict[str, Any]:
    return {
        "unique_lessons": [],
        "reflections": [],
        "risk_plans": 0,
        "risk_plan_days": [],
        "activity_days": [],
        "simulation_sessions": 0,
    }


def normalize_community_activity(raw: object) -> dict[str, Any]:
    base = default_community_activity()
    if not isinstance(raw, dict):
        return base
    lessons: list[int] = []
    for item in raw.get("unique_lessons") or []:
        try:
            value = int(item)
        except (TypeError, ValueError):
            continue
        if value not in lessons and 1 <= value <= 100:
            lessons.append(value)
    reflections: list[dict[str, str]] = []
    for item in raw.get("reflections") or []:
        if not isinstance(item, dict):
            continue
        quality = str(item.get("quality") or "").lower()
        if quality not in {"strong", "mixed", "needs_review"}:
            continue
        day = str(item.get("day") or "")[:32]
        reflections.append({"quality": quality, "day": day})
    days: list[str] = []
    for item in raw.get("activity_days") or []:
        day = str(item or "")[:32]
        if day and day not in days:
            days.append(day)
    risk_plan_days: list[str] = []
    for item in raw.get("risk_plan_days") or raw.get("_risk_days") or []:
        day = str(item or "")[:32]
        if day and day not in risk_plan_days:
            risk_plan_days.append(day)
    try:
        risk_plans = max(0, int(raw.get("risk_plans") or 0))
    except (TypeError, ValueError):
        risk_plans = 0
    if risk_plan_days:
        risk_plans = len(risk_plan_days)
    try:
        simulations = max(0, int(raw.get("simulation_sessions") or 0))
    except (TypeError, ValueError):
        simulations = 0
    return {
        "unique_lessons": lessons[:100],
        "reflections": reflections[-40:],
        "risk_plans": min(risk_plans, 50),
        "risk_plan_days": risk_plan_days[-60:],
        "activity_days": days[-120:],
        "simulation_sessions": min(simulations, 200),
    }


def apply_community_activity_event(
    activity: dict[str, Any],
    event: str,
    *,
    lesson_number: int | None = None,
    reflection_quality: str | None = None,
    day_key: str | None = None,
) -> dict[str, Any]:
    """Mutate a normalized activity payload for one server-local event."""
    current = normalize_community_activity(activity)
    day = str(day_key or bangkok_date_key())[:32]
    if day and day not in current["activity_days"]:
        current["activity_days"].append(day)
        current["activity_days"] = current["activity_days"][-120:]

    if event == "lesson" and lesson_number is not None:
        number = int(lesson_number)
        if number not in current["unique_lessons"] and 1 <= number <= 100:
            current["unique_lessons"].append(number)
    elif event == "reflection":
        quality = str(reflection_quality or "mixed").lower()
        if quality not in {"strong", "mixed", "needs_review"}:
            quality = "mixed"
        if not any(item.get("day") == day for item in current["reflections"]):
            current["reflections"].append({"quality": quality, "day": day})
            current["reflections"] = current["reflections"][-40:]
    elif event == "risk_plan":
        if day and day not in current["risk_plan_days"]:
            current["risk_plan_days"].append(day)
            current["risk_plan_days"] = current["risk_plan_days"][-60:]
        current["risk_plans"] = min(50, len(current["risk_plan_days"]))
    elif event == "simulation":
        current["simulation_sessions"] = min(
            200,
            int(current["simulation_sessions"]) + 1,
        )
    return current


def _bounded(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def _diminishing_count(count: int, *, soft_cap: int, hard_cap: int) -> float:
    """Map raw counts to 0..1 with strong diminishing returns after soft_cap."""
    n = max(0, int(count))
    soft = max(1, int(soft_cap))
    hard = max(soft, int(hard_cap))
    if n <= soft:
        return n / soft
    extra = n - soft
    span = max(1, hard - soft)
    return min(1.0, 1.0 + math.sqrt(extra / span) * 0.35)


def community_ranking_metrics(
    user_id: int,
    row: dict,
    lesson_count: int,
) -> dict:
    """Score only server-local community activity; never uses cash or holdings."""
    lesson_total = max(1, int(lesson_count))
    activity = normalize_community_activity(row.get("community_activity"))
    prepared_plans = int(activity.get("risk_plans") or 0)

    unique_lessons = list(activity.get("unique_lessons") or [])
    lesson_score = _bounded(len(unique_lessons) / lesson_total * 100.0)

    reflection_points = {"strong": 1.0, "mixed": 0.55, "needs_review": 0.2}
    reflections = list(activity.get("reflections") or [])
    quality_sum = sum(
        reflection_points.get(str(item.get("quality")), 0.0) for item in reflections
    )
    reflection_score = (
        _bounded((quality_sum / 5.0) * 100.0 * min(1.0, len(reflections) / 5.0))
        if reflections
        else 0.0
    )
    strong_reflections = sum(
        1 for item in reflections if item.get("quality") == "strong"
    )

    risk_planning_score = _bounded(
        _diminishing_count(prepared_plans, soft_cap=3, hard_cap=8) * 100.0
    )

    activity_days = list(activity.get("activity_days") or [])
    simulation_sessions = int(activity.get("simulation_sessions") or 0)
    participation_score = _bounded(
        _diminishing_count(len(activity_days), soft_cap=14, hard_cap=40) * 85.0
        + _diminishing_count(simulation_sessions, soft_cap=6, hard_cap=20) * 15.0
    )

    learning_score = _bounded(
        lesson_score * 0.40
        + reflection_score * 0.25
        + risk_planning_score * 0.20
        + participation_score * 0.15
    )

    visibility = str(row.get("ranking_visibility", "hidden")).lower()
    return {
        "user_id": int(user_id),
        "username": str(row.get("username", "") or f"User {user_id}")[:100],
        "ranking_visibility": "shown" if visibility == "shown" else "hidden",
        "learning_score": learning_score,
        "lesson_score": lesson_score,
        "lessons_completed": len(unique_lessons),
        "lesson_count": lesson_total,
        "reflection_score": reflection_score,
        "reflection_count": len(reflections),
        "strong_reflections": strong_reflections,
        "risk_planning_score": risk_planning_score,
        "prepared_risk_plans": prepared_plans,
        "planned_entries": prepared_plans,
        "participation_score": participation_score,
        "mission_days_completed": len(activity_days),
        "learning_actions": len(activity_days) + simulation_sessions,
        "server_local": True,
    }


def build_learning_leaderboard(
    users: dict[int, dict],
    lesson_count: int,
    category: str = "learning",
    caller_id: int | None = None,
    member_ids: Iterable[int] | None = None,
    *,
    board_enabled: bool = True,
    min_participants: int = MIN_BOARD_PARTICIPANTS,
) -> dict:
    normalized_category = (
        category if category in LEADERBOARD_CATEGORIES else "learning"
    )
    allowed = {int(value) for value in member_ids} if member_ids is not None else None
    metrics = [
        community_ranking_metrics(user_id, row, lesson_count)
        for user_id, row in users.items()
        if allowed is None or int(user_id) in allowed
    ]
    caller = next(
        (item for item in metrics if item["user_id"] == int(caller_id or 0)),
        None,
    )
    visible = [item for item in metrics if item["ranking_visibility"] == "shown"]
    field = LEADERBOARD_CATEGORIES[normalized_category]["field"]
    visible.sort(
        key=lambda item: (
            -float(item[field]),
            -float(item["lesson_score"]),
            -float(item["reflection_score"]),
            item["username"].casefold(),
            item["user_id"],
        )
    )
    min_needed = max(1, int(min_participants))
    board_available = bool(board_enabled) and len(visible) >= min_needed
    ranked = (
        [{**item, "rank": index} for index, item in enumerate(visible, start=1)]
        if board_available
        else []
    )
    caller_rank = next(
        (item["rank"] for item in ranked if item["user_id"] == int(caller_id or 0)),
        None,
    )
    return {
        "category": normalized_category,
        "definition": LEADERBOARD_CATEGORIES[normalized_category],
        "entries": ranked,
        "caller": caller,
        "caller_rank": caller_rank,
        "visible_count": len(visible),
        "hidden_count": len(metrics) - len(visible),
        "board_enabled": bool(board_enabled),
        "board_available": board_available,
        "min_participants": min_needed,
        "opted_in_count": len(visible),
    }


# Backward-compatible alias used by older imports/tests.
learning_ranking_metrics = community_ranking_metrics
