"""Educational staging helpers for Priority 18 simulation learning."""

from __future__ import annotations

from typing import Iterable

from .Localization import normalize_language


def fictional_data_label(language: object = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return "ข้อมูลสมมติ — เพื่อการศึกษาเท่านั้น ไม่ใช่ราคาหรือข่าวจริง"
    return "FICTIONAL DATA — educational simulation only; not real prices or news"


def fictional_chart_watermark(language: object = "english") -> str:
    language = normalize_language(language)
    return "ข้อมูลสมมติ" if language == "thai" else "FICTIONAL DATA"


def pre_decision_checklist(language: object = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return (
            "1) ข้อเท็จจริงของบริษัทที่รู้แล้วคืออะไร?\n"
            "2) ภาวะตลาดอาจช่วยหรือกดดันอย่างไร?\n"
            "3) ถ้าคิดผิด ผลเสียที่ยอมรับได้คืออะไร?\n"
            "4) ต้องการข้อมูลเพิ่มก่อนตัดสินใจหรือไม่?"
        )
    return (
        "1) What company fact do you already know?\n"
        "2) How might the market condition help or hurt?\n"
        "3) What downside can you accept if you are wrong?\n"
        "4) Do you need more information before deciding?"
    )


def scenario_vs_portfolio_text(
    holdings_count: int,
    language: object = "english",
) -> str:
    language = normalize_language(language)
    count = max(0, int(holdings_count))
    if language == "thai":
        holdings = (
            f"พอร์ตปัจจุบันมี {count} รายการถือครองที่บันทึกไว้"
            if count
            else "พอร์ตปัจจุบันยังไม่มีรายการถือครองที่บันทึกไว้"
        )
        return (
            "**สถานะในสถานการณ์:** ชั่วคราวสำหรับรอบ 5 วันนี้เท่านั้น "
            "การซื้อหรือพักเงินสดในแบบฝึกนี้ไม่สร้างหรือลบการถือครองในพอร์ต\n"
            f"**การถือครองในพอร์ต:** {holdings} — จัดการแยกที่ `/portfolio`"
        )
    holdings = (
        f"Your portfolio currently has {count} saved holding(s)"
        if count
        else "Your portfolio currently has no saved holdings"
    )
    return (
        "**Scenario position:** temporary for this five-day exercise only. "
        "Buy or Stay in Cash here does not create or remove a portfolio holding.\n"
        f"**Portfolio holdings:** {holdings} — manage them separately in `/portfolio`"
    )


def analysis_access_notice(language: object = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return (
            "\n\nการขอข้อมูลเพิ่มและการดูคำอธิบายเชิงลึก **ไม่มีค่าธรรมเนียมเงินจำลอง** "
            "เพราะการหาข้อมูลเป็นส่วนสำคัญของการเรียนรู้ "
            "ต้นทุนจำลองจะเกิดเฉพาะเมื่อเลือกซื้อและมีค่าคอมมิชชัน สเปรด หรือ slippage"
        )
    return (
        "\n\nRequesting more information and opening a deeper explanation "
        "**does not charge simulated cash**, because seeking evidence is part of learning. "
        "Simulated costs apply only if you Buy (commission, spread, or slippage)."
    )


def plain_cost_explanations(
    costs: dict | None,
    choice: str,
    language: object = "english",
) -> str:
    language = normalize_language(language)
    costs = costs or {}
    choice_key = str(choice or "").strip().lower()
    if choice_key in {"hold", "stay in cash", "cash"}:
        if language == "thai":
            return (
                "พักเงินสด: ไม่มีค่าคอมมิชชัน สเปรด หรือ slippage "
                "เพราะไม่ได้เปิดสถานะซื้อในตลาดจำลอง"
            )
        return (
            "Stay in Cash: no commission, spread, or slippage, "
            "because no simulated long position was opened."
        )

    commission = float(costs.get("commission", 0.0) or 0.0)
    spread = float(costs.get("spread", 0.0) or 0.0)
    slippage = float(costs.get("slippage", 0.0) or 0.0)
    total = float(costs.get("total", commission + spread + slippage) or 0.0)
    if language == "thai":
        return (
            f"• ค่าคอมมิชชัน (${commission:,.2f}): ค่าดำเนินการซื้อขายจำลอง\n"
            f"• สเปรด (${spread:,.2f}): ช่องว่างราคาระหว่างซื้อกับขายที่ทำให้ต้นทุนสูงขึ้นเล็กน้อย\n"
            f"• Slippage (${slippage:,.2f}): ราคาที่ได้จริงอาจต่างจากราคาที่คาดไว้เล็กน้อย\n"
            f"รวมต้นทุนจำลอง: ${total:,.2f}\n"
            "การอ่านข่าวหรือขอคำอธิบายเพิ่มไม่มีค่าธรรมเนียม"
        )
    return (
        f"• Commission (${commission:,.2f}): a simulated brokerage handling cost\n"
        f"• Spread (${spread:,.2f}): the buy/sell price gap that adds a small cost\n"
        f"• Slippage (${slippage:,.2f}): the filled price can differ slightly from the expected price\n"
        f"Total simulated costs: ${total:,.2f}\n"
        "Reading news or opening a deeper explanation has no fee."
    )


def movement_timeline(
    daily_returns: Iterable[float],
    events: Iterable[dict] | None,
    language: object = "english",
    *,
    compact: bool = False,
) -> str:
    language = normalize_language(language)
    returns = [float(value) for value in daily_returns or []]
    event_by_day = {
        int(event.get("day", 0)): event
        for event in (events or [])
        if isinstance(event, dict) and int(event.get("day", 0)) > 0
    }
    lines: list[str] = []
    for day, day_return in enumerate(returns, start=1):
        event = event_by_day.get(day)
        move = f"{day_return * 100:+.2f}%"
        if event:
            label = (
                event.get("label")
                if language == "thai"
                else event.get("label_english", event.get("label", ""))
            )
            if compact:
                lines.append(f"D{day} {move} — {label}")
            elif language == "thai":
                lines.append(f"วันที่ {day}: ราคาเคลื่อน {move} เพราะ {label}")
            else:
                lines.append(f"Day {day}: price moved {move} because {label}")
        elif compact:
            lines.append(f"D{day} {move}")
        elif language == "thai":
            lines.append(f"วันที่ {day}: ราคาเคลื่อน {move} จากสัญญาณตลาดทั่วไป")
        else:
            lines.append(f"Day {day}: price moved {move} from ordinary market noise")
    if not lines:
        return (
            "ไม่มีเส้นทางรายวันสำหรับรอบนี้"
            if language == "thai"
            else "No daily path is available for this round."
        )
    if compact:
        return " | ".join(lines)
    return "\n".join(f"• {line}" for line in lines)


def reasoning_comparison(
    learner_reason: object,
    events: Iterable[dict] | None,
    choice: str,
    language: object = "english",
    *,
    correct_action: str | None = None,
) -> str:
    """Compare the learner's pre-decision reason with later events.

    ``correct_action`` is accepted only for backward-compatible call sites and
    is intentionally ignored so the bot never grades a single Buy/Hold answer.
    """
    _ = correct_action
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
        if language == "thai" and str(choice).strip().lower() in {"hold", "stay in cash"}
        else "Stay in Cash"
        if str(choice).strip().lower() in {"hold", "stay in cash"}
        else str(choice)
    )
    if not reason:
        if language == "thai":
            return (
                f"คุณเลือก **{display_choice}** โดยยังไม่ได้บันทึกเหตุผล\n"
                f"สิ่งที่เกิดหลังตัดสินใจ: {later}\n"
                "ครั้งหน้าลองเขียนเหตุผลสั้น ๆ ก่อนเลือก เพื่อเทียบกับเหตุการณ์จริงของรอบ"
            )
        return (
            f"You chose **{display_choice}** without a saved reason.\n"
            f"What happened afterward: {later}\n"
            "Next time, write a short reason before choosing so you can compare it with the round's events."
        )
    if language == "thai":
        return (
            f"**เหตุผลของคุณก่อนผลลัพธ์:** {reason}\n"
            f"**สิ่งที่เกิดหลังตัดสินใจ:** {later}\n"
            f"**ตัวเลือกของคุณ:** {display_choice}\n"
            "เทียบว่าเหตุผลอธิบายเหตุการณ์ได้หรือไม่ ไม่ใช่ดูแค่กำไรหรือขาดทุน และไม่มีคำตอบเดียวที่ถูกเสมอ"
        )
    return (
        f"**Your reason before the outcome:** {reason}\n"
        f"**What happened afterward:** {later}\n"
        f"**Your choice:** {display_choice}\n"
        "Compare whether the reason explained the events—not only whether P&L was positive. There is no single always-correct action."
    )


def luck_vs_process_reminder(language: object = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return (
            "การทำนายถูกอาจมาจากเหตุผลที่อ่อนแอได้ "
            "กำไรครั้งเดียวไม่ได้พิสูจน์ว่ากระบวนการดี และการขาดทุนครั้งเดียวก็ไม่ได้พิสูจน์ว่าความคิดผิดเสมอไป "
            "ให้ประเมินจากหลักฐาน แผนความเสี่ยง และสิ่งที่เรียนรู้"
        )
    return (
        "A correct prediction can still come from weak reasoning. "
        "One profit does not prove a strong process, and one loss does not prove the idea was wrong. "
        "Judge the evidence, risk plan, and what you learned."
    )


def ai_unavailable_fallback(
    company: str,
    sector: str,
    business: str | None = None,
    language: object = "english",
) -> dict[str, str]:
    """Return a consistent educational scenario when AI generation is offline."""
    language = normalize_language(language)
    business_text = str(business or "").strip()
    if language == "thai":
        business_line = (
            f"ธุรกิจหลัก: {business_text}. "
            if business_text
            else ""
        )
        summary = (
            f"โหมดสำรองคงที่: {company} ในกลุ่ม {sector} เผชิญสัญญาณผสม "
            f"{business_line}"
            "รายได้ไตรมาสล่าสุดทรงตัว แต่คำสั่งซื้อใหม่ชะลอ และคู่แข่งลดราคา "
            "ตลาดโดยรวมไม่ผันผวนรุนแรง แต่ยังมีความไม่แน่นอน "
            "แบบฝึกนี้ให้ฝึกแยกข้อเท็จจริง ภาวะตลาด และผลเสียที่อาจเกิด "
            "ก่อนเลือกซื้อหรือพักเงินสด โดยไม่มีการรับประกันทิศทางราคา"
        )
        return {
            "tone": "mixed",
            "summary": summary,
            "correct_action": "Hold",
        }
    business_line = f"Main business: {business_text}. " if business_text else ""
    summary = (
        f"Consistent fallback mode: {company} in the {sector} sector faces mixed signals. "
        f"{business_line}"
        "Latest-quarter revenue is steady, but new orders slowed and a competitor cut prices. "
        "The broad market is not extreme, yet uncertainty remains. "
        "Use this exercise to separate company facts, market conditions, and downside risk "
        "before choosing Buy or Stay in Cash. No price direction is guaranteed."
    )
    return {
        "tone": "mixed",
        "summary": summary,
        "correct_action": "Hold",
    }


def beginner_view_title(language: object = "english") -> str:
    language = normalize_language(language)
    return "มุมมองมือใหม่" if language == "thai" else "Beginner view"


def detail_view_title(language: object = "english") -> str:
    language = normalize_language(language)
    return "รายละเอียดเพิ่ม" if language == "thai" else "More detail"
