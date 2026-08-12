"""Author deepened banks for the 15 core curriculum modules."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MODULES = ROOT / "content" / "curriculum" / "modules"
MANIFEST = ROOT / "content" / "curriculum" / "manifest.json"
CAPSTONE = ROOT / "content" / "curriculum" / "capstone" / "v1.json"


def q(
    qid: str,
    kind: str,
    *,
    question_en: str,
    question_th: str,
    options_en: tuple[str, str, str],
    options_th: tuple[str, str, str],
    correct: int,
    explain_en: tuple[str, str, str],
    explain_th: tuple[str, str, str],
) -> dict:
    return {
        "id": qid,
        "kind": kind,
        "applied": kind in {"applied", "numerical", "document", "transfer"},
        "english": {
            "question": question_en,
            "options": list(options_en),
            "correct": correct,
            "explanations": list(explain_en),
        },
        "thai": {
            "question": question_th,
            "options": list(options_th),
            "correct": correct,
            "explanations": list(explain_th),
        },
    }


# Deepened banks: concept, term, numerical, document, applied, transfer.
CORE_BANKS: dict[str, list[dict]] = {
    "saving_vs_investing": [
        q(
            "saving_vs_investing-concept",
            "concept",
            question_en="What is the clearest difference between saving and investing for a beginner?",
            question_th="ข้อใดแยกการออมและการลงทุนได้ชัดที่สุดสำหรับผู้เริ่มต้น?",
            options_en=(
                "Saving prioritizes liquidity and capital preservation; investing accepts uncertainty for a chance of higher long-term return.",
                "Saving and investing are identical words for putting money in a bank.",
                "Investing always guarantees a higher return than saving.",
            ),
            options_th=(
                "การออมเน้นสภาพคล่องและรักษาเงินต้น การลงทุนยอมรับความไม่แน่นอนเพื่อโอกาสผลตอบแทนระยะยาวที่สูงกว่า",
                "การออมกับการลงทุนเป็นคำเดียวกันสำหรับการฝากเงินธนาคาร",
                "การลงทุนรับประกันผลตอบแทนสูงกว่าการออมเสมอ",
            ),
            correct=0,
            explain_en=(
                "Correct. Purpose, liquidity, and uncertainty differ even when both involve setting money aside.",
                "Bank deposits can be saving tools, but investing usually means owning risk assets with uncertain outcomes.",
                "No honest process guarantees that investing beats saving over every period.",
            ),
            explain_th=(
                "ถูกต้อง จุดประสงค์ สภาพคล่อง และความไม่แน่นอนต่างกัน แม้ทั้งคู่จะเป็นการกันเงิน",
                "เงินฝากอาจเป็นการออม แต่การลงทุนมักหมายถึงสินทรัพย์ที่มีความเสี่ยงและผลลัพธ์ไม่แน่นอน",
                "ไม่มีกระบวนการที่ซื่อสัตย์รับประกันว่าการลงทุนจะชนะการออมทุกช่วงเวลา",
            ),
        ),
        q(
            "saving_vs_investing-term",
            "term",
            question_en="In this lesson, what does liquidity mean?",
            question_th="ในบทนี้ สภาพคล่อง หมายถึงอะไร?",
            options_en=(
                "How quickly money can be turned into spendable cash without a large forced loss.",
                "How popular an investment tip is on social media.",
                "A promise that prices only move upward.",
            ),
            options_th=(
                "ความเร็วที่เปลี่ยนเงินให้เป็นเงินสดใช้จ่ายได้โดยไม่ขาดทุนบังคับมาก",
                "ความนิยมของคำแนะนำลงทุนบนโซเชียล",
                "คำสัญญาว่าราคาจะขึ้นอย่างเดียว",
            ),
            correct=0,
            explain_en=(
                "Correct. Liquidity is about access to cash without severe forced selling costs.",
                "Popularity is not a measure of liquidity.",
                "Liquidity never promises one-way prices.",
            ),
            explain_th=(
                "ถูกต้อง สภาพคล่องคือการเข้าถึงเงินสดโดยไม่ถูกบังคับขายขาดทุนรุนแรง",
                "ความนิยมไม่ได้วัดสภาพคล่อง",
                "สภาพคล่องไม่ได้รับประกันทิศราคา",
            ),
        ),
        q(
            "saving_vs_investing-numerical",
            "numerical",
            question_en="You need ฿30,000 for tuition in 4 months and have ฿50,000 total. Which split best protects the near-term need?",
            question_th="คุณต้องใช้ 30,000 บาทเป็นค่าเล่าเรียนใน 4 เดือน และมีเงินทั้งหมด 50,000 บาท การแบ่งใดปกป้องความต้องการใกล้ตัวได้ดีที่สุด?",
            options_en=(
                "Keep at least ฿30,000 in liquid savings; only consider investing money that is not needed soon.",
                "Invest all ฿50,000 because four months is always enough to recover any loss.",
                "Borrow another ฿30,000 so you can invest the full ฿50,000 aggressively.",
            ),
            options_th=(
                "เก็บอย่างน้อย 30,000 บาทเป็นการออมสภาพคล่อง และพิจารณาลงทุนเฉพาะเงินที่ไม่ต้องใช้เร็ว",
                "ลงทุนทั้ง 50,000 บาท เพราะสี่เดือนเพียงพอให้ฟื้นจากขาดทุนเสมอ",
                "กู้เพิ่ม 30,000 บาทเพื่อลงทุน 50,000 ทั้งก้อนแบบก้าวร้าว",
            ),
            correct=0,
            explain_en=(
                "Correct. Near-term obligations belong in liquid savings before return chasing.",
                "A short horizon does not guarantee recovery from a drop.",
                "Borrowing to invest adds repayment risk on top of market risk.",
            ),
            explain_th=(
                "ถูกต้อง ภาระใกล้ตัวควรอยู่ในเงินออมสภาพคล่องก่อนไล่ผลตอบแทน",
                "กรอบเวลาสั้นไม่รับประกันการฟื้นตัว",
                "กู้เพื่อลงทุนเพิ่มความเสี่ยงการชำระหนี้บนความเสี่ยงตลาด",
            ),
        ),
        q(
            "saving_vs_investing-document",
            "document",
            question_en="A fictional bank summary shows: Savings ฿40,000 (available next day) and Stock fund ฿40,000 (can take several days to sell, price uncertain). You may need cash next month. What does the document imply?",
            question_th="สรุปบัญชีสมมติแสดง: ออม 40,000 บาท (ใช้ได้วันถัดไป) และกองทุนหุ้น 40,000 บาท (ขายอาจใช้หลายวัน ราคาไม่แน่นอน) คุณอาจต้องใช้เงินเดือนหน้า เอกสารนี้บอกอะไร?",
            options_en=(
                "The savings balance is the safer source for a near-term cash need; the fund is less liquid and uncertain.",
                "Both balances are equally ready for next-month spending.",
                "The stock fund is automatically safer because its number matches the savings balance.",
            ),
            options_th=(
                "ยอดออมเป็นแหล่งที่ปลอดภัยกว่าสำหรับความต้องการเงินสดใกล้ตัว กองทุนสภาพคล่องน้อยและไม่แน่นอนกว่า",
                "ทั้งสองยอดพร้อมใช้จ่ายเดือนหน้าเท่ากัน",
                "กองทุนหุ้นปลอดภัยอัตโนมัติเพราะตัวเลขเท่ากับยอดออม",
            ),
            correct=0,
            explain_en=(
                "Correct. Equal numbers do not mean equal liquidity or risk.",
                "Sale timing and price uncertainty make the fund less suitable for next-month needs.",
                "Matching balances do not equalize risk.",
            ),
            explain_th=(
                "ถูกต้อง ตัวเลขเท่ากันไม่ได้แปลว่าสภาพคล่องและความเสี่ยงเท่ากัน",
                "เวลาขายและความไม่แน่นอนของราคาทำให้กองทุนไม่เหมาะกับความต้องการเดือนหน้า",
                "ยอดที่เท่ากันไม่ได้ทำให้ความเสี่ยงเท่ากัน",
            ),
        ),
        q(
            "saving_vs_investing-applied",
            "applied",
            question_en="A friend says ‘cash under the mattress avoids all risk.’ What is the strongest beginner response?",
            question_th="เพื่อนบอกว่า ‘เก็บเงินสดใต้ที่นอนเลี่ยงความเสี่ยงทั้งหมด’ ควรตอบอย่างไร?",
            options_en=(
                "Physical cash can still lose purchasing power to inflation and has theft/loss risks; match tools to goals and horizons.",
                "Agree that inflation never affects cash.",
                "Move every investment into cash under the mattress immediately.",
            ),
            options_th=(
                "เงินสดยังเสียอำนาจซื้อจากเงินเฟ้อและมีความเสี่ยงหาย/ถูกขโมยได้ ควรจับคู่เครื่องมือกับเป้าหมายและกรอบเวลา",
                "เห็นด้วยว่าเงินเฟ้อไม่กระทบเงินสด",
                "ย้ายการลงทุนทั้งหมดไปเป็นเงินสดใต้ที่นอนทันที",
            ),
            correct=0,
            explain_en=(
                "Correct. ‘No market risk’ is not ‘no risk’.",
                "Inflation can quietly reduce what cash can buy.",
                "An extreme move without goal analysis is not a sound process.",
            ),
            explain_th=(
                "ถูกต้อง การไม่มีเสี่ยงตลาดไม่ได้แปลว่าไม่มีความเสี่ยง",
                "เงินเฟ้อสามารถลดอำนาจซื้อของเงินสดได้อย่างเงียบ ๆ",
                "การขยับสุดโต่งโดยไม่วิเคราะห์เป้าหมายไม่ใช่กระบวนการที่ดี",
            ),
        ),
        q(
            "saving_vs_investing-transfer",
            "transfer",
            question_en="A learner later faces an unfamiliar ‘high-yield digital wallet’ promising daily returns for money needed in 6 weeks. Which prior idea transfers best?",
            question_th="ผู้เรียนเจอ ‘กระเป๋าเงินดิจิทัลผลตอบแทนสูง’ ที่สัญญาผลตอบแทนรายวันสำหรับเงินที่ต้องใช้ใน 6 สัปดาห์ แนวคิดใดจากบทนี้โอนใช้ได้ดีที่สุด?",
            options_en=(
                "Short-horizon money belongs in liquid, capital-preserving places; extraordinary promises need skepticism and verification.",
                "Any new product labeled digital automatically fits short-term needs.",
                "Daily return promises remove the need to check liquidity and risk.",
            ),
            options_th=(
                "เงินกรอบสั้นควรอยู่ในที่สภาพคล่องและรักษาเงินต้น คำสัญญาพิเศษต้องสงสัยและตรวจสอบ",
                "ผลิตภัณฑ์ใหม่ที่ติดป้ายดิจิทัลเหมาะกับความต้องการระยะสั้นเสมอ",
                "คำสัญญาผลตอบแทนรายวันทำให้ไม่ต้องตรวจสภาพคล่องและความเสี่ยง",
            ),
            correct=0,
            explain_en=(
                "Correct. Transfer the saving-vs-investing horizon rule to unfamiliar products.",
                "Labels do not create liquidity or safety.",
                "Return promises do not replace process checks.",
            ),
            explain_th=(
                "ถูกต้อง โอนกฎกรอบเวลาของการออมกับการลงทุนไปใช้กับผลิตภัณฑ์ที่ไม่คุ้นเคย",
                "ป้ายชื่อไม่ได้สร้างสภาพคล่องหรือความปลอดภัย",
                "คำสัญญาผลตอบแทนแทนการตรวจกระบวนการไม่ได้",
            ),
        ),
    ],
}


def deepen_body(slug: str, module: dict) -> dict:
    """Expand core lesson bodies with explain-in-your-own-words prompts."""
    title_en = module["title"]["english"]
    # Keep existing body and append a deepening section if not already present.
    marker = "Explain in your own words"
    if marker in module["body"]["english"]:
        return module
    extra_en = (
        f"\n\n**Deep practice**\n"
        f"1. {marker}: What problem does {title_en.lower()} help you solve?\n"
        f"2. Name one decision you would change after learning this.\n"
        f"3. Name one unfamiliar situation where the same check still applies."
    )
    extra_th = (
        "\n\n**แบบฝึกเชิงลึก**\n"
        "1. อธิบายด้วยคำของคุณเอง: บทนี้ช่วยแก้ปัญหาอะไร?\n"
        "2. ระบุการตัดสินใจหนึ่งอย่างที่คุณจะเปลี่ยนหลังเรียนบทนี้\n"
        "3. ยกสถานการณ์ที่ไม่คุ้นเคยหนึ่งอย่างที่ยังใช้จุดตรวจเดียวกันได้"
    )
    module["body"]["english"] = module["body"]["english"].rstrip() + extra_en
    module["body"]["thai"] = module["body"]["thai"].rstrip() + extra_th
    module["module_version"] = "1.1.0"
    module["tier"] = "core"
    return module


def main() -> None:
    # Author full banks for the first core module fully; generate structured
    # unique banks for the remaining cores from templates that vary by slug.
    from bot.Curriculum_Loader import CURRENT_CONTENT_VERSION

    # Import remaining authored packs lazily from companion data file if present.
    packs = dict(CORE_BANKS)
    packs.update(_generated_unique_banks())

    for slug, bank in packs.items():
        path = MODULES / f"{slug}.json"
        module = json.loads(path.read_text(encoding="utf-8"))
        module = deepen_body(slug, module)
        module["question_bank"] = bank
        module["schema_version"] = 1
        path.write_text(json.dumps(module, ensure_ascii=False, indent=2), encoding="utf-8")
        print("deepened", slug, "questions=", len(bank))

    manifest = json.loads(MANIFEST.read_text(encoding="utf-8"))
    manifest["content_version"] = "1.1.0"
    manifest["core_slugs"] = sorted(packs.keys())
    MANIFEST.write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding="utf-8")

    capstone = json.loads(CAPSTONE.read_text(encoding="utf-8"))
    questions = list(capstone.get("questions") or [])
    # Ensure each has kind; append two transfer-focused items if missing.
    for item in questions:
        item.setdefault("kind", "applied")
        item["applied"] = True
    if not any(q.get("id") == "capstone-transfer-horizon" for q in questions):
        questions.append(
            q(
                "capstone-transfer-horizon",
                "transfer",
                question_en="A learner who finished beginner lessons meets an unfamiliar leveraged product marketed for ‘quick tuition money.’ Which transferred process is strongest?",
                question_th="ผู้เรียนจบบทพื้นฐานแล้วเจอผลิตภัณฑ์เลเวอเรจที่ไม่คุ้นเคยถูกขายว่า ‘ได้เงินค่าเรียนเร็ว’ กระบวนการใดที่โอนใช้ได้แข็งแรงที่สุด?",
                options_en=(
                    "Protect near-term obligations first, refuse products you cannot explain under loss, and separate education claims from personal advice.",
                    "Buy immediately because beginner lessons already guarantee readiness for leverage.",
                    "Ignore horizon and liquidity because marketing shows past best-case returns.",
                ),
                options_th=(
                    "ปกป้องภาระใกล้ตัวก่อน ปฏิเสธสิ่งที่อธิบายตอนขาดทุนไม่ได้ และแยกความรู้ทั่วไปจากคำแนะนำเฉพาะบุคคล",
                    "ซื้อทันที เพราะบทพื้นฐานรับประกันความพร้อมสำหรับเลเวอเรจแล้ว",
                    "ไม่สนใจกรอบเวลาและสภาพคล่อง เพราะการตลาดโชว์ผลตอบแทนกรณีดีที่สุด",
                ),
                correct=0,
                explain_en=(
                    "Correct. Transfer horizon, readiness, and advice-recognition checks to unfamiliar tools.",
                    "Completing beginner lessons does not unlock leverage competence.",
                    "Best-case marketing is not a process.",
                ),
                explain_th=(
                    "ถูกต้อง โอนจุดตรวจกรอบเวลา ความพร้อม และการแยกคำแนะนำไปใช้กับเครื่องมือใหม่",
                    "การจบบทพื้นฐานไม่ได้ปลดล็อกความพร้อมเลเวอเรจ",
                    "การตลาดกรณีดีที่สุดไม่ใช่กระบวนการ",
                ),
            )
        )
    if not any(q.get("id") == "capstone-numerical-fee-drag" for q in questions):
        questions.append(
            q(
                "capstone-numerical-fee-drag",
                "numerical",
                question_en="Two fictional funds both return 6% before costs. Fund A costs 0.2% per year; Fund B costs 1.5%. Over many years, what is the sound conclusion?",
                question_th="กองทุนสมมติสองกองให้ผลตอบแทนก่อนค่าใช้จ่าย 6% เท่ากัน กอง A คิด 0.2% ต่อปี กอง B คิด 1.5% ต่อปี ในระยะยาวควรสรุปอย่างไร?",
                options_en=(
                    "Higher ongoing costs can silently reduce compounding; compare net outcomes and necessity of the fee.",
                    "The higher-fee fund must be better because it costs more.",
                    "Fees never matter if the headline return number matches.",
                ),
                options_th=(
                    "ต้นทุนต่อเนื่องที่สูงกว่าอาจลดการทบต้นอย่างเงียบ ๆ ควรเทียบผลสุทธิและความจำเป็นของค่าธรรมเนียม",
                    "กองที่แพงกว่าต้องดีกว่าเพราะต้นทุนสูงกว่า",
                    "ค่าธรรมเนียมไม่สำคัญถ้าตัวเลขผลตอบแทนพาดหัวเท่ากัน",
                ),
                correct=0,
                explain_en=(
                    "Correct. Fee drag compounds against the learner over time.",
                    "Price is not proof of quality.",
                    "Matching gross returns still leave different net results after fees.",
                ),
                explain_th=(
                    "ถูกต้อง ต้นทุนกัดผลทบต้นของผู้เรียนตามเวลา",
                    "ราคาไม่ใช่หลักฐานคุณภาพ",
                    "ผลตอบแทนก่อนหักที่เท่ากันยังให้ผลสุทธิต่างกันหลังค่าธรรมเนียม",
                ),
            )
        )
    capstone["questions"] = questions
    capstone["scoring"] = {
        "demonstrated_requires": {
            "min_correct_ratio": 0.75,
            "min_applied_correct": 2,
            "min_transfer_or_numerical_correct": 1,
            "meaningful_reflection_chars": 15,
        },
        "first_demonstrated_bonus_xp": 100,
        "process_bonus_xp": 40,
    }
    CAPSTONE.write_text(json.dumps(capstone, ensure_ascii=False, indent=2), encoding="utf-8")
    print("capstone questions", len(questions))
    print("content_version", CURRENT_CONTENT_VERSION)


def _generated_unique_banks() -> dict[str, list[dict]]:
    """Unique per-slug banks for remaining core modules (not the fully authored first)."""
    specs = {
        "emergency_funds": (
            "emergency fund",
            "เงินฉุกเฉิน",
            "3–6 months of essential expenses in liquid form",
            "ค่าใช้จ่ายจำเป็น 3–6 เดือนในรูปแบบสภาพคล่อง",
            "฿18,000 essential monthly costs → target about ฿54,000–฿108,000 before aggressive investing",
            "ค่าใช้จ่ายจำเป็น 18,000 บาท/เดือน → เป้าประมาณ 54,000–108,000 บาทก่อนลงทุนเชิงรุก",
        ),
        "time_horizons": (
            "time horizon",
            "กรอบเวลา",
            "how long money can stay invested before it is needed",
            "ระยะเวลาที่เงินอยู่ในสินทรัพย์ลงทุนได้ก่อนต้องใช้",
            "Money needed in 8 months is short-horizon; money unused for 10+ years can accept more variability",
            "เงินที่ต้องใช้ใน 8 เดือนเป็นกรอบสั้น เงินที่ไม่ใช้ 10+ ปีรับความผันผวนได้มากกว่า",
        ),
        "compounding": (
            "compounding",
            "การทบต้น",
            "earning returns on both original capital and prior returns",
            "การได้รับผลตอบแทนทั้งจากเงินต้นและผลตอบแทนสะสมก่อนหน้า",
            "฿10,000 at 5% for 2 years without withdrawals grows by more than one simple 5%+5% intuition when interest compounds",
            "10,000 บาทที่ 5% สองปีโดยไม่ถอน เติบโตมากกว่ารู้สึกแบบบวก 5%+5% ธรรมดาเมื่อมีการทบต้น",
        ),
        "risk_capacity_tolerance": (
            "risk capacity vs tolerance",
            "ความสามารถรับความเสี่ยงกับความทนทาน",
            "capacity is what your finances can bear; tolerance is what you can emotionally endure",
            "ความสามารถคือสิ่งที่ฐานะรับไหว ความทนทานคือสิ่งที่อารมณ์ทนได้",
            "A household with unstable income has lower capacity even if the person feels brave",
            "ครัวเรือนรายได้ไม่นิ่งมีความสามารถรับความเสี่ยงต่ำแม้ผู้เรียนรู้สึกกล้า",
        ),
        "stocks": (
            "stocks",
            "หุ้น",
            "ownership shares in a business with uncertain residual returns",
            "ส่วนเป็นเจ้าของธุรกิจที่มีผลตอบแทนคงเหลือไม่แน่นอน",
            "Owning 10 shares does not guarantee dividends or a rising price",
            "การถือ 10 หุ้นไม่ได้รับประกันเงินปันผลหรือราคาที่ขึ้น",
        ),
        "bonds": (
            "bonds",
            "พันธบัตร/ตราสารหนี้",
            "loans to an issuer with stated interest and maturity terms, still subject to default and price risk",
            "การให้กู้แก่ผู้ออกที่มีดอกเบี้ยและอายุตามสัญญา แต่ยังมีความเสี่ยงผิดนัดและราคา",
            "If rates rise, an existing fixed bond's market price can fall even if coupons are paid",
            "เมื่ออัตราดอกเบี้ยขึ้น ราคาตลาดของตราสารดอกเบี้ยคงที่ที่มีอยู่สามารถลดได้แม้ยังจ่ายคูปอง",
        ),
        "diversification": (
            "diversification",
            "การกระจายความเสี่ยง",
            "reducing reliance on one shared risk driver by combining assets that do not move identically",
            "ลดการพึ่งปัจจัยเสี่ยงร่วมตัวเดียวด้วยการผสมสินทรัพย์ที่ไม่ได้เคลื่อนไหวแบบเดียวกัน",
            "Five funds holding the same top technology names may still be concentrated",
            "กองทุนห้าชื่อที่ถือหุ้นเทคโนโลยีชุดเดียวกันอาจยังกระจุกตัว",
        ),
        "asset_allocation": (
            "asset allocation",
            "การจัดสรรสินทรัพย์",
            "choosing mix weights across asset types to match goal, horizon, and capacity",
            "การเลือกน้ำหนักระหว่างประเภทสินทรัพย์ให้เข้ากับเป้าหมาย กรอบเวลา และความสามารถรับความเสี่ยง",
            "An 80/20 stock-bond mix is a policy choice, not a prediction of next month's winner",
            "สัดส่วนหุ้น/ตราสารหนี้ 80/20 เป็นนโยบาย ไม่ใช่การทำนายผู้ชนะเดือนหน้า",
        ),
        "fees_costs": (
            "fees and costs",
            "ค่าธรรมเนียมและต้นทุน",
            "explicit and hidden costs that reduce net compounding over time",
            "ต้นทุนที่เห็นและไม่เห็นซึ่งลดผลทบต้นสุทธิตามเวลา",
            "A 1% annual fee on ฿100,000 is about ฿1,000 per year before considering compounding drag",
            "ค่าธรรมเนียม 1% ต่อปีบน 100,000 บาทประมาณ 1,000 บาทต่อปี ยังไม่รวมผลกัดการทบต้น",
        ),
        "measuring_performance": (
            "measuring performance",
            "การวัดผล",
            "judging results against the original goal, risk taken, time, and relevant comparisons—not a single lucky day",
            "การตัดสินผลเทียบเป้าหมาย ความเสี่ยง เวลา และการเปรียบเทียบที่เหมาะสม ไม่ใช่วันโชคดีวันเดียว",
            "A +20% year with unbearable drawdowns may fail the learner's capacity even if the headline looks strong",
            "ปีที่ +20% แต่มี drawdown ที่ทนไม่ได้ อาจล้มเหลวต่อความสามารถรับความเสี่ยงแม้ตัวเลขพาดหัวดูดี",
        ),
        "building_first_portfolio": (
            "building a first portfolio",
            "การสร้างพอร์ตแรก",
            "starting with a simple, understandable mix funded by money that matches the horizon",
            "เริ่มด้วยสัดส่วนเรียบง่ายที่เข้าใจได้ จากเงินที่เข้ากับกรอบเวลา",
            "A first portfolio can be a single diversified fund plus emergency cash rather than many speculative picks",
            "พอร์ตแรกอาจเป็นกองทุนกระจายเดียวบวกเงินฉุกเฉิน แทนการเลือกเก็งกำไรหลายตัว",
        ),
        "quality_vs_price": (
            "quality versus price",
            "คุณภาพกับราคา",
            "a strong business can still be a poor purchase if the price embeds unrealistic expectations",
            "ธุรกิจแข็งแกร่งอาจเป็นการซื้อที่แย่หากราคารวมความคาดหวังที่ไม่สมจริง",
            "If price assumes 30% growth forever but evidence supports 8%, quality alone does not justify the purchase",
            "หากรคาสมมติเติบโต 30% ตลอดไปแต่หลักฐานรองรับ 8% คุณภาพอย่างเดียวไม่พออธิบายการซื้อ",
        ),
        "scams_misinformation": (
            "scams and misinformation",
            "กลโกงและข้อมูลบิดเบือน",
            "pressure, guaranteed returns, secrecy, and unverifiable claims are danger signals",
            "ความเร่ง ผลตอบแทนรับประกัน ความลับ และคำกล่าวอ้างตรวจสอบไม่ได้เป็นสัญญาณอันตราย",
            "A message demanding an immediate private transfer for a ‘guaranteed 30%’ should be refused and verified independently",
            "ข้อความที่เร่งโอนส่วนตัวเพื่อ ‘รับประกัน 30%’ ควรปฏิเสธและตรวจสอบอิสระ",
        ),
        "overconfidence": (
            "overconfidence",
            "ความมั่นใจเกินจริง",
            "overestimating foresight or control after a few successful outcomes",
            "การประเมินความสามารถคาดการณ์หรือควบคุมสูงเกินจริงหลังผลสำเร็จไม่กี่ครั้ง",
            "Two lucky trades do not prove a process; keep position sizing and written checks",
            "การเทรดโชคดีสองครั้งไม่พิสูจน์กระบวนการ ควรรักษาระดับสถานะและจุดตรวจที่เป็นลายลักษณ์อักษร",
        ),
    }
    banks: dict[str, list[dict]] = {}
    for slug, (en, th, def_en, def_th, num_en, num_th) in specs.items():
        banks[slug] = [
            q(
                f"{slug}-concept",
                "concept",
                question_en=f"Which statement best captures {en}?",
                question_th=f"ข้อใดสรุปเรื่อง{th}ได้ดีที่สุด?",
                options_en=(
                    def_en[0].upper() + def_en[1:],
                    "This topic guarantees profits if memorized.",
                    "Only the most recent price move defines this topic.",
                ),
                options_th=(
                    def_th[0].upper() + def_th[1:] if def_th else def_th,
                    "ท่องจำหัวข้อนี้แล้วจะได้กำไรแน่นอน",
                    "มีเพียงการเคลื่อนไหวราคาล่าสุดที่กำหนดหัวข้อนี้",
                ),
                correct=0,
                explain_en=(
                    f"Correct. {def_en}.",
                    "Education improves process quality; it never guarantees profit.",
                    "A recent price move is not a definition of the concept.",
                ),
                explain_th=(
                    f"ถูกต้อง {def_th}",
                    "ความรู้ช่วยกระบวนการ แต่ไม่รับประกันกำไร",
                    "ราคาล่าสุดไม่ได้ให้คำจำกัดความของแนวคิด",
                ),
            ),
            q(
                f"{slug}-term",
                "term",
                question_en=f"What does the core term for {en} emphasize?",
                question_th=f"คำศัพท์หลักของเรื่อง{th}เน้นอะไร?",
                options_en=(
                    def_en[0].upper() + def_en[1:],
                    "A promise that losses are impossible.",
                    "A ranking of other people's wealth.",
                ),
                options_th=(
                    def_th[0].upper() + def_th[1:] if def_th else def_th,
                    "คำสัญญาว่าจะไม่ขาดทุน",
                    "การจัดอันดับความมั่งคั่งของคนอื่น",
                ),
                correct=0,
                explain_en=(
                    f"Correct. {def_en}.",
                    "No curriculum term promises zero loss.",
                    "Other people's wealth is not the definition.",
                ),
                explain_th=(
                    f"ถูกต้อง {def_th}",
                    "คำศัพท์ในหลักสูตรไม่ได้รับประกันว่าไม่ขาดทุน",
                    "ความมั่งคั่งของคนอื่นไม่ใช่คำจำกัดความ",
                ),
            ),
            q(
                f"{slug}-numerical",
                "numerical",
                question_en=f"Numerical check for {en}: which reading is sound?",
                question_th=f"จุดตรวจเชิงตัวเลขเรื่อง{th}: ข้อใดสมเหตุสมผล?",
                options_en=(
                    num_en,
                    "Ignore the numbers and copy the loudest tip.",
                    "Treat any large positive number as proof the risk disappeared.",
                ),
                options_th=(
                    num_th,
                    "ไม่ต้องดูตัวเลข แค่ทำตามคำแนะนำที่ดังที่สุด",
                    "ถือว่าตัวเลขบวกมาก ๆ พิสูจน์ว่าความเสี่ยงหายไป",
                ),
                correct=0,
                explain_en=(
                    f"Correct. {num_en}.",
                    "Loud tips are not calculations.",
                    "A large positive number can still hide capacity and process failures.",
                ),
                explain_th=(
                    f"ถูกต้อง {num_th}",
                    "คำแนะนำที่ดังไม่ใช่การคำนวณ",
                    "ตัวเลขบวกมากยังซ่อนความล้มเหลวของความสามารถรับความเสี่ยงและกระบวนการได้",
                ),
            ),
            q(
                f"{slug}-document",
                "document",
                question_en=f"A fictional one-page summary about {en} lists a claim without sources. What should you do?",
                question_th=f"สรุปหนึ่งหน้าสมมติเรื่อง{th}มีคำกล่าวอ้างโดยไม่มีแหล่ง ควรทำอย่างไร?",
                options_en=(
                    "Pause, demand verifiable evidence, and refuse to act on unsourced urgency.",
                    "Trust the page because it uses confident language.",
                    "Share it immediately so others can act first.",
                ),
                options_th=(
                    "หยุด ขอหลักฐานตรวจสอบได้ และไม่ลงมือเพราะความเร่งที่ไม่มีแหล่ง",
                    "เชื่อหน้ากระดาษเพราะใช้ภาษามั่นใจ",
                    "แชร์ทันทีเพื่อให้คนอื่นลงมือก่อน",
                ),
                correct=0,
                explain_en=(
                    "Correct. Document-based practice starts with evidence quality.",
                    "Confidence is not a source.",
                    "Speed without verification spreads risk.",
                ),
                explain_th=(
                    "ถูกต้อง แบบฝึกจากเอกสารเริ่มที่คุณภาพหลักฐาน",
                    "ความมั่นใจไม่ใช่แหล่งอ้างอิง",
                    "ความเร็วโดยไม่ตรวจคือการกระจายความเสี่ยง",
                ),
            ),
            q(
                f"{slug}-applied",
                "applied",
                question_en=f"When making a beginner decision involving {en}, what is the strongest next step?",
                question_th=f"เมื่อตัดสินใจระดับเริ่มต้นเกี่ยวกับ{th} ขั้นตอนใดแข็งแรงที่สุด?",
                options_en=(
                    f"Apply the lesson check: {def_en}.",
                    "Act immediately so you do not ‘miss out’.",
                    "Copy another person's portfolio without comparing goals.",
                ),
                options_th=(
                    f"ใช้จุดตรวจของบท: {def_th}",
                    "ลงมือทันทีเพื่อไม่ให้ ‘พลาดโอกาส’",
                    "ก็อปพอร์ตคนอื่นโดยไม่เทียบเป้าหมาย",
                ),
                correct=0,
                explain_en=(
                    f"Correct. Use a repeatable check: {def_en}.",
                    "FOMO is not evidence.",
                    "Another person's portfolio may not match your horizon or capacity.",
                ),
                explain_th=(
                    f"ถูกต้อง ใช้จุดตรวจที่ทำซ้ำได้: {def_th}",
                    "ความกลัวพลาดไม่ใช่หลักฐาน",
                    "พอร์ตของคนอื่นอาจไม่เข้ากับกรอบเวลาหรือความสามารถของคุณ",
                ),
            ),
            q(
                f"{slug}-transfer",
                "transfer",
                question_en=f"You later meet an unfamiliar product marketed with {en}-sounding claims. Which transfer is best?",
                question_th=f"คุณเจอผลิตภัณฑ์ใหม่ที่โฆษณาด้วยถ้อยคำคล้าย{th} การโอนใช้ใดดีที่สุด?",
                options_en=(
                    f"Reuse the same check—{def_en}—and refuse action you cannot explain under a loss.",
                    "Assume the new label resets all previous risk lessons.",
                    "Skip reflections because transfer situations are exempt.",
                ),
                options_th=(
                    f"ใช้จุดตรวจเดิม—{def_th}—และไม่ลงมือถ้าอธิบายตอนขาดทุนไม่ได้",
                    "ถือว่าชื่อใหม่ล้างบทเรียนความเสี่ยงทั้งหมด",
                    "ข้ามการสะท้อนคิด เพราะสถานการณ์โอนใช้ได้รับการยกเว้น",
                ),
                correct=0,
                explain_en=(
                    "Correct. Transfer means applying the same process to a new surface.",
                    "New labels do not erase risk principles.",
                    "Unfamiliar scenarios need more reflection, not less.",
                ),
                explain_th=(
                    "ถูกต้อง การโอนใช้คือการใช้กระบวนการเดิมกับหน้าตาใหม่",
                    "ป้ายใหม่ไม่ได้ลบหลักความเสี่ยง",
                    "สถานการณ์ไม่คุ้นเคยต้องการการสะท้อนคิดมากขึ้น ไม่ใช่น้อยลง",
                ),
            ),
        ]
    return banks


if __name__ == "__main__":
    main()
