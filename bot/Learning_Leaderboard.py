"""Learning-first public rankings with explicit privacy and no profit incentives."""

from __future__ import annotations

import math
from typing import Any, Iterable

from .Learning_Recommendations import completed_lesson_numbers
from .Paper_Portfolio import portfolio_snapshot
from .Portfolio_Risk import analyze_portfolio_risk
from .Trade_Journal import (
    DEFAULT_RISK_PLAN,
    LEGACY_RISK_PLAN,
    normalize_trade_journal,
)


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
    "diversification": {
        "label": "Diversification",
        "thai": "การกระจายความเสี่ยง",
        "emoji": "🧺",
        "field": "diversification_score",
    },
    "participation": {
        "label": "Consistent participation",
        "thai": "การมีส่วนร่วมสม่ำเสมอ",
        "emoji": "📅",
        "field": "participation_score",
    },
    "net_worth": {
        "label": "Simulated net worth — entertainment",
        "thai": "มูลค่าจำลอง — เพื่อความบันเทิง",
        "emoji": "🎮",
        "field": "net_worth",
        "entertainment": True,
    },
}


def _number(value: Any, default: float = 0.0) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return float(default)
    return parsed if math.isfinite(parsed) else float(default)


def _whole(value: Any) -> int:
    return max(0, int(_number(value)))


def _bounded(value: float) -> float:
    return max(0.0, min(100.0, float(value)))


def learning_ranking_metrics(
    user_id: int,
    row: dict,
    lesson_count: int,
) -> dict:
    """Calculate education scores; profit, win rate, and returns are never inputs."""
    lesson_total = max(1, int(lesson_count))
    completed = completed_lesson_numbers(row, lesson_total)
    lesson_score = len(completed) / lesson_total * 100.0

    journal = normalize_trade_journal(row.get("trade_journal", []))
    reflections = [
        entry
        for entry in journal
        if entry.get("reflection_at") or entry.get("reflection_quality")
    ]
    reflection_points = {
        "strong": 1.0,
        "mixed": 0.60,
        "needs_review": 0.25,
    }
    reflection_quality_average = (
        sum(
            reflection_points.get(str(entry.get("reflection_quality", "")), 0.0)
            for entry in reflections
        )
        / len(reflections)
        if reflections
        else 0.0
    )
    reflection_score = _bounded(
        reflection_quality_average * min(1.0, len(reflections) / 3.0) * 100.0
    )
    strong_reflections = sum(
        entry.get("reflection_quality") == "strong" for entry in reflections
    )

    planned_entries = [
        entry
        for entry in journal
        if entry.get("entry_type") == "position"
    ]
    prepared_plans = sum(
        bool(str(entry.get("risk_plan", "")).strip())
        and entry.get("risk_plan") not in {DEFAULT_RISK_PLAN, LEGACY_RISK_PLAN}
        for entry in planned_entries
    )
    risk_planning_score = _bounded(
        prepared_plans / max(3, len(planned_entries)) * 100.0
    )

    snapshot = portfolio_snapshot(
        row.get("portfolio_holdings", {}),
        _whole(row.get("money")),
        row.get("portfolio_market_date"),
        row,
    )
    risk = analyze_portfolio_risk(snapshot)
    diversification_score = float(risk.get("score", 0.0))
    largest_position_pct = float(risk.get("largest_position_pct", 0.0))
    similar_group_pct = max(
        (
            float(group.get("weight_pct", 0.0))
            for group in risk.get("behavior_groups", [])
        ),
        default=0.0,
    )
    # Multiple names with the same shared factor do not receive full credit.
    diversification_score -= max(0.0, largest_position_pct - 40.0) * 0.55
    diversification_score -= max(0.0, similar_group_pct - 35.0) * 0.35
    diversification_score = _bounded(diversification_score)

    mission_days = _whole(row.get("mission_days_completed"))
    quiz_attempts = _whole(row.get("quiz_attempts"))
    rag_questions = _whole(row.get("rag_questions"))
    simulation_rounds = _whole(row.get("rounds"))
    breadth = sum(
        value > 0
        for value in (
            quiz_attempts,
            rag_questions,
            simulation_rounds,
            len(reflections),
        )
    )
    learning_actions = quiz_attempts + rag_questions + simulation_rounds + len(reflections)
    participation_score = _bounded(
        min(70.0, mission_days * 7.0)
        + breadth * 5.0
        + min(10.0, learning_actions * 0.5)
    )

    learning_score = _bounded(
        lesson_score * 0.40
        + reflection_score * 0.20
        + risk_planning_score * 0.15
        + diversification_score * 0.10
        + participation_score * 0.15
    )

    return {
        "user_id": int(user_id),
        "username": str(row.get("username", "") or f"User {user_id}")[:100],
        "ranking_visibility": (
            "hidden"
            if str(row.get("ranking_visibility", "shown")).lower() == "hidden"
            else "shown"
        ),
        "learning_score": learning_score,
        "lesson_score": lesson_score,
        "lessons_completed": len(completed),
        "lesson_count": lesson_total,
        "reflection_score": reflection_score,
        "reflection_count": len(reflections),
        "strong_reflections": strong_reflections,
        "risk_planning_score": risk_planning_score,
        "prepared_risk_plans": prepared_plans,
        "planned_entries": len(planned_entries),
        "diversification_score": diversification_score,
        "risk_has_positions": bool(risk.get("has_positions")),
        "position_count": int(risk.get("position_count", 0)),
        "largest_position_pct": largest_position_pct,
        "similar_group_pct": similar_group_pct,
        "participation_score": participation_score,
        "mission_days_completed": mission_days,
        "learning_actions": learning_actions,
        "net_worth": float(snapshot["net_worth"]),
    }


def build_learning_leaderboard(
    users: dict[int, dict],
    lesson_count: int,
    category: str = "learning",
    caller_id: int | None = None,
    member_ids: Iterable[int] | None = None,
) -> dict:
    normalized_category = (
        category if category in LEADERBOARD_CATEGORIES else "learning"
    )
    allowed = {int(value) for value in member_ids} if member_ids is not None else None
    metrics = [
        learning_ranking_metrics(user_id, row, lesson_count)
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
    ranked = [{**item, "rank": index} for index, item in enumerate(visible, start=1)]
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
        "visible_count": len(ranked),
        "hidden_count": len(metrics) - len(ranked),
    }
