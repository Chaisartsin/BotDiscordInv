"""Curated beginner curriculum used by the Discord learning flow.

The lesson text is intentionally short enough for Discord embeds. Every lesson
has one objective, a compact explanation, a glossary, and a randomized question bank.
"""

from .Curriculum import (
    CURRICULUM_GROUPS,
    LESSONS as EXPANDED_LESSONS,
    curriculum_group_text,
    lesson_numbers_for_group,
    lesson_numbers_for_slugs,
    lesson_terms,
    lesson_text,
)
from .Localization import missing_content_marker, normalize_language

LEGACY_LESSONS = [
    {
        "title": "พื้นฐานการลงทุน",
        "short_title": "Investing Basics",
        "objective": "เข้าใจว่าหุ้น ผลตอบแทน และความเสี่ยงคืออะไร",
        "body": (
            "หุ้นคือส่วนเล็ก ๆ ของความเป็นเจ้าของบริษัท ราคาสามารถขึ้นหรือลงตาม"
            "ผลประกอบการ ข่าว เศรษฐกิจ และความคาดหวังของตลาด\n\n"
            "กำไรที่สูงขึ้นมักมาพร้อมความไม่แน่นอนที่สูงขึ้น ไม่มีผลตอบแทนใดรับประกัน "
            "และเงินในบอตนี้เป็นเงินจำลองทั้งหมด"
        ),
        "why_it_matters": (
            "ถ้าเข้าใจว่าผลตอบแทนกับความเสี่ยงมาคู่กัน คุณจะไม่ตัดสินใจจากคำว่า "
            "“กำไรสูง” เพียงอย่างเดียว"
        ),
        "terms": {
            "หุ้น (Stock)": "ส่วนความเป็นเจ้าของในบริษัท",
            "ผลตอบแทน (Return)": "กำไรหรือขาดทุนจากการลงทุน",
            "ความเสี่ยง (Risk)": "โอกาสที่ผลลัพธ์จริงจะแตกต่างจากที่คาด",
        },
        "question": "ข้อใดอธิบายการลงทุนได้ถูกต้องที่สุด?",
        "options": [
            "ผลตอบแทนสูงรับประกันว่าจะไม่ขาดทุน",
            "ผลตอบแทนและความเสี่ยงต้องพิจารณาควบคู่กัน",
            "ราคาหุ้นขึ้นอยู่กับกราฟเท่านั้น",
        ],
        "correct": 1,
        "explanation": (
            "ถูกต้อง—การลงทุนไม่มีผลตอบแทนที่รับประกัน และควรประเมินทั้งโอกาสกับ"
            "ความเสี่ยงก่อนตัดสินใจ"
        ),
    },
    {
        "title": "อ่านข่าวบริษัท",
        "short_title": "Reading Company News",
        "objective": "แยกข้อเท็จจริง ผลกระทบ และความคิดเห็นออกจากกัน",
        "body": (
            "เวลาอ่านข่าว ให้ถาม 3 ข้อ: เกิดอะไรขึ้นจริง? กระทบรายได้ ต้นทุน หรือความเสี่ยง"
            "อย่างไร? ตลาดอาจรับรู้ข่าวนี้ไปแล้วหรือยัง?\n\n"
            "หัวข่าวที่ดูดีไม่ได้แปลว่าราคาต้องขึ้นเสมอ และข่าวลือควรมีน้ำหนักน้อยกว่า"
            "ประกาศจากบริษัทหรือแหล่งที่ตรวจสอบได้"
        ),
        "why_it_matters": (
            "การแยกข้อเท็จจริงจากความเห็นช่วยลดการซื้อขายตามกระแสหรือความกลัว"
        ),
        "terms": {
            "ปัจจัยพื้นฐาน (Fundamentals)": "ข้อมูลธุรกิจ เช่น รายได้ กำไร หนี้ และกระแสเงินสด",
            "ความเชื่อมั่น (Sentiment)": "มุมมองและอารมณ์โดยรวมของผู้ลงทุน",
            "ข่าวลือ (Rumor)": "ข้อมูลที่ยังไม่ได้รับการยืนยัน",
        },
        "question": "เมื่อเห็นข่าวว่าบริษัทจะได้สัญญาใหญ่ สิ่งแรกที่ควรทำคืออะไร?",
        "options": [
            "ซื้อทันทีเพราะราคาต้องขึ้น",
            "ตรวจแหล่งข่าวและดูว่าสัญญายืนยันแล้วหรือยัง",
            "ใช้เงินทั้งหมดเพื่อให้ได้กำไรมากที่สุด",
        ],
        "correct": 1,
        "explanation": (
            "ควรตรวจสอบแหล่งข่าวและสถานะของข้อมูลก่อน ข่าวลือกับประกาศยืนยันมี"
            "ความน่าเชื่อถือไม่เท่ากัน"
        ),
    },
    {
        "title": "อ่านกราฟแบบง่าย",
        "short_title": "Chart Basics",
        "objective": "มองแนวโน้มราคาและปริมาณโดยไม่ใช้อินดิเคเตอร์มากเกินไป",
        "body": (
            "กราฟช่วยให้เห็นพฤติกรรมราคาในอดีต แนวโน้มขาขึ้นมักมีจุดสูงและจุดต่ำ"
            "ที่ยกตัวขึ้น ส่วนแนวโน้มขาลงมักลดต่ำลง\n\n"
            "กราฟไม่ได้ทำนายอนาคตแน่นอน ควรใช้ร่วมกับข่าว ข้อมูลบริษัท และการควบคุมความเสี่ยง"
        ),
        "why_it_matters": (
            "กราฟช่วยจัดบริบทและจังหวะ แต่การเชื่อสัญญาณเดียวมากเกินไปอาจทำให้"
            "มองข้ามความเสี่ยงสำคัญ"
        ),
        "terms": {
            "แนวโน้ม (Trend)": "ทิศทางโดยรวมของราคา",
            "ปริมาณ (Volume)": "จำนวนหน่วยที่มีการซื้อขาย",
            "ความผันผวน (Volatility)": "ขนาดและความเร็วของการแกว่งของราคา",
        },
        "question": "กราฟราคามีประโยชน์อย่างไร?",
        "options": [
            "รับประกันราคาของวันพรุ่งนี้",
            "ช่วยเห็นแนวโน้มและพฤติกรรมราคาในอดีต",
            "ใช้แทนข้อมูลบริษัทได้ทั้งหมด",
        ],
        "correct": 1,
        "explanation": (
            "กราฟแสดงข้อมูลในอดีตและช่วยมองแนวโน้ม แต่ไม่รับประกันอนาคตและไม่ควร"
            "ใช้แทนข้อมูลด้านอื่นทั้งหมด"
        ),
    },
    {
        "title": "จัดการความเสี่ยง",
        "short_title": "Risk Management",
        "objective": "กำหนดขนาดสถานะและขาดทุนที่ยอมรับได้ก่อนซื้อขาย",
        "body": (
            "ก่อนซื้อขาย ให้ตัดสินใจก่อนว่าหากผิดทางคุณยอมเสียได้เท่าไร การใช้เงินเพียง"
            "บางส่วนช่วยให้ยังมีโอกาสเรียนรู้และแก้แผนในรอบถัดไป\n\n"
            "อย่าเพิ่มขนาดสถานะเพียงเพราะต้องการเอาเงินที่ขาดทุนคืนอย่างรวดเร็ว"
        ),
        "why_it_matters": (
            "การรักษาเงินทุนทำให้คุณอยู่ในเกมได้นานพอที่จะเรียนรู้จากหลายสถานการณ์"
        ),
        "terms": {
            "ขนาดสถานะ (Position Size)": "จำนวนเงินที่นำไปเสี่ยงในการซื้อขายหนึ่งครั้ง",
            "จุดหยุดขาดทุน (Stop Loss)": "ระดับที่กำหนดให้หยุดการขาดทุนตามแผน",
            "ขาดทุนสะสม (Drawdown)": "การลดลงของพอร์ตจากจุดสูงสุด",
        },
        "question": "เหตุใดจึงไม่ควรใช้เงินทั้งหมดกับหุ้นตัวเดียว?",
        "options": [
            "เพราะกำไรจะคำนวณยาก",
            "เพราะความผิดพลาดครั้งเดียวอาจกระทบพอร์ตอย่างรุนแรง",
            "เพราะบอตไม่อนุญาตให้ทำกำไร",
        ],
        "correct": 1,
        "explanation": (
            "การกระจุกเงินไว้จุดเดียวทำให้เหตุการณ์เดียวสร้างความเสียหายต่อพอร์ตได้มาก"
        ),
    },
    {
        "title": "สร้างพอร์ตและกระจายความเสี่ยง",
        "short_title": "Portfolio Building",
        "objective": "เข้าใจเหตุผลของการถือสินทรัพย์มากกว่าหนึ่งประเภท",
        "body": (
            "การกระจายความเสี่ยงคือการไม่พึ่งผลลัพธ์จากบริษัทหรืออุตสาหกรรมเดียว "
            "สินทรัพย์แต่ละชนิดตอบสนองต่อเศรษฐกิจต่างกัน\n\n"
            "การกระจายไม่ได้ป้องกันการขาดทุนทุกกรณี แต่ช่วยลดผลกระทบจากปัญหาเฉพาะจุด"
        ),
        "why_it_matters": (
            "พอร์ตที่สมดุลมักรับมือกับเหตุการณ์ไม่คาดคิดได้ดีกว่าการเดิมพันกับสินทรัพย์เดียว"
        ),
        "terms": {
            "พอร์ต (Portfolio)": "ชุดของสินทรัพย์ทั้งหมดที่ถืออยู่",
            "การกระจายความเสี่ยง (Diversification)": "การแบ่งเงินไปยังสินทรัพย์หลายแบบ",
            "การปรับสมดุล (Rebalancing)": "การปรับสัดส่วนพอร์ตกลับตามแผน",
        },
        "question": "ข้อใดเป็นตัวอย่างของการกระจายความเสี่ยง?",
        "options": [
            "ซื้อหุ้นบริษัทเดียวเพิ่มทุกครั้ง",
            "แบ่งเงินระหว่างหลายบริษัทและสินทรัพย์ที่ต่างกัน",
            "ซื้อสินทรัพย์ที่กำลังเป็นกระแสทั้งหมด",
        ],
        "correct": 1,
        "explanation": (
            "การแบ่งเงินระหว่างบริษัท ภาคธุรกิจ และสินทรัพย์ที่แตกต่างกันช่วยลด"
            "การพึ่งพาผลลัพธ์จากจุดเดียว"
        ),
    },
    {
        "title": "จิตวิทยาการซื้อขาย",
        "short_title": "Trading Psychology",
        "objective": "สังเกต FOMO ความกลัว และการพยายามเอาคืน",
        "body": (
            "อารมณ์ทำให้คนเปลี่ยนแผนได้ง่าย FOMO ทำให้รีบซื้อเพราะกลัวตกรถ ส่วน"
            "revenge trading คือการเพิ่มความเสี่ยงเพื่อเอาขาดทุนคืน\n\n"
            "แผนที่เขียนไว้ก่อนเกิดอารมณ์ช่วยให้ตัดสินใจสม่ำเสมอขึ้น"
        ),
        "why_it_matters": (
            "ทักษะควบคุมอารมณ์สำคัญพอ ๆ กับการอ่านข่าวหรือกราฟ"
        ),
        "terms": {
            "FOMO": "ความกลัวว่าจะพลาดโอกาสจนรีบตัดสินใจ",
            "Revenge Trading": "การเสี่ยงมากขึ้นเพื่อพยายามเอาขาดทุนคืน",
            "วินัย (Discipline)": "การทำตามกระบวนการและขีดจำกัดที่วางไว้",
        },
        "question": "หลังขาดทุน ผู้เล่นเพิ่มเงินลงทุนทันทีเพื่อเอาคืน พฤติกรรมนี้เรียกว่าอะไร?",
        "options": [
            "การกระจายความเสี่ยง",
            "Revenge trading",
            "การปรับสมดุลพอร์ต",
        ],
        "correct": 1,
        "explanation": (
            "นี่คือ revenge trading ซึ่งมักทำให้ความเสี่ยงสูงขึ้นเพราะตัดสินใจจากอารมณ์"
        ),
    },
    {
        "title": "เตรียมสู่กลยุทธ์ขั้นสูง",
        "short_title": "Advanced Readiness",
        "objective": "รวมข่าว กราฟ ความเสี่ยง และแผนออกจากสถานะเข้าด้วยกัน",
        "body": (
            "กลยุทธ์ที่ดีควรระบุเหตุผลเข้า ขนาดสถานะ เงื่อนไขที่ทำให้สมมติฐานผิด และ"
            "แผนออกก่อนส่งคำสั่ง\n\n"
            "เครื่องมือขั้นสูงไม่ได้ทำให้ผลลัพธ์แน่นอน สิ่งสำคัญคือกระบวนการที่ตรวจสอบและ"
            "ทำซ้ำได้"
        ),
        "why_it_matters": (
            "เมื่อทุกการตัดสินใจมีเหตุผลและขีดจำกัด คุณสามารถทบทวนได้ว่าอะไรควรปรับปรุง"
        ),
        "terms": {
            "แผนการซื้อขาย (Trade Plan)": "เงื่อนไขเข้า ออก และขนาดความเสี่ยงที่กำหนดล่วงหน้า",
            "สมมติฐาน (Thesis)": "เหตุผลหลักที่คาดว่าการลงทุนจะเป็นไปตามแผน",
            "Risk/Reward": "การเปรียบเทียบขาดทุนที่ยอมรับกับกำไรที่คาดหวัง",
        },
        "question": "แผนการซื้อขายควรถูกกำหนดเมื่อใด?",
        "options": [
            "ก่อนส่งคำสั่งและก่อนอารมณ์เข้ามากระทบ",
            "หลังขาดทุนแล้วเท่านั้น",
            "ไม่จำเป็นหากข่าวดูเป็นบวก",
        ],
        "correct": 0,
        "explanation": (
            "ควรวางเหตุผล ขนาดความเสี่ยง และแผนออกก่อนส่งคำสั่ง เพื่อให้ตรวจสอบ"
            "การตัดสินใจได้อย่างมีวินัย"
        ),
    },
]


# The seven original introductions remain above as migration reference. The
# active catalog is the complete, grouped curriculum in Curriculum.py.
LESSONS = EXPANDED_LESSONS


LEARNING_GOALS = {
    "investing_basics": {
        "english": "Understand investing basics",
        "thai": "เข้าใจพื้นฐานการลงทุน",
        "lessons": lesson_numbers_for_slugs(
            "saving_vs_investing",
            "emergency_funds",
            "financial_goals",
            "time_horizons",
            "compounding",
            "inflation",
            "risk_capacity_tolerance",
        ),
    },
    "first_portfolio": {
        "english": "Build my first portfolio",
        "thai": "สร้างพอร์ตแรกของฉัน",
        "lessons": lesson_numbers_for_slugs(
            "stocks",
            "bonds",
            "cash_equivalents",
            "index_funds",
            "etfs",
            "diversification",
            "asset_allocation",
            "building_first_portfolio",
            "rebalancing",
            "fees_costs",
        ),
    },
    "risk_management": {
        "english": "Learn risk management",
        "thai": "เรียนรู้การจัดการความเสี่ยง",
        "lessons": lesson_numbers_for_slugs(
            "risk_capacity_tolerance",
            "diversification",
            "asset_allocation",
            "concentration_risk",
            "market_risk",
            "liquidity_risk",
            "volatility_permanent_loss",
            "fomo",
            "panic_selling",
            "confirmation_bias",
            "recency_bias",
            "overconfidence",
            "scams_misinformation",
        ),
    },
    "funds_etfs": {
        "english": "Understand funds and ETFs",
        "thai": "เข้าใจกองทุนและ ETF",
        "lessons": lesson_numbers_for_slugs(
            "mutual_funds",
            "index_funds",
            "etfs",
            "diversification",
            "asset_allocation",
            "fees_costs",
        ),
    },
    "company_evaluation": {
        "english": "Learn to evaluate companies",
        "thai": "เรียนรู้การประเมินบริษัท",
        "lessons": lesson_numbers_for_group("company_evaluation"),
    },
}


def normalize_learning_goal(value) -> str:
    normalized = str(value or "").strip().lower()
    return normalized if normalized in LEARNING_GOALS else ""


def learning_goal_label(value, language: str = "english") -> str:
    goal = LEARNING_GOALS.get(normalize_learning_goal(value))
    if not goal:
        return ""
    language = normalize_language(language)
    label = str(goal.get(language, "") or "").strip()
    if label:
        return label
    return missing_content_marker(
        f"learning_goal.{normalize_learning_goal(value)}",
        language,
    )


def goal_related_lessons(value) -> tuple[int, ...]:
    goal = LEARNING_GOALS.get(normalize_learning_goal(value))
    return tuple(goal["lessons"]) if goal else ()


GLOSSARY = {
    term: definition
    for lesson in LESSONS
    for term, definition in lesson["terms"].items()
}

GLOSSARY_ENGLISH = {
    term: definition
    for lesson in LESSONS
    for term, definition in lesson["terms_en"].items()
}


TUTORIAL_PAGES = [
    {
        "title": "บอตนี้คืออะไร และไม่ใช่อะไร",
        "description": (
            "นี่คือพื้นที่เรียนรู้ด้วยเงิน บริษัท ราคา และผลลัพธ์ **จำลองทั้งหมด** "
            "บอตอธิบายหลักการทั่วไปและช่วยฝึกคิด แต่ไม่รู้สถานการณ์การเงินจริงทั้งหมดของคุณ\n\n"
            "บอตไม่ใช่นายหน้า ไม่รับฝากเงินจริง ไม่รับประกันกำไร และไม่ให้คำแนะนำการลงทุนเฉพาะบุคคล"
        ),
    },
    {
        "title": "การออม การลงทุน และการเก็งกำไรต่างกัน",
        "description": (
            "**การออม** เน้นเงินที่ต้องใช้เร็วและความมั่นคง\n"
            "**การลงทุน** ใช้เป้าหมายระยะยาวและยอมรับความไม่แน่นอนเพื่อโอกาสเติบโต\n"
            "**การเก็งกำไร/ซื้อขายระยะสั้น** พยายามหาประโยชน์จากการเปลี่ยนแปลงราคาและมีความเสี่ยงสูงกว่า\n\n"
            "เงินฉุกเฉินและค่าใช้จ่ายใกล้ ๆ ไม่ควรถูกปฏิบัติเหมือนเงินลงทุนระยะยาว"
        ),
    },
    {
        "title": "เริ่มจากเป้าหมายและกรอบเวลา",
        "description": (
            "ก่อนเลือกสินทรัพย์ ให้ถามว่าเงินนี้มีไว้เพื่ออะไร ต้องใช้เมื่อไร และจะรับการลดลงชั่วคราวได้แค่ไหน\n\n"
            "เป้าหมายอีก 20 ปีอาจรับความผันผวนได้มากกว่าเงินที่ต้องใช้ปีหน้า ไม่มีสินทรัพย์เดียวที่เหมาะกับทุกเป้าหมาย"
        ),
    },
    {
        "title": "ความเสี่ยง การกระจาย และกองทุน",
        "description": (
            "การถือบริษัทเดียวทำให้เหตุการณ์ของบริษัทนั้นกระทบพอร์ตมาก การกระจายไปหลายบริษัท กลุ่มธุรกิจ และประเภทสินทรัพย์ช่วยลดการพึ่งพาจุดเดียว\n\n"
            "กองทุนรวมและ ETF สามารถรวมสินทรัพย์หลายรายการไว้ในหน่วยเดียว แต่ยังมีความเสี่ยง ค่าธรรมเนียม และเป้าหมายที่ต่างกัน"
        ),
    },
    {
        "title": "หลักฐาน ความไม่แน่นอน และข้อมูลผิด",
        "description": (
            "ข่าว กราฟ และตัวเลขเป็นหลักฐานบางส่วน ไม่ใช่คำทำนาย ตรวจแหล่งที่มา วันที่ ความขัดแย้งทางผลประโยชน์ และสิ่งที่ข้อมูลยังไม่บอก\n\n"
            "คำว่า ‘รับประกันกำไร’ ‘ไม่มีความเสี่ยง’ หรือการเร่งให้รีบโอนเงินเป็นสัญญาณเตือน การขอข้อมูลเพิ่มหรือไม่ทำอะไรเป็นการตัดสินใจที่ถูกต้องได้"
        ),
    },
    {
        "title": "แบบฝึกตัดสินใจแบบมีผู้ช่วย",
        "description": (
            "สถานการณ์: โพสต์จากผู้มีอิทธิพลที่ไม่ระบุแหล่งข่าวบอกว่าบริษัทสมมติจะ ‘ขึ้นแน่นอน 40% ภายในสัปดาห์นี้’ แต่คุณยังไม่รู้พื้นฐานบริษัท ค่าธรรมเนียม หรือความเสี่ยง\n\n"
            "เลือกด้านล่างว่าจะ **ลงทุนตอนนี้**, **พักเงินสด**, หรือ **ขอข้อมูลเพิ่ม** บอตจะอธิบายกระบวนการ ไม่ให้คะแนนจากกำไรที่ยังไม่เกิดขึ้น"
        ),
    },
    {
        "title": "กระบวนการตัดสินใจไม่เท่ากับผลลัพธ์",
        "description": (
            "**ตัดสินใจดีแต่ผลลบ:** คุณตรวจแหล่งข้อมูล กระจายความเสี่ยง และจำกัดขนาดสถานะ แต่เหตุการณ์ใหม่ที่คาดไม่ได้ทำให้ราคาลดลง\n\n"
            "**ตัดสินใจแย่แต่ได้กำไร:** คุณทุ่มเงินตามข่าวลือโดยไม่มีแผน แล้วราคาเพิ่มขึ้นเพราะโชค ผลกำไรไม่ได้ทำให้กระบวนการนั้นปลอดภัย\n\n"
            "ให้ทบทวนสิ่งที่รู้ตอนตัดสินใจ ไม่ตัดสินตัวเองจากผลลัพธ์ย้อนหลังเพียงอย่างเดียว"
        ),
    },
    {
        "title": "จุดตรวจความเข้าใจสั้น ๆ",
        "description": (
            "ตอบคำถามสั้น 3 ข้อด้านล่าง คำตอบผิดไม่มีโทษและลองใหม่ได้ทันที\n\n"
            "จุดประสงค์คือแก้ความเข้าใจผิดก่อนเปิดแบบฝึกเต็มรูปแบบ ไม่ใช่สอบแข่งขันหรือบังคับเส้นทางการเรียน"
        ),
    },
    {
        "title": "เลือกสิ่งที่จะเรียนต่อด้วยตัวเอง",
        "description": (
            "หลังผ่านจุดตรวจ คุณเลือกบทเรียนใดก็ได้ ตั้งหรือเอาเป้าหมายการเรียนออก และกลับมาทบทวนบทแนะนำด้วย `/start` ได้ทุกเมื่อ\n\n"
            "ใช้ `/learn` เพื่อเรียน, `/research` เพื่อถามจากคลังความรู้, `/portfolio` เพื่อฝึกถือสินทรัพย์ และ `/simulate` เพื่อฝึกการตัดสินใจ ไม่มีเส้นทางบังคับ"
        ),
    },
]


TUTORIAL_PAGES_EN = [
    {
        "title": "What this bot is and is not",
        "description": (
            "This is a learning space where all money, companies, prices, and outcomes are "
            "**simulated**. The bot explains general principles and helps you practice thinking; "
            "it does not know your complete real financial situation.\n\n"
            "It is not a broker, does not accept real money, cannot guarantee profit, and does not provide personalized financial advice."
        ),
    },
    {
        "title": "Saving, investing, and trading are different",
        "description": (
            "**Saving** prioritizes stability for money needed soon.\n"
            "**Investing** uses a longer goal and accepts uncertainty for possible growth.\n"
            "**Short-term trading or speculation** seeks to benefit from price changes and usually carries greater risk.\n\n"
            "Emergency money and near-term expenses should not be treated like long-term investment money."
        ),
    },
    {
        "title": "Begin with a goal and time horizon",
        "description": (
            "Before choosing an asset, ask what the money is for, when it will be needed, and how much temporary decline can be tolerated.\n\n"
            "A goal twenty years away may tolerate more volatility than money needed next year. No single asset is appropriate for every goal."
        ),
    },
    {
        "title": "Risk, diversification, funds, and ETFs",
        "description": (
            "Owning one company makes its problems unusually important. Diversifying across companies, sectors, and asset types reduces dependence on one outcome.\n\n"
            "Mutual funds and ETFs can hold many assets in one product, but they still have risks, fees, and different objectives."
        ),
    },
    {
        "title": "Evidence, uncertainty, and misinformation",
        "description": (
            "News, charts, and figures are partial evidence, not predictions. Check the source, date, conflicts of interest, and what the information does not establish.\n\n"
            "‘Guaranteed returns,’ ‘no risk,’ and pressure to transfer money quickly are warning signs. Asking for more information or taking no action can be a sound decision."
        ),
    },
    {
        "title": "Guided decision practice",
        "description": (
            "Scenario: an unsourced influencer post claims a fictional company will ‘certainly rise 40% this week,’ but you do not know its fundamentals, fees, or risks.\n\n"
            "Choose **Invest now**, **Stay in cash**, or **Need more information** below. The bot explains the process rather than scoring an outcome that has not happened."
        ),
    },
    {
        "title": "Decision process is not the same as outcome",
        "description": (
            "**Good decision, bad outcome:** you checked sources, diversified, and limited position size, but an unforeseeable event caused a loss.\n\n"
            "**Bad decision, lucky outcome:** you concentrated money based on a rumor with no plan, and the price happened to rise. Profit does not make that process safe.\n\n"
            "Review what was knowable when the decision was made instead of judging only with hindsight."
        ),
    },
    {
        "title": "Short understanding checkpoint",
        "description": (
            "Answer three short questions below. A wrong answer has no penalty and can be retried immediately.\n\n"
            "The purpose is to correct misunderstandings before opening the full exercises—not to create a stressful exam or force a learning path."
        ),
    },
    {
        "title": "Choose what to learn next",
        "description": (
            "After the checkpoint, choose any lesson, add or remove a learning goal, and replay this tutorial with `/start` whenever you want.\n\n"
            "Use `/learn` to study, `/research` for sourced questions, `/portfolio` to practice ownership, or `/simulate` for decision exercises. No path is mandatory."
        ),
    },
]


TUTORIAL_CHECKPOINTS = {
    "english": [
        {
            "question": "What can this bot provide?",
            "options": (
                "General education with simulated activities",
                "Guaranteed returns",
                "Personal instructions for real money",
            ),
            "correct": 0,
            "explanation": "The bot provides general education and simulated practice, not guarantees or personal financial instructions.",
        },
        {
            "question": "Is position size the same as the amount that could be lost?",
            "options": (
                "Always exactly the same",
                "No; position size is invested exposure, while possible loss depends on price movement and the plan",
                "Loss is impossible in a diversified fund",
            ),
            "correct": 1,
            "explanation": "Position size describes exposure. Possible loss depends on what happens, costs, and the risk or exit plan.",
        },
        {
            "question": "Can a sound decision produce a loss?",
            "options": (
                "No, a good process always profits",
                "Only when the chart was read incorrectly",
                "Yes; uncertainty can produce a bad outcome even after a sound process",
            ),
            "correct": 2,
            "explanation": "A sound process manages uncertainty; it cannot remove uncertainty or guarantee a profitable outcome.",
        },
    ],
    "thai": [
        {
            "question": "บอตนี้ให้อะไรได้?",
            "options": (
                "ความรู้ทั่วไปพร้อมกิจกรรมจำลอง",
                "ผลตอบแทนที่รับประกัน",
                "คำสั่งใช้เงินจริงเฉพาะบุคคล",
            ),
            "correct": 0,
            "explanation": "บอตให้ความรู้ทั่วไปและการฝึกจำลอง ไม่รับประกันผลและไม่สั่งการเงินจริงเฉพาะบุคคล",
        },
        {
            "question": "ขนาดสถานะเท่ากับจำนวนเงินที่อาจขาดทุนเสมอหรือไม่?",
            "options": (
                "เท่ากันเสมอ",
                "ไม่เท่ากัน ขนาดสถานะคือมูลค่าที่เปิดรับ ส่วนผลขาดทุนขึ้นกับราคาและแผน",
                "กองทุนกระจายความเสี่ยงขาดทุนไม่ได้",
            ),
            "correct": 1,
            "explanation": "ขนาดสถานะบอกมูลค่าที่เปิดรับ ส่วนผลขาดทุนขึ้นกับเหตุการณ์ ต้นทุน และแผนความเสี่ยงหรือออกจากสถานะ",
        },
        {
            "question": "การตัดสินใจที่มีเหตุผลอาจขาดทุนได้หรือไม่?",
            "options": (
                "ไม่ได้ กระบวนการที่ดีต้องกำไรเสมอ",
                "ได้เฉพาะเมื่ออ่านกราฟผิด",
                "ได้ เพราะความไม่แน่นอนทำให้ผลลบเกิดขึ้นได้แม้กระบวนการดี",
            ),
            "correct": 2,
            "explanation": "กระบวนการที่ดีช่วยจัดการความไม่แน่นอน แต่ไม่สามารถลบความไม่แน่นอนหรือรับประกันกำไร",
        },
    ],
}
