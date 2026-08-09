"""Bilingual, self-directed beginner investing curriculum.

Groups make the catalog easier to browse. They are deliberately not levels,
prerequisites, recommendations, or unlock gates: every lesson remains available.
"""

from __future__ import annotations

from collections import OrderedDict

from .Localization import missing_content_marker, normalize_language


CURRICULUM_GROUPS = OrderedDict(
    (
        (
            "foundation",
            {
                "english": "Foundation",
                "thai": "พื้นฐาน",
                "description_en": "Prepare the money, goal, time, and risk context before choosing investments.",
                "description_th": "เตรียมความพร้อมด้านเงิน เป้าหมาย เวลา และความเสี่ยงก่อนเลือกการลงทุน",
            },
        ),
        (
            "building_blocks",
            {
                "english": "Investment building blocks",
                "thai": "องค์ประกอบการลงทุน",
                "description_en": "Understand the main asset and fund types used to assemble a portfolio.",
                "description_th": "เข้าใจสินทรัพย์และกองทุนหลักที่ใช้ประกอบเป็นพอร์ต",
            },
        ),
        (
            "portfolio_skills",
            {
                "english": "Portfolio skills",
                "thai": "ทักษะการจัดพอร์ต",
                "description_en": "Build, maintain, measure, and compare a portfolio with a repeatable process.",
                "description_th": "สร้าง ดูแล วัดผล และเปรียบเทียบพอร์ตด้วยกระบวนการที่ทำซ้ำได้",
            },
        ),
        (
            "company_evaluation",
            {
                "english": "Company evaluation",
                "thai": "การประเมินบริษัท",
                "description_en": "Read how a business works, funds itself, and may differ from its stock price.",
                "description_th": "อ่านวิธีดำเนินธุรกิจ การจัดหาเงินทุน และแยกบริษัทออกจากราคาหุ้น",
            },
        ),
        (
            "risk_behavior",
            {
                "english": "Risk and behavior",
                "thai": "ความเสี่ยงและพฤติกรรม",
                "description_en": "Recognize portfolio risks, decision biases, scams, and emotional pressure.",
                "description_th": "รู้จักความเสี่ยงของพอร์ต อคติในการตัดสินใจ กลโกง และแรงกดดันทางอารมณ์",
            },
        ),
        (
            "advanced_readiness",
            {
                "english": "Advanced readiness",
                "thai": "ความพร้อมก่อนเรื่องขั้นสูง",
                "description_en": "Judge readiness and understand why complex mechanics require more knowledge.",
                "description_th": "ประเมินความพร้อมและเข้าใจว่าทำไมกลไกซับซ้อนจึงต้องใช้ความรู้เพิ่ม",
            },
        ),
    )
)


def _lesson(
    group: str,
    slug: str,
    title_en: str,
    title_th: str,
    concept_en: str,
    concept_th: str,
    practice_en: str,
    practice_th: str,
    term_en: str,
    term_th: str,
    definition_en: str,
    definition_th: str,
) -> dict:
    correct_statement_en = practice_en
    correct_statement_th = practice_th
    wrong_en = (
        "Use only the most recent result and ignore the original purpose.",
        "Assume this concept removes uncertainty and guarantees a profit.",
    )
    wrong_th = (
        "ใช้เฉพาะผลลัพธ์ล่าสุดและไม่สนใจจุดประสงค์เดิม",
        "ถือว่าแนวคิดนี้ขจัดความไม่แน่นอนและรับประกันกำไร",
    )
    correct = sum(ord(character) for character in slug) % 3
    options_en = list(wrong_en)
    options_th = list(wrong_th)
    options_en.insert(correct, correct_statement_en)
    options_th.insert(correct, correct_statement_th)
    question_bank = (
        {
            "id": f"{slug}-concept",
            "applied": False,
            "english": {
                "question": f"Which statement accurately summarizes {title_en.lower()}?",
                "options": (
                    concept_en,
                    "Only the latest outcome matters; the original purpose can be ignored.",
                    "Understanding this topic guarantees that an investment will be profitable.",
                ),
                "correct": 0,
                "explanations": (
                    f"Correct. {concept_en}",
                    "This is incorrect because a recent outcome cannot replace the goal, evidence, and original decision context.",
                    "This is incorrect because education improves a process but never removes uncertainty or guarantees profit.",
                ),
            },
            "thai": {
                "question": f"ข้อใดสรุปเรื่อง{title_th}ได้ถูกต้อง?",
                "options": (
                    concept_th,
                    "ดูเฉพาะผลล่าสุดก็พอ และไม่ต้องสนใจจุดประสงค์เดิม",
                    "เมื่อเข้าใจเรื่องนี้แล้ว การลงทุนจะมีกำไรแน่นอน",
                ),
                "correct": 0,
                "explanations": (
                    f"ถูกต้อง {concept_th}",
                    "ยังไม่ถูก เพราะผลล่าสุดไม่สามารถแทนเป้าหมาย หลักฐาน และบริบทตอนตัดสินใจได้",
                    "ยังไม่ถูก เพราะความรู้ช่วยให้กระบวนการดีขึ้น แต่ไม่ขจัดความไม่แน่นอนหรือรับประกันกำไร",
                ),
            },
        },
        {
            "id": f"{slug}-decision",
            "applied": True,
            "english": {
                "question": f"A beginner is making a decision involving {title_en.lower()}. What is the strongest next step?",
                "options": (
                    practice_en,
                    "Act immediately because waiting means the opportunity is certainly lost.",
                    "Copy the most profitable-looking person without checking whether their goal and risks differ.",
                ),
                "correct": 0,
                "explanations": (
                    f"Correct. {practice_en}",
                    "Urgency is not evidence. A sound process leaves room to check the purpose, risks, and missing information.",
                    "Another person's outcome does not establish that the same choice fits this learner's goal, horizon, or capacity.",
                ),
            },
            "thai": {
                "question": f"ผู้เริ่มต้นกำลังตัดสินใจเกี่ยวกับ{title_th} ขั้นตอนใดเหมาะสมที่สุด?",
                "options": (
                    practice_th,
                    "ลงมือทันที เพราะการรอหมายถึงพลาดโอกาสแน่นอน",
                    "ทำตามคนที่ดูมีกำไรมากที่สุดโดยไม่ตรวจว่าเป้าหมายและความเสี่ยงต่างกันหรือไม่",
                ),
                "correct": 0,
                "explanations": (
                    f"ถูกต้อง {practice_th}",
                    "ความเร่งไม่ใช่หลักฐาน กระบวนการที่ดีต้องเหลือเวลาให้ตรวจเป้าหมาย ความเสี่ยง และข้อมูลที่ขาด",
                    "ผลของคนอื่นไม่ได้พิสูจน์ว่าทางเลือกเดียวกันเหมาะกับเป้าหมาย กรอบเวลา หรือความสามารถรับความเสี่ยงของผู้เรียน",
                ),
            },
        },
        {
            "id": f"{slug}-term",
            "applied": False,
            "english": {
                "question": f"In this lesson, what does “{term_en}” mean?",
                "options": (
                    definition_en,
                    "A promise that the investment cannot lose money.",
                    "A label for whichever asset rose most recently.",
                ),
                "correct": 0,
                "explanations": (
                    f"Correct. {term_en} means: {definition_en}",
                    "No key term in this curriculum promises safety or a guaranteed return.",
                    "A recent price move does not define this term or establish future value.",
                ),
            },
            "thai": {
                "question": f"ในบทนี้ “{term_th}” หมายถึงอะไร?",
                "options": (
                    definition_th,
                    "คำสัญญาว่าการลงทุนจะไม่ขาดทุน",
                    "ชื่อเรียกสินทรัพย์ใดก็ตามที่เพิ่งขึ้นมากที่สุด",
                ),
                "correct": 0,
                "explanations": (
                    f"ถูกต้อง {term_th} หมายถึง: {definition_th}",
                    "คำศัพท์สำคัญในหลักสูตรนี้ไม่มีคำใดรับประกันความปลอดภัยหรือผลตอบแทน",
                    "การเปลี่ยนราคาล่าสุดไม่ได้กำหนดความหมายของคำนี้หรือพิสูจน์มูลค่าอนาคต",
                ),
            },
        },
        {
            "id": f"{slug}-scenario",
            "applied": True,
            "english": {
                "question": f"A fictional market event creates uncertainty around {title_en.lower()}. Which response best protects the quality of the decision?",
                "options": (
                    f"Pause and apply this check: {practice_en}",
                    "Increase the position until a previous loss has been recovered.",
                    "Treat a lucky gain as proof that no further review is needed.",
                ),
                "correct": 0,
                "explanations": (
                    f"Correct. The scenario should be handled through a repeatable check: {practice_en}",
                    "Increasing exposure to recover a loss changes risk without improving the evidence.",
                    "A lucky result does not prove that the process was sound or that the risk disappeared.",
                ),
            },
            "thai": {
                "question": f"เหตุการณ์ตลาดสมมติสร้างความไม่แน่นอนเกี่ยวกับ{title_th} การตอบสนองใดรักษาคุณภาพการตัดสินใจได้ดีที่สุด?",
                "options": (
                    f"หยุดและใช้จุดตรวจนี้: {practice_th}",
                    "เพิ่มขนาดสถานะจนกว่าจะเอาขาดทุนครั้งก่อนคืนมาได้",
                    "ถือว่ากำไรจากโชคพิสูจน์แล้วว่าไม่ต้องทบทวนอีก",
                ),
                "correct": 0,
                "explanations": (
                    f"ถูกต้อง ควรรับมือสถานการณ์ด้วยจุดตรวจที่ทำซ้ำได้: {practice_th}",
                    "การเพิ่มความเสี่ยงเพื่อเอาขาดทุนคืนเปลี่ยนระดับความเสี่ยงโดยไม่ได้ทำให้หลักฐานดีขึ้น",
                    "ผลกำไรจากโชคไม่ได้พิสูจน์ว่ากระบวนการดีหรือความเสี่ยงหายไป",
                ),
            },
        },
    )
    objective_en = f"Explain {title_en.lower()} and use it in a beginner investment decision."
    objective_th = f"อธิบายเรื่อง{title_th}และนำไปใช้กับการตัดสินใจลงทุนระดับเริ่มต้น"
    return {
        "group": group,
        "slug": slug,
        "title": title_th,
        "title_en": title_en,
        "short_title": title_en,
        "objective": objective_th,
        "objective_en": objective_en,
        "body": f"{concept_th}\n\nแนวทางฝึกใช้: {practice_th}",
        "body_en": f"{concept_en}\n\nPractice lens: {practice_en}",
        "why_it_matters": practice_th,
        "why_it_matters_en": practice_en,
        "terms": {
            f"{term_th} ({term_en})": definition_th,
            "จุดตรวจการตัดสินใจ (Decision check)": practice_th,
        },
        "terms_en": {
            term_en: definition_en,
            "Decision check": practice_en,
        },
        "question": f"ข้อใดนำแนวคิดเรื่อง{title_th}ไปใช้ได้เหมาะสมที่สุด?",
        "question_en": f"Which statement best applies the lesson on {title_en.lower()}?",
        "options": tuple(options_th),
        "options_en": tuple(options_en),
        "correct": correct,
        "explanation": f"ถูกต้อง — {practice_th}",
        "explanation_en": f"Correct — {practice_en}",
        "question_bank": question_bank,
    }


LESSONS = [
    # Foundation
    _lesson(
        "foundation", "saving_vs_investing", "Saving versus investing", "การออมเทียบกับการลงทุน",
        "Saving prioritizes access and stability for money needed soon. Investing accepts uncertain prices for possible long-term growth; short-term trading is a different, higher-attention activity.",
        "การออมเน้นสภาพคล่องและความมั่นคงสำหรับเงินที่ต้องใช้เร็ว การลงทุนยอมรับราคาที่ไม่แน่นอนเพื่อโอกาสเติบโตระยะยาว ส่วนการซื้อขายระยะสั้นเป็นกิจกรรมอีกแบบที่ต้องติดตามมากกว่า",
        "Match the tool to when the money is needed instead of treating every spare baht as investment capital.",
        "เลือกวิธีให้ตรงกับเวลาที่ต้องใช้เงิน ไม่ถือว่าเงินว่างทุกบาทเป็นเงินลงทุน",
        "Liquidity", "สภาพคล่อง", "How quickly money can be accessed without a large loss of value.", "ความรวดเร็วในการเปลี่ยนสินทรัพย์เป็นเงินโดยไม่เสียมูลค่ามาก",
    ),
    _lesson(
        "foundation", "emergency_funds", "Emergency funds", "เงินสำรองฉุกเฉิน",
        "An emergency fund is a readily available buffer for unexpected essential costs or lost income. Its job is resilience, not maximum return, so it is normally kept separate from volatile investments.",
        "เงินสำรองฉุกเฉินคือเงินที่เข้าถึงง่ายสำหรับค่าใช้จ่ายจำเป็นที่ไม่คาดคิดหรือรายได้ที่หายไป หน้าที่คือสร้างความยืดหยุ่น ไม่ใช่ทำผลตอบแทนสูงสุด จึงมักแยกจากการลงทุนที่ผันผวน",
        "Protect near-term needs before taking market risk, and size the buffer from personal obligations rather than a universal number.",
        "ปกป้องค่าใช้จ่ายใกล้ตัวก่อนรับความเสี่ยงตลาด และกำหนดเงินสำรองตามภาระของตนแทนตัวเลขเดียวสำหรับทุกคน",
        "Emergency fund", "เงินสำรองฉุกเฉิน", "Accessible money reserved for financial shocks.", "เงินที่เข้าถึงได้และกันไว้รับเหตุการณ์ทางการเงินที่ไม่คาดคิด",
    ),
    _lesson(
        "foundation", "financial_goals", "Financial goals", "เป้าหมายทางการเงิน",
        "A useful goal names the purpose, target amount, approximate date, and priority. Different goals can require different accounts and risk levels even for the same person.",
        "เป้าหมายที่ใช้ได้จริงระบุจุดประสงค์ จำนวนเงิน วันที่โดยประมาณ และลำดับความสำคัญ คนเดียวกันอาจต้องใช้บัญชีและระดับความเสี่ยงต่างกันสำหรับแต่ละเป้าหมาย",
        "Define the goal before selecting an asset so performance can be judged against the need it is meant to serve.",
        "กำหนดเป้าหมายก่อนเลือกสินทรัพย์ เพื่อวัดผลเทียบกับความต้องการที่เงินก้อนนั้นมีหน้าที่ตอบสนอง",
        "Goal", "เป้าหมาย", "A defined future use for money with an amount and time context.", "การใช้เงินในอนาคตที่กำหนดจำนวนและกรอบเวลาไว้",
    ),
    _lesson(
        "foundation", "time_horizons", "Time horizons", "กรอบเวลา",
        "A time horizon is the period before money is likely to be needed. A longer horizon can provide more time to recover from declines, but it never makes risky assets safe or guarantees recovery.",
        "กรอบเวลาคือช่วงก่อนที่คาดว่าจะต้องใช้เงิน ระยะที่ยาวขึ้นอาจให้เวลาฟื้นจากการลดลงมากขึ้น แต่ไม่ได้ทำให้สินทรัพย์เสี่ยงปลอดภัยหรือรับประกันว่าจะฟื้น",
        "Avoid relying on volatile assets for a fixed near-term payment that cannot wait through a market decline.",
        "หลีกเลี่ยงการพึ่งสินทรัพย์ผันผวนสำหรับรายจ่ายใกล้ตัวที่เลื่อนไม่ได้หากตลาดลดลง",
        "Time horizon", "กรอบเวลา", "The expected time until money will be used.", "ช่วงเวลาที่คาดว่าจะถือเงินก่อนนำไปใช้",
    ),
    _lesson(
        "foundation", "compounding", "Compounding", "การทบต้น",
        "Compounding occurs when returns are earned on earlier returns as well as the original amount. Time, contribution rate, return, fees, taxes, and losses all affect the result; smooth examples are not forecasts.",
        "การทบต้นเกิดเมื่อผลตอบแทนใหม่คำนวณบนทั้งเงินต้นและผลตอบแทนเดิม เวลา เงินที่เติม ผลตอบแทน ค่าธรรมเนียม ภาษี และการขาดทุนล้วนมีผล ตัวอย่างเส้นเรียบไม่ใช่คำพยากรณ์",
        "Use conservative ranges and include costs when estimating growth rather than extending one good year forever.",
        "ใช้ช่วงประมาณการที่ระมัดระวังและรวมต้นทุน ไม่ขยายผลจากปีที่ดีเพียงปีเดียวไปตลอด",
        "Compounding", "การทบต้น", "Earning a return on prior returns as well as principal.", "การได้ผลตอบแทนบนผลตอบแทนเดิมรวมกับเงินต้น",
    ),
    _lesson(
        "foundation", "inflation", "Inflation", "เงินเฟ้อ",
        "Inflation is a broad rise in prices that reduces what a unit of money can buy. A balance can increase in nominal terms while its purchasing power barely grows or even falls.",
        "เงินเฟ้อคือการเพิ่มขึ้นของราคาโดยรวมซึ่งลดสิ่งที่เงินหนึ่งหน่วยซื้อได้ ยอดเงินอาจเพิ่มในรูปตัวเลขแต่กำลังซื้อแทบไม่เพิ่มหรืออาจลดลง",
        "Compare long-term results in both nominal money and inflation-adjusted purchasing power.",
        "เปรียบเทียบผลระยะยาวทั้งเป็นเงินตามตัวเลขและกำลังซื้อหลังปรับเงินเฟ้อ",
        "Real return", "ผลตอบแทนจริง", "Return after accounting for inflation.", "ผลตอบแทนหลังคำนึงถึงเงินเฟ้อ",
    ),
    _lesson(
        "foundation", "risk_capacity_tolerance", "Risk capacity versus risk tolerance", "ความสามารถรับความเสี่ยงเทียบกับความเต็มใจ",
        "Risk tolerance describes emotional willingness to face losses. Risk capacity describes financial ability to absorb them without missing essential goals; the two can point in different directions.",
        "ความเต็มใจรับความเสี่ยงบอกความรู้สึกเมื่อเผชิญการขาดทุน ส่วนความสามารถรับความเสี่ยงบอกฐานะทางการเงินว่าสามารถรับได้โดยไม่กระทบเป้าหมายจำเป็น ทั้งสองอาจไม่ตรงกัน",
        "Use the lower practical limit when willingness is high but the money cannot safely absorb a large decline.",
        "ใช้ข้อจำกัดที่ต่ำกว่าเมื่อใจพร้อมเสี่ยงสูงแต่สถานะการเงินไม่สามารถรับการลดลงมากได้อย่างปลอดภัย",
        "Risk capacity", "ความสามารถรับความเสี่ยง", "Financial ability to withstand loss without harming essential needs.", "ความสามารถทางการเงินในการรับขาดทุนโดยไม่กระทบความจำเป็นหลัก",
    ),

    # Investment building blocks
    _lesson(
        "building_blocks", "stocks", "Stocks", "หุ้น",
        "A stock represents an ownership claim on a company. Shareholders may benefit from business growth and dividends, but they are paid after lenders and can lose much or all of the investment.",
        "หุ้นคือสิทธิความเป็นเจ้าของส่วนหนึ่งในบริษัท ผู้ถือหุ้นอาจได้ประโยชน์จากการเติบโตและเงินปันผล แต่ได้รับสิทธิหลังเจ้าหนี้และอาจเสียเงินลงทุนมากหรือทั้งหมด",
        "Study the business, price, and portfolio role instead of treating a ticker as a guaranteed claim on future growth.",
        "ศึกษาธุรกิจ ราคา และบทบาทในพอร์ต ไม่มองชื่อย่อหุ้นว่าเป็นสิทธิรับการเติบโตในอนาคตแบบรับประกัน",
        "Shareholder", "ผู้ถือหุ้น", "An owner of shares in a company.", "ผู้ที่ถือส่วนความเป็นเจ้าของในบริษัท",
    ),
    _lesson(
        "building_blocks", "bonds", "Bonds", "พันธบัตรและหุ้นกู้",
        "A bond is a loan to a government or organization with promised interest and repayment terms. Its price can still move with interest rates, credit quality, and time remaining, and repayment can fail.",
        "ตราสารหนี้คือการให้รัฐบาลหรือองค์กรกู้ตามเงื่อนไขดอกเบี้ยและการคืนเงิน ราคายังเปลี่ยนตามอัตราดอกเบี้ย คุณภาพเครดิต และเวลาคงเหลือ และผู้ออกอาจผิดนัดได้",
        "Check issuer credit, maturity, currency, and interest-rate sensitivity rather than assuming every bond is cash-like.",
        "ตรวจเครดิตผู้ออก วันครบกำหนด สกุลเงิน และความไวต่อดอกเบี้ย ไม่ถือว่าตราสารหนี้ทุกชนิดเหมือนเงินสด",
        "Maturity", "วันครบกำหนด", "The date a bond is scheduled to repay principal.", "วันที่ตราสารหนี้กำหนดคืนเงินต้น",
    ),
    _lesson(
        "building_blocks", "cash_equivalents", "Cash equivalents", "สินทรัพย์เทียบเท่าเงินสด",
        "Cash equivalents are short-term, highly liquid instruments intended to preserve value and provide access. They usually have lower expected return, and inflation, fees, currency, or issuer risk can still matter.",
        "สินทรัพย์เทียบเท่าเงินสดเป็นตราสารระยะสั้นที่มีสภาพคล่องสูง เน้นรักษามูลค่าและเข้าถึงง่าย มักมีผลตอบแทนคาดหวังต่ำกว่า และยังมีผลจากเงินเฟ้อ ค่าธรรมเนียม สกุลเงิน หรือผู้ออก",
        "Use them for liquidity and stability needs, then verify what protection and withdrawal conditions actually apply.",
        "ใช้เพื่อความคล่องตัวและความมั่นคง พร้อมตรวจว่ามีความคุ้มครองและเงื่อนไขถอนแบบใดจริง",
        "Cash equivalent", "สินทรัพย์เทียบเท่าเงินสด", "A short-term liquid instrument with relatively stable value.", "ตราสารระยะสั้นที่เปลี่ยนเป็นเงินง่ายและมีมูลค่าค่อนข้างมั่นคง",
    ),
    _lesson(
        "building_blocks", "mutual_funds", "Mutual funds", "กองทุนรวม",
        "A mutual fund pools investor money under a stated mandate and is priced from its underlying assets, commonly once per trading day. Active or passive management, fees, holdings, and redemption rules differ.",
        "กองทุนรวมรวบรวมเงินผู้ลงทุนตามนโยบายที่ระบุ และคำนวณราคาจากสินทรัพย์ภายใน โดยทั่วไปวันละครั้ง การบริหารเชิงรุกหรือเชิงรับ ค่าธรรมเนียม สินทรัพย์ และเงื่อนไขขายคืนต่างกัน",
        "Read the objective, holdings, benchmark, costs, and dealing rules before comparing recent returns.",
        "อ่านวัตถุประสงค์ สินทรัพย์ ดัชนีอ้างอิง ต้นทุน และกติกาซื้อขายก่อนเปรียบเทียบผลตอบแทนล่าสุด",
        "Net asset value", "มูลค่าทรัพย์สินสุทธิ", "A fund's assets minus liabilities, usually expressed per unit.", "สินทรัพย์กองทุนลบหนี้สิน มักแสดงต่อหน่วย",
    ),
    _lesson(
        "building_blocks", "index_funds", "Index funds", "กองทุนดัชนี",
        "An index fund seeks to track a defined index rather than select securities to beat it. Results can differ from the index because of costs, sampling, taxes, timing, and tracking decisions.",
        "กองทุนดัชนีพยายามติดตามดัชนีที่กำหนดแทนการเลือกหลักทรัพย์เพื่อชนะดัชนี ผลอาจต่างจากดัชนีเพราะต้นทุน การสุ่มถือ ภาษี เวลา และวิธีติดตาม",
        "Identify exactly which index is tracked and whether its constituents match the exposure you intend.",
        "ระบุให้ชัดว่าติดตามดัชนีใดและองค์ประกอบของดัชนีตรงกับความเสี่ยงที่ต้องการหรือไม่",
        "Tracking difference", "ส่วนต่างการติดตาม", "The gap between a fund's return and its index return.", "ความต่างระหว่างผลตอบแทนกองทุนกับดัชนี",
    ),
    _lesson(
        "building_blocks", "etfs", "ETFs", "กองทุน ETF",
        "An ETF is a pooled fund whose units trade on an exchange during the day. The market price can differ from net asset value, and trading spreads join the fund's ongoing fees as costs.",
        "ETF คือกองทุนรวมที่หน่วยซื้อขายในตลาดระหว่างวัน ราคาตลาดอาจต่างจากมูลค่าทรัพย์สินสุทธิ และส่วนต่างราคาเสนอซื้อขายเป็นต้นทุนนอกเหนือจากค่าธรรมเนียมกองทุน",
        "Check holdings, index method, liquidity, spread, currency, and total cost—not merely the ETF label.",
        "ตรวจสินทรัพย์ วิธีดัชนี สภาพคล่อง ส่วนต่างราคา สกุลเงิน และต้นทุนรวม ไม่ดูแค่คำว่า ETF",
        "Bid-ask spread", "ส่วนต่างราคาเสนอซื้อขาย", "The difference between the highest bid and lowest asking price.", "ความต่างระหว่างราคาเสนอซื้อสูงสุดกับราคาเสนอขายต่ำสุด",
    ),
    _lesson(
        "building_blocks", "diversification", "Diversification", "การกระจายความเสี่ยง",
        "Diversification spreads exposure across independent sources of risk. Owning many names is not enough when they share the same sector, geography, currency, business driver, or fund holdings.",
        "การกระจายความเสี่ยงแบ่งการพึ่งพาไปยังแหล่งความเสี่ยงที่เป็นอิสระ การถือหลายชื่อยังไม่พอหากอยู่ภาคธุรกิจ ประเทศ สกุลเงิน ปัจจัยธุรกิจ หรือสินทรัพย์กองทุนเดียวกัน",
        "Look through labels to the underlying exposures and ask what could cause several holdings to fall together.",
        "มองทะลุชื่อไปยังความเสี่ยงจริงและถามว่าเหตุใดสินทรัพย์หลายรายการจึงอาจลดลงพร้อมกัน",
        "Correlation", "สหสัมพันธ์", "The degree to which returns tend to move together.", "ระดับที่ผลตอบแทนมีแนวโน้มเคลื่อนไหวไปด้วยกัน",
    ),
    _lesson(
        "building_blocks", "asset_allocation", "Asset allocation", "การจัดสรรสินทรัพย์",
        "Asset allocation is the division of a portfolio among asset types such as stocks, bonds, and cash. It often drives portfolio behavior more than the choice between two similar securities.",
        "การจัดสรรสินทรัพย์คือการแบ่งพอร์ตระหว่างประเภทสินทรัพย์ เช่น หุ้น ตราสารหนี้ และเงินสด ซึ่งมักกำหนดพฤติกรรมพอร์ตมากกว่าการเลือกหลักทรัพย์คล้ายกันสองรายการ",
        "Set broad weights from goals, horizon, capacity, and liquidity needs before choosing individual products.",
        "กำหนดสัดส่วนกว้างจากเป้าหมาย กรอบเวลา ความสามารถรับความเสี่ยง และสภาพคล่องก่อนเลือกผลิตภัณฑ์รายตัว",
        "Asset allocation", "การจัดสรรสินทรัพย์", "The portfolio weights assigned to different asset classes.", "สัดส่วนพอร์ตที่กำหนดให้สินทรัพย์แต่ละประเภท",
    ),

    # Portfolio skills
    _lesson(
        "portfolio_skills", "building_first_portfolio", "Building a first portfolio", "การสร้างพอร์ตแรก",
        "A first portfolio should connect each holding to a goal, role, target weight, known risks, and review rule. Simplicity makes costs, overlap, and behavior easier to understand.",
        "พอร์ตแรกควรเชื่อมสินทรัพย์แต่ละรายการกับเป้าหมาย หน้าที่ สัดส่วนเป้าหมาย ความเสี่ยงที่รู้ และกติกาทบทวน ความเรียบง่ายช่วยให้เข้าใจต้นทุน ความซ้ำซ้อน และพฤติกรรมง่ายขึ้น",
        "Write the plan and maximum acceptable concentration before buying, while staying in cash remains a valid choice.",
        "เขียนแผนและความกระจุกตัวสูงสุดที่รับได้ก่อนซื้อ โดยการพักเงินสดยังเป็นตัวเลือกที่ถูกต้อง",
        "Target weight", "สัดส่วนเป้าหมาย", "The intended percentage of a portfolio assigned to a holding or asset class.", "ร้อยละของพอร์ตที่ตั้งใจให้กับสินทรัพย์หรือประเภทสินทรัพย์",
    ),
    _lesson(
        "portfolio_skills", "rebalancing", "Rebalancing", "การปรับสมดุลพอร์ต",
        "Rebalancing returns portfolio weights toward a chosen allocation after prices or contributions move them. It manages exposure; it is not a signal that predicts which asset will rise next.",
        "การปรับสมดุลนำสัดส่วนพอร์ตกลับเข้าใกล้เป้าหมายหลังราคาและเงินเติมทำให้เบี่ยงไป เป็นการจัดการความเสี่ยง ไม่ใช่สัญญาณทำนายสินทรัพย์ที่จะขึ้นต่อ",
        "Use a time or tolerance-band rule and include taxes, fees, spreads, and new contributions before trading.",
        "ใช้กติกาตามเวลาหรือช่วงเบี่ยงเบน และรวมภาษี ค่าธรรมเนียม ส่วนต่างราคา และเงินเติมก่อนซื้อขาย",
        "Rebalancing band", "ช่วงปรับสมดุล", "A permitted deviation from target weight before action is considered.", "ช่วงที่ยอมให้สัดส่วนต่างจากเป้าหมายก่อนพิจารณาปรับ",
    ),
    _lesson(
        "portfolio_skills", "fees_costs", "Fees and transaction costs", "ค่าธรรมเนียมและต้นทุนธุรกรรม",
        "Costs include management fees, commissions, spreads, slippage, taxes, and sometimes currency conversion. Repeated small costs compound against wealth and can turn frequent activity into underperformance.",
        "ต้นทุนรวมค่าบริหาร ค่านายหน้า ส่วนต่างราคา สลิปเพจ ภาษี และบางครั้งค่าแปลงสกุลเงิน ต้นทุนเล็กที่เกิดซ้ำทบลดความมั่งคั่งและอาจทำให้การซื้อขายบ่อยด้อยผล",
        "Compare total cost in money and percentage over the expected holding period, not just the most visible fee.",
        "เปรียบเทียบต้นทุนรวมทั้งจำนวนเงินและร้อยละตลอดช่วงถือ ไม่ดูเฉพาะค่าที่เห็นชัดที่สุด",
        "Expense ratio", "อัตราค่าใช้จ่าย", "A fund's recurring operating costs expressed as a percentage of assets.", "ค่าใช้จ่ายดำเนินงานประจำของกองทุนคิดเป็นร้อยละของสินทรัพย์",
    ),
    _lesson(
        "portfolio_skills", "dividends_interest", "Dividends and interest", "เงินปันผลและดอกเบี้ย",
        "Dividends are company distributions that can change or stop; interest is compensation under a lending or deposit arrangement. Both are components of total return, not free money separate from asset value and risk.",
        "เงินปันผลคือการจ่ายจากบริษัทซึ่งเปลี่ยนหรืองดได้ ดอกเบี้ยคือผลตอบแทนตามการให้กู้หรือฝาก ทั้งสองเป็นส่วนของผลตอบแทนรวม ไม่ใช่เงินฟรีที่แยกจากมูลค่าและความเสี่ยงของสินทรัพย์",
        "Track cash actually received, taxes, reinvestment, and price change together when measuring performance.",
        "ติดตามเงินสดที่ได้รับจริง ภาษี การนำกลับลงทุน และการเปลี่ยนราคาพร้อมกันเมื่อวัดผล",
        "Total return", "ผลตอบแทนรวม", "Price change plus income, after relevant costs.", "การเปลี่ยนราคาและรายได้รวมกันหลังหักต้นทุนที่เกี่ยวข้อง",
    ),
    _lesson(
        "portfolio_skills", "taxes_general", "Taxes as a general concept", "ภาษีในภาพรวม",
        "Taxes can differ by country, account, asset, income type, holding period, and personal circumstances. A simulated result before tax is therefore not the same as spendable real-world return.",
        "ภาษีต่างกันตามประเทศ บัญชี สินทรัพย์ ประเภทรายได้ ระยะถือ และสถานการณ์บุคคล ผลจำลองก่อนภาษีจึงไม่เท่าผลตอบแทนจริงที่นำไปใช้ได้",
        "Treat tax as a planning input and verify current rules with an appropriate official source or qualified professional.",
        "ใช้ภาษีเป็นข้อมูลวางแผนและตรวจสอบกฎปัจจุบันกับแหล่งทางการหรือผู้เชี่ยวชาญที่เหมาะสม",
        "Taxable event", "เหตุการณ์ที่อาจเสียภาษี", "An action or payment that may create a tax obligation.", "การกระทำหรือการรับเงินที่อาจก่อภาระภาษี",
    ),
    _lesson(
        "portfolio_skills", "benchmark_comparison", "Benchmark comparison", "การเปรียบเทียบดัชนีอ้างอิง",
        "A benchmark is a transparent comparison representing a relevant opportunity set or strategy. An unsuitable benchmark can make performance appear better or worse without revealing skill.",
        "ดัชนีอ้างอิงคือเกณฑ์เปรียบเทียบที่โปร่งใสและแทนโอกาสหรือกลยุทธ์ที่เกี่ยวข้อง เกณฑ์ที่ไม่เหมาะอาจทำให้ผลงานดูดีหรือแย่โดยไม่ได้บอกทักษะ",
        "Match currency, asset mix, risk, cash flows, period, and reinvested income before drawing conclusions.",
        "จับคู่สกุลเงิน ส่วนผสมสินทรัพย์ ความเสี่ยง กระแสเงิน ช่วงเวลา และรายได้ที่นำกลับลงทุนก่อนสรุป",
        "Benchmark", "ดัชนีอ้างอิง", "A standard used to compare a portfolio's results and risk.", "มาตรฐานที่ใช้เปรียบเทียบผลและความเสี่ยงของพอร์ต",
    ),
    _lesson(
        "portfolio_skills", "measuring_performance", "Measuring performance properly", "การวัดผลการลงทุนอย่างถูกต้อง",
        "Performance should reconcile beginning value, contributions, withdrawals, price movement, income, fees, realized results, and remaining unrealized results. Percentage methods also need to handle the timing of cash flows.",
        "การวัดผลควรเชื่อมมูลค่าเริ่มต้น เงินเติม เงินถอน ราคา รายได้ ค่าธรรมเนียม ผลที่รับรู้แล้ว และผลที่ยังไม่รับรู้ วิธีคิดร้อยละต้องคำนึงถึงเวลาของกระแสเงินด้วย",
        "Use the same dates and assumptions for portfolio and benchmark, and show both money and percentage results.",
        "ใช้วันที่และสมมติฐานเดียวกันสำหรับพอร์ตกับดัชนี และแสดงผลทั้งจำนวนเงินและร้อยละ",
        "Unrealized return", "ผลตอบแทนที่ยังไม่รับรู้", "Gain or loss on a position that is still held.", "กำไรหรือขาดทุนของสถานะที่ยังถืออยู่",
    ),

    # Company evaluation
    _lesson(
        "company_evaluation", "business_models", "Business models", "รูปแบบธุรกิจ",
        "A business model explains the customer, problem solved, product, payment method, key costs, and resources needed to deliver. Growth is more useful when the economics can become durable and cash-producing.",
        "รูปแบบธุรกิจอธิบายลูกค้า ปัญหาที่แก้ สินค้า วิธีรับเงิน ต้นทุนหลัก และทรัพยากรที่ใช้ส่งมอบ การเติบโตมีความหมายมากขึ้นเมื่อเศรษฐศาสตร์ธุรกิจยั่งยืนและสร้างเงินสดได้",
        "Describe how one sale becomes revenue, cost, and cash before relying on a growth story.",
        "อธิบายว่าการขายหนึ่งครั้งกลายเป็นรายได้ ต้นทุน และเงินสดอย่างไรก่อนเชื่อเรื่องการเติบโต",
        "Business model", "รูปแบบธุรกิจ", "The system through which a company creates, delivers, and captures value.", "ระบบที่บริษัทใช้สร้าง ส่งมอบ และรับมูลค่ากลับมา",
    ),
    _lesson(
        "company_evaluation", "revenue_costs_profit", "Revenue, costs, and profit", "รายได้ ต้นทุน และกำไร",
        "Revenue records sales, while expenses reflect resources consumed; profit is what remains under accounting rules. Revenue growth can coexist with falling margins, losses, or weak cash collection.",
        "รายได้บันทึกยอดขาย ค่าใช้จ่ายสะท้อนทรัพยากรที่ใช้ และกำไรคือส่วนที่เหลือตามกติกาบัญชี รายได้โตอาจเกิดพร้อมอัตรากำไรลด ขาดทุน หรือเก็บเงินสดได้น้อย",
        "Trace changes in volume, price, product mix, gross margin, and operating costs rather than reading the top line alone.",
        "ติดตามปริมาณ ราคา ส่วนผสมสินค้า อัตรากำไรขั้นต้น และค่าใช้จ่ายดำเนินงาน ไม่อ่านเพียงยอดรายได้",
        "Operating margin", "อัตรากำไรจากการดำเนินงาน", "Operating profit divided by revenue.", "กำไรจากการดำเนินงานหารด้วยรายได้",
    ),
    _lesson(
        "company_evaluation", "balance_sheets", "Balance sheets", "งบดุล",
        "A balance sheet reports assets, liabilities, and owners' equity at a point in time. Their quality, liquidity, measurement, and off-balance-sheet commitments matter beyond the totals.",
        "งบดุลรายงานสินทรัพย์ หนี้สิน และส่วนของเจ้าของ ณ จุดเวลา คุณภาพ สภาพคล่อง วิธีวัด และภาระนอกงบสำคัญกว่าตัวเลขรวมเพียงอย่างเดียว",
        "Compare liquid assets and reliable funding with near-term obligations, then inspect what changed between periods.",
        "เปรียบเทียบสินทรัพย์คล่องตัวและแหล่งเงินที่เชื่อถือได้กับภาระใกล้ครบกำหนด แล้วดูสิ่งที่เปลี่ยนระหว่างงวด",
        "Working capital", "เงินทุนหมุนเวียน", "Current assets minus current liabilities.", "สินทรัพย์หมุนเวียนลบหนี้สินหมุนเวียน",
    ),
    _lesson(
        "company_evaluation", "cash_flow", "Cash flow", "กระแสเงินสด",
        "Cash-flow statements classify cash from operations, investing, and financing. Profit and operating cash can differ because of credit sales, inventory, non-cash charges, capital spending, and timing.",
        "งบกระแสเงินสดแบ่งเงินสดจากดำเนินงาน ลงทุน และจัดหาเงิน กำไรกับเงินสดดำเนินงานอาจต่างเพราะขายเชื่อ สินค้าคงคลัง รายการไม่ใช้เงิน ลงทุนสินทรัพย์ และเวลา",
        "Ask whether the core business funds necessary investment or repeatedly depends on new borrowing or shares.",
        "ถามว่าธุรกิจหลักสร้างเงินพอลงทุนจำเป็นหรือพึ่งหนี้และหุ้นใหม่ซ้ำ ๆ",
        "Free cash flow", "กระแสเงินสดอิสระ", "Operating cash flow less spending needed on long-term assets, under a stated definition.", "กระแสเงินสดดำเนินงานลบเงินลงทุนสินทรัพย์ระยะยาวตามนิยามที่ระบุ",
    ),
    _lesson(
        "company_evaluation", "debt", "Debt", "หนี้",
        "Debt can fund productive investment but creates fixed claims, maturity dates, covenants, and refinancing exposure. Risk depends on cash-flow stability, currency, interest type, collateral, and creditor priority.",
        "หนี้ช่วยลงทุนที่สร้างผลผลิตได้แต่สร้างภาระคงที่ วันครบกำหนด เงื่อนไข และความเสี่ยงต่ออายุ ความเสี่ยงขึ้นกับเงินสด สกุลเงิน ดอกเบี้ย หลักประกัน และลำดับเจ้าหนี้",
        "Compare interest and maturities with cash the business can generate under a weaker scenario, not only a good year.",
        "เปรียบเทียบดอกเบี้ยและวันครบกำหนดกับเงินสดที่ธุรกิจสร้างได้ในสถานการณ์อ่อนแอ ไม่ดูแค่ปีที่ดี",
        "Interest coverage", "ความสามารถชำระดอกเบี้ย", "A measure comparing earnings or cash flow with interest obligations.", "ตัวชี้วัดที่เปรียบเทียบกำไรหรือเงินสดกับภาระดอกเบี้ย",
    ),
    _lesson(
        "company_evaluation", "valuation_basics", "Valuation basics", "พื้นฐานการประเมินมูลค่า",
        "Valuation connects price to expected future cash, growth, risk, and time. Multiples and discounted-cash-flow models summarize assumptions; they do not reveal one objectively correct price.",
        "การประเมินมูลค่าเชื่อมราคากับเงินสดอนาคต การเติบโต ความเสี่ยง และเวลา ตัวคูณและแบบจำลองคิดลดสรุปสมมติฐาน ไม่ได้เผยราคาถูกต้องเพียงค่าเดียว",
        "Test a range of assumptions and identify which variable must be unusually optimistic to justify the price.",
        "ทดสอบสมมติฐานหลายช่วงและระบุตัวแปรที่ต้องมองโลกดีผิดปกติเพื่อรองรับราคา",
        "Valuation multiple", "ตัวคูณมูลค่า", "Price divided by a business measure such as earnings, sales, or book value.", "ราคาหารด้วยตัววัดธุรกิจ เช่น กำไร รายได้ หรือมูลค่าบัญชี",
    ),
    _lesson(
        "company_evaluation", "competitive_advantages", "Competitive advantages", "ความได้เปรียบในการแข่งขัน",
        "A competitive advantage helps a company retain customers or favorable economics despite rivals. Brand, switching costs, networks, scale, regulation, and scarce assets can weaken as technology or behavior changes.",
        "ความได้เปรียบช่วยให้บริษัทรักษาลูกค้าหรือเศรษฐศาสตร์ที่ดีแม้มีคู่แข่ง แบรนด์ ต้นทุนเปลี่ยน ระบบเครือข่าย ขนาด กฎ และทรัพยากรหายากอ่อนลงได้เมื่อเทคโนโลยีหรือพฤติกรรมเปลี่ยน",
        "Look for evidence in retention, pricing, margins, returns on capital, and reinvestment—not adjectives in marketing.",
        "หาหลักฐานจากการรักษาลูกค้า อำนาจราคา อัตรากำไร ผลตอบแทนทุน และการลงทุนซ้ำ ไม่ใช่คำคุณศัพท์ในโฆษณา",
        "Switching cost", "ต้นทุนการเปลี่ยน", "The money, time, or disruption a customer faces when changing suppliers.", "เงิน เวลา หรือความยุ่งยากที่ลูกค้าเผชิญเมื่อเปลี่ยนผู้ให้บริการ",
    ),
    _lesson(
        "company_evaluation", "management_governance", "Management and governance", "ผู้บริหารและธรรมาภิบาล",
        "Management allocates capital and operates the business; governance sets oversight, incentives, controls, and treatment of owners and stakeholders. Charisma is weaker evidence than consistent actions and transparent reporting.",
        "ผู้บริหารจัดสรรทุนและดำเนินธุรกิจ ธรรมาภิบาลกำหนดการกำกับ แรงจูงใจ การควบคุม และการปฏิบัติต่อเจ้าของกับผู้มีส่วนได้เสีย ความน่าเชื่อถือจากการกระทำสม่ำเสมอและรายงานโปร่งใสดีกว่าบุคลิก",
        "Compare promises with capital allocation, related-party dealings, incentive design, board independence, and error disclosure.",
        "เปรียบเทียบคำพูดกับการจัดสรรทุน รายการกับบุคคลเกี่ยวข้อง แรงจูงใจ ความอิสระกรรมการ และการเปิดเผยข้อผิดพลาด",
        "Governance", "ธรรมาภิบาล", "The system for directing, overseeing, and holding an organization accountable.", "ระบบกำกับ ดูแล และทำให้องค์กรรับผิดชอบ",
    ),
    _lesson(
        "company_evaluation", "quality_vs_price", "Company quality versus stock price", "คุณภาพบริษัทเทียบกับราคาหุ้น",
        "A strong company can be a poor investment when expectations in the price are too high. A weak company can rise temporarily; neither price movement nor business quality alone determines prospective return.",
        "บริษัทแข็งแรงอาจเป็นการลงทุนที่แย่เมื่อราคารวมความคาดหวังสูงเกิน บริษัทอ่อนแออาจขึ้นชั่วคราว การเคลื่อนไหวราคาหรือคุณภาพธุรกิจอย่างเดียวไม่กำหนดผลตอบแทนอนาคต",
        "Write separate conclusions for business quality, financial risk, valuation, and portfolio fit before making a decision.",
        "เขียนข้อสรุปแยกสำหรับคุณภาพธุรกิจ ความเสี่ยงการเงิน มูลค่า และความเหมาะกับพอร์ตก่อนตัดสินใจ",
        "Expectations", "ความคาดหวังในราคา", "Assumptions about the future already reflected in a market price.", "สมมติฐานอนาคตที่สะท้อนอยู่ในราคาตลาดแล้ว",
    ),

    # Risk and behavior
    _lesson(
        "risk_behavior", "concentration_risk", "Concentration risk", "ความเสี่ยงจากการกระจุกตัว",
        "Concentration risk arises when one holding, issuer, sector, country, factor, or source of income can dominate results. Hidden overlap can create concentration even across many funds or names.",
        "ความเสี่ยงกระจุกตัวเกิดเมื่อสินทรัพย์ ผู้ออก ภาคธุรกิจ ประเทศ ปัจจัย หรือแหล่งรายได้เดียวครองผลลัพธ์ ความซ้ำซ้อนที่ซ่อนอยู่สร้างการกระจุกแม้ถือหลายกองทุนหรือหลายชื่อ",
        "Measure exposure through underlying holdings and stress what a 10%, 25%, or 50% fall would do to the whole portfolio.",
        "วัดความเสี่ยงผ่านสินทรัพย์ภายในและทดสอบว่าการลดลง 10%, 25% หรือ 50% กระทบพอร์ตทั้งหมดอย่างไร",
        "Concentration", "การกระจุกตัว", "Dependence on a small number of related outcomes.", "การพึ่งพาผลลัพธ์ที่เกี่ยวข้องเพียงไม่กี่แหล่ง",
    ),
    _lesson(
        "risk_behavior", "market_risk", "Market risk", "ความเสี่ยงตลาด",
        "Market risk is broad movement caused by growth expectations, rates, inflation, liquidity, or panic. Diversifying companies can reduce company-specific risk but cannot remove a market-wide decline.",
        "ความเสี่ยงตลาดคือการเคลื่อนไหวกว้างจากคาดการณ์เศรษฐกิจ ดอกเบี้ย เงินเฟ้อ สภาพคล่อง หรือความตื่นตระหนก การกระจายบริษัทลดความเสี่ยงรายบริษัทได้แต่ไม่ขจัดตลาดลงทั้งระบบ",
        "Size the overall risky allocation for a severe market decline instead of expecting stock selection to avoid every downturn.",
        "กำหนดสัดส่วนสินทรัพย์เสี่ยงให้รับตลาดลงรุนแรงได้ ไม่คาดว่าการเลือกหุ้นจะหลบทุกขาลง",
        "Systematic risk", "ความเสี่ยงเชิงระบบ", "Broad risk shared across much of a market.", "ความเสี่ยงกว้างที่สินทรัพย์จำนวนมากในตลาดเผชิญร่วมกัน",
    ),
    _lesson(
        "risk_behavior", "liquidity_risk", "Liquidity risk", "ความเสี่ยงสภาพคล่อง",
        "Liquidity risk is the possibility that an asset cannot be sold quickly near a fair price. It can worsen during stress as buyers disappear, spreads widen, or withdrawals face restrictions.",
        "ความเสี่ยงสภาพคล่องคือโอกาสที่ขายสินทรัพย์เร็วใกล้ราคายุติธรรมไม่ได้ ซึ่งรุนแรงขึ้นยามวิกฤตเมื่อผู้ซื้อหาย ส่วนต่างราคากว้าง หรือมีข้อจำกัดถอน",
        "Do not fund a fixed near-term obligation with an asset whose exit depends on calm markets or another buyer.",
        "ไม่ใช้สินทรัพย์ที่ต้องพึ่งตลาดสงบหรือผู้ซื้อรายอื่นรองรับรายจ่ายใกล้ตัวที่กำหนดแน่นอน",
        "Market depth", "ความลึกของตลาด", "Available buying and selling interest across different prices.", "ปริมาณความต้องการซื้อขายที่มีอยู่ในหลายระดับราคา",
    ),
    _lesson(
        "risk_behavior", "volatility_permanent_loss", "Volatility versus permanent loss", "ความผันผวนเทียบกับการสูญเสียถาวร",
        "Volatility describes variation in price; permanent loss occurs when capital cannot recover because value was destroyed, an asset defaulted, dilution persisted, or the investor was forced to sell. They overlap but are not identical.",
        "ความผันผวนบอกการแกว่งราคา ส่วนการสูญเสียถาวรเกิดเมื่อทุนฟื้นไม่ได้เพราะมูลค่าถูกทำลาย ผิดนัด เพิ่มหุ้นต่อเนื่อง หรือถูกบังคับขาย ทั้งสองเกี่ยวข้องแต่ไม่เหมือนกัน",
        "Ask whether the thesis and financial capacity survived, and whether the holding period is truly flexible, before labeling a fall temporary.",
        "ถามว่าสมมติฐานและฐานะการเงินยังอยู่หรือไม่ และระยะถือยืดหยุ่นจริงหรือไม่ ก่อนเรียกการลดลงว่าชั่วคราว",
        "Permanent loss", "การสูญเสียถาวร", "Capital impairment that cannot reasonably be recovered.", "ความเสียหายของเงินทุนที่ไม่สามารถคาดหวังว่าจะฟื้นได้อย่างสมเหตุผล",
    ),
    _lesson(
        "risk_behavior", "fomo", "FOMO", "ความกลัวพลาดโอกาส",
        "Fear of missing out creates urgency from other people's visible gains or a fast-rising price. It narrows attention to upside and can make price, evidence, position size, and exit planning feel unimportant.",
        "ความกลัวพลาดโอกาสสร้างความเร่งจากกำไรที่เห็นของผู้อื่นหรือราคาที่ขึ้นเร็ว ทำให้สนใจแต่ด้านบวกและมองราคา หลักฐาน ขนาดสถานะ และแผนออกว่าไม่สำคัญ",
        "Pause, restate the evidence and maximum loss, and accept that missing one opportunity is safer than abandoning the process.",
        "หยุด ทบทวนหลักฐานและขาดทุนสูงสุด และยอมรับว่าพลาดหนึ่งโอกาสปลอดภัยกว่าทิ้งกระบวนการ",
        "FOMO", "ความกลัวพลาดโอกาส", "Urgency driven by fear that others will profit without you.", "ความเร่งที่เกิดจากกลัวผู้อื่นได้กำไรโดยไม่มีเรา",
    ),
    _lesson(
        "risk_behavior", "panic_selling", "Panic selling", "การขายด้วยความตื่นตระหนก",
        "Panic selling is an urgent sale driven mainly by fear during a decline. Selling can be rational when facts or needs changed, but price movement alone does not prove the original plan failed.",
        "การขายด้วยความตื่นตระหนกคือการรีบขายเพราะกลัวระหว่างราคาลด การขายอาจสมเหตุผลเมื่อข้อเท็จจริงหรือความจำเป็นเปลี่ยน แต่ราคาลงอย่างเดียวไม่พิสูจน์ว่าแผนเดิมผิด",
        "Use prewritten review triggers, liquidity reserves, and position limits so decisions can be based on evidence under stress.",
        "ใช้เงื่อนไขทบทวนที่เขียนล่วงหน้า เงินสำรอง และขีดจำกัดสถานะเพื่อให้ตัดสินใจจากหลักฐานยามกดดัน",
        "Panic selling", "การขายด้วยความตื่นตระหนก", "Fear-led selling without a structured reassessment.", "การขายที่ขับเคลื่อนด้วยความกลัวโดยไม่ประเมินใหม่อย่างมีโครงสร้าง",
    ),
    _lesson(
        "risk_behavior", "confirmation_bias", "Confirmation bias", "อคติยืนยันความเชื่อ",
        "Confirmation bias makes people seek, remember, and trust evidence that supports an existing belief while discounting contrary facts. More research can increase confidence without improving accuracy if sources are one-sided.",
        "อคติยืนยันความเชื่อทำให้ค้นหา จำ และเชื่อหลักฐานที่สนับสนุนความคิดเดิม พร้อมลดน้ำหนักข้อเท็จจริงที่ขัดกัน การค้นมากขึ้นอาจเพิ่มความมั่นใจโดยไม่เพิ่มความถูกต้องหากแหล่งข้อมูลด้านเดียว",
        "Write what would disprove the thesis and deliberately inspect credible opposing evidence before acting.",
        "เขียนสิ่งที่จะหักล้างสมมติฐานและตั้งใจตรวจหลักฐานฝั่งตรงข้ามที่น่าเชื่อถือก่อนลงมือ",
        "Disconfirming evidence", "หลักฐานหักล้าง", "Credible information that challenges a current belief.", "ข้อมูลที่น่าเชื่อถือซึ่งท้าทายความเชื่อปัจจุบัน",
    ),
    _lesson(
        "risk_behavior", "recency_bias", "Recency bias", "อคติจากเหตุการณ์ล่าสุด",
        "Recency bias gives recent events excessive weight. A short boom can make risk seem absent, while a recent crash can make long-term recovery or variation seem impossible.",
        "อคติจากเหตุการณ์ล่าสุดให้น้ำหนักช่วงใกล้ปัจจุบันมากเกิน ช่วงขึ้นสั้นทำให้ดูเหมือนไม่มีความเสี่ยง ส่วนวิกฤตล่าสุดทำให้การฟื้นหรือความหลากหลายระยะยาวดูเป็นไปไม่ได้",
        "Use multiple market conditions and a horizon matching the decision rather than projecting the latest period unchanged.",
        "ใช้ข้อมูลหลายสภาวะตลาดและช่วงเวลาที่ตรงกับการตัดสินใจ ไม่ลากช่วงล่าสุดไปข้างหน้าเหมือนเดิม",
        "Recency bias", "อคติจากเหตุการณ์ล่าสุด", "Overweighting recent information relative to broader evidence.", "การให้น้ำหนักข้อมูลล่าสุดมากเกินเมื่อเทียบกับหลักฐานกว้าง",
    ),
    _lesson(
        "risk_behavior", "overconfidence", "Overconfidence", "ความมั่นใจเกินจริง",
        "Overconfidence appears as overly narrow forecasts, excessive trading, high concentration, or attributing luck to skill. A winning result does not reveal how much uncertainty or hidden risk was present.",
        "ความมั่นใจเกินจริงปรากฏผ่านคาดการณ์แคบ ซื้อขายมาก กระจุกตัวสูง หรือมองโชคเป็นฝีมือ ผลลัพธ์ที่ชนะไม่ได้บอกความไม่แน่นอนหรือความเสี่ยงซ่อนที่มีอยู่",
        "Record probabilities, alternatives, costs, and reasons before the outcome, then review process separately from profit.",
        "บันทึกความน่าจะเป็น ทางเลือก ต้นทุน และเหตุผลก่อนรู้ผล แล้วทบทวนกระบวนการแยกจากกำไร",
        "Calibration", "การปรับความมั่นใจ", "How closely stated confidence matches actual outcomes over many decisions.", "ระดับที่ความมั่นใจที่ระบุตรงกับผลจริงในหลายการตัดสินใจ",
    ),
    _lesson(
        "risk_behavior", "scams_misinformation", "Scam and misinformation recognition", "การรู้ทันกลโกงและข้อมูลผิด",
        "Warning signs include guaranteed returns, secrecy, impersonation, fabricated testimonials, pressure, unregistered sellers, unexplained custody, and demands to transfer quickly. Accurate facts can also be arranged misleadingly or be outdated.",
        "สัญญาณเตือนรวมการรับประกันกำไร ความลับ การปลอมตัว รีวิวเท็จ การเร่ง ผู้ขายไม่มีใบอนุญาต การเก็บทรัพย์สินไม่ชัด และการบังคับโอนเร็ว ข้อเท็จจริงที่ถูกต้องก็อาจถูกจัดให้เข้าใจผิดหรือล้าสมัย",
        "Stop, preserve evidence, verify identities and claims independently through official channels, and never let urgency replace verification.",
        "หยุด เก็บหลักฐาน ตรวจตัวตนและคำกล่าวอ้างอย่างอิสระผ่านช่องทางทางการ และไม่ให้ความเร่งแทนการตรวจสอบ",
        "Social engineering", "วิศวกรรมสังคม", "Manipulating people into revealing information or transferring assets.", "การชักจูงคนให้เปิดเผยข้อมูลหรือโอนทรัพย์สิน",
    ),

    # Advanced readiness
    _lesson(
        "advanced_readiness", "readiness", "Readiness for complex subjects", "ความพร้อมสำหรับเรื่องซับซ้อน",
        "Readiness means being able to explain the instrument, payoff, maximum and path-dependent loss, liquidity, costs, taxes, counterparty, operational process, and portfolio role without relying on promotional language.",
        "ความพร้อมหมายถึงอธิบายตราสาร รูปแบบผลตอบแทน ขาดทุนสูงสุดและตามเส้นทาง สภาพคล่อง ต้นทุน ภาษี คู่สัญญา ขั้นตอน และบทบาทในพอร์ตได้โดยไม่พึ่งคำโฆษณา",
        "Stay with simpler tools when you cannot independently model adverse scenarios or monitor the obligations involved.",
        "ใช้เครื่องมือเรียบง่ายต่อไปเมื่อยังจำลองสถานการณ์เสียหายหรือดูแลภาระที่เกี่ยวข้องด้วยตนเองไม่ได้",
        "Payoff", "รูปแบบผลตอบแทน", "How an instrument's gain or loss changes under different outcomes.", "วิธีที่กำไรหรือขาดทุนของตราสารเปลี่ยนตามผลลัพธ์ต่าง ๆ",
    ),
    _lesson(
        "advanced_readiness", "complex_mechanics", "Why complex mechanics need more knowledge", "เหตุผลที่กลไกซับซ้อนต้องใช้ความรู้เพิ่ม",
        "Leverage and margin amplify exposure and can force sales; options add expiry and non-linear payoffs; short selling can have open-ended loss and borrowing constraints; crypto can add custody, protocol, venue, and regulatory risks.",
        "เลเวอเรจและมาร์จินขยายความเสี่ยงและอาจบังคับขาย ออปชันมีวันหมดอายุและผลตอบแทนไม่เป็นเส้นตรง ชอร์ตอาจขาดทุนไม่จำกัดและติดข้อจำกัดยืม ส่วนคริปโตเพิ่มความเสี่ยงการเก็บรักษา โปรโตคอล ตลาด และกฎ",
        "Treat each mechanism as a separate curriculum requiring mechanics, failure modes, and operational practice before simulated or real use.",
        "ถือแต่ละกลไกเป็นหลักสูตรแยกที่ต้องเรียนวิธีทำงาน จุดล้มเหลว และการปฏิบัติการก่อนใช้ในแบบจำลองหรือเงินจริง",
        "Leverage", "เลเวอเรจ", "Exposure larger than the capital committed, often created through borrowing or derivatives.", "ความเสี่ยงที่มากกว่าเงินทุนที่ใส่ มักเกิดจากการกู้หรืออนุพันธ์",
    ),
    _lesson(
        "advanced_readiness", "reasons_to_avoid", "Reasons not to use advanced mechanics", "เหตุผลที่จะไม่ใช้กลไกขั้นสูง",
        "Complexity is not a requirement for a sound plan. Advanced products may add fragility, cost, attention demands, tax complexity, behavioral pressure, and losses that arrive faster than a learner can respond.",
        "ความซับซ้อนไม่ใช่ข้อบังคับของแผนที่ดี ผลิตภัณฑ์ขั้นสูงอาจเพิ่มความเปราะ ต้นทุน ภาระติดตาม ภาษี แรงกดดัน และขาดทุนที่เกิดเร็วกว่าผู้เรียนตอบสนองได้",
        "Choose the simplest approach that can plausibly serve the goal; declining a product is a complete and valid decision.",
        "เลือกวิธีเรียบง่ายที่สุดที่ตอบเป้าหมายได้ และการปฏิเสธผลิตภัณฑ์เป็นการตัดสินใจที่สมบูรณ์และถูกต้อง",
        "Complexity risk", "ความเสี่ยงจากความซับซ้อน", "Risk created by misunderstanding or being unable to operate a product reliably.", "ความเสี่ยงจากความไม่เข้าใจหรือไม่สามารถใช้ผลิตภัณฑ์ได้อย่างน่าเชื่อถือ",
    ),
    _lesson(
        "advanced_readiness", "personal_advice", "Recognizing personal financial advice", "การรู้จักคำแนะนำการเงินเฉพาะบุคคล",
        "General education explains concepts and trade-offs without deciding for a person. Personal advice applies a recommendation to someone's finances, goals, obligations, tax situation, risk capacity, and jurisdiction.",
        "ความรู้ทั่วไปอธิบายแนวคิดและข้อแลกเปลี่ยนโดยไม่ตัดสินแทนบุคคล คำแนะนำเฉพาะบุคคลนำข้อเสนอไปใช้กับฐานะ เป้าหมาย ภาระ ภาษี ความสามารถรับความเสี่ยง และเขตอำนาจของคนนั้น",
        "Treat instructions using words such as ‘you should buy’ or exact personal allocations as advice claims requiring context, qualifications, conflicts, and regulatory checks.",
        "มองคำสั่งเช่น ‘คุณควรซื้อ’ หรือสัดส่วนเฉพาะตัวว่าเป็นคำแนะนำที่ต้องตรวจบริบท คุณสมบัติ ผลประโยชน์ทับซ้อน และกฎ",
        "Personal financial advice", "คำแนะนำการเงินเฉพาะบุคคล", "A recommendation applied to an individual's circumstances and objectives.", "ข้อเสนอที่นำไปใช้กับสถานการณ์และเป้าหมายของบุคคล",
    ),
]


# Preserve the meaning of the original seven completion slots as closely as the
# new curriculum allows. Existing learners keep their XP and see their old
# completion attached to a semantic successor instead of an unrelated lesson.
LEGACY_COMPLETION_SUCCESSORS = (
    "saving_vs_investing",
    "scams_misinformation",
    "measuring_performance",
    "risk_capacity_tolerance",
    "diversification",
    "overconfidence",
    "building_first_portfolio",
)
_source_order = {
    lesson["slug"]: position
    for position, lesson in enumerate(LESSONS)
}
_legacy_order = {
    slug: position
    for position, slug in enumerate(LEGACY_COMPLETION_SUCCESSORS)
}
LESSONS.sort(
    key=lambda lesson: (
        0,
        _legacy_order[lesson["slug"]],
    )
    if lesson["slug"] in _legacy_order
    else (1, _source_order[lesson["slug"]])
)


LESSONS_BY_SLUG = {
    lesson["slug"]: number
    for number, lesson in enumerate(LESSONS, start=1)
}


def lesson_numbers_for_group(group_id: str) -> tuple[int, ...]:
    return tuple(
        number
        for number, lesson in enumerate(LESSONS, start=1)
        if lesson["group"] == group_id
    )


def lesson_numbers_for_slugs(*slugs: str) -> tuple[int, ...]:
    return tuple(
        LESSONS_BY_SLUG[slug]
        for slug in slugs
        if slug in LESSONS_BY_SLUG
    )


def lesson_text(lesson: dict, field: str, language: str) -> str:
    language = normalize_language(language)
    key = f"{field}_en" if language == "english" else field
    value = str(lesson.get(key, "") or "").strip()
    if value:
        return value
    return missing_content_marker(
        f"lesson.{lesson.get('slug', 'unknown')}.{field}",
        language,
    )


def lesson_terms(lesson: dict, language: str) -> dict[str, str]:
    language = normalize_language(language)
    key = "terms_en" if language == "english" else "terms"
    terms = lesson.get(key)
    if isinstance(terms, dict) and terms:
        return {
            str(term): str(definition)
            for term, definition in terms.items()
            if str(term).strip() and str(definition).strip()
        }
    marker = missing_content_marker(
        f"lesson.{lesson.get('slug', 'unknown')}.terms",
        language,
    )
    return {marker: marker}


def curriculum_group_text(group_id: str, field: str, language: str) -> str:
    group = CURRICULUM_GROUPS.get(group_id, {})
    language = normalize_language(language)
    suffix = "en" if language == "english" else "th"
    key = "english" if suffix == "en" and field == "title" else "thai" if field == "title" else f"{field}_{suffix}"
    value = str(group.get(key, "") or "").strip()
    if value:
        return value
    return missing_content_marker(f"curriculum_group.{group_id}.{field}", language)


assert len(LESSONS) == 45
assert all(len(lesson_numbers_for_group(group_id)) <= 25 for group_id in CURRICULUM_GROUPS)
