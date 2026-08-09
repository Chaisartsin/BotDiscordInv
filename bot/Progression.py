"""Pure definitions and calculations for missions and learning achievements."""

from __future__ import annotations

from datetime import datetime
from typing import Any, Dict, List
from zoneinfo import ZoneInfo

from .Curriculum import LESSONS


BANGKOK_TIMEZONE = ZoneInfo("Asia/Bangkok")
MISSION_XP = 25
DAILY_COMPLETION_BONUS_XP = 75

MISSION_DEFINITIONS = (
    {
        "activity": "lesson",
        "field": "mission_lesson",
        "emoji": "📘",
        "title": "เรียนหรือทบทวน 1 บท",
        "command": "/learn",
    },
    {
        "activity": "simulation",
        "field": "mission_practice",
        "emoji": "📈",
        "title": "จบสถานการณ์จำลอง 5 วัน 1 รอบ",
        "command": "/simulate",
    },
    {
        "activity": "question",
        "field": "mission_question",
        "emoji": "💬",
        "title": "ถามคำถามที่พบแหล่งความรู้ 1 ข้อ",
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


def mission_snapshot(row: Dict[str, Any]) -> Dict[str, Any]:
    missions = []
    for mission in MISSION_DEFINITIONS:
        completed = bool(int(row.get(mission["field"], 0)))
        missions.append({**mission, "completed": completed})
    completed_count = sum(item["completed"] for item in missions)
    return {
        "date": str(row.get("mission_date", "")),
        "missions": missions,
        "completed": completed_count,
        "total": len(missions),
        "all_completed": completed_count == len(missions),
        "bonus_claimed": bool(int(row.get("mission_bonus_claimed", 0))),
        "mission_days_completed": int(row.get("mission_days_completed", 0)),
    }


def achievement_catalog(
    row: Dict[str, Any],
    lesson_goal: int | None = None,
) -> List[Dict[str, Any]]:
    lesson_goal = len(LESSONS) if lesson_goal is None else max(1, int(lesson_goal))
    definitions = (
        (
            "welcome",
            "👋",
            "เริ่มต้นอย่างถูกวิธี",
            "จบบทแนะนำสำหรับผู้ใช้ใหม่",
            int(row.get("onboarding_complete", 0)),
            1,
        ),
        (
            "first_lesson",
            "📘",
            "ก้าวแรกของนักลงทุน",
            "ผ่านบทเรียนแรก",
            int(row.get("lesson_progress", 0)),
            1,
        ),
        (
            "simulation_regular",
            "🔁",
            "นักจำลองต่อเนื่อง",
            "จบสถานการณ์ลงทุนจำลอง 5 วันครบ 5 รอบ",
            int(row.get("rounds", 0)),
            5,
        ),
        (
            "first_simulation",
            "📈",
            "สถานการณ์แรก",
            "จบรอบลงทุนจำลองครั้งแรก",
            int(row.get("rounds", 0)),
            1,
        ),
        (
            "curious_learner",
            "🔎",
            "นักค้นคว้า",
            "ถามคำถามที่พบแหล่งความรู้ครบ 5 ข้อ",
            int(row.get("rag_questions", 0)),
            5,
        ),
        (
            "foundation_graduate",
            "🎓",
            "จบหลักสูตรพื้นฐาน",
            "ผ่านบทเรียนพื้นฐานครบทุกบท",
            int(row.get("lesson_progress", 0)),
            lesson_goal,
        ),
        (
            "consistent_student",
            "🗓️",
            "เรียนอย่างสม่ำเสมอ",
            "ทำภารกิจรายวันครบ 3 วัน",
            int(row.get("mission_days_completed", 0)),
            3,
        ),
        (
            "market_apprentice",
            "🧭",
            "ฝึกอ่านตลาด",
            "จบสถานการณ์ลงทุนจำลอง 10 รอบ",
            int(row.get("rounds", 0)),
            10,
        ),
    )
    return [
        {
            "id": badge_id,
            "emoji": emoji,
            "title": title,
            "description": description,
            "current": min(max(0, current), target),
            "target": target,
            "unlocked": current >= target,
        }
        for badge_id, emoji, title, description, current, target in definitions
    ]
