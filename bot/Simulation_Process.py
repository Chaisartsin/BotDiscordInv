"""Process-based simulation assessment: six-part rubric without outcome grading."""

from __future__ import annotations

from typing import Any, Iterable

from .Localization import normalize_language


RUBRIC_PARTS = (
    "evidence",
    "uncertainty",
    "position_size",
    "information",
    "defensible_action",
    "reflection",
)

PART_MAX = 2
RUBRIC_MAX = PART_MAX * len(RUBRIC_PARTS)  # 12

# XP scales with process quality only — never with P&L.
PROCESS_XP_BY_QUALITY = {
    "strong": 40,
    "mixed": 20,
    "needs_review": 8,
}

PART_LABELS = {
    "evidence": {"english": "Evidence", "thai": "หลักฐาน"},
    "uncertainty": {"english": "Uncertainty", "thai": "ความไม่แน่นอน"},
    "position_size": {"english": "Position size", "thai": "ขนาดสถานะ"},
    "information": {"english": "Information seeking", "thai": "การหาข้อมูล"},
    "defensible_action": {"english": "Defensible action", "thai": "ทางเลือกที่ป้องกันได้"},
    "reflection": {"english": "Reflection", "thai": "การสะท้อนคิด"},
}

EVIDENCE_MARKERS = (
    "revenue",
    "margin",
    "sales",
    "order",
    "competitor",
    "cost",
    "company",
    "fact",
    "report",
    "evidence",
    "รายได้",
    "กำไร",
    "ยอดขาย",
    "คู่แข่ง",
    "ต้นทุน",
    "บริษัท",
    "หลักฐาน",
    "รายงาน",
)
UNCERTAINTY_MARKERS = (
    "uncertain",
    "uncertainty",
    "might",
    "could",
    "maybe",
    "risk",
    "unknown",
    "mixed",
    "unclear",
    "not sure",
    "ไม่แน่ใจ",
    "ความเสี่ยง",
    "ไม่แน่นอน",
    "อาจ",
    "ผสม",
    "ยังไม่ชัด",
    "ผลเสีย",
)
INFO_MARKERS = (
    "more information",
    "more evidence",
    "need more",
    "ขอข้อมูล",
    "ข้อมูลเพิ่ม",
    "หาข้อมูล",
    "ต้องการข้อมูล",
)
SIZE_MARKERS = (
    "small",
    "limit",
    "size",
    "position",
    "afford",
    "downside",
    "ขนาด",
    "จำกัด",
    "สถานะ",
    "ผลเสีย",
    "รับได้",
)


def defensible_actions_for_tone(tone: object) -> tuple[str, ...]:
    """Return every action that can be defended for this scenario tone.

    Beginner scenarios never have a single hidden correct Buy/Hold key.
    Hold (stay in cash) is always defensible as risk control. Buy is also
    defensible when the tone is mixed or bullish; on bearish tone Buy remains
    conditionally scorable only with strong uncertainty + modest size.
    """
    key = str(tone or "mixed").strip().lower()
    if "bear" in key:
        return ("Hold", "Buy")
    if "bull" in key:
        return ("Buy", "Hold")
    return ("Buy", "Hold")


def _normalize_choice(choice: object) -> str:
    text = str(choice or "").strip().lower()
    if text in {"hold", "stay in cash", "cash"}:
        return "Hold"
    if text in {"buy", "long"}:
        return "Buy"
    return str(choice or "").strip().title() or "Hold"


def _blob(*parts: object) -> str:
    return " ".join(str(part or "").strip().lower() for part in parts if str(part or "").strip())


def _contains_any(text: str, markers: Iterable[str]) -> bool:
    return any(marker in text for marker in markers)


def _clip_score(value: float) -> int:
    return max(0, min(PART_MAX, int(round(value))))


def score_evidence(evidence: object, reason: object, summary: object = "") -> int:
    text = _blob(evidence, reason)
    if not text:
        return 0
    summary_text = str(summary or "").lower()
    hits = sum(1 for marker in EVIDENCE_MARKERS if marker in text)
    if hits >= 2 or (hits >= 1 and len(text) >= 24):
        return 2
    if hits >= 1 or any(token and token in text for token in summary_text.split()[:8] if len(token) > 4):
        return 1
    return 1 if len(text) >= 40 else 0


def score_uncertainty(uncertainty: object, reason: object) -> int:
    text = _blob(uncertainty, reason)
    if not text:
        return 0
    if _contains_any(text, UNCERTAINTY_MARKERS):
        return 2 if len(str(uncertainty or "").strip()) >= 8 or text.count(" ") >= 4 else 1
    return 1 if len(text) >= 50 else 0


def score_position_size(
    choice: object,
    requested_amount: int,
    money: int,
    position_limit: int,
    risk_plan: object = "",
    *,
    tone: object = "mixed",
) -> int:
    action = _normalize_choice(choice)
    cash = max(0, int(money))
    size = max(0, int(requested_amount))
    limit = max(1, int(position_limit) if position_limit else max(1, size))
    risk_text = _blob(risk_plan)
    has_size_plan = _contains_any(risk_text, SIZE_MARKERS) or len(risk_text) >= 12

    if action == "Hold":
        return 2 if has_size_plan or cash > 0 else 1

    if cash <= 0 or size <= 0:
        return 0
    ratio = size / max(cash, 1)
    limit_ratio = size / max(limit, 1)
    modest = ratio <= 0.25 and limit_ratio <= 1.0
    moderate = ratio <= 0.40 and limit_ratio <= 1.0
    if modest:
        return 2
    if moderate and (has_size_plan or "bear" not in str(tone or "").lower()):
        return 1 if "bear" in str(tone or "").lower() else 2
    if moderate:
        return 1
    if has_size_plan and ratio <= 0.55:
        return 1
    return 0


def score_information(
    *,
    news_shown: bool,
    analysis_done: bool,
    reason: object = "",
    choice: object = "Hold",
) -> int:
    if analysis_done:
        return 2
    if news_shown:
        return 2
    text = _blob(reason)
    if _contains_any(text, INFO_MARKERS):
        return 1
    # Staying in cash without extra news is still an information-preserving choice.
    if _normalize_choice(choice) == "Hold":
        return 1
    return 0


def score_defensible_action(
    choice: object,
    tone: object,
    *,
    uncertainty_score: int = 0,
    position_score: int = 0,
    defensible_actions: Iterable[str] | None = None,
) -> int:
    action = _normalize_choice(choice)
    allowed = tuple(defensible_actions or defensible_actions_for_tone(tone))
    allowed_norm = {_normalize_choice(item) for item in allowed}
    if action in allowed_norm:
        if "bear" in str(tone or "").lower() and action == "Buy":
            # Buy into bearish evidence is only partially defensible with caution.
            if uncertainty_score >= 1 and position_score >= 1:
                return 1
            return 0
        return 2
    return 0


def score_reflection(
    reason: object,
    evidence: object = "",
    uncertainty: object = "",
    risk_plan: object = "",
) -> int:
    filled = sum(
        1
        for part in (reason, evidence, uncertainty, risk_plan)
        if len(str(part or "").strip()) >= 8
    )
    reason_len = len(str(reason or "").strip())
    if filled >= 3 and reason_len >= 15:
        return 2
    if filled >= 2 or reason_len >= 25:
        return 1
    if reason_len >= 12:
        return 1
    return 0


def quality_from_total(total: int) -> str:
    if total >= 9:
        return "strong"
    if total >= 5:
        return "mixed"
    return "needs_review"


def score_simulation_process(
    *,
    choice: object,
    tone: object = "mixed",
    money: int = 0,
    requested_amount: int = 0,
    position_limit: int = 0,
    reason: object = "",
    evidence: object = "",
    uncertainty: object = "",
    risk_plan: object = "",
    news_shown: bool = False,
    analysis_done: bool = False,
    summary: object = "",
    defensible_actions: Iterable[str] | None = None,
    pnl: float | int | None = None,
) -> dict[str, Any]:
    """Score the decision process. ``pnl`` is accepted only to prove it is ignored."""
    _ = pnl  # Outcome must never change the process score.
    parts = {
        "evidence": score_evidence(evidence, reason, summary),
        "uncertainty": score_uncertainty(uncertainty, reason),
        "position_size": score_position_size(
            choice,
            requested_amount,
            money,
            position_limit or requested_amount,
            risk_plan,
            tone=tone,
        ),
        "information": score_information(
            news_shown=news_shown,
            analysis_done=analysis_done,
            reason=reason,
            choice=choice,
        ),
    }
    parts["defensible_action"] = score_defensible_action(
        choice,
        tone,
        uncertainty_score=parts["uncertainty"],
        position_score=parts["position_size"],
        defensible_actions=defensible_actions,
    )
    parts["reflection"] = score_reflection(reason, evidence, uncertainty, risk_plan)
    total = sum(int(parts[name]) for name in RUBRIC_PARTS)
    quality = quality_from_total(total)
    return {
        "parts": parts,
        "total": total,
        "max_total": RUBRIC_MAX,
        "quality": quality,
        "xp": int(PROCESS_XP_BY_QUALITY[quality]),
        "choice": _normalize_choice(choice),
        "defensible_actions": tuple(
            defensible_actions or defensible_actions_for_tone(tone)
        ),
        "pnl_ignored": True,
    }


def format_rubric_summary(process: dict, language: object = "english") -> str:
    language = normalize_language(language)
    parts = process.get("parts") or {}
    lines = []
    for name in RUBRIC_PARTS:
        label = PART_LABELS[name]["thai" if language == "thai" else "english"]
        score = int(parts.get(name, 0))
        lines.append(f"• {label}: {score}/{PART_MAX}")
    quality = str(process.get("quality", "needs_review"))
    quality_label = {
        "strong": ("แข็งแรง", "Strong"),
        "mixed": ("ปานกลาง", "Mixed"),
        "needs_review": ("ควรทบทวน", "Needs review"),
    }.get(quality, ("ควรทบทวน", "Needs review"))
    shown = quality_label[0 if language == "thai" else 1]
    total = int(process.get("total", 0))
    maximum = int(process.get("max_total", RUBRIC_MAX))
    if language == "thai":
        header = f"**คะแนนกระบวนการ {total}/{maximum} — {shown}** (ไม่ใช้ P&L ในการให้คะแนน)\n"
    else:
        header = f"**Process score {total}/{maximum} — {shown}** (P&L is not used for scoring)\n"
    return header + "\n".join(lines)


def reasoning_vs_events_without_hindsight(
    learner_reason: object,
    events: Iterable[dict] | None,
    choice: str,
    language: object = "english",
) -> str:
    """Compare the pre-decision reason with later events without grading the match."""
    language = normalize_language(language)
    reason = str(learner_reason or "").strip()
    event_labels = []
    for event in events or []:
        if not isinstance(event, dict):
            continue
        label = (
            event.get("label")
            if language == "thai"
            else event.get("label_english", event.get("label", ""))
        )
        if label:
            event_labels.append(str(label))
    later = "; ".join(event_labels[:3]) if event_labels else (
        "ไม่มีเหตุการณ์เด่นที่บันทึกไว้"
        if language == "thai"
        else "no standout recorded events"
    )
    display_choice = (
        "พักเงินสด"
        if language == "thai" and _normalize_choice(choice) == "Hold"
        else "Stay in Cash"
        if _normalize_choice(choice) == "Hold"
        else str(choice)
    )
    disclaimer = (
        "การเปรียบเทียบนี้เพื่อการเรียนรู้เท่านั้น ไม่ได้ให้คะแนนว่าทายถูกหรือผิด"
        if language == "thai"
        else "This comparison is for learning only and does not score whether the prediction matched."
    )
    if not reason:
        if language == "thai":
            return (
                f"คุณเลือก **{display_choice}** โดยยังไม่ได้บันทึกเหตุผล\n"
                f"สิ่งที่เกิดหลังตัดสินใจ: {later}\n"
                f"{disclaimer}"
            )
        return (
            f"You chose **{display_choice}** without a saved reason.\n"
            f"What happened afterward: {later}\n"
            f"{disclaimer}"
        )
    if language == "thai":
        return (
            f"**เหตุผลของคุณก่อนผลลัพธ์:** {reason}\n"
            f"**สิ่งที่เกิดหลังตัดสินใจ:** {later}\n"
            f"**ตัวเลือกของคุณ:** {display_choice}\n"
            f"{disclaimer}"
        )
    return (
        f"**Your reason before the outcome:** {reason}\n"
        f"**What happened afterward:** {later}\n"
        f"**Your choice:** {display_choice}\n"
        f"{disclaimer}"
    )
