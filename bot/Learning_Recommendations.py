"""Deterministic adaptive lesson recommendations from learning evidence."""

from __future__ import annotations

import json
from typing import Any

from .Learning_Content import LESSONS


MAX_TRACKED_LESSONS = 100


def normalize_lesson_counts(raw: Any) -> dict[str, int]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw or "{}")
        except (TypeError, ValueError, json.JSONDecodeError):
            raw = {}
    if not isinstance(raw, dict):
        return {}

    normalized = {}
    for raw_key, raw_value in raw.items():
        try:
            lesson_number = int(raw_key)
            count = int(raw_value)
        except (TypeError, ValueError):
            continue
        if 1 <= lesson_number <= MAX_TRACKED_LESSONS and count > 0:
            normalized[str(lesson_number)] = min(count, 1_000_000)
    return normalized


def normalize_completed_lessons(raw: Any) -> list[int]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw or "[]")
        except (TypeError, ValueError, json.JSONDecodeError):
            raw = []
    if not isinstance(raw, (list, tuple, set)):
        return []

    normalized = set()
    for raw_value in raw:
        try:
            lesson_number = int(raw_value)
        except (TypeError, ValueError):
            continue
        if 1 <= lesson_number <= MAX_TRACKED_LESSONS:
            normalized.add(lesson_number)
    return sorted(normalized)


def completed_lesson_numbers(progress: dict, lesson_count: int) -> list[int]:
    """Return exact completions, deriving the old sequential state when needed."""
    if "completed_lessons" in progress:
        completed = normalize_completed_lessons(progress.get("completed_lessons"))
    else:
        try:
            legacy_progress = int(progress.get("lesson_progress", 0))
        except (TypeError, ValueError):
            legacy_progress = 0
        completed = list(range(1, max(0, legacy_progress) + 1))
    return [number for number in completed if number <= max(0, int(lesson_count))]


def build_learning_recommendations(
    progress: dict,
    lessons: list[dict] | tuple[dict, ...] = LESSONS,
    limit: int = 3,
) -> dict:
    """Rank lessons using mistakes and accuracy for support-only surfaces."""
    lesson_count = len(lessons)
    completed_numbers = completed_lesson_numbers(progress, lesson_count)
    completed_set = set(completed_numbers)
    completed = len(completed_numbers)
    attempts_by_lesson = normalize_lesson_counts(
        progress.get("lesson_attempts", {})
    )
    mistakes_by_lesson = normalize_lesson_counts(
        progress.get("lesson_mistakes", {})
    )
    try:
        last_mistake = int(progress.get("last_mistake_lesson", 0))
    except (TypeError, ValueError):
        last_mistake = 0
    if not 1 <= last_mistake <= lesson_count:
        last_mistake = 0

    next_lesson = next(
        (
            number
            for number in range(1, lesson_count + 1)
            if number not in completed_set
        ),
        None,
    )
    ranked = []
    total_attempts = 0
    total_mistakes = 0

    for lesson_number, lesson in enumerate(lessons, start=1):
        key = str(lesson_number)
        attempts = attempts_by_lesson.get(key, 0)
        mistakes = min(mistakes_by_lesson.get(key, 0), attempts)
        correct_answers = max(0, attempts - mistakes)
        total_attempts += attempts
        total_mistakes += mistakes
        accuracy = (
            correct_answers / attempts * 100.0
            if attempts > 0
            else None
        )
        score = 0.0
        reasons = []
        if mistakes:
            error_rate = mistakes / attempts if attempts > 0 else 1.0
            score += min(54.0, mistakes * 18.0)
            score += error_rate * 30.0
            reasons.append(
                f"ตอบผิด {mistakes} จาก {attempts} ครั้ง"
            )
        if attempts > 0 and correct_answers == 0:
            score += 20.0
            reasons.append("ยังไม่เคยตอบบทนี้ถูก")
        if lesson_number == last_mistake:
            score += 35.0
            reasons.append("เป็นจุดที่เพิ่งตอบพลาดล่าสุด")
        if lesson_number == next_lesson:
            score += 30.0
            reasons.append("เป็นบทแรกตามหมายเลขที่ยังไม่จบ")
        if lesson_number in completed_set:
            score = max(0.0, score - 10.0)
            if mistakes:
                reasons.append("ผ่านแล้วแต่ควรทบทวนจุดที่เคยพลาด")

        if score <= 0:
            continue
        ranked.append(
            {
                "lesson_number": lesson_number,
                "title": lesson["title"],
                "short_title": lesson.get(
                    "short_title",
                    lesson["title"],
                ),
                "objective": lesson["objective"],
                "score": round(score, 2),
                "attempts": attempts,
                "mistakes": mistakes,
                "correct_answers": correct_answers,
                "accuracy_pct": accuracy,
                "completed": lesson_number in completed_set,
                "is_next": lesson_number == next_lesson,
                "reasons": reasons,
            }
        )

    if not ranked and next_lesson is not None:
        lesson = lessons[next_lesson - 1]
        ranked.append(
            {
                "lesson_number": next_lesson,
                "title": lesson["title"],
                "short_title": lesson.get(
                    "short_title",
                    lesson["title"],
                ),
                "objective": lesson["objective"],
                "score": 30.0,
                "attempts": 0,
                "mistakes": 0,
                "correct_answers": 0,
                "accuracy_pct": None,
                "completed": False,
                "is_next": True,
                "reasons": ["เป็นบทแรกตามหมายเลขที่ยังไม่จบ"],
            }
        )

    ranked.sort(
        key=lambda item: (
            -item["score"],
            not item["is_next"],
            item["lesson_number"],
        )
    )
    recommendations = ranked[: max(1, int(limit))]
    primary = recommendations[0] if recommendations else None
    if primary:
        mode = "lesson"
        next_actions = [
            (
                f"เปิด `/learn` แล้วเลือกบท {primary['lesson_number']} "
                "จากเมนู จากนั้นอ่านเป้าหมายกับคำศัพท์ก่อนตอบใหม่"
            ),
            "หลังตอบ ให้สรุปแนวคิดด้วยคำของตัวเองหนึ่งประโยค",
        ]
        if primary["mistakes"]:
            next_actions.append(
                "เปรียบเทียบคำตอบที่เลือกกับคำอธิบายว่าต่างกันตรงไหน"
            )
    else:
        mode = "extension"
        next_actions = [
            "เปิด `/simulate` เพื่อประยุกต์แนวคิดในสถานการณ์จำลอง 5 วัน",
            "เปิด `/portfolio` แล้วเลือกสมุดบันทึกเพื่อทบทวนเหตุผลของดีล",
            "เปิด `/portfolio` แล้วเลือกตรวจความเสี่ยงเพื่อเชื่อมบทเรียนกับพอร์ต",
        ]

    overall_accuracy = (
        (total_attempts - total_mistakes) / total_attempts * 100.0
        if total_attempts > 0
        else None
    )
    return {
        "mode": mode,
        "completed_lessons": completed,
        "lesson_count": lesson_count,
        "total_attempts": total_attempts,
        "total_mistakes": total_mistakes,
        "overall_accuracy_pct": overall_accuracy,
        "last_mistake_lesson": last_mistake,
        "primary": primary,
        "recommendations": recommendations,
        "next_actions": next_actions,
    }
