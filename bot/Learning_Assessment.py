"""Pure assessment-state calculations for friendly, evidence-based learning."""

from __future__ import annotations

import json
from datetime import date, timedelta
from typing import Any


LEARNING_STATES = (
    "introduced",
    "practiced",
    "demonstrated",
    "needs_review",
)
REVIEW_INTERVAL_DAYS = (3, 7, 14, 30)


CAPSTONE_QUESTIONS = (
    {
        "id": "capstone-goal-liquidity",
        "applied": True,
        "english": {
            "question": "A learner needs tuition money next year but is considering putting it all into one volatile stock. What is the strongest response?",
            "options": (
                "Separate the near-term need, protect liquidity, and only invest money whose horizon and risk capacity fit.",
                "Buy the stock because one year is always enough time to recover.",
                "Use more money so a small price increase reaches the goal faster.",
            ),
            "correct": 0,
            "explanations": (
                "Correct. The goal, short horizon, liquidity need, and concentration risk should be addressed before return potential.",
                "A one-year horizon does not guarantee recovery from a volatile decline.",
                "A larger position increases the possible loss and does not improve the evidence.",
            ),
        },
        "thai": {
            "question": "ผู้เรียนต้องใช้ค่าเล่าเรียนปีหน้าแต่กำลังคิดจะใส่เงินทั้งหมดในหุ้นผันผวนตัวเดียว ควรตอบสนองอย่างไร?",
            "options": (
                "แยกเงินที่ต้องใช้ใกล้ตัว รักษาสภาพคล่อง และลงทุนเฉพาะเงินที่กรอบเวลากับความสามารถรับความเสี่ยงเหมาะสม",
                "ซื้อหุ้นเพราะหนึ่งปีเพียงพอให้ราคาฟื้นเสมอ",
                "ใช้เงินมากขึ้นเพื่อให้ราคาเพิ่มเล็กน้อยก็ถึงเป้าหมายเร็วขึ้น",
            ),
            "correct": 0,
            "explanations": (
                "ถูกต้อง ต้องจัดการเป้าหมาย กรอบเวลาสั้น สภาพคล่อง และความกระจุกตัวก่อนมองโอกาสผลตอบแทน",
                "กรอบเวลาหนึ่งปีไม่รับประกันว่าจะฟื้นจากการลดลงที่ผันผวน",
                "สถานะที่ใหญ่ขึ้นเพิ่มขาดทุนที่อาจเกิดและไม่ได้ทำให้หลักฐานดีขึ้น",
            ),
        },
    },
    {
        "id": "capstone-fund-overlap",
        "applied": True,
        "english": {
            "question": "A portfolio owns five funds with different names, but each is dominated by the same technology companies. What should the learner conclude?",
            "options": (
                "The names differ, but underlying overlap can still create concentration and correlated losses.",
                "Five product names automatically guarantee diversification.",
                "Only the cheapest fund can fall during a market panic.",
            ),
            "correct": 0,
            "explanations": (
                "Correct. Diversification depends on underlying exposures and shared drivers, not the number of labels.",
                "Different names can hold the same assets and therefore do not guarantee diversification.",
                "Related funds can fall together when their shared holdings or market factor declines.",
            ),
        },
        "thai": {
            "question": "พอร์ตถือกองทุนห้าชื่อ แต่ทุกกองมีบริษัทเทคโนโลยีชุดเดียวกันเป็นสัดส่วนหลัก ควรสรุปอย่างไร?",
            "options": (
                "ชื่อแตกต่างกันแต่สินทรัพย์ซ้ำยังสร้างความกระจุกตัวและการขาดทุนที่เคลื่อนไหวพร้อมกันได้",
                "ชื่อผลิตภัณฑ์ห้าชื่อรับประกันการกระจายความเสี่ยงโดยอัตโนมัติ",
                "เฉพาะกองทุนที่ถูกที่สุดเท่านั้นที่ลดลงได้ตอนตลาดตื่นตระหนก",
            ),
            "correct": 0,
            "explanations": (
                "ถูกต้อง การกระจายขึ้นกับความเสี่ยงภายในและปัจจัยร่วม ไม่ใช่จำนวนชื่อ",
                "ชื่อที่ต่างกันอาจถือสินทรัพย์เดียวกัน จึงไม่รับประกันการกระจาย",
                "กองทุนที่เกี่ยวข้องกันอาจลดพร้อมกันเมื่อสินทรัพย์หรือปัจจัยตลาดร่วมลดลง",
            ),
        },
    },
    {
        "id": "capstone-company-price",
        "applied": True,
        "english": {
            "question": "A high-quality fictional company reports good growth, but its stock price assumes even faster growth for many years. What distinction matters?",
            "options": (
                "A good company can still be a poor investment when the price embeds expectations that are too demanding.",
                "Good revenue growth makes valuation irrelevant.",
                "A quality company guarantees that every buyer earns a profit.",
            ),
            "correct": 0,
            "explanations": (
                "Correct. Business quality, financial risk, valuation, and portfolio fit require separate conclusions.",
                "Growth is only one input; price and the assumptions required to justify it still matter.",
                "No company quality level guarantees an investor's return at every purchase price.",
            ),
        },
        "thai": {
            "question": "บริษัทสมมติคุณภาพดีรายงานการเติบโต แต่ราคาหุ้นคาดการเติบโตที่เร็วกว่านั้นอีกหลายปี ความแตกต่างใดสำคัญ?",
            "options": (
                "บริษัทดีอาจเป็นการลงทุนที่แย่เมื่อราคารวมความคาดหวังที่สูงเกินไป",
                "รายได้เติบโตดีทำให้การประเมินมูลค่าไม่สำคัญ",
                "บริษัทคุณภาพดีรับประกันว่าผู้ซื้อทุกราคาจะได้กำไร",
            ),
            "correct": 0,
            "explanations": (
                "ถูกต้อง ต้องสรุปคุณภาพธุรกิจ ความเสี่ยงการเงิน มูลค่า และความเหมาะกับพอร์ตแยกกัน",
                "การเติบโตเป็นข้อมูลหนึ่ง ราคาและสมมติฐานที่รองรับราคายังสำคัญ",
                "คุณภาพบริษัทไม่รับประกันผลตอบแทนของผู้ลงทุนในทุกราคาซื้อ",
            ),
        },
    },
    {
        "id": "capstone-misinformation",
        "applied": True,
        "english": {
            "question": "An influencer promises a guaranteed 30% return and demands an immediate transfer to a private wallet. What is the sound process?",
            "options": (
                "Do not transfer; preserve the claim and independently verify identity, authorization, custody, and evidence through official sources.",
                "Transfer a small amount because a smaller scam cannot cause harm.",
                "Trust the claim if many comments show profits.",
            ),
            "correct": 0,
            "explanations": (
                "Correct. Guarantees, urgency, private transfers, and unverifiable identity are multiple warning signs.",
                "A smaller transfer can still be lost and can expose identity, payment, or account information.",
                "Comments and testimonials can be fabricated and do not independently verify the claim.",
            ),
        },
        "thai": {
            "question": "อินฟลูเอนเซอร์รับประกันผลตอบแทน 30% และเร่งให้โอนไปกระเป๋าส่วนตัวทันที กระบวนการใดเหมาะสม?",
            "options": (
                "ไม่โอน เก็บหลักฐาน และตรวจตัวตน การอนุญาต การเก็บทรัพย์สิน และหลักฐานอย่างอิสระผ่านแหล่งทางการ",
                "โอนจำนวนน้อยเพราะกลโกงขนาดเล็กไม่ก่ออันตราย",
                "เชื่อคำกล่าวอ้างหากมีความเห็นจำนวนมากแสดงกำไร",
            ),
            "correct": 0,
            "explanations": (
                "ถูกต้อง การรับประกัน ความเร่ง การโอนส่วนตัว และตัวตนที่ตรวจไม่ได้เป็นสัญญาณเตือนหลายข้อ",
                "เงินน้อยก็สูญได้และอาจเปิดเผยข้อมูลตัวตน การชำระเงิน หรือบัญชี",
                "ความเห็นและรีวิวสร้างปลอมได้และไม่ใช่การตรวจสอบคำกล่าวอ้างอย่างอิสระ",
            ),
        },
    },
    {
        "id": "capstone-process-outcome",
        "applied": True,
        "english": {
            "question": "A concentrated rumor-based trade makes a lucky profit while a diversified evidence-based plan has a temporary loss. What should be evaluated?",
            "options": (
                "Evaluate the evidence, sizing, alternatives, and risk process separately from the short-term outcomes.",
                "The profitable trade was automatically the better decision.",
                "The temporary loss proves diversification does not work.",
            ),
            "correct": 0,
            "explanations": (
                "Correct. Good decisions can have bad outcomes and weak decisions can be lucky; process and outcome are separate evidence.",
                "Profit alone cannot reveal whether the decision used sound evidence or took reckless hidden risk.",
                "Diversification reduces dependence on one outcome; it does not prevent every temporary decline.",
            ),
        },
        "thai": {
            "question": "ดีลกระจุกตัวตามข่าวลือได้กำไรจากโชค แต่แผนกระจายที่ใช้หลักฐานขาดทุนชั่วคราว ควรประเมินอะไร?",
            "options": (
                "ประเมินหลักฐาน ขนาด ทางเลือก และกระบวนการความเสี่ยงแยกจากผลระยะสั้น",
                "ดีลที่กำไรเป็นการตัดสินใจที่ดีกว่าโดยอัตโนมัติ",
                "ขาดทุนชั่วคราวพิสูจน์ว่าการกระจายใช้ไม่ได้",
            ),
            "correct": 0,
            "explanations": (
                "ถูกต้อง การตัดสินใจดีอาจได้ผลลบและการตัดสินใจอ่อนอาจโชคดี กระบวนการกับผลลัพธ์เป็นหลักฐานคนละส่วน",
                "กำไรอย่างเดียวไม่บอกว่าการตัดสินใจใช้หลักฐานดีหรือรับความเสี่ยงซ่อนแบบประมาท",
                "การกระจายลดการพึ่งผลเดียว ไม่ได้ป้องกันการลดลงชั่วคราวทุกครั้ง",
            ),
        },
    },
)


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


def apply_assessment_result(
    record: dict,
    answers: list[dict],
    reflection: str,
    today: str,
) -> tuple[dict, dict]:
    record = normalize_assessment_record(record)
    was_practiced = bool(record["sessions"])
    was_demonstrated = bool(record["demonstrated_at"])
    had_application = bool(record["application_correct"])
    had_reflection = bool(record["meaningful_reflections"])
    had_delayed_review = bool(record["delayed_review_passed"])
    was_due = bool(record["next_review_on"] and record["next_review_on"] <= today)
    total = len(answers)
    correct = sum(bool(answer.get("correct")) for answer in answers)
    applied_correct = sum(
        bool(answer.get("correct")) and bool(answer.get("applied"))
        for answer in answers
    )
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

    demonstrated_now = total >= 3 and correct / max(1, total) >= 0.75 and applied_correct > 0 and meaningful_reflection
    if demonstrated_now:
        record["demonstrated_at"] = record["demonstrated_at"] or today
    passed_review = total >= 3 and correct / max(1, total) >= 2 / 3 and applied_correct > 0
    if was_practiced and passed_review:
        record["delayed_review_passed"] = record["delayed_review_passed"] or was_due
    record["needs_review"] = not passed_review
    if passed_review:
        interval_index = min(record["review_sessions"], len(REVIEW_INTERVAL_DAYS) - 1)
        record["next_review_on"] = (date.fromisoformat(today) + timedelta(days=REVIEW_INTERVAL_DAYS[interval_index])).isoformat()
    else:
        record["next_review_on"] = (date.fromisoformat(today) + timedelta(days=1)).isoformat()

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

    return record, {
        "correct": correct,
        "total": total,
        "applied_correct": applied_correct,
        "demonstrated": bool(record["demonstrated_at"]),
        "needs_review": bool(record["needs_review"]),
        "next_review_on": record["next_review_on"],
        "xp_awarded": xp,
        "xp_parts": xp_parts,
        "was_review": was_practiced,
        "was_due": was_due,
        "confidence_summary": session_confidence,
    }
