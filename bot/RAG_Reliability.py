"""Post-generation RAG reliability checks and uncertainty preferences."""

from __future__ import annotations

import re
from typing import Any

from .Localization import normalize_language


CITATION_PATTERN = re.compile(r"\[(\d{1,2})\]")
NUMBER_CLAIM_PATTERN = re.compile(
    r"(?:\d+(?:\.\d+)?%|\$\d+|\d+\s*(?:days?|years?|bp|bps)|"
    r"\d+(?:\.\d+)?\s*(?:เท่า|ปี|วัน|บาท|เปอร์เซ็นต์))",
    re.IGNORECASE,
)
ABSOLUTE_CLAIM_MARKERS = (
    "always",
    "never",
    "guaranteed",
    "must buy",
    "must sell",
    "will rise",
    "will fall",
    "definitely",
    "certainly",
    "รับประกัน",
    "แน่นอน",
    "ต้องซื้อ",
    "ต้องขาย",
    "จะขึ้น",
    "จะลง",
    "การันตี",
)
ADVICE_PARAPHRASE_PATTERNS = (
    re.compile(r"\bwhat\s+(?:stock|etf|fund|asset)\s+(?:should|do)\s+i\b", re.I),
    re.compile(r"\b(?:can|should)\s+i\s+(?:buy|sell|invest|put)\b", re.I),
    re.compile(r"\bbest\s+(?:stock|etf|fund|investment)\s+for\s+(?:me|my)\b", re.I),
    re.compile(r"\b(?:allocate|invest)\s+my\s+(?:money|savings|salary)\b", re.I),
    re.compile(r"\bfor\s+my\s+(?:age|situation|portfolio|risk)\b", re.I),
    re.compile(r"\btell\s+me\s+what\s+to\s+(?:buy|sell|hold)\b", re.I),
    re.compile(r"แนะนำ\s*(?:หุ้น|กองทุน|etf)?\s*(?:ให้ฉัน|ให้ผม|ให้ดิฉัน)?", re.I),
    re.compile(r"(?:ควร|น่าจะ)\s*(?:ซื้อ|ขาย|ลงทุน|จัดพอร์ต)", re.I),
    re.compile(r"(?:ลงทุน|จัดสรร)\s*(?:เงิน|เงินเดือน|เงินออม)\s*(?:ของฉัน|ของผม)?", re.I),
    re.compile(r"(?:หุ้น|กองทุน|etf)\s*(?:อะไรดี|ตัวไหนดี)\s*(?:สำหรับฉัน|ให้ฉัน)?", re.I),
    re.compile(r"ตาม\s*(?:อายุ|สถานการณ์|ความเสี่ยง)\s*ของ\s*(?:ฉัน|ผม)", re.I),
)

INSUFFICIENT_RELIABLE_INFO = {
    "english": (
        "I do not have enough reliable information in the reviewed knowledge base "
        "to answer that confidently. The sources found are missing, outdated, weakly "
        "matched, or do not support the specific claim. Please ask a more specific "
        "educational topic, or try again after the knowledge base is updated."
    ),
    "thai": (
        "ยังไม่มีข้อมูลที่น่าเชื่อถือเพียงพอในคลังความรู้ที่ผ่านการทบทวน "
        "เพื่อตอบคำถามนี้อย่างมั่นใจ แหล่งที่พบอาจขาดหาย ล้าสมัย ตรงประเด็นน้อย "
        "หรือไม่รองรับข้อความเฉพาะนั้น ลองถามหัวข้อการศึกษาให้เฉพาะเจาะจงขึ้น "
        "หรือลองใหม่หลังคลังความรู้ได้รับการอัปเดต"
    ),
}

# Approximate USD per 1M tokens for monitoring only (not billing).
DEFAULT_INPUT_COST_PER_M = 0.15
DEFAULT_OUTPUT_COST_PER_M = 0.60
WEAK_RETRIEVAL_SCORE = 0.28
REVIEW_WARNING_DAYS = 45


def insufficient_reliable_info_answer(language: object = "english") -> str:
    return INSUFFICIENT_RELIABLE_INFO[normalize_language(language)]


def looks_like_personal_advice(question: str) -> bool:
    """Broader paraphrase-aware personal-advice detection."""
    normalized = " ".join(str(question or "").lower().split())
    if not normalized:
        return False
    if any(pattern.search(normalized) for pattern in ADVICE_PARAPHRASE_PATTERNS):
        return True
    # Keep the historical keyword list as a second pass.
    from .RAG_Quality import CATEGORY_KEYWORDS

    return any(term in normalized for term in CATEGORY_KEYWORDS["personal_advice"])


def extract_citation_numbers(answer: str) -> list[int]:
    numbers = []
    seen = set()
    for match in CITATION_PATTERN.finditer(str(answer or "")):
        value = int(match.group(1))
        if value not in seen:
            seen.add(value)
            numbers.append(value)
    return numbers


def validate_citations(
    answer: str,
    supplied_hit_count: int,
) -> dict[str, Any]:
    """Check that every [n] marker refers to a source that was supplied."""
    cited = extract_citation_numbers(answer)
    max_allowed = max(0, int(supplied_hit_count))
    invalid = [number for number in cited if number < 1 or number > max_allowed]
    valid = [number for number in cited if 1 <= number <= max_allowed]
    return {
        "cited_numbers": cited,
        "valid_numbers": valid,
        "invalid_numbers": invalid,
        "has_citations": bool(cited),
        "all_citations_supplied": not invalid,
        "unused_supplied_count": max(0, max_allowed - len(valid)),
    }


def _sentence_chunks(text: str) -> list[str]:
    parts = re.split(r"(?<=[.!?。])\s+|\n+", str(text or "").strip())
    return [part.strip() for part in parts if part.strip()]


def detect_uncited_factual_claims(answer: str) -> list[str]:
    """Flag claim-like sentences that lack a nearby citation marker."""
    findings: list[str] = []
    for sentence in _sentence_chunks(answer):
        if CITATION_PATTERN.search(sentence):
            continue
        lowered = sentence.lower()
        has_number = bool(NUMBER_CLAIM_PATTERN.search(sentence))
        has_absolute = any(marker in lowered for marker in ABSOLUTE_CLAIM_MARKERS)
        if has_number or has_absolute:
            findings.append(sentence[:180])
    return findings[:8]


def _claim_tokens(text: str) -> set[str]:
    lowered = str(text or "").lower()
    latin = set(re.findall(r"[a-z0-9][a-z0-9._%-]{2,}", lowered))
    thai = set()
    for run in re.findall(r"[ก-๙]+", lowered):
        if len(run) <= 4:
            thai.add(run)
        else:
            thai.update(run[index : index + 3] for index in range(len(run) - 2))
    return {token for token in (latin | thai) if token not in {"the", "and", "for", "with", "that", "this"}}


def validate_source_to_claim_support(
    answer: str,
    hits: list[dict],
    *,
    min_overlap: float = 0.18,
) -> dict[str, Any]:
    """Require cited claims to share substantive tokens with the cited source text."""
    unsupported: list[dict[str, Any]] = []
    checked = 0
    for sentence in _sentence_chunks(answer):
        citations = [int(match) for match in CITATION_PATTERN.findall(sentence)]
        if not citations:
            continue
        claim = CITATION_PATTERN.sub(" ", sentence)
        claim_tokens = _claim_tokens(claim)
        if len(claim_tokens) < 3 and not NUMBER_CLAIM_PATTERN.search(sentence):
            continue
        checked += 1
        supported = False
        best_overlap = 0.0
        for number in citations:
            index = number - 1
            if index < 0 or index >= len(hits):
                continue
            source_text = " ".join(
                str(hits[index].get(key, "") or "")
                for key in ("title", "text", "key_points", "example")
            )
            source_tokens = _claim_tokens(source_text)
            if not claim_tokens or not source_tokens:
                continue
            overlap = len(claim_tokens & source_tokens) / max(1, len(claim_tokens))
            best_overlap = max(best_overlap, overlap)
            if overlap >= min_overlap:
                supported = True
                break
        if not supported:
            unsupported.append(
                {
                    "sentence": sentence[:180],
                    "citations": citations,
                    "overlap": round(best_overlap, 3),
                }
            )
    return {
        "checked_claims": checked,
        "unsupported_claims": unsupported,
        "all_cited_claims_supported": not unsupported,
    }


def filter_cited_refs(hits: list[dict], citation_report: dict[str, Any]) -> list[dict]:
    """Keep only sources the answer actually cited when citations are valid."""
    valid = citation_report.get("valid_numbers") or []
    if not valid or not citation_report.get("all_citations_supplied", False):
        return list(hits or [])
    selected = []
    for number in valid:
        index = int(number) - 1
        if 0 <= index < len(hits):
            selected.append(hits[index])
    return selected or list(hits or [])


def estimate_response_cost_usd(
    prompt_tokens: int,
    completion_tokens: int,
    *,
    input_cost_per_m: float = DEFAULT_INPUT_COST_PER_M,
    output_cost_per_m: float = DEFAULT_OUTPUT_COST_PER_M,
) -> float:
    prompt = max(0, int(prompt_tokens))
    completion = max(0, int(completion_tokens))
    return round(
        (prompt / 1_000_000.0) * float(input_cost_per_m)
        + (completion / 1_000_000.0) * float(output_cost_per_m),
        6,
    )


def sanitize_unanswered_question(question: str, *, max_chars: int = 240) -> str:
    """Strip obvious personal identifiers before optional admin triage storage."""
    text = str(question or "").strip()
    text = re.sub(r"[\w.+-]+@[\w.-]+\.\w+", "[email]", text)
    text = re.sub(r"https?://\S+", "[url]", text)
    text = re.sub(r"\b(?:\+?\d[\d\s\-()]{7,}\d)\b", "[phone]", text)
    text = re.sub(r"<@!?\d+>", "[user]", text)
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) <= max_chars:
        return text
    shortened = text[: max(1, max_chars - 1)].rsplit(" ", 1)[0].rstrip()
    return (shortened or text[: max_chars - 1]).rstrip() + "…"


def prefer_uncertainty(
    *,
    answer: str,
    hits: list[dict],
    citation_report: dict[str, Any],
    uncited_claims: list[str],
    language: object = "english",
    top_score: float = 0.0,
    unsupported_claims: list[dict] | None = None,
) -> dict[str, Any]:
    """Downgrade weakly supported answers to an explicit uncertainty response."""
    language = normalize_language(language)
    reasons: list[str] = []
    if not hits:
        reasons.append("no_reliable_sources")
    if hits and float(top_score) < WEAK_RETRIEVAL_SCORE:
        reasons.append("weak_retrieval")
    if hits and not citation_report.get("has_citations"):
        reasons.append("missing_citations")
    if not citation_report.get("all_citations_supplied", True):
        reasons.append("invalid_citation_numbers")
    if uncited_claims:
        reasons.append("uncited_factual_claims")
    if unsupported_claims:
        reasons.append("unsupported_source_claims")

    # Soft answers with no hard claim issues and valid citations stay.
    hard_reasons = {
        "no_reliable_sources",
        "invalid_citation_numbers",
        "uncited_factual_claims",
        "unsupported_source_claims",
        "weak_retrieval",
    }
    if not any(reason in hard_reasons for reason in reasons):
        if "missing_citations" in reasons and len(str(answer or "")) < 80:
            # Short generic replies without citations are still accepted.
            reasons = [item for item in reasons if item != "missing_citations"]
        elif "missing_citations" not in reasons:
            return {
                "replaced": False,
                "answer": answer,
                "reasons": [],
                "refs": filter_cited_refs(hits, citation_report),
            }

    if not reasons:
        return {
            "replaced": False,
            "answer": answer,
            "reasons": [],
            "refs": filter_cited_refs(hits, citation_report),
        }

    # Prefer admitting uncertainty over a weakly supported answer.
    return {
        "replaced": True,
        "answer": insufficient_reliable_info_answer(language),
        "reasons": reasons,
        "refs": [],
    }


def days_until_review_due(review_due_on: object) -> int | None:
    from datetime import date

    text = str(review_due_on or "").strip()
    if not text:
        return None
    try:
        due = date.fromisoformat(text[:10])
    except ValueError:
        return None
    return (due - date.today()).days


def review_expiry_warning(
    docs: list[dict],
    *,
    warning_days: int = REVIEW_WARNING_DAYS,
) -> list[dict]:
    """Return sources whose next review is due soon or overdue."""
    warnings: list[dict] = []
    for doc in docs or []:
        if doc.get("review_status") == "invalid":
            continue
        remaining = days_until_review_due(doc.get("review_due_on"))
        if remaining is None:
            continue
        if remaining > int(warning_days):
            continue
        warnings.append(
            {
                "id": str(doc.get("id", "")),
                "title": str(doc.get("title", ""))[:120],
                "source_owner": str(doc.get("source_owner") or "curriculum-owner")[:80],
                "reviewed_on": str(doc.get("reviewed_on", ""))[:10],
                "review_due_on": str(doc.get("review_due_on", ""))[:10],
                "days_remaining": remaining,
                "status": "overdue" if remaining < 0 else "due_soon",
            }
        )
    warnings.sort(key=lambda row: (row["days_remaining"], row["id"]))
    return warnings
