"""Privacy-aware learning activity summaries for Discord administrators."""

from __future__ import annotations

from typing import Any, Iterable

from .Learning_Recommendations import (
    completed_lesson_numbers,
    normalize_lesson_counts,
)
from .Progression import bangkok_date_key
from .Localization import normalize_language
from .Learning_Assessment import (
    assessment_overview,
    normalize_assessment_records,
)


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


def _lesson_titles(titles: Iterable[str]) -> tuple[str, ...]:
    normalized = tuple(str(title).strip() for title in titles)
    return normalized or ("บทเรียน",)


def _badge_count(value: Any) -> int:
    return len(
        {
            badge.strip()
            for badge in str(value or "").split("|")
            if badge.strip()
        }
    )


def student_learning_metrics(
    user_id: int,
    row: dict[str, Any],
    lesson_titles: Iterable[str],
    date_key: str | None = None,
    language: str = "thai",
) -> dict[str, Any]:
    """Normalize one stored row into education-only dashboard metrics."""
    titles = _lesson_titles(lesson_titles)
    is_thai = normalize_language(language) == "thai"
    lesson_count = len(titles)
    today = date_key or bangkok_date_key()
    completed_lessons = completed_lesson_numbers(row, lesson_count)
    lesson_progress = len(completed_lessons)
    assessment = assessment_overview(
        normalize_assessment_records(row.get("lesson_assessments", {})),
        completed_lessons,
        lesson_count,
        today,
    )
    attempts = _safe_int(row.get("quiz_attempts"))
    mistakes_by_lesson = normalize_lesson_counts(
        row.get("lesson_mistakes", {})
    )
    mistakes = min(
        attempts,
        sum(
            count
            for lesson, count in mistakes_by_lesson.items()
            if 1 <= _safe_int(lesson) <= lesson_count
        ),
    )
    correct = max(0, attempts - mistakes)
    accuracy = (correct / attempts * 100.0) if attempts else None
    today_completed = (
        sum(
            bool(_safe_int(row.get(field)))
            for field in (
                "mission_lesson",
                "mission_practice",
                "mission_question",
            )
        )
        if str(row.get("mission_date", "")) == today
        else 0
    )
    last_mistake_lesson = _safe_int(row.get("last_mistake_lesson"))
    if not 1 <= last_mistake_lesson <= lesson_count:
        last_mistake_lesson = 0

    support_reasons = []
    onboarding_complete = bool(_safe_int(row.get("onboarding_complete")))
    if not onboarding_complete:
        support_reasons.append(
            "ยังไม่จบบทแนะนำ" if is_thai else "Tutorial not completed"
        )
    if last_mistake_lesson:
        support_reasons.append(
            f"ควรทบทวนบท {last_mistake_lesson}"
            if is_thai
            else f"Review lesson {last_mistake_lesson}"
        )
    due_reviews = len(assessment["topics_to_review"])
    if due_reviews:
        support_reasons.append(
            f"มี {due_reviews} หัวข้อครบกำหนดทบทวน"
            if is_thai
            else f"{due_reviews} topics are due for review"
        )
    if attempts >= 3 and accuracy is not None and accuracy < 60:
        support_reasons.append(
            f"ความแม่นยำแบบทดสอบ {accuracy:.0f}%"
            if is_thai
            else f"Quiz accuracy is {accuracy:.0f}%"
        )
    if onboarding_complete and lesson_progress == 0:
        support_reasons.append(
            "ยังไม่ผ่านบทเรียน" if is_thai else "No lesson completed yet"
        )

    if not onboarding_complete:
        next_action = (
            "ใช้ `/start` เพื่อจบบทแนะนำ"
            if is_thai
            else "Use `/start` to finish the tutorial"
        )
    elif due_reviews:
        next_action = (
            "เปิด `/learn` แล้วเลือก ‘หัวข้อที่ควรทบทวน’"
            if is_thai
            else "Open `/learn` and choose Topics to review"
        )
    elif last_mistake_lesson:
        next_action = (
            f"เปิด `/learn` แล้วทบทวนบท {last_mistake_lesson} — "
            f"{titles[last_mistake_lesson - 1]}"
            if is_thai
            else f"Open `/learn` and review lesson {last_mistake_lesson} — "
            f"{titles[last_mistake_lesson - 1]}"
        )
    elif lesson_progress < lesson_count:
        next_action = (
            "เปิด `/learn` แล้วเลือกบทที่ยังไม่จบตามความสนใจ"
            if is_thai
            else "Open `/learn` and choose any unfinished lesson that interests you"
        )
    elif today_completed < 3:
        next_action = (
            "เปิด `/learn` แล้วเลือกภารกิจวันนี้"
            if is_thai
            else "Open `/learn` and choose one of today's missions"
        )
    else:
        next_action = (
            "ทบทวนบทที่เคยผิด หรือเปิด `/simulate` เพื่อฝึกอธิบายเหตุผล"
            if is_thai
            else "Review a previous mistake or open `/simulate` to practise explaining a decision"
        )

    return {
        "user_id": int(user_id),
        "username": str(row.get("username", "") or f"User {user_id}"),
        "experience_level": str(
            row.get("experience_level", "beginner") or "beginner"
        ),
        "onboarding_complete": onboarding_complete,
        "lesson_progress": lesson_progress,
        "completed_lessons": completed_lessons,
        "lesson_count": lesson_count,
        "course_completed": lesson_progress >= lesson_count,
        "learning_xp": _safe_int(row.get("learning_xp")),
        "quiz_attempts": attempts,
        "quiz_mistakes": mistakes,
        "quiz_correct": correct,
        "quiz_accuracy": accuracy,
        "lesson_mistakes": mistakes_by_lesson,
        "last_mistake_lesson": last_mistake_lesson,
        "assessment_counts": assessment["counts"],
        "topics_to_review_count": due_reviews,
        "simulation_rounds": _safe_int(row.get("rounds")),
        "rag_questions": _safe_int(row.get("rag_questions")),
        "mission_days_completed": _safe_int(
            row.get("mission_days_completed")
        ),
        "missions_today": today_completed,
        "active_today": today_completed > 0,
        "badge_count": _badge_count(row.get("badges")),
        "support_reasons": support_reasons,
        "needs_support": bool(support_reasons),
        "next_action": next_action,
    }


def build_learning_dashboard(
    users: dict[int, dict[str, Any]],
    member_ids: Iterable[int],
    lesson_titles: Iterable[str],
    date_key: str | None = None,
    language: str = "thai",
) -> dict[str, Any]:
    """Build an aggregate using only users who belong to the current guild."""
    titles = _lesson_titles(lesson_titles)
    today = date_key or bangkok_date_key()
    allowed_ids = {int(member_id) for member_id in member_ids}
    students = [
        student_learning_metrics(user_id, row, titles, today, language)
        for user_id, row in users.items()
        if int(user_id) in allowed_ids
    ]
    students.sort(
        key=lambda item: (
            not item["needs_support"],
            item["lesson_progress"],
            item["quiz_accuracy"]
            if item["quiz_accuracy"] is not None
            else 101.0,
            item["username"].casefold(),
        )
    )

    total_attempts = sum(item["quiz_attempts"] for item in students)
    total_mistakes = sum(item["quiz_mistakes"] for item in students)
    total_correct = max(0, total_attempts - total_mistakes)
    quiz_accuracy = (
        total_correct / total_attempts * 100.0
        if total_attempts
        else None
    )

    lesson_funnel = []
    review_topics = []
    for lesson_number, title in enumerate(titles, start=1):
        completions = sum(
            lesson_number in item["completed_lessons"]
            for item in students
        )
        mistakes = sum(
            _safe_int(item["lesson_mistakes"].get(str(lesson_number), 0))
            for item in students
        )
        affected_students = sum(
            _safe_int(item["lesson_mistakes"].get(str(lesson_number), 0)) > 0
            for item in students
        )
        lesson_funnel.append(
            {
                "lesson_number": lesson_number,
                "title": title,
                "completed_students": completions,
            }
        )
        if mistakes:
            review_topics.append(
                {
                    "lesson_number": lesson_number,
                    "title": title,
                    "mistakes": mistakes,
                    "students": affected_students,
                }
            )
    review_topics.sort(
        key=lambda item: (
            -item["mistakes"],
            -item["students"],
            item["lesson_number"],
        )
    )

    support_queue = [
        item for item in students if item["needs_support"]
    ]
    support_queue.sort(
        key=lambda item: (
            not bool(item["last_mistake_lesson"]),
            item["quiz_accuracy"]
            if item["quiz_accuracy"] is not None
            else 101.0,
            item["lesson_progress"],
            item["username"].casefold(),
        )
    )

    return {
        "date": today,
        "registered_students": len(students),
        "onboarded_students": sum(
            item["onboarding_complete"] for item in students
        ),
        "active_today": sum(item["active_today"] for item in students),
        "course_graduates": sum(
            item["course_completed"] for item in students
        ),
        "lesson_completions": sum(
            item["lesson_progress"] for item in students
        ),
        "quiz_attempts": total_attempts,
        "quiz_mistakes": total_mistakes,
        "quiz_correct": total_correct,
        "quiz_accuracy": quiz_accuracy,
        "simulation_rounds": sum(
            item["simulation_rounds"] for item in students
        ),
        "rag_questions": sum(
            item["rag_questions"] for item in students
        ),
        "mission_days_completed": sum(
            item["mission_days_completed"] for item in students
        ),
        "learning_xp": sum(item["learning_xp"] for item in students),
        "assessment_counts": {
            state: sum(
                item["assessment_counts"].get(state, 0)
                for item in students
            )
            for state in (
                "introduced",
                "practiced",
                "demonstrated",
                "needs_review",
            )
        },
        "lesson_funnel": lesson_funnel,
        "review_topics": review_topics,
        "support_queue": support_queue,
        "students": students,
    }
