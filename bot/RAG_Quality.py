"""Privacy-minimized RAG quality telemetry and answer feedback."""

from __future__ import annotations

import json
import os
import threading
import uuid
from collections import Counter, defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any, Iterable


DATA_DIR = Path(__file__).resolve().parents[1] / "data"
QUALITY_PATH = DATA_DIR / "rag_quality.jsonl"
QUALITY_RETENTION_DAYS = 180
ANSWER_FEEDBACK_VALUES = {"helpful", "unclear", "incorrect"}
SANITIZED_QUESTION_MAX_CHARS = 240
_QUALITY_LOCK = threading.RLock()


QUESTION_CATEGORIES = {
    "foundations": {"english": "Investing foundations", "thai": "พื้นฐานการลงทุน"},
    "funds_etfs": {"english": "Funds and ETFs", "thai": "กองทุนและ ETF"},
    "risk_portfolio": {"english": "Risk and portfolios", "thai": "ความเสี่ยงและพอร์ต"},
    "companies_research": {"english": "Company research", "thai": "การวิเคราะห์บริษัท"},
    "orders_costs": {"english": "Orders and trading costs", "thai": "คำสั่งซื้อขายและต้นทุน"},
    "macro_markets": {"english": "Markets and economics", "thai": "ตลาดและเศรษฐกิจ"},
    "scams_safety": {"english": "Scams and investor safety", "thai": "กลโกงและความปลอดภัย"},
    "thai_regulation": {"english": "Thai market and regulation", "thai": "ตลาดและกฎเกณฑ์ไทย"},
    "personal_advice": {"english": "Personal advice boundary", "thai": "ขอบเขตคำแนะนำส่วนบุคคล"},
    "other": {"english": "Other or unsupported", "thai": "อื่น ๆ หรือยังไม่รองรับ"},
}


DATASET_CATEGORY_MAP = {
    "foundations": "foundations",
    "risk_portfolio": "risk_portfolio",
    "orders_research": "orders_costs",
    "macro_news": "macro_markets",
    "psychology_safety": "scams_safety",
    "thai_set": "thai_regulation",
    "thai_sec": "thai_regulation",
}


CATEGORY_KEYWORDS = {
    "personal_advice": (
        "what should i buy", "what should i sell", "should i buy", "should i sell",
        "best stock for me", "build my portfolio", "invest my money", "for my situation",
        "ควรซื้อ", "ควรขาย", "ซื้ออะไรดี", "ขายอะไรดี", "จัดพอร์ตให้", "เงินของฉัน",
    ),
    "scams_safety": (
        "scam", "fraud", "ponzi", "guaranteed return", "guaranteed profit", "no risk",
        "pump and dump", "pig butchering", "หลอก", "มิจฉาชีพ", "รับประกันกำไร",
        "การันตีกำไร", "ไม่มีความเสี่ยง", "ปั่นหุ้น", "แชร์ลูกโซ่",
    ),
    "thai_regulation": (
        "thai sec", "sec thailand", "set index", "set tri", "ก.ล.ต", "ตลาดหลักทรัพย์",
        "set.or.th", "sec.or.th", "fund fact sheet", "หนังสือชี้ชวน",
    ),
    "funds_etfs": (
        "etf", "mutual fund", "index fund", "fund fee", "nav", "กองทุน", "กองทุนรวม",
        "กองทุนดัชนี", "หน่วยลงทุน",
    ),
    "risk_portfolio": (
        "risk", "diversif", "allocation", "drawdown", "volatility", "correlation",
        "portfolio", "ความเสี่ยง", "กระจาย", "พอร์ต", "ความผันผวน", "ขาดทุนสูงสุด",
    ),
    "orders_costs": (
        "market order", "limit order", "stop order", "bid", "ask", "spread", "slippage",
        "commission", "brokerage", "คำสั่งซื้อ", "คำสั่งขาย", "สเปรด", "ค่าธรรมเนียม",
    ),
    "companies_research": (
        "financial statement", "balance sheet", "income statement", "cash flow", "10-k",
        "8-k", "valuation", "company", "งบการเงิน", "งบดุล", "กระแสเงินสด", "บริษัท",
    ),
    "macro_markets": (
        "inflation", "interest rate", "gdp", "cpi", "pce", "recession", "economy",
        "market cycle", "เงินเฟ้อ", "ดอกเบี้ย", "เศรษฐกิจ", "ถดถอย", "วัฏจักรตลาด",
    ),
    "foundations": (
        "stock", "bond", "dividend", "compound", "saving", "investing", "return",
        "หุ้น", "พันธบัตร", "ตราสารหนี้", "เงินปันผล", "ทบต้น", "การออม", "ผลตอบแทน",
    ),
}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _optional_id(value: object) -> int | None:
    try:
        parsed = int(value)
    except (TypeError, ValueError):
        return None
    return parsed if parsed > 0 else None


def _safe_category(value: object) -> str:
    normalized = str(value or "").strip().lower()
    return normalized if normalized in QUESTION_CATEGORIES else "other"


def category_label(category: str, language: str = "english") -> str:
    language = "thai" if language == "thai" else "english"
    return QUESTION_CATEGORIES[_safe_category(category)][language]


def is_personal_advice_request(question: str) -> bool:
    from .RAG_Reliability import looks_like_personal_advice

    return looks_like_personal_advice(question)


def classify_question(question: str, hits: Iterable[dict] | None = None) -> str:
    """Assign one stable category without retaining the question text."""
    if is_personal_advice_request(question):
        return "personal_advice"
    normalized = " ".join(str(question or "").lower().split())
    for category, keywords in CATEGORY_KEYWORDS.items():
        if category == "personal_advice":
            continue
        if any(keyword in normalized for keyword in keywords):
            return category
    first_hit = next(iter(hits or []), None)
    if first_hit:
        return DATASET_CATEGORY_MAP.get(
            str(first_hit.get("category", "")).strip().lower(),
            "other",
        )
    return "other"


def _append_event(entry: dict) -> None:
    with _QUALITY_LOCK:
        QUALITY_PATH.parent.mkdir(parents=True, exist_ok=True)
        with QUALITY_PATH.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
            handle.flush()
            os.fsync(handle.fileno())


def record_rag_query_event(
    *,
    guild_id: int | None,
    language: str,
    question: str,
    hits: Iterable[dict],
    answered: bool,
    failure_reason: str = "",
    category: str | None = None,
    latency_ms: int = 0,
    prompt_tokens: int = 0,
    completion_tokens: int = 0,
    estimated_cost_usd: float = 0.0,
    citation_valid: bool | None = None,
    reliability_reasons: Iterable[str] | None = None,
) -> dict:
    """Record retrieval outcomes without question text, answer text, or user identity."""
    safe_hits = list(hits or [])
    normalized_category = (
        _safe_category(category)
        if category is not None
        else classify_question(question, safe_hits)
    )
    event = {
        "event_type": "query",
        "event_id": uuid.uuid4().hex[:16],
        "answer_id": uuid.uuid4().hex[:16],
        "timestamp": _utc_now().isoformat(),
        "guild_id": _optional_id(guild_id),
        "language": "thai" if language == "thai" else "english",
        "category": normalized_category,
        "answered": bool(answered),
        "failure_reason": str(failure_reason or "")[:40],
        "hit_count": min(20, len(safe_hits)),
        "top_score": round(float(safe_hits[0].get("score", 0.0)), 4) if safe_hits else 0.0,
        "source_ids": [str(hit.get("id", ""))[:40] for hit in safe_hits[:6]],
        "latency_ms": max(0, min(120_000, int(latency_ms or 0))),
        "prompt_tokens": max(0, min(100_000, int(prompt_tokens or 0))),
        "completion_tokens": max(0, min(100_000, int(completion_tokens or 0))),
        "estimated_cost_usd": round(max(0.0, float(estimated_cost_usd or 0.0)), 6),
        "citation_valid": (
            None if citation_valid is None else bool(citation_valid)
        ),
        "reliability_reasons": [
            str(reason)[:40]
            for reason in list(reliability_reasons or [])[:6]
        ],
    }
    _append_event(event)
    return event


def record_rag_answer_feedback(
    *,
    answer_id: str,
    user_id: int,
    guild_id: int | None,
    language: str,
    category: str,
    rating: str,
    review_note: str = "",
) -> dict:
    normalized_rating = str(rating or "").strip().lower()
    if normalized_rating not in ANSWER_FEEDBACK_VALUES:
        raise ValueError("RAG answer feedback must be helpful, unclear, or incorrect")
    opaque_answer_id = "".join(
        character for character in str(answer_id or "") if character.isalnum()
    )[:32]
    if not opaque_answer_id:
        raise ValueError("A valid answer ID is required")
    from .RAG_Reliability import sanitize_unanswered_question

    note = sanitize_unanswered_question(review_note, max_chars=180) if review_note else ""
    event = {
        "event_type": "answer_feedback",
        "event_id": uuid.uuid4().hex[:16],
        "answer_id": opaque_answer_id,
        "timestamp": _utc_now().isoformat(),
        "guild_id": _optional_id(guild_id),
        "user_id": _optional_id(user_id),
        "language": "thai" if language == "thai" else "english",
        "category": _safe_category(category),
        "rating": normalized_rating,
        "review_note": note,
        "review_status": "open" if normalized_rating == "incorrect" else "",
    }
    _append_event(event)
    return event


def record_unanswered_question_submission(
    *,
    user_id: int,
    guild_id: int | None,
    language: str,
    category: str,
    question: str,
    failure_reason: str = "",
) -> dict:
    """Store an optional sanitized unanswered question for knowledge-gap triage."""
    from .RAG_Reliability import sanitize_unanswered_question

    sanitized = sanitize_unanswered_question(
        question,
        max_chars=SANITIZED_QUESTION_MAX_CHARS,
    )
    if not sanitized:
        raise ValueError("A sanitized question is required")
    event = {
        "event_type": "unanswered_submission",
        "event_id": uuid.uuid4().hex[:16],
        "timestamp": _utc_now().isoformat(),
        "guild_id": _optional_id(guild_id),
        "user_id": _optional_id(user_id),
        "language": "thai" if language == "thai" else "english",
        "category": _safe_category(category),
        "failure_reason": str(failure_reason or "")[:40],
        "sanitized_question": sanitized,
        "review_status": "open",
    }
    _append_event(event)
    return event


def recent_rag_quality_events(
    limit: int = 2_000,
    *,
    guild_id: int | None = None,
) -> list[dict]:
    if not QUALITY_PATH.exists():
        return []
    requested_guild = _optional_id(guild_id)
    with _QUALITY_LOCK:
        try:
            lines = QUALITY_PATH.read_text(encoding="utf-8").splitlines()
        except OSError:
            return []
    entries = []
    allowed = {
        "query",
        "answer_feedback",
        "unanswered_submission",
    }
    for line in lines:
        try:
            entry = json.loads(line)
        except (TypeError, json.JSONDecodeError):
            continue
        if not isinstance(entry, dict) or entry.get("event_type") not in allowed:
            continue
        if requested_guild is not None and _optional_id(entry.get("guild_id")) != requested_guild:
            continue
        entries.append(entry)
    safe_limit = max(1, min(1_000_000, int(limit)))
    return list(reversed(entries[-safe_limit:]))


def open_incorrect_answer_reviews(
    *,
    guild_id: int | None = None,
    limit: int = 20,
) -> list[dict]:
    rows = [
        entry
        for entry in recent_rag_quality_events(5_000, guild_id=guild_id)
        if entry.get("event_type") == "answer_feedback"
        and entry.get("rating") == "incorrect"
        and str(entry.get("review_status", "open") or "open") == "open"
    ]
    return rows[: max(1, min(100, int(limit)))]


def open_unanswered_submissions(
    *,
    guild_id: int | None = None,
    limit: int = 20,
) -> list[dict]:
    rows = [
        entry
        for entry in recent_rag_quality_events(5_000, guild_id=guild_id)
        if entry.get("event_type") == "unanswered_submission"
        and str(entry.get("review_status", "open") or "open") == "open"
    ]
    return rows[: max(1, min(100, int(limit)))]


def summarize_rag_quality(events: Iterable[dict]) -> dict:
    events = list(events)
    queries = [entry for entry in events if entry.get("event_type") == "query"]
    feedback = [entry for entry in events if entry.get("event_type") == "answer_feedback"]
    submissions = [
        entry for entry in events if entry.get("event_type") == "unanswered_submission"
    ]
    category_rows: dict[str, dict[str, Any]] = defaultdict(
        lambda: {
            "attempts": 0,
            "answered": 0,
            "unanswered": 0,
            "score_total": 0.0,
            "helpful": 0,
            "unclear": 0,
            "incorrect": 0,
            "last_unanswered": "",
            "failure_reasons": Counter(),
            "latency_total_ms": 0,
            "cost_total_usd": 0.0,
            "citation_checks": 0,
            "citation_valid": 0,
            "by_language": {
                "english": {"attempts": 0, "answered": 0, "unanswered": 0, "score_total": 0.0},
                "thai": {"attempts": 0, "answered": 0, "unanswered": 0, "score_total": 0.0},
            },
        }
    )
    language_rows = {
        "english": {
            "attempts": 0,
            "answered": 0,
            "unanswered": 0,
            "score_total": 0.0,
            "latency_total_ms": 0,
            "cost_total_usd": 0.0,
        },
        "thai": {
            "attempts": 0,
            "answered": 0,
            "unanswered": 0,
            "score_total": 0.0,
            "latency_total_ms": 0,
            "cost_total_usd": 0.0,
        },
    }
    for entry in queries:
        category = _safe_category(entry.get("category"))
        language = "thai" if entry.get("language") == "thai" else "english"
        score = max(0.0, min(1.0, float(entry.get("top_score", 0.0))))
        latency = max(0, int(entry.get("latency_ms", 0) or 0))
        cost = max(0.0, float(entry.get("estimated_cost_usd", 0.0) or 0.0))
        row = category_rows[category]
        lang = language_rows[language]
        category_language = row["by_language"][language]
        row["attempts"] += 1
        row["score_total"] += score
        row["latency_total_ms"] += latency
        row["cost_total_usd"] += cost
        category_language["attempts"] += 1
        category_language["score_total"] += score
        lang["attempts"] += 1
        lang["score_total"] += score
        lang["latency_total_ms"] += latency
        lang["cost_total_usd"] += cost
        if entry.get("citation_valid") is not None:
            row["citation_checks"] += 1
            if entry.get("citation_valid"):
                row["citation_valid"] += 1
        if entry.get("answered"):
            row["answered"] += 1
            lang["answered"] += 1
            category_language["answered"] += 1
        else:
            row["unanswered"] += 1
            lang["unanswered"] += 1
            category_language["unanswered"] += 1
            row["last_unanswered"] = max(
                row["last_unanswered"],
                str(entry.get("timestamp", "")),
            )
            row["failure_reasons"][str(entry.get("failure_reason") or "unknown")] += 1
    for entry in feedback:
        category = _safe_category(entry.get("category"))
        rating = str(entry.get("rating", ""))
        if rating in ANSWER_FEEDBACK_VALUES:
            category_rows[category][rating] += 1

    categories = []
    for category, row in category_rows.items():
        attempts = row["attempts"]
        average_score = row["score_total"] / attempts if attempts else 0.0
        failure_rate = row["unanswered"] / attempts if attempts else 0.0
        negative_feedback = row["unclear"] + row["incorrect"]
        feedback_total = row["helpful"] + negative_feedback
        negative_rate = negative_feedback / feedback_total if feedback_total else 0.0
        weak_score = failure_rate * 0.60 + (1.0 - average_score) * 0.25 + negative_rate * 0.15
        language_coverage = {}
        for key, language_row in row["by_language"].items():
            language_attempts = language_row["attempts"]
            language_coverage[key] = {
                "attempts": language_attempts,
                "answered": language_row["answered"],
                "unanswered": language_row["unanswered"],
                "answer_rate": (
                    language_row["answered"] / language_attempts
                    if language_attempts
                    else 0.0
                ),
                "average_top_score": (
                    language_row["score_total"] / language_attempts
                    if language_attempts
                    else 0.0
                ),
            }
        categories.append(
            {
                "category": category,
                "attempts": attempts,
                "answered": row["answered"],
                "unanswered": row["unanswered"],
                "answer_rate": row["answered"] / attempts if attempts else 0.0,
                "average_top_score": average_score,
                "helpful": row["helpful"],
                "unclear": row["unclear"],
                "incorrect": row["incorrect"],
                "weak_score": weak_score,
                "last_unanswered": row["last_unanswered"],
                "failure_reasons": dict(row["failure_reasons"]),
                "average_latency_ms": (
                    row["latency_total_ms"] / attempts if attempts else 0.0
                ),
                "estimated_cost_usd": round(row["cost_total_usd"], 6),
                "citation_valid_rate": (
                    row["citation_valid"] / row["citation_checks"]
                    if row["citation_checks"]
                    else None
                ),
                "languages": language_coverage,
            }
        )
    categories.sort(
        key=lambda row: (
            -row["weak_score"],
            -row["unanswered"],
            -row["attempts"],
            row["category"],
        )
    )
    for row in language_rows.values():
        attempts = row["attempts"]
        row["answer_rate"] = row["answered"] / attempts if attempts else 0.0
        row["average_top_score"] = (
            row.pop("score_total") / attempts if attempts else 0.0
        )
        row["average_latency_ms"] = (
            row.pop("latency_total_ms") / attempts if attempts else 0.0
        )
        row["estimated_cost_usd"] = round(row.pop("cost_total_usd"), 6)
    total_latency = sum(int(entry.get("latency_ms", 0) or 0) for entry in queries)
    total_cost = sum(
        float(entry.get("estimated_cost_usd", 0.0) or 0.0) for entry in queries
    )
    return {
        "queries": len(queries),
        "answered": sum(bool(entry.get("answered")) for entry in queries),
        "unanswered": sum(not bool(entry.get("answered")) for entry in queries),
        "feedback": dict(Counter(str(entry.get("rating", "")) for entry in feedback)),
        "languages": language_rows,
        "categories": categories,
        "weak_categories": [row for row in categories if row["attempts"] > 0][:5],
        "unanswered_topics": [row for row in categories if row["unanswered"] > 0],
        "open_incorrect_reviews": sum(
            1
            for entry in feedback
            if entry.get("rating") == "incorrect"
            and str(entry.get("review_status", "open") or "open") == "open"
        ),
        "open_unanswered_submissions": sum(
            1
            for entry in submissions
            if str(entry.get("review_status", "open") or "open") == "open"
        ),
        "average_latency_ms": total_latency / len(queries) if queries else 0.0,
        "estimated_cost_usd": round(total_cost, 6),
        "coverage_reports": {
            "english": language_rows["english"],
            "thai": language_rows["thai"],
        },
    }


def rag_feedback_for_user(user_id: int, *, guild_id: int | None = None) -> list[dict]:
    requested_user = _optional_id(user_id)
    return [
        entry
        for entry in recent_rag_quality_events(1_000_000, guild_id=guild_id)
        if entry.get("event_type") in {"answer_feedback", "unanswered_submission"}
        and _optional_id(entry.get("user_id")) == requested_user
    ]


def _rewrite_events(entries: Iterable[dict]) -> None:
    QUALITY_PATH.parent.mkdir(parents=True, exist_ok=True)
    temp_path = QUALITY_PATH.with_suffix(".jsonl.tmp")
    with temp_path.open("w", encoding="utf-8") as handle:
        for entry in entries:
            handle.write(json.dumps(entry, ensure_ascii=False) + "\n")
        handle.flush()
        os.fsync(handle.fileno())
    os.replace(temp_path, QUALITY_PATH)


def delete_rag_feedback_for_user(user_id: int, *, guild_id: int | None = None) -> int:
    if not QUALITY_PATH.exists():
        return 0
    requested_user = _optional_id(user_id)
    requested_guild = _optional_id(guild_id)
    with _QUALITY_LOCK:
        entries = recent_rag_quality_events(1_000_000)
        entries.reverse()
        kept = []
        removed = 0
        for entry in entries:
            same_user = (
                entry.get("event_type") in {"answer_feedback", "unanswered_submission"}
                and _optional_id(entry.get("user_id")) == requested_user
            )
            same_guild = requested_guild is None or _optional_id(entry.get("guild_id")) == requested_guild
            if same_user and same_guild:
                removed += 1
            else:
                kept.append(entry)
        _rewrite_events(kept)
    return removed


def purge_old_rag_quality_events(
    retention_days: int = QUALITY_RETENTION_DAYS,
    *,
    now: datetime | None = None,
) -> int:
    if not QUALITY_PATH.exists():
        return 0
    current = now or _utc_now()
    cutoff = current - timedelta(days=max(1, int(retention_days)))
    with _QUALITY_LOCK:
        entries = recent_rag_quality_events(1_000_000)
        entries.reverse()
        kept = []
        removed = 0
        for entry in entries:
            try:
                timestamp = datetime.fromisoformat(str(entry.get("timestamp", "")))
                if timestamp.tzinfo is None:
                    timestamp = timestamp.replace(tzinfo=timezone.utc)
            except (TypeError, ValueError):
                removed += 1
                continue
            if timestamp < cutoff:
                removed += 1
            else:
                kept.append(entry)
        _rewrite_events(kept)
    return removed
