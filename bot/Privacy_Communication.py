"""Learner-facing privacy and security communication (Priority 21)."""

from __future__ import annotations

from typing import Any

from .Localization import normalize_language


def privacy_summary_lines(language: object = "english") -> list[str]:
    language = normalize_language(language)
    if language == "thai":
        return [
            "บอตนี้เก็บข้อมูลการเรียนในเซิร์ฟเวอร์ปัจจุบันเท่านั้น คำตอบส่วนใหญ่เป็นข้อความส่วนตัวโดยค่าเริ่มต้น",
            "การปรากฏในอันดับสาธารณะและการตอบในช่องสาธารณะต้องเลือกเปิดเอง",
            "คำถามใน `/research` อาจถูกส่งไปประมวลผลที่ผู้ให้บริการ AI ภายนอก แล้วจึงตอบกลับพร้อมแหล่งอ้างอิงที่อนุมัติ",
            "คุณสามารถดูตัวอย่างข้อมูลก่อนส่งออก และลบข้อมูลส่วนตัวของเซิร์ฟเวอร์นี้ได้จาก `/settings`",
        ]
    return [
        "This bot stores learning data for the current Discord server only. Most replies are private by default.",
        "Public channel replies and public rankings are opt-in; you must confirm before enabling either.",
        "Questions in `/research` may be sent to an external AI provider for processing, then answered with approved citations.",
        "You can preview your data before export and delete this server’s personal records from `/settings`.",
    ]


def privacy_summary_embed_fields(language: object = "english") -> list[tuple[str, str]]:
    language = normalize_language(language)
    if language == "thai":
        return [
            ("สรุปความเป็นส่วนตัว", "\n".join(f"• {line}" for line in privacy_summary_lines(language))),
            ("ข้อมูลที่เก็บในเครื่อง", "\n".join(f"• {item}" for item in stored_data_items(language))),
            ("ข้อมูลที่ไม่เก็บ", "\n".join(f"• {item}" for item in not_stored_items(language))),
            ("ระยะเวลาเก็บข้อมูล", "\n".join(f"• {item}" for item in retention_plain_language(language))),
        ]
    return [
        ("Privacy summary", "\n".join(f"• {line}" for line in privacy_summary_lines(language))),
        ("Stored locally", "\n".join(f"• {item}" for item in stored_data_items(language))),
        ("Not stored", "\n".join(f"• {item}" for item in not_stored_items(language))),
        ("Retention (plain language)", "\n".join(f"• {item}" for item in retention_plain_language(language))),
    ]


def stored_data_items(language: object = "english") -> list[str]:
    language = normalize_language(language)
    if language == "thai":
        return [
            "ความคืบหน้าการเรียน แบบทดสอบ ความมั่นใจ และการสะท้อนความคิด",
            "เงินจำลอง พอร์ต สมุดบันทึกการซื้อขาย และการตั้งค่าส่วนตัว",
            "คะแนนคำตอบ RAG ส่วนตัว ผลตอบรับเบต้า และบันทึกข้อผิดพลาดสั้น ๆ",
            "รหัสเซิร์ฟเวอร์และรหัสผู้ใช้ Discord ที่ใช้แยกบัญชีต่อเซิร์ฟเวอร์",
        ]
    return [
        "Learning progress, quizzes, confidence, and reflections",
        "Simulated cash, portfolio, trade journal, and preference settings",
        "Private RAG answer ratings, beta feedback, and short error records",
        "Discord server ID and user ID used to keep each server’s account separate",
    ]


def not_stored_items(language: object = "english") -> list[str]:
    language = normalize_language(language)
    if language == "thai":
        return [
            "ข้อความคำถาม/คำตอบ RAG ในบันทึกคุณภาพแบบไม่ระบุตัวตน",
            "รหัสผ่าน Discord หรือโทเคนส่วนตัวของคุณ",
            "ข้อมูลบัตรชำระเงินหรือข้อมูลธนาคาร",
            "ข้อความแชททั่วไปนอกคำสั่งของบอต",
        ]
    return [
        "RAG question/answer text inside anonymous quality measurements",
        "Your Discord password or personal Discord tokens",
        "Payment-card or bank details",
        "Ordinary chat messages outside this bot’s commands",
    ]


def retention_plain_language(language: object = "english") -> list[str]:
    language = normalize_language(language)
    if language == "thai":
        return [
            "บัญชีที่ไม่ได้ใช้งานนานประมาณ 1 ปี อาจถูกลบอัตโนมัติ",
            "ผลตอบรับและคะแนน RAG เก็บประมาณ 6 เดือน",
            "บันทึกข้อผิดพลาดเก็บประมาณ 30 วัน",
            "ไฟล์กราฟจำลองเก็บประมาณ 2 วัน และสำรองฐานข้อมูลประมาณ 30 วัน",
        ]
    return [
        "Inactive learner accounts may be removed after about 1 year",
        "Feedback and RAG ratings are kept about 6 months",
        "Error records are kept about 30 days",
        "Simulation graph files about 2 days; database backups about 30 days",
    ]


def rag_external_ai_disclosure(language: object = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return (
            "คำถามที่คุณส่งในงานวิจัยอาจถูกส่งไปประมวลผลที่ผู้ให้บริการ AI ภายนอก "
            "บอตใช้เฉพาะคลังความรู้ที่อนุมัติในการอ้างอิง และไม่เก็บข้อความคำถาม/คำตอบไว้ในบันทึกคุณภาพแบบไม่ระบุตัวตน"
        )
    return (
        "Questions you send through research may be processed by an external AI provider. "
        "The bot cites only approved knowledge sources and does not keep question/answer text "
        "in anonymous quality measurements."
    )


def public_response_confirm_text(language: object = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return (
            "เปิดการตอบในช่องสาธารณะหรือไม่? สมาชิกอื่นอาจเห็นข้อมูลทั่วไปและโปรไฟล์ที่บอตส่งในช่อง "
            "คุณเปลี่ยนกลับเป็นข้อความส่วนตัวได้ทุกเมื่อใน `/settings`"
        )
    return (
        "Enable public channel replies? Other members may see general bot replies and profile "
        "information posted in the channel. You can switch back to private replies anytime in `/settings`."
    )


def public_ranking_confirm_text(language: object = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return (
            "เข้าร่วมอันดับสาธารณะหรือไม่? ชื่อที่แสดงใน Discord อาจปรากฏในอันดับการเรียนหรือมูลค่าจำลอง "
            "ไม่แสดงการถือครองหรือข้อความสะท้อนความคิด คุณซ่อนตัวได้ทุกเมื่อ"
        )
    return (
        "Join public rankings? Your Discord display name may appear on learning or simulated-value "
        "leaderboards. Holdings and reflections stay private. You can hide yourself anytime."
    )


def deletion_consequences_text(language: object = "english") -> str:
    language = normalize_language(language)
    if language == "thai":
        return (
            "การลบจะลบบัญชีการเรียน เงินจำลอง พอร์ต ผลตอบรับ คะแนนคำตอบ RAG และบันทึกข้อผิดพลาดในเซิร์ฟเวอร์นี้ "
            "ไม่สามารถกู้คืนจากเมนูนี้ได้ บันทึก audit ของผู้ดูแลยังคงอยู่เพื่อความปลอดภัย "
            "ข้อมูลในเซิร์ฟเวอร์อื่นไม่ถูกลบ และบทบาทนักเรียนอาจถูกลบออก"
        )
    return (
        "Deletion removes this server’s learning account, simulated money, portfolio, feedback, "
        "private RAG ratings, and error records. It cannot be undone from this menu. "
        "Administrator audit records remain for safety. Other servers are unchanged, and the "
        "Student role may be removed."
    )


def export_preview_summary(payload: dict[str, Any], language: object = "english") -> str:
    """Build a private, non-sensitive preview of what an export would contain."""
    language = normalize_language(language)
    account = payload.get("account") or {}
    state = account.get("state") if isinstance(account, dict) else None
    state = state if isinstance(state, dict) else {}
    feedback_count = len(payload.get("beta_feedback") or [])
    rag_count = len(payload.get("rag_answer_feedback") or [])
    error_count = len(payload.get("interaction_errors") or [])
    lessons = state.get("completed_lessons") or []
    if isinstance(lessons, str):
        lesson_count = len([part for part in lessons.split(",") if part.strip()])
    elif isinstance(lessons, (list, tuple, set)):
        lesson_count = len(lessons)
    else:
        lesson_count = 0
    holdings = state.get("portfolio_holdings") or {}
    holding_count = len(holdings) if isinstance(holdings, dict) else 0
    if language == "thai":
        return (
            f"ตัวอย่างการส่งออก (ยังไม่ส่งไฟล์)\n"
            f"• บัญชีในเซิร์ฟเวอร์นี้: {'มี' if account else 'ไม่มี'}\n"
            f"• บทเรียนที่จบแล้ว: {lesson_count}\n"
            f"• รายการถือครองจำลอง: {holding_count}\n"
            f"• ผลตอบรับเบต้า: {feedback_count}\n"
            f"• คะแนนคำตอบ RAG: {rag_count}\n"
            f"• บันทึกข้อผิดพลาด: {error_count}\n"
            f"ไฟล์จริงจะเป็น JSON ส่วนตัวของเซิร์ฟเวอร์นี้เท่านั้น ไม่รวมบันทึก audit ของผู้ดูแล"
        )
    return (
        f"Export preview (no file sent yet)\n"
        f"• Account in this server: {'yes' if account else 'no'}\n"
        f"• Completed lessons: {lesson_count}\n"
        f"• Simulated holdings: {holding_count}\n"
        f"• Beta feedback entries: {feedback_count}\n"
        f"• RAG answer ratings: {rag_count}\n"
        f"• Error records: {error_count}\n"
        f"The download is a private JSON file for this server only and excludes administrator audit logs."
    )
