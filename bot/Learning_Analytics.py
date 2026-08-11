"""Privacy-safe learning analytics (Priority 23).

Aggregates measure whether the bot teaches successfully. They never return
learner display names, free-text reflections, or question/answer content.
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from typing import Any, Iterable

from .Learning_Assessment import normalize_assessment_records
from .Learning_Recommendations import completed_lesson_numbers, normalize_lesson_counts
from .Localization import normalize_language
from .Trade_Journal import normalize_trade_journal


@dataclass(frozen=True)
class LearningAnalyticsReport:
    """Typed analytics boundary object for admin dashboards."""

    tutorial_completion_rate: float | None
    lesson_completion_rate: float | None
    delayed_review_pass_rate: float | None
    reflection_completion_rate: float | None
    confidence_vs_correctness: dict[str, dict[str, float | int]]
    common_incorrect_lessons: tuple[dict[str, Any], ...]
    accessibility_mode_usage: dict[str, int]
    language_usage: dict[str, int]
    simulation_with_risk_plan_rate: float | None
    help_requests_by_screen: dict[str, int]
    expired_control_events: int
    abandoned_journey_events: int
    notes: tuple[str, ...] = field(default_factory=tuple)

    def as_dict(self) -> dict[str, Any]:
        return {
            "tutorial_completion_rate": self.tutorial_completion_rate,
            "lesson_completion_rate": self.lesson_completion_rate,
            "delayed_review_pass_rate": self.delayed_review_pass_rate,
            "reflection_completion_rate": self.reflection_completion_rate,
            "confidence_vs_correctness": self.confidence_vs_correctness,
            "common_incorrect_lessons": list(self.common_incorrect_lessons),
            "accessibility_mode_usage": dict(self.accessibility_mode_usage),
            "language_usage": dict(self.language_usage),
            "simulation_with_risk_plan_rate": self.simulation_with_risk_plan_rate,
            "help_requests_by_screen": dict(self.help_requests_by_screen),
            "expired_control_events": self.expired_control_events,
            "abandoned_journey_events": self.abandoned_journey_events,
            "notes": list(self.notes),
        }


def _rate(numerator: int, denominator: int) -> float | None:
    if denominator <= 0:
        return None
    return round(100.0 * numerator / denominator, 1)


def _safe_int(value: Any, default: int = 0) -> int:
    try:
        return max(0, int(value))
    except (TypeError, ValueError):
        return default


def build_learning_analytics(
    rows: Iterable[dict[str, Any]],
    *,
    lesson_count: int,
    event_counts: dict[str, int] | None = None,
) -> LearningAnalyticsReport:
    """Aggregate privacy-safe teaching metrics across anonymized store rows."""
    students = list(rows)
    onboarded = sum(1 for row in students if _safe_int(row.get("onboarding_complete")))
    lesson_slots = max(1, int(lesson_count)) * max(1, len(students))
    completed_lessons = sum(
        len(completed_lesson_numbers(row, lesson_count)) for row in students
    )

    delayed_due = 0
    delayed_passed = 0
    reflection_eligible = 0
    reflection_done = 0
    confidence_totals: dict[str, dict[str, int]] = {
        key: {"answers": 0, "correct": 0}
        for key in ("unsure", "low", "medium", "high")
    }
    mistake_counter: Counter[int] = Counter()
    accessibility_usage: Counter[str] = Counter()
    language_usage: Counter[str] = Counter()
    sims = 0
    sims_with_plan = 0

    for row in students:
        language_usage[normalize_language(row.get("language", "english"))] += 1
        accessibility_usage[f"reading:{row.get('reading_mode', 'simple')}"] += 1
        accessibility_usage[f"visual:{row.get('visual_mode', 'visual')}"] += 1
        accessibility_usage[f"density:{row.get('display_density', 'standard')}"] += 1
        accessibility_usage[f"motion:{row.get('motion_mode', 'motion')}"] += 1

        assessments = normalize_assessment_records(row.get("lesson_assessments", {}))
        for lesson_number, record in assessments.items():
            reflection_eligible += 1
            if _safe_int(record.get("meaningful_reflections")) > 0:
                reflection_done += 1
            if record.get("delayed_review_passed"):
                delayed_due += 1
                delayed_passed += 1
            elif _safe_int(record.get("questions_answered")) > 0:
                # Completed assessments are the delayed-review eligible pool when
                # historical due flags were not persisted.
                delayed_due += 1
            for level in confidence_totals:
                answers = _safe_int((record.get("confidence") or {}).get(level))
                correct = _safe_int((record.get("confidence_correct") or {}).get(level))
                confidence_totals[level]["answers"] += answers
                confidence_totals[level]["correct"] += correct

        mistakes = normalize_lesson_counts(row.get("lesson_mistakes", {}))
        for lesson, count in mistakes.items():
            if 1 <= _safe_int(lesson) <= lesson_count:
                mistake_counter[_safe_int(lesson)] += _safe_int(count)

        practice_rounds = _safe_int(row.get("practice_rounds"))
        sims += practice_rounds
        journal = normalize_trade_journal(row.get("trade_journal", []))
        planned = sum(
            1
            for entry in journal
            if str(entry.get("risk_plan") or "").strip()
            and str(entry.get("risk_plan")).strip().lower()
            not in {"", "none", "n/a", "-"}
        )
        # Attribute planned reflections to simulation/practice intensity without IDs.
        if practice_rounds > 0:
            sims_with_plan += min(practice_rounds, max(1, planned))

    confidence_report = {
        level: {
            "answers": values["answers"],
            "correct": values["correct"],
            "accuracy_pct": _rate(values["correct"], values["answers"]),
        }
        for level, values in confidence_totals.items()
    }
    common_incorrect = tuple(
        {"lesson": lesson, "mistakes": count}
        for lesson, count in mistake_counter.most_common(5)
    )
    events = event_counts or {}
    notes = (
        "Metrics exclude simulated wealth, win rate, trade count, and click-time proxies.",
        "Rows are aggregated without learner names, reflections text, or RAG question text.",
        "Tutorial checkpoint accuracy is not historically stored; completion is reported instead.",
    )
    return LearningAnalyticsReport(
        tutorial_completion_rate=_rate(onboarded, len(students)),
        lesson_completion_rate=_rate(completed_lessons, lesson_slots),
        delayed_review_pass_rate=_rate(delayed_passed, delayed_due),
        reflection_completion_rate=_rate(reflection_done, reflection_eligible),
        confidence_vs_correctness=confidence_report,
        common_incorrect_lessons=common_incorrect,
        accessibility_mode_usage=dict(accessibility_usage),
        language_usage=dict(language_usage),
        simulation_with_risk_plan_rate=_rate(sims_with_plan, sims),
        help_requests_by_screen={
            key: int(value)
            for key, value in events.items()
            if key.startswith("help:")
        },
        expired_control_events=int(events.get("expired_controls", 0)),
        abandoned_journey_events=int(events.get("abandoned_journeys", 0)),
        notes=notes,
    )


def format_learning_analytics(
    report: LearningAnalyticsReport,
    language: object = "english",
) -> str:
    language = normalize_language(language)
    data = report.as_dict()

    def pct(value: float | None) -> str:
        return "n/a" if value is None else f"{value:.1f}%"

    if language == "thai":
        lines = [
            f"จบบทแนะนำ: {pct(data['tutorial_completion_rate'])}",
            f"ความคืบหน้าบทเรียนรวม: {pct(data['lesson_completion_rate'])}",
            f"ผ่านทบทวนล่าช้า: {pct(data['delayed_review_pass_rate'])}",
            f"เขียนสะท้อนความคิด: {pct(data['reflection_completion_rate'])}",
            f"จำลองที่มีแผนความเสี่ยง: {pct(data['simulation_with_risk_plan_rate'])}",
            f"หมดอายุของปุ่ม: {data['expired_control_events']}",
            f"การเดินทางที่ค้าง: {data['abandoned_journey_events']}",
        ]
    else:
        lines = [
            f"Tutorial completion: {pct(data['tutorial_completion_rate'])}",
            f"Lesson completion (slot fill): {pct(data['lesson_completion_rate'])}",
            f"Delayed-review pass rate: {pct(data['delayed_review_pass_rate'])}",
            f"Reflection completion: {pct(data['reflection_completion_rate'])}",
            f"Simulations with a risk plan signal: {pct(data['simulation_with_risk_plan_rate'])}",
            f"Expired-control events: {data['expired_control_events']}",
            f"Abandoned-journey events: {data['abandoned_journey_events']}",
        ]
        for level, stats in data["confidence_vs_correctness"].items():
            lines.append(
                f"Confidence {level}: {stats['correct']}/{stats['answers']} correct ({pct(stats['accuracy_pct'])})"
            )
    return "\n".join(f"• {line}" for line in lines)


_EVENT_COUNTERS: Counter[str] = Counter()


def record_analytics_event(event_name: str, *, count: int = 1) -> None:
    """Increment an anonymized UX/teaching event counter (no user IDs)."""
    key = str(event_name or "").strip().lower()
    if not key:
        return
    _EVENT_COUNTERS[key] += max(1, int(count))


def analytics_event_counts() -> dict[str, int]:
    return dict(_EVENT_COUNTERS)
