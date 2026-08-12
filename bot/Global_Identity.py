"""Merge rules for promoting per-server learner rows into one global identity."""

from __future__ import annotations

from copy import deepcopy
from typing import Any

from .Accessibility import default_preferences, normalize_preferences
from .Learning_Assessment import (
    learning_state,
    normalize_assessment_record,
    normalize_assessment_records,
)
from .Learning_Recommendations import normalize_completed_lessons, normalize_lesson_counts
from .Paper_Portfolio import current_market_date, normalize_holdings
from .Trade_Journal import normalize_trade_journal

PREFERENCE_KEYS = tuple(default_preferences().keys())

PORTFOLIO_KEYS = (
    "money",
    "portfolio_holdings",
    "portfolio_trade_count",
    "portfolio_realized_pnl",
    "portfolio_realized_price_movement",
    "portfolio_realized_cost_basis",
    "portfolio_fees_paid",
    "portfolio_spread_paid",
    "portfolio_slippage_paid",
    "portfolio_rounding_adjustment",
    "portfolio_market_date",
    "portfolio_analysis_started",
    "portfolio_activity_log",
    "portfolio_dividends_received",
    "portfolio_cash_interest_received",
    "portfolio_stock_split_count",
    "trade_journal",
    "rounds",
    "total_gain",
    "total_loss",
    "wins",
    "losses",
)

_STATE_RANK = {
    "introduced": 1,
    "needs_review": 2,
    "practiced": 3,
    "demonstrated": 4,
}


def _as_int(value: Any, default: int = 0) -> int:
    try:
        return int(value)
    except (TypeError, ValueError):
        return default


def _as_float(value: Any, default: float = 0.0) -> float:
    try:
        return float(value)
    except (TypeError, ValueError):
        return default


def _timestamp_key(value: Any) -> str:
    return str(value or "")


def extract_portfolio_snapshot(payload: dict, *, source_guild_id: int | None = None) -> dict:
    snapshot = {key: deepcopy(payload.get(key)) for key in PORTFOLIO_KEYS}
    snapshot["portfolio_holdings"] = normalize_holdings(
        snapshot.get("portfolio_holdings") or {}
    )
    snapshot["trade_journal"] = normalize_trade_journal(
        snapshot.get("trade_journal") or []
    )
    if source_guild_id is not None:
        snapshot["source_guild_id"] = int(source_guild_id)
    return snapshot


def portfolio_activity_score(payload: dict) -> tuple:
    """Higher score wins when choosing the active portfolio."""
    holdings = normalize_holdings(payload.get("portfolio_holdings") or {})
    activity = payload.get("portfolio_activity_log") or []
    return (
        _as_int(payload.get("portfolio_trade_count"), 0),
        len(activity) if isinstance(activity, list) else 0,
        len(holdings),
        abs(_as_float(payload.get("portfolio_realized_pnl"), 0.0)),
        _as_int(payload.get("rounds"), 0),
    )


def merge_assessment_record(left: dict, right: dict) -> dict:
    left_n = normalize_assessment_record(left)
    right_n = normalize_assessment_record(right)
    today = current_market_date()
    left_state = learning_state(left_n, today)
    right_state = learning_state(right_n, today)
    primary, secondary = (
        (left_n, right_n)
        if _STATE_RANK.get(left_state, 0) >= _STATE_RANK.get(right_state, 0)
        else (right_n, left_n)
    )
    merged = deepcopy(primary)
    for key in (
        "sessions",
        "review_sessions",
        "questions_answered",
        "correct_answers",
        "application_correct",
        "depth_correct",
        "process_correct",
        "reflections",
        "meaningful_reflections",
    ):
        merged[key] = max(_as_int(primary.get(key), 0), _as_int(secondary.get(key), 0))
    left_ratio = (
        primary["best_correct"] / primary["best_total"]
        if primary.get("best_total")
        else -1.0
    )
    right_ratio = (
        secondary["best_correct"] / secondary["best_total"]
        if secondary.get("best_total")
        else -1.0
    )
    if right_ratio > left_ratio or (
        right_ratio == left_ratio
        and _as_int(secondary.get("best_total"), 0) > _as_int(primary.get("best_total"), 0)
    ):
        merged["best_correct"] = secondary["best_correct"]
        merged["best_total"] = secondary["best_total"]
    for stamp in (
        "introduced_at",
        "practiced_at",
        "demonstrated_at",
        "last_assessed_on",
        "next_review_on",
    ):
        candidates = [value for value in (primary.get(stamp), secondary.get(stamp)) if value]
        if not candidates:
            continue
        if stamp == "next_review_on":
            merged[stamp] = min(candidates)
        elif stamp == "last_assessed_on":
            merged[stamp] = max(candidates)
        else:
            merged[stamp] = min(candidates)
    merged["delayed_review_passed"] = bool(
        primary.get("delayed_review_passed") or secondary.get("delayed_review_passed")
    )
    # Keep review pressure if either side still needs it and neither demonstrated.
    if merged.get("demonstrated_at"):
        merged["needs_review"] = bool(
            primary.get("needs_review") and secondary.get("needs_review")
        )
    else:
        merged["needs_review"] = bool(
            primary.get("needs_review") or secondary.get("needs_review")
        )
    for bucket in ("confidence", "confidence_correct"):
        merged[bucket] = {
            key: max(
                _as_int(primary.get(bucket, {}).get(key), 0),
                _as_int(secondary.get(bucket, {}).get(key), 0),
            )
            for key in ("unsure", "low", "medium", "high")
        }
    if len(str(secondary.get("last_reflection") or "")) > len(
        str(primary.get("last_reflection") or "")
    ):
        merged["last_reflection"] = secondary.get("last_reflection") or ""
    return normalize_assessment_record(merged)


def merge_assessment_maps(left, right) -> dict[str, dict]:
    merged = normalize_assessment_records(left)
    for key, record in normalize_assessment_records(right).items():
        if key in merged:
            merged[key] = merge_assessment_record(merged[key], record)
        else:
            merged[key] = normalize_assessment_record(record)
    return merged


def recalculate_learning_xp(payload: dict) -> int:
    """Rebuild XP from merged evidence instead of summing duplicated awards."""
    total = 0
    for record in normalize_assessment_records(
        payload.get("lesson_assessments", {})
    ).values():
        if record.get("sessions"):
            total += 20
        if record.get("application_correct"):
            total += 45
        if record.get("meaningful_reflections"):
            total += 50
        if record.get("demonstrated_at"):
            total += 60
        if record.get("delayed_review_passed"):
            total += 60
    capstone = normalize_assessment_record(payload.get("capstone_assessment", {}))
    if capstone.get("sessions"):
        total += 20
    if capstone.get("application_correct"):
        total += 45
    if capstone.get("meaningful_reflections"):
        total += 50
    if capstone.get("demonstrated_at"):
        total += 160  # demonstrated + first-time capstone bonus
    if capstone.get("delayed_review_passed"):
        total += 60
    total += _as_int(payload.get("mission_days_completed"), 0) * 25
    total += min(200, _as_int(payload.get("practice_rounds"), 0) * 5)
    total += min(100, _as_int(payload.get("rag_questions"), 0) * 5)
    return max(0, min(10_000_000, total))


def merge_learner_accounts(
    candidates: list[dict],
) -> tuple[dict, list[dict]]:
    """
    Merge per-server accounts for one Discord user.

    Returns (global_payload, archived_portfolios).
    Each candidate must include ``payload``, ``updated_at``, and ``guild_id``.
    """
    if not candidates:
        raise ValueError("at least one learner account is required")

    ordered = sorted(
        candidates,
        key=lambda item: (
            _timestamp_key(item.get("updated_at")),
            portfolio_activity_score(item.get("payload") or {}),
            _as_int(item.get("guild_id"), 0),
        ),
        reverse=True,
    )
    base = deepcopy(ordered[0]["payload"])
    preference_source = max(
        ordered,
        key=lambda item: _timestamp_key(item.get("updated_at")),
    )
    preferences = normalize_preferences(preference_source["payload"])

    completed: set[int] = set()
    lesson_attempts: dict[str, int] = {}
    lesson_mistakes: dict[str, int] = {}
    assessments: dict[str, dict] = {}
    capstone = {}
    onboarding_complete = 0
    experience_level = "beginner"
    learning_goal = ""
    last_learning_lesson = 0
    last_mistake_lesson = 0
    quiz_attempts = 0
    practice_rounds = 0
    rag_questions = 0
    mission_days_completed = 0
    badges: set[str] = set()
    usernames: list[str] = []

    for item in ordered:
        payload = item.get("payload") or {}
        usernames.append(str(payload.get("username") or item.get("username") or ""))
        completed.update(normalize_completed_lessons(payload.get("completed_lessons")))
        for key, value in normalize_lesson_counts(
            payload.get("lesson_attempts", {})
        ).items():
            lesson_attempts[key] = max(lesson_attempts.get(key, 0), _as_int(value, 0))
        for key, value in normalize_lesson_counts(
            payload.get("lesson_mistakes", {})
        ).items():
            lesson_mistakes[key] = max(lesson_mistakes.get(key, 0), _as_int(value, 0))
        assessments = merge_assessment_maps(
            assessments,
            payload.get("lesson_assessments", {}),
        )
        capstone = merge_assessment_record(
            capstone,
            payload.get("capstone_assessment", {}),
        )
        if _as_int(payload.get("onboarding_complete"), 0):
            onboarding_complete = 1
        level = str(payload.get("experience_level") or "").strip()
        if level and experience_level == "beginner":
            experience_level = level
        if not learning_goal:
            learning_goal = str(payload.get("learning_goal") or "")
        last_learning_lesson = max(
            last_learning_lesson,
            _as_int(payload.get("last_learning_lesson"), 0),
        )
        last_mistake_lesson = max(
            last_mistake_lesson,
            _as_int(payload.get("last_mistake_lesson"), 0),
        )
        quiz_attempts = max(quiz_attempts, _as_int(payload.get("quiz_attempts"), 0))
        practice_rounds = max(practice_rounds, _as_int(payload.get("practice_rounds"), 0))
        rag_questions = max(rag_questions, _as_int(payload.get("rag_questions"), 0))
        mission_days_completed = max(
            mission_days_completed,
            _as_int(payload.get("mission_days_completed"), 0),
        )
        raw_badges = str(payload.get("badges") or "")
        badges.update(part.strip() for part in raw_badges.split(",") if part.strip())

    active_source = max(
        ordered,
        key=lambda item: (
            portfolio_activity_score(item.get("payload") or {}),
            _timestamp_key(item.get("updated_at")),
        ),
    )
    active_portfolio = extract_portfolio_snapshot(
        active_source["payload"],
        source_guild_id=active_source.get("guild_id"),
    )
    archived = []
    for item in ordered:
        if int(item.get("guild_id") or 0) == int(active_source.get("guild_id") or 0):
            continue
        score = portfolio_activity_score(item.get("payload") or {})
        if score == (0, 0, 0, 0.0, 0):
            continue
        archived.append(
            extract_portfolio_snapshot(
                item["payload"],
                source_guild_id=item.get("guild_id"),
            )
        )

    merged = {
        **base,
        **active_portfolio,
        "username": next((name for name in usernames if name), ""),
        "completed_lessons": sorted(completed),
        "lesson_progress": len(completed),
        "lesson_attempts": lesson_attempts,
        "lesson_mistakes": lesson_mistakes,
        "lesson_assessments": assessments,
        "capstone_assessment": capstone,
        "onboarding_complete": onboarding_complete,
        "experience_level": experience_level or "beginner",
        "learning_goal": learning_goal,
        "last_learning_lesson": last_learning_lesson,
        "last_mistake_lesson": last_mistake_lesson,
        "quiz_attempts": quiz_attempts,
        "practice_rounds": practice_rounds,
        "rag_questions": rag_questions,
        "mission_days_completed": mission_days_completed,
        "badges": ",".join(sorted(badges)),
        "archived_portfolios": archived,
        "pending_portfolio_choice": 1 if len(archived) > 0 else 0,
        **preferences,
    }
    if not merged.get("portfolio_market_date"):
        merged["portfolio_market_date"] = current_market_date()
    if not merged.get("portfolio_analysis_started"):
        merged["portfolio_analysis_started"] = merged["portfolio_market_date"]
    merged["learning_xp"] = recalculate_learning_xp(merged)
    # Ranking visibility is per-server and must not live on the global row.
    merged["ranking_visibility"] = "hidden"
    return merged, archived


def apply_chosen_portfolio(payload: dict, archive_index: int) -> dict:
    """Swap the active portfolio with an archived snapshot chosen by the learner."""
    archives = list(payload.get("archived_portfolios") or [])
    if archive_index < 0 or archive_index >= len(archives):
        raise ValueError("unknown archived portfolio")
    current = extract_portfolio_snapshot(payload)
    chosen = archives[archive_index]
    updated = deepcopy(payload)
    for key in PORTFOLIO_KEYS:
        updated[key] = deepcopy(chosen.get(key))
    remaining = [
        item for index, item in enumerate(archives) if index != archive_index
    ]
    remaining.append(current)
    updated["archived_portfolios"] = remaining
    updated["pending_portfolio_choice"] = 0
    return updated
