# Invest_Logic.py
from dataclasses import dataclass
import random
from typing import Dict, Tuple
from openai import OpenAI

from .Market_Realism import (
    MARKET_CONDITIONS,
    TRADING_DAYS_PER_YEAR,
    path_risk_metrics,
    scenario_condition,
    stable_seed,
)
from .Personalization import personalization_policy
from .Simulation_Learning import ai_unavailable_fallback
from .Simulation_Process import defensible_actions_for_tone


@dataclass
class Scenario:
    name: str
    sector: str
    difficulty: int       # 1..5
    stars: str            # "★☆☆☆☆"
    tone: str             # bullish/bearish/mixed
    summary: str
    # Deprecated single key kept empty for older call sites; never used for grading.
    correct_action: str = ""
    lesson: str | None = None # Curriculum lesson tag
    business: str | None = None
    market_condition: str | None = None
    scenario_seed: int | None = None
    generation_status: str = "generated"
    defensible_actions: tuple[str, ...] = ("Buy", "Hold")

    def __post_init__(self) -> None:
        actions = tuple(
            str(action).strip().title()
            for action in (self.defensible_actions or ())
            if str(action).strip()
        )
        if not actions:
            actions = defensible_actions_for_tone(self.tone)
        object.__setattr__(self, "defensible_actions", actions)
        # Legacy constructors may still pass correct_action; never use it for grading.
        object.__setattr__(self, "correct_action", "")


def _stars(n: int) -> str:
    n = max(1, min(5, int(n)))
    return "★" * n + "☆" * (5 - n)


def _language(value: str) -> str:
    return "thai" if str(value).strip().lower() == "thai" else "english"


def _pick_difficulty(
    bankroll: int,
    rounds: int = 0,
    rng: random.Random | None = None,
) -> int:
    """
    Bias toward easier scenarios but still allow hard ones even for new players.
    If rounds < 5, lock to difficulty 1 or 2 for curriculum.
    """
    chooser = rng or random
    if rng is not None:
        return chooser.choices(
            [1, 2, 3, 4, 5],
            weights=[0.30, 0.30, 0.20, 0.13, 0.07],
            k=1,
        )[0]
    if rounds < 5:
        return chooser.choice([1, 2])
        
    base = 1 if bankroll < 5_000 else 2 if bankroll < 20_000 else 3
    weights = {
        1: [0.45, 0.30, 0.15, 0.07, 0.03],
        2: [0.25, 0.35, 0.20, 0.12, 0.08],
        3: [0.15, 0.25, 0.30, 0.20, 0.10],
    }[base]
    return chooser.choices([1, 2, 3, 4, 5], weights=weights, k=1)[0]


def compute_trade_size(max_cap: int, bankroll: int, difficulty: int) -> int:
    """
    Cap the trade size based on bankroll and difficulty.
    Exposure never exceeds available simulated cash and is unavailable when
    the account has no positive cash.
    """
    difficulty = max(1, min(5, difficulty))
    scale = {1: 0.15, 2: 0.20, 3: 0.25, 4: 0.30, 5: 0.35}[difficulty]
    available_cash = max(0, int(bankroll))
    if available_cash == 0:
        return 0
    return min(
        available_cash,
        max(1, int(available_cash * scale)),
        max(0, int(max_cap)),
    )


def generate_scenario(
    ai: OpenAI,
    company: str,
    sector: str,
    bankroll: int,
    rounds: int = 0,
    *,
    model_id: str,
    business: str | None = None,
    language: str = "english",
    scenario_seed: int | str | None = None,
    experience_level: str = "beginner",
) -> Scenario:
    """
    Generate scenario with tone and summary via Typhoon.
    Multiple defensible actions are derived from tone; there is no single graded action.
    """
    normalized_seed = stable_seed(scenario_seed)
    seeded_rng = random.Random(normalized_seed) if normalized_seed is not None else None
    policy = personalization_policy(experience_level, "standard")
    difficulty = policy.scenario_difficulty(
        _pick_difficulty(bankroll, rounds, seeded_rng)
    )
    language = _language(language)

    lesson = None
    if rounds < 5 or normalized_seed is not None:
        curriculum = (
            [
                "ราคาหุ้นมักขยับตามกระแสข่าว (Price moves on news)",
                "ซื้อเมื่อราคาต่ำกว่ามูลค่า (Buy low idea)",
                "ความเสี่ยงผลตอบแทน (Risk vs. reward)",
                "การกระจายความเสี่ยง (Why diversify)",
                "ความอดทนชนะความตื่นตระหนก (Why patience beats panic)",
            ]
            if language == "thai"
            else [
                "Prices often react to news",
                "The buy-low concept",
                "Risk versus reward",
                "Why diversification matters",
                "Why patience can beat panic",
            ]
        )
        lesson_index = (
            normalized_seed % len(curriculum)
            if normalized_seed is not None
            else rounds
        )
        lesson = curriculum[lesson_index]

    if normalized_seed is not None:
        tone = seeded_rng.choices(
            ["bullish", "bearish", "mixed"],
            weights=[0.35, 0.35, 0.30],
            k=1,
        )[0]
        condition_key = scenario_condition(normalized_seed, tone)
        condition_label = MARKET_CONDITIONS[condition_key][
            "thai" if language == "thai" else "english"
        ]
        revenue_change = seeded_rng.randint(3, 18)
        margin_change = seeded_rng.randint(1, 6)
        if tone == "bearish":
            revenue_change *= -1
            margin_change *= -1
        elif tone == "mixed":
            margin_change *= -1
        if language == "thai":
            summary = (
                f"แบบฝึกเมล็ด {normalized_seed}: {company} รายงานการเปลี่ยนแปลงรายได้ "
                f"{revenue_change:+d}% และอัตรากำไร {margin_change:+d} จุดเปอร์เซ็นต์ "
                f"จากเหตุการณ์เฉพาะของบริษัท ขณะที่ตลาดโดยรวมอยู่ในภาวะ {condition_label} "
                "เหตุการณ์บริษัทและภาวะตลาดอาจส่งผลคนละทิศทาง และบริษัทในกลุ่มเดียวกัน"
                "อาจเคลื่อนไหวคล้ายกันแต่ไม่เท่ากัน"
            )
        else:
            summary = (
                f"Class exercise seed {normalized_seed}: {company} reports a "
                f"{revenue_change:+d}% revenue change and a {margin_change:+d}-point "
                f"margin change from a company-specific event while the broad market is in "
                f"a {condition_label} condition. Company and market effects can point in "
                "different directions, and related sectors can move together without moving identically."
            )
        actions = defensible_actions_for_tone(tone)
        return Scenario(
            name=company,
            sector=sector,
            difficulty=difficulty,
            stars=_stars(difficulty),
            tone=tone,
            summary=summary,
            lesson=lesson,
            business=business,
            market_condition=condition_key,
            scenario_seed=normalized_seed,
            generation_status="deterministic",
            defensible_actions=actions,
        )

    if language == "thai":
        sys = "คุณสร้างสถานการณ์ลงทุนเพื่อฝึกตัดสินใจและหลีกเลี่ยงคำแนะนำเฉพาะบุคคล"
        depth_rule = (
            "เขียน 2-3 บรรทัด ใช้สัญญาณค่อนข้างชัด อธิบายศัพท์จำเป็น และใช้ภาษาที่มือใหม่อ่านง่าย "
            if policy.beginner
            else "เขียน 4-6 บรรทัด ใช้คำศัพท์มาตรฐานและมีข้อแลกเปลี่ยนอย่างน้อยหนึ่งข้อ "
            if policy.familiar
            else "เขียน 5-7 บรรทัด ให้หลักฐานบางส่วนขัดกันและไม่ฟันธงปฏิกิริยาตลาด "
        )
        user = (
            "สร้างสถานการณ์หุ้นจำลองเป็นภาษาไทย\n"
            f"บริษัท: {company}; กลุ่ม: {sector}; ธุรกิจ: {business or 'ไม่ระบุ'}; "
            f"ความยาก: {difficulty}/5\n"
            f"{depth_rule}"
            "ใช้เหตุการณ์เฉพาะเจาะจงและตัวเลขสมจริง พร้อมบริบทของคู่แข่ง เศรษฐกิจ "
            "หรือนโยบายรัฐ ห้ามบอกตรงๆ ว่าควร Buy หรือพักเงินสด\n"
        )
        if lesson:
            user += f"ผูกเรื่องราวกับบทเรียนนี้: '{lesson}'\n"
        user += "ตอบ JSON: {'tone':'bullish'|'bearish'|'mixed', 'summary':'...(สถานการณ์ละเอียด)...'}"
    else:
        sys = (
            "Create educational investment simulations for decision practice. "
            "Avoid personalized financial advice and write in English."
        )
        depth_rule = (
            "Write two or three concise beginner-friendly lines with fairly clear signals and define necessary terms. "
            if policy.beginner
            else "Write four to six lines with normal terminology and at least one trade-off. "
            if policy.familiar
            else "Write five to seven lines with conflicting evidence and no declared market reaction. "
        )
        user = (
            "Create a simulated stock scenario in English.\n"
            f"Company: {company}; sector: {sector}; main business: "
            f"{business or 'not specified'}; difficulty: {difficulty}/5.\n"
            f"{depth_rule}"
            "Use a specific event and realistic figures with relevant competitor, economic, "
            "or policy context. Do not reveal whether to Buy or stay in cash.\n"
        )
        if lesson:
            user += f"Connect the story to this lesson: '{lesson}'.\n"
        user += "Return JSON: {'tone':'bullish'|'bearish'|'mixed', 'summary':'...(detailed scenario)...'}"
    

    generation_status = "generated"
    fallback = ai_unavailable_fallback(company, sector, business, language)
    try:
        resp = ai.chat.completions.create(
            model=model_id,
            messages=[{"role": "system", "content": sys}, {"role": "user", "content": user}],
            temperature=0.4,
            max_tokens=220,
        )
        txt = resp.choices[0].message.content.strip()
    except Exception:
        generation_status = "service_unavailable"
        return Scenario(
            name=company,
            sector=sector,
            difficulty=difficulty,
            stars=_stars(difficulty),
            tone=fallback["tone"],
            summary=fallback["summary"],
            lesson=lesson,
            business=business,
            market_condition=None,
            scenario_seed=None,
            generation_status=generation_status,
            defensible_actions=tuple(fallback.get("defensible_actions") or ("Buy", "Hold")),
        )

    tone, summary = fallback["tone"], fallback["summary"]
    try:
        import json
        j = json.loads(txt.replace("'", '"'))
        tone = (j.get("tone") or fallback["tone"]).lower()
        summary = j.get("summary", fallback["summary"])
    except Exception:
        pass

    return Scenario(
        name=company,
        sector=sector,
        difficulty=difficulty,
        stars=_stars(difficulty),
        tone=tone,
        summary=summary,
        lesson=lesson,
        business=business,
        market_condition=None,
        scenario_seed=None,
        generation_status=generation_status,
        defensible_actions=defensible_actions_for_tone(tone),
    )


def generate_news(
    ai: OpenAI,
    scenario: Scenario,
    *,
    model_id: str,
    language: str = "english",
) -> Dict:
    """
    News focuses on 'company decisions' and clarity depends on difficulty:

    - difficulty 1–2 (easy):
        Every blurb clearly states if investors/public see it as positive or negative.
    - difficulty 3 (medium):
        Mix of clearly positive/negative and 'mixed/divided' reactions.
    - difficulty 4–5 (hard):
        Several items are just factual; reaction is ambiguous or conflicting.
    """
    language = _language(language)
    if scenario.scenario_seed is not None:
        rng = random.Random(int(scenario.scenario_seed) ^ 0xC1A55)
        condition_key = scenario.market_condition or scenario_condition(
            int(scenario.scenario_seed),
            scenario.tone,
        )
        condition_label = MARKET_CONDITIONS[condition_key][
            "thai" if language == "thai" else "english"
        ]
        figures = [rng.randint(4, 24) for _ in range(6)]
        if language == "thai":
            items = [
                {
                    "headline": f"{scenario.name} อัปเดตยอดขาย",
                    "blurb": f"ยอดขายเปลี่ยน {figures[0]}% จากปัจจัยเฉพาะบริษัท ไม่ใช่เหตุการณ์ทั้งตลาด",
                },
                {
                    "headline": f"กลุ่ม {scenario.sector} เผชิญต้นทุนร่วม",
                    "blurb": f"ต้นทุนกลุ่มเปลี่ยน {figures[1]}% จึงอาจทำให้บริษัทที่เกี่ยวข้องเคลื่อนไหวคล้ายกัน",
                },
                {
                    "headline": f"ตลาดจำลองอยู่ในภาวะ {condition_label}",
                    "blurb": "นี่เป็นเหตุการณ์ระดับตลาดที่กระทบหลายกลุ่ม แต่ความไวของแต่ละบริษัทต่างกัน",
                },
                {
                    "headline": f"{scenario.name} ปรับแผนผลิตภัณฑ์",
                    "blurb": f"บริษัทเปลี่ยนงบโครงการ {figures[2]}% ซึ่งอาจสวนทางกับตลาดโดยรวม",
                },
                {
                    "headline": "นักลงทุนเปรียบเทียบปัจจัยบริษัทกับปัจจัยตลาด",
                    "blurb": "ราคาอาจขึ้นจากข่าวบริษัทแม้ตลาดอ่อนตัว หรือกลับกัน",
                },
                {
                    "headline": "แบบฝึกใช้ผลลัพธ์ที่ทำซ้ำได้",
                    "blurb": f"เมล็ดสถานการณ์ {scenario.scenario_seed} ให้บริษัท ข่าวหลัก และเส้นทางตลาดเดียวกัน",
                },
            ]
        else:
            items = [
                {
                    "headline": f"{scenario.name} updates sales",
                    "blurb": f"Sales change {figures[0]}% for a company-specific reason rather than a market-wide event.",
                },
                {
                    "headline": f"The {scenario.sector} sector faces a shared cost change",
                    "blurb": f"A {figures[1]}% sector cost move can make related companies move together without identical results.",
                },
                {
                    "headline": f"The simulated market is in a {condition_label} condition",
                    "blurb": "This market-wide event affects many sectors, but each company has different sensitivity.",
                },
                {
                    "headline": f"{scenario.name} changes its product plan",
                    "blurb": f"A {figures[2]}% project-budget change can move against the broad market direction.",
                },
                {
                    "headline": "Learners compare company and market effects",
                    "blurb": "Company news can lift a price during a weak market, or weigh on it during growth.",
                },
                {
                    "headline": "Class exercise uses a reproducible result",
                    "blurb": f"Scenario seed {scenario.scenario_seed} reproduces the company, core news, and market path.",
                },
            ]
        return {
            "items": items,
            "brief": {
                "bias": scenario.tone,
                "pros": [items[0]["blurb"]],
                "cons": [items[3]["blurb"]],
                "signals": [items[1]["blurb"], items[2]["blurb"]],
            },
            "generation_status": "deterministic",
        }
    d = scenario.difficulty
    if d <= 2:
        reaction_rule = (
            "ระดับความยากต่ำ (ง่าย): ให้ทุกข่าวระบุชัดใน blurb ว่าข่าวนี้ "
            "เป็นบวกหรือเป็นลบต่อมุมมองนักลงทุน เช่น "
            "'โดยภาพรวมตลาดตอบรับเชิงบวก' หรือ 'นักลงทุนส่วนใหญ่กังวลและมองเชิงลบ'"
        )
    elif d == 3:
        reaction_rule = (
            "ระดับความยากกลาง: ให้บางข่าวระบุชัดว่าเป็นบวกหรือลบ, "
            "บางข่าวให้บอกว่า 'มุมมองนักลงทุนยังแบ่งฝ่าย/ผสม' อย่างชัดเจน"
        )
    else:
        reaction_rule = (
            "ระดับความยากสูง: หลายข่าวเล่าเป็นข้อเท็จจริงเฉยๆ โดยไม่ฟันธงชัดว่าเป็นบวกหรือลบ, "
            "บางข่าวอาจมีมุมมองขัดแย้งกัน ให้ผู้เล่นต้องตีความเอง"
        )

    sys = "คุณช่วยสร้างพาดหัวข่าวสั้นเกี่ยวกับการตัดสินใจของบริษัทในตลาดหุ้น เพื่อให้ผู้เล่นฝึกอ่านข่าว"
    user = (
        f"บริษัท {scenario.name} ({scenario.sector}) ทำธุรกิจ: "
        f"{scenario.business or 'ไม่ระบุ'} โทนตลาดภาพรวม: {scenario.tone}.\n"
        "สร้างข่าวภาษาไทย 6-8 ชิ้น โดยแต่ละข่าวต้องมี:\n"
        "- headline: อธิบาย 'การตัดสินใจของบริษัท' ให้เห็นชัด "
        "เช่น เปิดตัวผลิตภัณฑ์ใหม่, ปรับลดต้นทุน, ซื้อกิจการ, ปรับโครงสร้าง, ขยายตลาด ฯลฯ\n"
        "- blurb: สรุปสั้น 1 ประโยคว่าเกิดอะไรขึ้น และมุมมองของตลาด/นักลงทุนเป็นอย่างไร "
        "(ถ้าตามกติกาความยากต้องพูดถึง)\n"
        f"- {reaction_rule}\n\n"
        "อย่าใช้ศัพท์เทคนิคเยอะเกินไป ให้คนเริ่มต้นอ่านรู้เรื่อง\n"
        "ตอบ JSON: {\n"
        "  'items': [\n"
        "    {'headline': '...', 'blurb': '...'}, ...\n"
        "  ],\n"
        "  'brief': {\n"
        "    'bias': 'bullish' | 'bearish' | 'mixed',\n"
        "    'pros': ['มุมบวกสำคัญ 1-3 ข้อ'],\n"
        "    'cons': ['มุมเสี่ยง 1-3 ข้อ'],\n"
        "    'signals': ['ตัวชี้วัดหรือสิ่งที่ควรจับตา 1-3 ข้อ']\n"
        "  }\n"
        "}"
    )

    if language == "english":
        reaction_rule = (
            "Clearly label every market reaction positive or negative."
            if d <= 2
            else (
                "Mix clear positive or negative reactions with explicitly mixed reactions."
                if d == 3
                else "Leave several reactions factual, ambiguous, or conflicting for interpretation."
            )
        )
        sys = (
            "Create simulated company news in English so beginners can practice "
            "interpreting market information."
        )
        user = (
            f"Company: {scenario.name} ({scenario.sector}); business: "
            f"{scenario.business or 'not specified'}; overall tone: {scenario.tone}.\n"
            "Create 6-8 items. Each needs a headline describing a company decision and a "
            f"one-sentence blurb. Difficulty rule: {reaction_rule}\n"
            "Avoid unnecessary jargon. Return JSON with items and a brief containing bias, "
            "pros, cons, and signals."
        )

    generation_status = "generated"
    try:
        r = ai.chat.completions.create(
            model=model_id,
            messages=[{"role": "system", "content": sys}, {"role": "user", "content": user}],
            temperature=0.6,
            max_tokens=420,
        )
        txt = r.choices[0].message.content
        import json
        j = json.loads(txt.replace("'", '"'))
        items = j.get("items", [])
        brief = j.get("brief", {})
    except Exception:
        generation_status = "service_unavailable"
        items = (
            [{
                "headline": "บริษัทประกาศกลยุทธ์ใหม่",
                "blurb": "บริษัทเปลี่ยนทิศทางธุรกิจครั้งใหญ่ ทำให้นักลงทุนต้องจับตาปฏิกิริยาตลาดอย่างใกล้ชิด",
            }]
            if language == "thai"
            else [{
                "headline": "Company announces a new strategy",
                "blurb": "A major change in direction leaves investors watching the market reaction.",
            }]
        )
        brief = {"bias": "mixed", "pros": [], "cons": [], "signals": []}

    normalized_items = []
    if isinstance(items, list):
        for item in items:
            if not isinstance(item, dict):
                continue
            headline = str(item.get("headline", "") or "").strip()[:180]
            blurb = str(item.get("blurb", "") or "").strip()[:500]
            if headline:
                normalized_items.append(
                    {"headline": headline, "blurb": blurb}
                )

    if not normalized_items:
        generation_status = "service_unavailable"
        normalized_items = (
            [{
                "headline": "บริษัทประกาศกลยุทธ์ใหม่",
                "blurb": "บริษัทเปลี่ยนทิศทางธุรกิจ ทำให้ผู้เรียนต้องแยกหลักฐานบริษัทออกจากภาวะตลาด",
            }]
            if language == "thai"
            else [{
                "headline": "Company announces a new strategy",
                "blurb": "A change in business direction asks learners to separate company evidence from market conditions.",
            }]
        )

    if not isinstance(brief, dict):
        brief = {}
    normalized_bias = str(brief.get("bias", "mixed") or "mixed").lower()
    if normalized_bias not in {"bullish", "bearish", "mixed"}:
        normalized_bias = "mixed"

    def normalized_brief_list(key: str) -> list[str]:
        values = brief.get(key, [])
        if not isinstance(values, list):
            return []
        return [
            str(value).strip()[:500]
            for value in values[:5]
            if str(value).strip()
        ]

    return {
        "items": normalized_items[:8],
        "brief": {
            "bias": normalized_bias,
            "pros": normalized_brief_list("pros"),
            "cons": normalized_brief_list("cons"),
            "signals": normalized_brief_list("signals"),
        },
        "generation_status": generation_status,
    }


def simulate_outcome(
    choice: str,
    scenario: Scenario,
    money: int,
    *,
    requested_amount: int,
    simulation_seed: int | None = None,
) -> Tuple[int, int, int, Dict]:
    """
    Simulate five market days with a regime, event shocks, daily noise,
    and trading costs.

    Scenario tone creates a bias rather than a guaranteed direction. This means
    good news can still be sold, bad news can already be priced in, and mixed
    situations can break either way. A fixed seed can be supplied for tests or
    repeatable educational replays.

    Buy takes temporary long exposure. Hold means staying in simulated cash, so
    it has no market P&L or transaction cost. Short selling is deliberately not
    part of the beginner scenario; ordinary portfolio sales are handled only
    when the learner already owns the asset.
    """
    base = int(requested_amount)
    if base <= 0:
        raise ValueError("requested_amount must be positive")
    if choice.strip().lower() == "buy" and base > max(0, int(money)):
        raise ValueError("requested_amount cannot exceed available simulated cash")
    difficulty = max(1, min(5, int(scenario.difficulty)))

    if simulation_seed is None:
        simulation_seed = scenario.scenario_seed
    if simulation_seed is None:
        simulation_seed = random.SystemRandom().randrange(0, 2**32)
    simulation_seed = stable_seed(simulation_seed)
    rng = random.Random(simulation_seed)

    base_daily_volatility = {
        1: 0.007,
        2: 0.010,
        3: 0.014,
        4: 0.019,
        5: 0.025,
    }[difficulty]
    condition_key = (
        scenario.market_condition
        if scenario.market_condition in MARKET_CONDITIONS
        else scenario_condition(simulation_seed, scenario.tone)
    )
    condition = MARKET_CONDITIONS[condition_key]
    daily_volatility = max(
        base_daily_volatility,
        float(condition["daily_volatility"]),
    )
    daily_move_cap = {
        1: 0.040,
        2: 0.055,
        3: 0.070,
        4: 0.090,
        5: 0.120,
    }[difficulty]

    tone_key = scenario.tone.lower()
    regime = condition_key
    regime_drift = float(condition["daily_drift"])
    regime_labels = {
        key: value["thai"]
        for key, value in MARKET_CONDITIONS.items()
    }

    # Easier scenarios react more clearly to their stated tone. Hard scenarios
    # are intentionally more ambiguous.
    aligned_probability = {
        1: 0.82,
        2: 0.76,
        3: 0.70,
        4: 0.64,
        5: 0.58,
    }[difficulty]
    aligned = rng.random() < aligned_probability
    company_magnitude = rng.uniform(
        daily_volatility * 0.7,
        daily_volatility * 1.8,
    )

    if "bull" in tone_key:
        company_shock = company_magnitude if aligned else -company_magnitude
        company_event = (
            "ข่าวบวกได้รับการตอบรับจากตลาด"
            if aligned
            else "ข่าวดีถูกขายทำกำไรหลังราคาสะท้อนไปล่วงหน้า"
        )
        company_event_english = (
            "The market responds positively to favorable company news"
            if aligned
            else "Investors take profits because the favorable news was already reflected in the price"
        )
    elif "bear" in tone_key:
        company_shock = -company_magnitude if aligned else company_magnitude
        company_event = (
            "ข่าวลบกดดันความเชื่อมั่น"
            if aligned
            else "ตลาดมองว่าข่าวลบสะท้อนในราคาไปแล้ว"
        )
        company_event_english = (
            "Negative company news weakens confidence"
            if aligned
            else "The market judges that the negative news was already reflected in the price"
        )
    else:
        company_shock = rng.choice([-1, 1]) * company_magnitude * 0.65
        company_event = (
            "ข้อมูลผสมถูกตีความเชิงบวก"
            if company_shock >= 0
            else "ข้อมูลผสมเพิ่มความกังวล"
        )
        company_event_english = (
            "Mixed information is interpreted positively"
            if company_shock >= 0
            else "Mixed information increases concern"
        )

    sector_shock = rng.uniform(
        -daily_volatility * 0.75,
        daily_volatility * 0.75,
    )
    macro_shock = regime_drift * 2.0 + rng.uniform(
        -daily_volatility * 0.65,
        daily_volatility * 0.65,
    )
    sector_event = (
        f"ปัจจัยร่วมของกลุ่ม {scenario.sector} ช่วยหนุนบริษัทที่เกี่ยวข้อง"
        if sector_shock >= 0
        else f"ปัจจัยร่วมของกลุ่ม {scenario.sector} กดดันบริษัทที่เกี่ยวข้อง"
    )
    sector_event_english = (
        f"A shared {scenario.sector} sector factor supports related companies"
        if sector_shock >= 0
        else f"A shared {scenario.sector} sector factor weighs on related companies"
    )
    macro_event = f"เหตุการณ์ระดับตลาด: {condition['thai']}"
    macro_event_english = f"Market-wide event: {condition['english']}"
    event_shocks = {1: company_shock, 2: sector_shock, 3: macro_shock}
    events = [
        {
            "day": 1,
            "scope": "company",
            "label": company_event,
            "label_english": company_event_english,
            "impact": company_shock,
        },
        {
            "day": 2,
            "scope": "sector",
            "label": sector_event,
            "label_english": sector_event_english,
            "impact": sector_shock,
        },
        {
            "day": 3,
            "scope": "market",
            "label": macro_event,
            "label_english": macro_event_english,
            "impact": macro_shock,
        },
    ]

    daily_returns = []
    benchmark_daily_returns = []
    cumulative_factor = 1.0
    benchmark_factor = 1.0
    cumulative_returns = []
    for day in range(1, 6):
        shared_market_noise = rng.gauss(0.0, daily_volatility * 0.70)
        benchmark_day_return = regime_drift + shared_market_noise
        company_noise = rng.gauss(0.0, daily_volatility * 0.55)
        day_return = (
            0.78 * benchmark_day_return
            + company_noise
            + event_shocks.get(day, 0.0)
        )
        day_return = max(-daily_move_cap, min(daily_move_cap, day_return))
        benchmark_day_return = max(
            -daily_move_cap,
            min(daily_move_cap, benchmark_day_return),
        )
        daily_returns.append(day_return)
        benchmark_daily_returns.append(benchmark_day_return)
        cumulative_factor *= 1.0 + day_return
        benchmark_factor *= 1.0 + benchmark_day_return
        cumulative_returns.append(cumulative_factor - 1.0)

    market_return = cumulative_factor - 1.0
    benchmark_return = benchmark_factor - 1.0
    choice_upper = choice.upper()
    if choice_upper not in {"BUY", "HOLD"}:
        raise ValueError(
            "Beginner scenarios support Buy or Stay in Cash only; short selling is unavailable."
        )
    if choice_upper == "BUY":
        position_side = "Long"
        gross_pnl = base * market_return
    else:
        position_side = "Cash"
        gross_pnl = 0.0

    if position_side == "Cash":
        commission = 0.0
        spread_cost = 0.0
        slippage = 0.0
        borrow_fee = 0.0
    else:
        commission = base * 0.0005
        spread_rate = 0.0006 + (difficulty - 1) * 0.0002
        spread_cost = base * spread_rate
        slippage_rate = rng.uniform(
            0.0002,
            0.0004 + difficulty * 0.00012,
        )
        slippage = base * slippage_rate
        borrow_fee = 0.0

    total_cost = commission + spread_cost + slippage + borrow_fee
    pnl = int(round(gross_pnl - total_cost))
    new_money = money + pnl
    risk_metrics = path_risk_metrics(
        daily_returns,
        [float(condition["cash_rate"]) / TRADING_DAYS_PER_YEAR] * 5,
    )

    return new_money, pnl, base, {
        "pct": pnl / base,
        "market_move": market_return,
        "market_return": market_return,
        "daily_returns": daily_returns,
        "benchmark_daily_returns": benchmark_daily_returns,
        "cumulative_returns": cumulative_returns,
        "benchmark_return": benchmark_return,
        "benchmark_relative_return": market_return - benchmark_return,
        "regime": regime,
        "regime_label": regime_labels[regime],
        "regime_label_english": condition["english"],
        "condition_explanation": condition["explanation"],
        "daily_volatility": daily_volatility,
        "volatility_label": (
            "ต่ำ" if difficulty <= 2 else "ปานกลาง" if difficulty == 3 else "สูง"
        ),
        "events": events,
        "position_side": position_side,
        "gross_pnl": gross_pnl,
        "costs": {
            "commission": commission,
            "spread": spread_cost,
            "slippage": slippage,
            "borrow_fee": borrow_fee,
            "total": total_cost,
        },
        "simulation_days": 5,
        "simulation_seed": simulation_seed,
        **risk_metrics,
    }


def generate_tip_and_reason(
    ai: OpenAI,
    scenario: Scenario,
    action: str,
    pnl: int,
    size: int,
    trend: str,
    *,
    model_id: str,
    market_context: str | None = None,
    language: str = "english",
) -> str:
    language = _language(language)
    if language == "thai":
        sys = (
            "คุณอธิบายผลตลาดจำลองและให้บทเรียนแบบสั้น ชัด ไม่สั่งให้ผู้ใช้ลงทุนจริง "
            "ยึดผลจำลองที่ให้มาเป็นหลัก และอธิบายว่าข่าวสร้างความเอนเอียงแต่ไม่รับประกันทิศทาง"
        )
        lesson_instruction = (
            f" เชื่อมโยงกับบทเรียนนี้อย่างชัดเจน: '{scenario.lesson}'"
            if scenario.lesson else ""
        )
        user = (
            f"บริษัท: {scenario.name} ({scenario.sector}) | โทน: {scenario.tone} | แนวโน้ม: {trend}\n"
            f"ผู้เล่นเลือก: {action} | P&L: {pnl} จากขนาด {size}\n"
            f"ผลตลาดจำลอง: {market_context or 'ยังไม่มีผลเส้นทางตลาด'}\n"
            "อธิบายว่าทำไมราคาขึ้น ลง หรือแกว่ง แยกการเคลื่อนไหวตลาดจากผลของสถานะ "
            f"Buy/พักเงินสด แล้วให้ TIP 1-2 ข้อ{lesson_instruction}\nตอบเป็นไทย 3-5 บรรทัด"
        )
    else:
        sys = (
            "Explain simulated market results with a short, clear lesson in English. "
            "Do not direct real investing. Use the supplied simulation and explain that "
            "news creates a bias but never guarantees direction."
        )
        lesson_instruction = (
            f" Connect the explanation clearly to this lesson: '{scenario.lesson}'."
            if scenario.lesson else ""
        )
        user = (
            f"Company: {scenario.name} ({scenario.sector}) | tone: {scenario.tone} | trend: {trend}\n"
            f"Player action: {action} | P&L: {pnl} on position size {size}\n"
            f"Simulated market result: {market_context or 'no path details available'}\n"
            "Briefly explain why the price rose, fell, or moved sideways. Separate the market "
            "move from the Buy/stay-in-cash result and give one or two tips."
            f"{lesson_instruction} Answer in English in 3-5 lines."
        )
    try:
        r = ai.chat.completions.create(
            model=model_id,
            messages=[{"role": "system", "content": sys}, {"role": "user", "content": user}],
            temperature=0.5,
            max_tokens=350,
        )
        return r.choices[0].message.content.strip()
    except Exception:
        return (
            "ราคาขยับตามกระแสข่าวและสัญญาณเทคนิค TIP: รอการยืนยันด้วยปริมาณก่อนเพิ่มน้ำหนัก"
            if language == "thai"
            else (
                "Price moved with the news and market uncertainty. Tip: look for confirming "
                "evidence before increasing a simulated position."
            )
        )
