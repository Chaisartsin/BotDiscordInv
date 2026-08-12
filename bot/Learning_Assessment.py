"""Pure assessment-state calculations for friendly, evidence-based learning."""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any

from .Curriculum_Loader import load_capstone_questions, load_capstone_scoring


LEARNING_STATES = (
    "introduced",
    "practiced",
    "demonstrated",
    "needs_review",
)
# Spacing widens after successful delayed reviews so recall is tested further out.
REVIEW_INTERVAL_DAYS = (3, 7, 14, 30, 60)
DEPTH_KINDS = frozenset({"transfer", "numerical", "document"})
PROCESS_KINDS = frozenset({"process"})

CAPSTONE_SCORING = load_capstone_scoring()
CAPSTONE_QUESTIONS = load_capstone_questions()


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


def _date_text(value: Any) -> str:
    text = str(value or "")[:10]
    try:
        return date.fromisoformat(text).isoformat()
    except ValueError:
        return ""


def normalize_assessment_record(raw: Any) -> dict:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw or "{}")
        except (TypeError, ValueError, json.JSONDecodeError):
            raw = {}
    raw = raw if isinstance(raw, dict) else {}
    confidence = raw.get("confidence", {})
    confidence = confidence if isinstance(confidence, dict) else {}
    confidence_correct = raw.get("confidence_correct", {})
    confidence_correct = confidence_correct if isinstance(confidence_correct, dict) else {}
    return {
        "introduced_at": _date_text(raw.get("introduced_at")),
        "practiced_at": _date_text(raw.get("practiced_at")),
        "demonstrated_at": _date_text(raw.get("demonstrated_at")),
        "last_assessed_on": _date_text(raw.get("last_assessed_on")),
        "next_review_on": _date_text(raw.get("next_review_on")),
        "sessions": _safe_int(raw.get("sessions")),
        "review_sessions": _safe_int(raw.get("review_sessions")),
        "questions_answered": _safe_int(raw.get("questions_answered")),
        "correct_answers": _safe_int(raw.get("correct_answers")),
        "best_correct": _safe_int(raw.get("best_correct")),
        "best_total": _safe_int(raw.get("best_total")),
        "application_correct": _safe_int(raw.get("application_correct")),
        "depth_correct": _safe_int(raw.get("depth_correct")),
        "process_correct": _safe_int(raw.get("process_correct")),
        "reflections": _safe_int(raw.get("reflections")),
        "meaningful_reflections": _safe_int(raw.get("meaningful_reflections")),
        "last_reflection": str(raw.get("last_reflection", "") or "")[:500],
        "needs_review": bool(raw.get("needs_review", False)),
        "delayed_review_passed": bool(raw.get("delayed_review_passed", False)),
        "confidence": {
            key: _safe_int(confidence.get(key))
            for key in ("unsure", "low", "medium", "high")
        },
        "confidence_correct": {
            key: _safe_int(confidence_correct.get(key))
            for key in ("unsure", "low", "medium", "high")
        },
    }


def normalize_assessment_records(raw: Any) -> dict[str, dict]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw or "{}")
        except (TypeError, ValueError, json.JSONDecodeError):
            raw = {}
    if not isinstance(raw, dict):
        return {}
    normalized = {}
    for key, value in raw.items():
        try:
            number = int(key)
        except (TypeError, ValueError):
            continue
        if 1 <= number <= 100:
            normalized[str(number)] = normalize_assessment_record(value)
    return normalized


def record_for_lesson(
    records: dict[str, dict],
    lesson_number: int,
    completed_lessons: set[int] | None = None,
) -> dict:
    record = normalize_assessment_record(records.get(str(lesson_number), {}))
    if completed_lessons and lesson_number in completed_lessons and not record["sessions"]:
        record["introduced_at"] = record["introduced_at"] or "legacy"
        record["practiced_at"] = record["practiced_at"] or "legacy"
        record["sessions"] = 1
    return record


def learning_state(record: dict, today: str) -> str:
    record = normalize_assessment_record(record)
    due = bool(record["next_review_on"] and record["next_review_on"] <= today)
    if record["needs_review"] or due:
        return "needs_review"
    if record["demonstrated_at"]:
        return "demonstrated"
    if record["sessions"] or record["practiced_at"]:
        return "practiced"
    return "introduced"


def assessment_overview(
    records: dict[str, dict],
    completed_lessons: list[int] | set[int],
    lesson_count: int,
    today: str,
) -> dict:
    completed = {int(number) for number in completed_lessons}
    counts = {state: 0 for state in LEARNING_STATES}
    topics_to_review = []
    states = {}
    for number in range(1, lesson_count + 1):
        record = record_for_lesson(records, number, completed)
        has_evidence = bool(record["introduced_at"] or record["sessions"] or number in completed)
        state = learning_state(record, today) if has_evidence else "available"
        states[str(number)] = state
        if has_evidence:
            counts[state] += 1
        if state == "needs_review":
            topics_to_review.append(
                {
                    "lesson_number": number,
                    "next_review_on": record["next_review_on"],
                    "best_correct": record["best_correct"],
                    "best_total": record["best_total"],
                }
            )
    return {
        "states": states,
        "counts": counts,
        "topics_to_review": topics_to_review,
    }


def mark_introduced(records: dict[str, dict], lesson_number: int, today: str) -> dict[str, dict]:
    normalized = normalize_assessment_records(records)
    key = str(int(lesson_number))
    record = normalize_assessment_record(normalized.get(key, {}))
    record["introduced_at"] = record["introduced_at"] or today
    normalized[key] = record
    return normalized


def _answer_kind(answer: dict) -> str:
    kind = str(answer.get("kind") or "").strip().lower()
    if kind:
        return kind
    if bool(answer.get("applied")):
        return "applied"
    return "concept"


def _session_depth_counts(answers: list[dict]) -> dict[str, int]:
    depth_present = 0
    depth_correct = 0
    process_correct = 0
    applied_correct = 0
    for answer in answers:
        kind = _answer_kind(answer)
        correct = bool(answer.get("correct"))
        if kind in DEPTH_KINDS:
            depth_present += 1
            if correct:
                depth_correct += 1
        if kind in PROCESS_KINDS or "process" in str(answer.get("question_id", "")):
            if correct:
                process_correct += 1
        if correct and (
            bool(answer.get("applied")) or kind in DEPTH_KINDS | {"applied"} | PROCESS_KINDS
        ):
            applied_correct += 1
    return {
        "depth_present": depth_present,
        "depth_correct": depth_correct,
        "process_correct": process_correct,
        "applied_correct": applied_correct,
    }


def _review_interval_days(record: dict) -> int:
    """Widen spacing after the learner has already passed a delayed review."""
    sessions = _safe_int(record.get("review_sessions"))
    if record.get("delayed_review_passed"):
        sessions = max(sessions, 2)
    index = min(sessions, len(REVIEW_INTERVAL_DAYS) - 1)
    return REVIEW_INTERVAL_DAYS[index]


def apply_assessment_result(
    record: dict,
    answers: list[dict],
    reflection: str,
    today: str,
    *,
    mode: str = "lesson",
    require_depth: bool = False,
    scoring: dict | None = None,
) -> tuple[dict, dict]:
    record = normalize_assessment_record(record)
    was_practiced = bool(record["sessions"])
    was_demonstrated = bool(record["demonstrated_at"])
    had_application = bool(record["application_correct"])
    had_reflection = bool(record["meaningful_reflections"])
    had_delayed_review = bool(record["delayed_review_passed"])
    had_process = bool(record["process_correct"])
    was_due = bool(record["next_review_on"] and record["next_review_on"] <= today)
    total = len(answers)
    correct = sum(bool(answer.get("correct")) for answer in answers)
    depth = _session_depth_counts(answers)
    applied_correct = depth["applied_correct"]
    depth_correct = depth["depth_correct"]
    process_correct = depth["process_correct"]
    reflection = str(reflection or "").strip()[:500]
    meaningful_reflection = len(reflection) >= 15
    record["introduced_at"] = record["introduced_at"] or today
    record["practiced_at"] = record["practiced_at"] or today
    record["last_assessed_on"] = today
    record["sessions"] += 1
    if was_practiced:
        record["review_sessions"] += 1
    record["questions_answered"] += total
    record["correct_answers"] += correct
    record["application_correct"] += applied_correct
    record["depth_correct"] += depth_correct
    record["process_correct"] += process_correct
    previous_ratio = (
        record["best_correct"] / record["best_total"]
        if record["best_total"]
        else -1.0
    )
    current_ratio = correct / max(1, total)
    if current_ratio > previous_ratio or (
        current_ratio == previous_ratio and total > record["best_total"]
    ):
        record["best_correct"] = correct
        record["best_total"] = total
    if reflection:
        record["reflections"] += 1
        record["last_reflection"] = reflection
        if meaningful_reflection:
            record["meaningful_reflections"] += 1
    session_confidence = {
        key: {"answers": 0, "correct": 0}
        for key in ("unsure", "low", "medium", "high")
    }
    for answer in answers:
        confidence = str(answer.get("confidence", "unsure"))
        if confidence not in record["confidence"]:
            confidence = "unsure"
        record["confidence"][confidence] += 1
        session_confidence[confidence]["answers"] += 1
        if bool(answer.get("correct")):
            record["confidence_correct"][confidence] += 1
            session_confidence[confidence]["correct"] += 1

    rules = scoring or (CAPSTONE_SCORING if mode == "capstone" else {})
    demonstrated_requires = rules.get("demonstrated_requires") or {}
    min_ratio = float(demonstrated_requires.get("min_correct_ratio", 0.75))
    min_applied = int(demonstrated_requires.get("min_applied_correct", 1))
    min_depth = int(demonstrated_requires.get("min_transfer_or_numerical_correct", 0))
    if mode == "capstone":
        demonstrated_now = (
            total >= 3
            and current_ratio >= min_ratio
            and applied_correct >= max(1, min_applied)
            and depth_correct >= max(1, min_depth)
            and meaningful_reflection
        )
    elif require_depth or depth["depth_present"]:
        # Core banks include transfer/numerical/document; demonstration needs one.
        demonstrated_now = (
            total >= 3
            and current_ratio >= 0.75
            and applied_correct > 0
            and (depth_correct > 0 if depth["depth_present"] else True)
            and meaningful_reflection
        )
    else:
        demonstrated_now = (
            total >= 3
            and current_ratio >= 0.75
            and applied_correct > 0
            and meaningful_reflection
        )
    if demonstrated_now:
        record["demonstrated_at"] = record["demonstrated_at"] or today

    depth_ok_for_review = (
        depth_correct > 0
        if (was_due and depth["depth_present"])
        else True
    )
    passed_review = (
        total >= 3
        and current_ratio >= 2 / 3
        and applied_correct > 0
        and depth_ok_for_review
    )
    if was_practiced and passed_review:
        record["delayed_review_passed"] = record["delayed_review_passed"] or was_due
    record["needs_review"] = not passed_review
    if passed_review:
        days = _review_interval_days(record)
        record["next_review_on"] = (
            date.fromisoformat(today) + timedelta(days=days)
        ).isoformat()
    else:
        record["next_review_on"] = (
            date.fromisoformat(today) + timedelta(days=1)
        ).isoformat()

    xp = 0
    xp_parts = []
    if not was_practiced:
        xp += 20
        xp_parts.append(("completed_practice", 20))
    if applied_correct and not had_application:
        xp += 45
        xp_parts.append(("application", 45))
    if meaningful_reflection and not had_reflection:
        xp += 50
        xp_parts.append(("reflection", 50))
    if demonstrated_now and not was_demonstrated:
        xp += 60
        xp_parts.append(("demonstrated", 60))
    if was_due and passed_review and not had_delayed_review:
        xp += 60
        xp_parts.append(("delayed_review", 60))
    process_bonus = 0
    if mode == "capstone" and process_correct and not had_process:
        process_bonus = int(rules.get("process_bonus_xp", 40) or 0)
        if process_bonus:
            xp += process_bonus
            xp_parts.append(("process", process_bonus))

    return record, {
        "correct": correct,
        "total": total,
        "applied_correct": applied_correct,
        "depth_correct": depth_correct,
        "process_correct": process_correct,
        "demonstrated": bool(record["demonstrated_at"]),
        "needs_review": bool(record["needs_review"]),
        "next_review_on": record["next_review_on"],
        "xp_awarded": xp,
        "xp_parts": xp_parts,
        "was_review": was_practiced,
        "was_due": was_due,
        "confidence_summary": session_confidence,
        "process_bonus": process_bonus,
        "first_demonstrated_bonus_xp": int(
            rules.get("first_demonstrated_bonus_xp", 100) or 100
        )
        if mode == "capstone"
        else 0,
    }
