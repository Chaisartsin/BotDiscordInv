"""Central, non-prescriptive presentation and practice-difficulty policy."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, TypeVar

from .Localization import normalize_language


T = TypeVar("T")
EXPERIENCE_LEVELS = ("beginner", "familiar", "experienced")
READING_MODES = ("simple", "standard")


def normalize_experience(value: object) -> str:
    normalized = str(value or "").strip().lower()
    if normalized == "returning":
        return "familiar"
    return normalized if normalized in EXPERIENCE_LEVELS else "beginner"


def normalize_reading_mode(value: object) -> str:
    normalized = str(value or "").strip().lower()
    return normalized if normalized in READING_MODES else "simple"


@dataclass(frozen=True)
class PersonalizationPolicy:
    experience_level: str
    reading_mode: str

    @property
    def beginner(self) -> bool:
        return self.experience_level == "beginner"

    @property
    def familiar(self) -> bool:
        return self.experience_level == "familiar"

    @property
    def experienced(self) -> bool:
        return self.experience_level == "experienced"

    @property
    def simple_reading(self) -> bool:
        return self.reading_mode == "simple"

    @property
    def define_terms(self) -> bool:
        return self.beginner or self.simple_reading

    @property
    def guided_examples(self) -> bool:
        return self.beginner

    @property
    def requires_complex_confirmation(self) -> bool:
        return self.beginner

    @property
    def show_optional_advanced(self) -> bool:
        return self.familiar

    @property
    def show_deep_metrics(self) -> bool:
        return self.experienced

    @property
    def short_selling_enabled(self) -> bool:
        return False

    @property
    def locks_features(self) -> bool:
        return False

    @property
    def makes_recommendations(self) -> bool:
        return False

    @property
    def metric_limit(self) -> int:
        return 3 if self.beginner else 6 if self.familiar else 10

    @property
    def lesson_question_count(self) -> int:
        return 3 if self.beginner else 4

    @property
    def rag_point_limit(self) -> int:
        return 3 if self.beginner else 5 if self.familiar else 7

    @property
    def rag_token_limit(self) -> int:
        return 240 if self.beginner else 380 if self.familiar else 520

    def scenario_difficulty(self, base_difficulty: int) -> int:
        base = max(1, min(5, int(base_difficulty)))
        if self.beginner:
            return min(base, 2)
        if self.familiar:
            return max(2, min(base + 1, 4))
        return max(4, min(base + 2, 5))

    def take_metrics(self, values: Iterable[T]) -> list[T]:
        return list(values)[: self.metric_limit]


def personalization_policy(
    experience_level: object = "beginner",
    reading_mode: object = "simple",
) -> PersonalizationPolicy:
    return PersonalizationPolicy(
        normalize_experience(experience_level),
        normalize_reading_mode(reading_mode),
    )


def experience_label(experience_level: object, language: object = "english") -> str:
    language = normalize_language(language)
    labels = {
        "beginner": {"english": "Beginner", "thai": "มือใหม่"},
        "familiar": {"english": "Some experience", "thai": "เคยลองมาบ้าง"},
        "experienced": {"english": "Experienced", "thai": "มีประสบการณ์"},
    }
    return labels[normalize_experience(experience_level)][language]


def reading_label(reading_mode: object, language: object = "english") -> str:
    language = normalize_language(language)
    labels = {
        "simple": {"english": "Simple reading", "thai": "ภาษาแบบง่าย"},
        "standard": {"english": "Standard detail", "thai": "รายละเอียดมาตรฐาน"},
    }
    return labels[normalize_reading_mode(reading_mode)][language]


def personalization_note(policy: PersonalizationPolicy, language: object) -> str:
    language = normalize_language(language)
    if language == "thai":
        details = {
            "beginner": "คำอธิบายสั้น นิยามศัพท์ ตัวอย่างนำทาง และตัวเลขหลัก",
            "familiar": "คำศัพท์มาตรฐาน รายละเอียดเพิ่ม และมุมมองขั้นสูงแบบเลือกเปิด",
            "experienced": "ตัวชี้วัดลึก สถานการณ์กำกวม และคำถามเปรียบเทียบ",
        }
        return f"มุมมอง **{experience_label(policy.experience_level, language)} · {reading_label(policy.reading_mode, language)}** — {details[policy.experience_level]}"
    details = {
        "beginner": "short explanations, defined terms, guided examples, and core numbers",
        "familiar": "normal terminology, added detail, and optional advanced context",
        "experienced": "deeper metrics, ambiguity, and stronger comparison questions",
    }
    return f"View: **{experience_label(policy.experience_level, language)} · {reading_label(policy.reading_mode, language)}** — {details[policy.experience_level]}"


def compact_text(text: object, policy: PersonalizationPolicy, max_chars: int = 900) -> str:
    """Keep simple/beginner screens short without borrowing or translating content."""
    value = str(text or "").strip()
    if not value or (not policy.beginner and not policy.simple_reading):
        return value[:max_chars]
    paragraphs = [part.strip() for part in value.split("\n") if part.strip()]
    compact = "\n".join(paragraphs[:2]) if paragraphs else value
    limit = min(max_chars, 560 if policy.beginner else 760)
    if len(compact) <= limit:
        return compact
    shortened = compact[:limit].rsplit(" ", 1)[0].rstrip(" ,;:-")
    return (shortened or compact[:limit]).rstrip() + "…"


def guided_example(surface: str, language: object = "english") -> str:
    language = normalize_language(language)
    examples = {
        "lesson": {
            "english": "Example: compare the evidence with the goal before deciding; waiting for missing information is allowed.",
            "thai": "ตัวอย่าง: เปรียบเทียบหลักฐานกับเป้าหมายก่อนตัดสินใจ และสามารถรอข้อมูลที่ขาดได้",
        },
        "simulation": {
            "english": "Guided example: identify the company fact, the market condition, and the possible downside before choosing Buy or Stay in Cash.",
            "thai": "ตัวอย่างนำทาง: แยกข้อเท็จจริงของบริษัท ภาวะตลาด และผลเสียที่อาจเกิด ก่อนเลือกซื้อหรือพักเงินสด",
        },
        "portfolio": {
            "english": "Guided example: a $1,000 position falling 10% changes the account by about $100 before costs.",
            "thai": "ตัวอย่างนำทาง: สถานะ $1,000 ที่ลดลง 10% ทำให้บัญชีเปลี่ยนประมาณ $100 ก่อนต้นทุน",
        },
        "profile": {
            "english": "Focus on learning evidence and decision process before simulation outcomes.",
            "thai": "ดูหลักฐานการเรียนและกระบวนการตัดสินใจก่อนผลลัพธ์จำลอง",
        },
        "dashboard": {
            "english": "Use these signals to start a discussion, not to label or rank a learner.",
            "thai": "ใช้สัญญาณเหล่านี้เพื่อเริ่มการสนทนา ไม่ใช่ตีตราหรือจัดอันดับผู้เรียน",
        },
    }
    return examples.get(surface, examples["lesson"])[language]


def assessment_prompt_prefix(policy: PersonalizationPolicy, language: object) -> str:
    language = normalize_language(language)
    if policy.experienced:
        return (
            "Compare the evidence, uncertainty, and trade-offs. "
            if language == "english"
            else "เปรียบเทียบหลักฐาน ความไม่แน่นอน และข้อแลกเปลี่ยน: "
        )
    if policy.familiar:
        return (
            "Apply the concept to the situation. "
            if language == "english"
            else "ประยุกต์แนวคิดกับสถานการณ์: "
        )
    return ""


def formula_explanation(formula: str, policy: PersonalizationPolicy, language: object) -> str:
    language = normalize_language(language)
    copy = {
        "win_rate": {
            "english": {
                "simple": "Win rate = positive simulated rounds ÷ all completed rounds. It describes past exercises, not decision quality or future success.",
                "standard": "Win rate divides positive simulated rounds by all completed rounds. Compare it with costs, risk, and process quality; a high win rate can still include one large loss.",
            },
            "thai": {
                "simple": "อัตราชนะ = รอบจำลองที่เป็นบวก ÷ รอบที่จบทั้งหมด เป็นข้อมูลแบบฝึกที่ผ่านมา ไม่ใช่คุณภาพการตัดสินใจหรือผลในอนาคต",
                "standard": "อัตราชนะหารรอบจำลองที่เป็นบวกด้วยรอบที่จบทั้งหมด ควรเทียบกับต้นทุน ความเสี่ยง และคุณภาพกระบวนการ เพราะอัตราชนะสูงอาจยังมีขาดทุนครั้งใหญ่ได้",
            },
        },
        "risk_adjusted_return": {
            "english": {
                "simple": "Risk-adjusted return compares return with how much the path moved around. Higher is not automatically better or safer.",
                "standard": "Risk-adjusted return compares excess return with volatility. Use it beside drawdown, concentration, and the time period—not as a forecast or recommendation.",
            },
            "thai": {
                "simple": "ผลตอบแทนปรับความเสี่ยงเปรียบเทียบผลตอบแทนกับความแกว่งของเส้นทาง ค่าสูงไม่ได้แปลว่าดีกว่าหรือปลอดภัยกว่าเสมอ",
                "standard": "ผลตอบแทนปรับความเสี่ยงเปรียบเทียบผลตอบแทนส่วนเกินกับความผันผวน ต้องดูร่วมกับ drawdown การกระจุกตัว และช่วงเวลา ไม่ใช่ใช้พยากรณ์หรือแนะนำ",
            },
        },
        "learning_score": {
            "english": {
                "simple": "The learning score uses only this server’s lessons, reflections, risk-plan days, and participation days. Profit and balances are excluded, and spam adds little after soft caps.",
                "standard": "The learning score weights server-local lesson completions (40%), reflection quality with one credit per day (25%), distinct risk-plan days with diminishing returns (20%), and participation days (15%). Simulated profit, balances, holdings, and cross-server history never count.",
            },
            "thai": {
                "simple": "คะแนนการเรียนใช้เฉพาะบทเรียน การทบทวน วันที่มีแผนความเสี่ยง และวันที่เข้าร่วมในเซิร์ฟเวอร์นี้ โดยไม่ใช้กำไรหรือยอดเงิน และการสแปมได้แต้มน้อยหลังถึงเพดาน",
                "standard": "คะแนนการเรียนถ่วงน้ำหนักบทเรียนในเซิร์ฟเวอร์นี้ 40% คุณภาพการทบทวนวันละไม่เกินหนึ่งครั้ง 25% วันที่มีแผนความเสี่ยงแบบลดทอน 20% และวันที่เข้าร่วม 15% โดยไม่ใช้กำไรจำลอง ยอดเงิน รายการถือครอง หรือประวัติข้ามเซิร์ฟเวอร์",
            },
        },
    }
    mode = "simple" if policy.simple_reading or policy.beginner else "standard"
    return copy[formula][language][mode]
