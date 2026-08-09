"""Pure helpers for recording reflective paper-trade journal entries."""

from __future__ import annotations

import json
import math
from copy import deepcopy
from typing import Any


JOURNAL_LIMIT = 200
NOTE_LIMIT = 240
QUANTITY_EPSILON = 1e-8
REFLECTION_BASE_XP = 25
REFLECTION_REASON_XP = 10
REFLECTION_RISK_XP = 10
REFLECTION_FOLLOWED_XP = 5

REFLECTION_CHANGE_LABELS = {
    "price": {"english": "Price", "thai": "ราคา"},
    "evidence": {"english": "Company evidence", "thai": "ข้อมูลบริษัท"},
    "news": {"english": "News", "thai": "ข่าว"},
    "risk": {"english": "Risk", "thai": "ความเสี่ยง"},
    "emotion": {"english": "Emotion", "thai": "อารมณ์"},
    "nothing": {"english": "Nothing important", "thai": "ไม่มีสิ่งสำคัญเปลี่ยน"},
}
REFLECTION_LESSON_BY_CHANGE = {
    "price": 3,
    "evidence": 2,
    "news": 2,
    "risk": 4,
    "emotion": 6,
    "nothing": 7,
}

DEFAULT_BUY_REASON = "ยังไม่ได้ระบุเหตุผลในการซื้อ"
DEFAULT_RISK_PLAN = "ยังไม่ได้ระบุแผนความเสี่ยง"
DEFAULT_SELL_REASON = "ยังไม่ได้ระบุเหตุผลในการขาย"
LEGACY_RISK_PLAN = "ไม่มีข้อมูลแผนเดิมสำหรับหน่วยที่ซื้อก่อนระบบสมุดบันทึก"


def _number(value: Any, default: float = 0.0) -> float:
    try:
        parsed = float(value)
    except (TypeError, ValueError):
        return float(default)
    return parsed if math.isfinite(parsed) else float(default)


def _note(value: Any, default: str) -> str:
    normalized = " ".join(str(value or "").strip().split())
    return (normalized or default)[:NOTE_LIMIT]


def _reflection_change(value: Any) -> str:
    text = " ".join(str(value or "").strip().lower().split())
    aliases = {
        "price": ("price", "ราคา"),
        "evidence": ("evidence", "company", "fundamental", "ข้อมูล", "บริษัท"),
        "news": ("news", "event", "ข่าว", "เหตุการณ์"),
        "risk": ("risk", "volatility", "ความเสี่ยง", "ผันผวน"),
        "emotion": ("emotion", "fear", "greed", "fomo", "revenge", "อารมณ์", "กลัว", "โลภ"),
        "nothing": ("nothing", "none", "same", "ไม่มี", "เหมือนเดิม"),
    }
    for category, words in aliases.items():
        if any(word in text for word in words):
            return category
    return "evidence"


def _followed_plan(value: Any) -> str:
    text = " ".join(str(value or "").strip().lower().split())
    if any(word in text for word in ("partly", "partial", "some", "บางส่วน", "บ้าง")):
        return "partly"
    if any(word in text for word in ("no", "not", "didn't", "ไม่ได้", "ไม่ทำ", "ไม่ตาม")):
        return "no"
    if any(word in text for word in ("yes", "follow", "ตามแผน", "ใช่", "ทำตาม")):
        return "yes"
    return "partly"


def _has_prepared_reason(entry: dict) -> bool:
    return bool(entry.get("reason")) and entry.get("reason") != DEFAULT_BUY_REASON


def _has_prepared_risk_plan(entry: dict) -> bool:
    return bool(entry.get("risk_plan")) and entry.get("risk_plan") not in {
        DEFAULT_RISK_PLAN,
        LEGACY_RISK_PLAN,
    }


def detect_beginner_misconception(text: Any) -> tuple[str, int]:
    """Return a misconception code and the lesson that addresses it."""
    normalized = " ".join(str(text or "").strip().lower().split())
    patterns = (
        ("profit_proves_right", 1, ("profit means right", "made money so", "กำไรแปลว่าถูก", "ได้กำไรจึงถูก")),
        ("loss_proves_wrong", 1, ("loss means wrong", "lost so wrong", "ขาดทุนแปลว่าผิด", "ขาดทุนจึงผิด")),
        ("no_risk", 4, ("guaranteed", "no risk", "can't lose", "ไม่มีความเสี่ยง", "รับประกันกำไร")),
        ("oversized", 4, ("all in", "double down", "ทุ่มหมด", "ลงทั้งหมด", "ถัวแบบไม่จำกัด")),
        ("emotion_driven", 6, ("fomo", "revenge trade", "panic", "กลัวตกรถ", "เอาคืน", "ตื่นตระหนก")),
    )
    for code, lesson_number, phrases in patterns:
        if any(phrase in normalized for phrase in phrases):
            return code, lesson_number
    return "", 0


def process_outcome_message(
    process_quality: str,
    pnl: float,
    language: str = "english",
) -> str:
    """Explain why process quality and a single P&L result are different."""
    is_thai = language == "thai"
    profitable = _number(pnl) > 0.005
    losing = _number(pnl) < -0.005
    if process_quality == "strong" and losing:
        return (
            "กระบวนการตัดสินใจดีอาจขาดทุนได้ เพราะผลตลาดมีความไม่แน่นอน สิ่งสำคัญคือทำตามข้อมูลและจำกัดความเสี่ยง"
            if is_thai else
            "A sound decision can lose because markets are uncertain. Keep the evidence-based process and controlled risk."
        )
    if process_quality == "needs_review" and profitable:
        return (
            "กำไรครั้งนี้อาจมาจากโชค ผลกำไรไม่ได้ทำให้กระบวนการที่ขาดเหตุผลหรือแผนความเสี่ยงกลายเป็นการตัดสินใจที่ดี"
            if is_thai else
            "This profit may include luck. A gain does not turn an unplanned or unsupported process into a good decision."
        )
    if process_quality == "strong" and profitable:
        return (
            "ผลลัพธ์สนับสนุนแผนครั้งนี้ แต่ควรประเมินคุณภาพจากเหตุผลและการควบคุมความเสี่ยง ไม่ใช่กำไรครั้งเดียว"
            if is_thai else
            "The result supported the plan this time, but judge quality by evidence and risk control—not one profit."
        )
    if process_quality == "needs_review" and losing:
        return (
            "ขาดทุนไม่ได้พิสูจน์ว่าความคิดผิดเสมอไป แต่ครั้งหน้าควรเขียนเหตุผลและขอบเขตความเสี่ยงก่อนตัดสินใจ"
            if is_thai else
            "A loss alone does not prove the idea wrong, but the next decision needs a written reason and risk boundary."
        )
    return (
        "ผลลัพธ์ครั้งเดียวไม่สามารถตัดสินคุณภาพได้ทั้งหมด ทบทวนข้อมูล แผน และสิ่งที่เปลี่ยนไป"
        if is_thai else
        "One result cannot fully judge decision quality. Review the evidence, plan, and what changed."
    )


def reflection_feedback(entry: dict, language: str = "english") -> dict:
    """Build deterministic teaching feedback for one normalized entry."""
    normalized = _normalize_entry(entry, int(entry.get("id", 1))) or {}
    quality = normalized.get("reflection_quality", "mixed")
    misconception = normalized.get("reflection_misconception", "")
    lesson_number = int(normalized.get("reflection_lesson_number", 0))
    return {
        "process_quality": quality,
        "outcome_message": process_outcome_message(
            quality,
            normalized.get("realized_pnl", 0.0),
            language,
        ),
        "misconception": misconception,
        "lesson_number": lesson_number,
    }


def _normalize_entry(raw: Any, fallback_id: int) -> dict | None:
    if not isinstance(raw, dict):
        return None
    symbol = str(raw.get("symbol", "")).strip().upper()[:20]
    if not symbol:
        return None

    entry_type = (
        "sale"
        if str(raw.get("entry_type", "")).lower() == "sale"
        else "position"
    )
    journal_id = max(1, int(_number(raw.get("id"), fallback_id)))
    original_quantity = max(
        0.0,
        _number(raw.get("original_quantity")),
    )
    remaining_quantity = max(
        0.0,
        min(
            original_quantity,
            _number(raw.get("remaining_quantity"), original_quantity),
        ),
    )
    original_cost_basis = max(
        0.0,
        _number(raw.get("original_cost_basis")),
    )
    remaining_cost_basis = max(
        0.0,
        min(
            original_cost_basis,
            _number(
                raw.get("remaining_cost_basis"),
                original_cost_basis,
            ),
        ),
    )
    realized_pnl = _number(raw.get("realized_pnl"))
    reflection_at = str(raw.get("reflection_at", "") or "")[:32]
    reflection_lesson = _note(raw.get("reflection_lesson"), "")
    has_reflection = bool(reflection_at or reflection_lesson)
    reflection_changed = (
        _reflection_change(raw.get("reflection_changed"))
        if has_reflection
        else ""
    )
    reflection_followed_plan = (
        _followed_plan(raw.get("reflection_followed_plan"))
        if has_reflection
        else ""
    )
    reflection_quality = str(
        raw.get("reflection_quality", "") or ""
    ).lower()
    if reflection_quality not in {"strong", "mixed", "needs_review"}:
        reflection_quality = ""

    if entry_type == "sale" or remaining_quantity <= QUANTITY_EPSILON:
        status = "closed"
        remaining_quantity = 0.0
        remaining_cost_basis = 0.0
    elif (
        remaining_quantity < original_quantity - QUANTITY_EPSILON
        or abs(realized_pnl) > 0.005
    ):
        status = "partial"
    else:
        status = "open"

    return {
        "id": journal_id,
        "entry_type": entry_type,
        "symbol": symbol,
        "opened_date": str(raw.get("opened_date", "") or "")[:10],
        "entry_price": max(0.0, _number(raw.get("entry_price"))),
        "original_quantity": original_quantity,
        "original_cost_basis": original_cost_basis,
        "remaining_quantity": remaining_quantity,
        "remaining_cost_basis": remaining_cost_basis,
        "reason": _note(raw.get("reason"), DEFAULT_BUY_REASON),
        "risk_plan": _note(raw.get("risk_plan"), DEFAULT_RISK_PLAN),
        "status": status,
        "realized_pnl": realized_pnl,
        "last_exit_date": str(
            raw.get("last_exit_date", "") or ""
        )[:10],
        "last_exit_price": max(
            0.0,
            _number(raw.get("last_exit_price")),
        ),
        "last_exit_reason": _note(
            raw.get("last_exit_reason"),
            DEFAULT_SELL_REASON,
        ),
        "reflection_changed": reflection_changed,
        "reflection_followed_plan": reflection_followed_plan,
        "reflection_lesson": reflection_lesson,
        "reflection_at": reflection_at,
        "reflection_quality": reflection_quality,
        "reflection_misconception": str(
            raw.get("reflection_misconception", "") or ""
        )[:40],
        "reflection_lesson_number": max(
            0,
            min(7, int(_number(raw.get("reflection_lesson_number"), 0))),
        ),
        "reflection_xp": max(
            0,
            min(50, int(_number(raw.get("reflection_xp"), 0))),
        ),
    }


def normalize_trade_journal(raw: Any) -> list[dict]:
    if isinstance(raw, str):
        try:
            raw = json.loads(raw or "[]")
        except (TypeError, ValueError, json.JSONDecodeError):
            raw = []
    if not isinstance(raw, list):
        return []

    normalized = []
    used_ids = set()
    for index, candidate in enumerate(raw, start=1):
        entry = _normalize_entry(candidate, index)
        if entry is None:
            continue
        while entry["id"] in used_ids:
            entry["id"] += 1
        used_ids.add(entry["id"])
        normalized.append(entry)
    normalized.sort(key=lambda entry: entry["id"])
    return _trim_journal(normalized)


def _trim_journal(entries: list[dict]) -> list[dict]:
    if len(entries) <= JOURNAL_LIMIT:
        return entries

    active = [
        entry
        for entry in entries
        if entry["status"] in {"open", "partial"}
    ]
    if len(active) >= JOURNAL_LIMIT:
        keep_ids = {
            entry["id"]
            for entry in active[-JOURNAL_LIMIT:]
        }
    else:
        closed = [
            entry
            for entry in entries
            if entry["status"] == "closed"
        ]
        remaining_slots = JOURNAL_LIMIT - len(active)
        keep_ids = {
            entry["id"]
            for entry in (
                active + closed[-remaining_slots:]
            )
        }
    return [entry for entry in entries if entry["id"] in keep_ids]


def _next_id(entries: list[dict]) -> int:
    return max((int(entry["id"]) for entry in entries), default=0) + 1


def record_buy_journal(
    raw_entries: Any,
    receipt: dict,
    reason: str | None = None,
    risk_plan: str | None = None,
) -> tuple[list[dict], dict]:
    entries = deepcopy(normalize_trade_journal(raw_entries))
    quantity = max(0.0, _number(receipt.get("quantity")))
    total_cost = max(
        0.0,
        _number(
            receipt.get(
                "total_cash_amount",
                receipt.get("gross_amount"),
            )
        ),
    )
    entry = {
        "id": _next_id(entries),
        "entry_type": "position",
        "symbol": str(receipt.get("symbol", "")).upper(),
        "opened_date": str(receipt.get("date", ""))[:10],
        "entry_price": max(
            0.0,
            _number(receipt.get("execution_price")),
        ),
        "original_quantity": quantity,
        "original_cost_basis": total_cost,
        "remaining_quantity": quantity,
        "remaining_cost_basis": total_cost,
        "reason": _note(reason, DEFAULT_BUY_REASON),
        "risk_plan": _note(risk_plan, DEFAULT_RISK_PLAN),
        "status": "open",
        "realized_pnl": 0.0,
        "last_exit_date": "",
        "last_exit_price": 0.0,
        "last_exit_reason": DEFAULT_SELL_REASON,
    }
    normalized_entry = _normalize_entry(entry, entry["id"])
    entries.append(normalized_entry)
    return _trim_journal(entries), normalized_entry


def record_sell_journal(
    raw_entries: Any,
    receipt: dict,
    reason: str | None = None,
) -> tuple[list[dict], list[int]]:
    entries = deepcopy(normalize_trade_journal(raw_entries))
    symbol = str(receipt.get("symbol", "")).strip().upper()
    sold_quantity = max(0.0, _number(receipt.get("quantity")))
    remaining_position_quantity = max(
        0.0,
        _number(receipt.get("remaining_quantity")),
    )
    held_before_sale = sold_quantity + remaining_position_quantity
    sale_fraction = (
        min(1.0, sold_quantity / held_before_sale)
        if held_before_sale > QUANTITY_EPSILON
        else 1.0
    )
    realized_total = _number(receipt.get("realized_pnl"))
    exit_reason = _note(reason, DEFAULT_SELL_REASON)

    candidates = [
        entry
        for entry in entries
        if (
            entry["entry_type"] == "position"
            and entry["symbol"] == symbol
            and entry["remaining_quantity"] > QUANTITY_EPSILON
        )
    ]
    affected_ids = []
    tracked_sold_quantity = 0.0
    allocated_realized = 0.0

    for entry in candidates:
        quantity_before = entry["remaining_quantity"]
        cost_before = entry["remaining_cost_basis"]
        entry_sold_quantity = min(
            quantity_before,
            quantity_before * sale_fraction,
        )
        if entry_sold_quantity <= QUANTITY_EPSILON:
            continue

        entry_cost_sold = cost_before * sale_fraction
        pnl_share = (
            realized_total * entry_sold_quantity / sold_quantity
            if sold_quantity > QUANTITY_EPSILON
            else 0.0
        )
        entry["remaining_quantity"] = max(
            0.0,
            quantity_before - entry_sold_quantity,
        )
        entry["remaining_cost_basis"] = max(
            0.0,
            cost_before - entry_cost_sold,
        )
        entry["realized_pnl"] += pnl_share
        entry["last_exit_date"] = str(receipt.get("date", ""))[:10]
        entry["last_exit_price"] = max(
            0.0,
            _number(receipt.get("execution_price")),
        )
        entry["last_exit_reason"] = exit_reason
        if entry["remaining_quantity"] <= QUANTITY_EPSILON:
            entry["remaining_quantity"] = 0.0
            entry["remaining_cost_basis"] = 0.0
            entry["status"] = "closed"
        else:
            entry["status"] = "partial"

        tracked_sold_quantity += entry_sold_quantity
        allocated_realized += pnl_share
        affected_ids.append(entry["id"])

    untracked_quantity = max(
        0.0,
        sold_quantity - tracked_sold_quantity,
    )
    if untracked_quantity > QUANTITY_EPSILON:
        untracked_share = (
            untracked_quantity / sold_quantity
            if sold_quantity > QUANTITY_EPSILON
            else 1.0
        )
        untracked_realized = realized_total - allocated_realized
        net_proceeds = max(
            0.0,
            _number(receipt.get("net_cash_change")),
        )
        estimated_cost = max(
            0.0,
            net_proceeds * untracked_share - untracked_realized,
        )
        fallback_entry = {
            "id": _next_id(entries),
            "entry_type": "sale",
            "symbol": symbol,
            "opened_date": str(receipt.get("date", ""))[:10],
            "entry_price": 0.0,
            "original_quantity": untracked_quantity,
            "original_cost_basis": estimated_cost,
            "remaining_quantity": 0.0,
            "remaining_cost_basis": 0.0,
            "reason": exit_reason,
            "risk_plan": LEGACY_RISK_PLAN,
            "status": "closed",
            "realized_pnl": untracked_realized,
            "last_exit_date": str(receipt.get("date", ""))[:10],
            "last_exit_price": max(
                0.0,
                _number(receipt.get("execution_price")),
            ),
            "last_exit_reason": exit_reason,
        }
        normalized_fallback = _normalize_entry(
            fallback_entry,
            fallback_entry["id"],
        )
        entries.append(normalized_fallback)
        affected_ids.append(normalized_fallback["id"])

    return _trim_journal(entries), affected_ids


def record_trade_reflection(
    raw_entries: Any,
    journal_id: int,
    changed: str,
    followed_plan: str,
    learned: str,
    reflected_at: str,
    language: str = "english",
) -> tuple[list[dict], dict, int, dict]:
    """Save a reflection and award one-time process XP for an exited trade."""
    entries = deepcopy(normalize_trade_journal(raw_entries))
    target = next(
        (entry for entry in entries if entry["id"] == int(journal_id)),
        None,
    )
    if target is None:
        raise ValueError("Trade journal entry not found.")
    if target["status"] == "open" and not target.get("last_exit_date"):
        raise ValueError("Sell at least part of this position before reflecting.")

    learned_note = _note(learned, "")
    if len(learned_note) < 3:
        raise ValueError("Write a short statement about what you learned.")

    already_rewarded = bool(
        target.get("reflection_at")
        or target.get("reflection_lesson")
        or int(target.get("reflection_xp", 0)) > 0
    )
    normalized_change = _reflection_change(changed)
    normalized_followed = _followed_plan(followed_plan)
    misconception, misconception_lesson = detect_beginner_misconception(
        learned_note
    )
    prepared_reason = _has_prepared_reason(target)
    prepared_risk = _has_prepared_risk_plan(target)
    quality_score = (
        int(prepared_reason)
        + int(prepared_risk)
        + int(normalized_followed == "yes")
        + int(normalized_followed == "partly") * 0.5
    )
    process_quality = (
        "strong"
        if quality_score >= 3
        else "mixed"
        if quality_score >= 1.5
        else "needs_review"
    )
    recommended_lesson = misconception_lesson or REFLECTION_LESSON_BY_CHANGE[
        normalized_change
    ]
    xp_total = (
        REFLECTION_BASE_XP
        + (REFLECTION_REASON_XP if prepared_reason else 0)
        + (REFLECTION_RISK_XP if prepared_risk else 0)
        + (
            REFLECTION_FOLLOWED_XP
            if normalized_followed == "yes"
            else 3
            if normalized_followed == "partly"
            else 0
        )
    )
    awarded_xp = 0 if already_rewarded else xp_total

    target.update(
        {
            "reflection_changed": normalized_change,
            "reflection_followed_plan": normalized_followed,
            "reflection_lesson": learned_note,
            "reflection_at": str(reflected_at or "")[:32],
            "reflection_quality": process_quality,
            "reflection_misconception": misconception,
            "reflection_lesson_number": recommended_lesson,
            "reflection_xp": int(target.get("reflection_xp", 0))
            or xp_total,
        }
    )
    normalized_target = _normalize_entry(target, target["id"])
    target_index = next(
        index for index, entry in enumerate(entries) if entry["id"] == target["id"]
    )
    entries[target_index] = normalized_target
    feedback = reflection_feedback(normalized_target, language)
    return _trim_journal(entries), normalized_target, awarded_xp, feedback
