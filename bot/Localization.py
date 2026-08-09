"""Central English/Thai interface copy for shared and audited bot surfaces."""

from __future__ import annotations

from typing import Any


SUPPORTED_LANGUAGES = ("english", "thai")


def normalize_language(language: object) -> str:
    return "thai" if str(language).strip().lower() == "thai" else "english"


COPY: dict[str, dict[str, str]] = {
    "action_already_received": {
        "english": "This action was already received, so it was not processed twice.",
        "thai": "ระบบได้รับการดำเนินการนี้แล้ว จึงไม่ประมวลผลซ้ำ",
    },
    "view_owned_by_another": {
        "english": "This menu belongs to another user. Run the command yourself to open your own menu.",
        "thai": "เมนูนี้เป็นของผู้ใช้อื่น โปรดใช้คำสั่งด้วยตนเองเพื่อเปิดเมนูของคุณ",
    },
    "file_admin_required": {
        "english": "Your account is not listed in `BOT_ADMINS.txt`, so this administrator action was not run.",
        "thai": "บัญชีของคุณไม่อยู่ในไฟล์ `BOT_ADMINS.txt` จึงไม่ดำเนินการของผู้ดูแลนี้",
    },
    "role_admin_required": {
        "english": "Only an account listed in `BOT_ADMINS.txt` can manage roles.",
        "thai": "เฉพาะบัญชีที่อยู่ในไฟล์ `BOT_ADMINS.txt` เท่านั้นที่จัดการบทบาทได้",
    },
    "server_only": {
        "english": "This control works only inside a Discord server. Return to the server and run the command again.",
        "thai": "ตัวควบคุมนี้ใช้ได้เฉพาะในเซิร์ฟเวอร์ Discord โปรดกลับไปที่เซิร์ฟเวอร์แล้วใช้คำสั่งอีกครั้ง",
    },
    "controls_expired": {
        "english": "This menu expired to keep your session safe. Run `/{command}` again to open fresh controls; your saved progress was not changed.",
        "thai": "เมนูนี้หมดอายุเพื่อความปลอดภัย โปรดใช้ `/{command}` อีกครั้งเพื่อเปิดตัวควบคุมใหม่ ความคืบหน้าที่บันทึกไว้ไม่เปลี่ยนแปลง",
    },
    "controls_recovery_footer": {
        "english": "If these controls expire, run /{command} again. Saved progress will remain.",
        "thai": "หากตัวควบคุมหมดอายุ ให้ใช้ /{command} อีกครั้ง ความคืบหน้าที่บันทึกไว้จะยังคงอยู่",
    },
    "unexpected_error": {
        "english": "Something unexpected went wrong; internal details were not shown.\nError ID: `{error_id}` • try `/{command}` again. If it repeats, include this ID in `/help` → **Feedback**.",
        "thai": "เกิดข้อผิดพลาดที่ไม่คาดคิดและไม่แสดงรายละเอียดภายใน\nรหัสข้อผิดพลาด: `{error_id}` • ลองใช้ `/{command}` อีกครั้ง หากเกิดซ้ำให้ส่งรหัสนี้ผ่าน `/help` → **ผลตอบรับ**",
    },
    "profile_my": {"english": "My profile", "thai": "โปรไฟล์ของฉัน"},
    "profile_leaderboard": {"english": "Learning rankings", "thai": "อันดับการเรียน"},
    "profile_learning": {"english": "Choose lessons", "thai": "เลือกบทเรียน"},
    "profile_title": {
        "english": "Learning and simulation profile — {name}",
        "thai": "โปรไฟล์การเรียนและการจำลอง — {name}",
    },
    "dashboard_title": {"english": "Learning Activity Dashboard", "thai": "แดชบอร์ดกิจกรรมการเรียน"},
    "dashboard_learners": {"english": "Learner overview", "thai": "ภาพรวมผู้เรียน"},
    "dashboard_activity": {"english": "Cumulative activity", "thai": "กิจกรรมสะสม"},
    "dashboard_lesson_progress": {"english": "Progress by lesson", "thai": "ความคืบหน้ารายบท"},
    "dashboard_review": {"english": "Topics to review together", "thai": "หัวข้อที่ควรทบทวนร่วมกัน"},
    "dashboard_support": {"english": "Learners who may need support", "thai": "ผู้เรียนที่อาจต้องการความช่วยเหลือ"},
    "student_report_title": {"english": "Learning report — {name}", "thai": "รายงานการเรียน — {name}"},
    "student_path": {"english": "Learning path", "thai": "เส้นทางการเรียน"},
    "student_understanding": {"english": "Understanding", "thai": "ความเข้าใจ"},
    "student_practice": {"english": "Practice and research", "thai": "การฝึกและค้นคว้า"},
    "student_support": {"english": "Signals to follow up", "thai": "สัญญาณที่ควรติดตาม"},
    "student_next": {"english": "Possible next step", "thai": "ขั้นต่อไปที่เป็นไปได้"},
    "dashboard_refresh": {"english": "Refresh overview", "thai": "รีเฟรชภาพรวม"},
    "dashboard_student_data": {"english": "Manage learner data", "thai": "จัดการข้อมูลผู้เรียน"},
    "dashboard_roles": {"english": "Manage roles", "thai": "จัดการบทบาท"},
    "dashboard_student_help": {"english": "Open learner report", "thai": "เปิดรายงานผู้เรียน"},
    "dashboard_audit": {"english": "View audit log", "thai": "ดูบันทึกผู้ดูแล"},
    "dashboard_rebuild": {"english": "Rebuild knowledge index", "thai": "สร้างดัชนีความรู้ใหม่"},
    "dashboard_feedback": {"english": "View beta feedback", "thai": "ดูผลตอบรับ Beta"},
    "dashboard_rag": {"english": "View RAG quality", "thai": "ดูคุณภาพ RAG"},
    "select_learner": {"english": "Select a learner to review or manage", "thai": "เลือกผู้เรียนที่ต้องการตรวจสอบหรือจัดการ"},
    "student_report_help": {
        "english": "Use `/dashboard student:member` to open one learner's learning report.",
        "thai": "ใช้ `/dashboard student:สมาชิก` เพื่อเปิดรายงานการเรียนของผู้เรียนหนึ่งคน",
    },
    "rebuild_prompt": {
        "english": "Rebuild the knowledge index? Every row will be checked for ID, version, review date, HTTPS source, and approval status. This can take a moment.",
        "thai": "ต้องการสร้างดัชนีความรู้ใหม่หรือไม่ ระบบจะตรวจ ID เวอร์ชัน วันที่ทบทวน แหล่ง HTTPS และสถานะอนุมัติของทุกแถว ซึ่งอาจใช้เวลาสักครู่",
    },
    "confirm_rebuild": {"english": "Confirm index rebuild", "thai": "ยืนยันสร้างดัชนีใหม่"},
    "cancel": {"english": "Cancel", "thai": "ยกเลิก"},
    "rebuild_cancelled": {"english": "Knowledge-index rebuild was cancelled.", "thai": "ยกเลิกการสร้างดัชนีความรู้ใหม่แล้ว"},
    "confirm_reset": {"english": "Confirm data reset", "thai": "ยืนยันรีเซ็ตข้อมูล"},
    "reset_cancelled": {"english": "Data reset was cancelled.", "thai": "ยกเลิกการรีเซ็ตข้อมูลแล้ว"},
    "reset_unknown": {"english": "That reset type is no longer available. Return to `/dashboard` and choose again.", "thai": "ไม่พบประเภทการรีเซ็ตนี้แล้ว โปรดกลับไปที่ `/dashboard` แล้วเลือกอีกครั้ง"},
    "student_no_longer_managed": {
        "english": "This user no longer has the **{role}** role. Return to `/dashboard` and refresh the learner list.",
        "thai": "ผู้ใช้นี้ไม่มีบทบาท **{role}** แล้ว โปรดกลับไปที่ `/dashboard` และรีเฟรชรายชื่อผู้เรียน",
    },
    "member_left_server": {
        "english": "This member is no longer in the server. Return to `/dashboard` and select another learner.",
        "thai": "สมาชิกนี้ไม่อยู่ในเซิร์ฟเวอร์แล้ว โปรดกลับไปที่ `/dashboard` และเลือกผู้เรียนคนอื่น",
    },
    "delete_confirm": {"english": "Delete my bot data", "thai": "ลบข้อมูลบอตของฉัน"},
    "delete_cancelled": {"english": "Data deletion was cancelled.", "thai": "ยกเลิกการลบข้อมูลแล้ว"},
    "formula_win_rate": {
        "english": "Win rate means winning rounds divided by all completed rounds. It describes past simulated rounds; it does not predict future results.",
        "thai": "อัตราชนะคือจำนวนรอบที่ชนะหารด้วยรอบที่จบทั้งหมด ใช้อธิบายผลจำลองที่ผ่านมาและไม่ได้ทำนายผลในอนาคต",
    },
    "formula_learning_score": {
        "english": "The learning score combines lessons (40%), reflection quality (20%), risk planning (15%), diversification (10%), and consistent participation (15%). Profit and net worth are not included.",
        "thai": "คะแนนการเรียนรวมบทเรียน 40% คุณภาพการทบทวน 20% การวางแผนความเสี่ยง 15% การกระจาย 10% และการมีส่วนร่วมสม่ำเสมอ 15% โดยไม่รวมกำไรหรือมูลค่าพอร์ต",
    },
    "this_command": {"english": "this command", "thai": "คำสั่งนี้"},
    "onboarding_dm_required": {
        "english": "Open a server where the bot is installed and use `/start` to receive the Student role before using other commands.",
        "thai": "เปิดเซิร์ฟเวอร์ที่ติดตั้งบอต แล้วใช้ `/start` เพื่อรับบทบาทนักเรียนก่อนใช้คำสั่งอื่น",
    },
    "onboarding_server_required": {
        "english": "Before using **/{command}**, use `/start` first. The bot will assign the **{role}** role, then unlock its other commands.",
        "thai": "ก่อนใช้ **/{command}** กรุณาใช้ `/start` ก่อน บอตจะมอบบทบาท **{role}** แล้วจึงเปิดใช้คำสั่งอื่น",
    },
    "dashboard_health": {"english": "System health", "thai": "สถานะระบบ"},
    "health_refresh": {"english": "Refresh health", "thai": "รีเฟรชสถานะ"},
    "health_title": {"english": "Administrator system health", "thai": "สถานะระบบสำหรับผู้ดูแล"},
    "health_status_healthy": {
        "english": "All required systems report healthy.",
        "thai": "ระบบที่จำเป็นทั้งหมดรายงานว่าสมบูรณ์",
    },
    "health_status_attention": {
        "english": "The bot is available, but one or more items need attention.",
        "thai": "บอตยังใช้งานได้ แต่มีอย่างน้อยหนึ่งรายการที่ควรตรวจสอบ",
    },
    "health_status_unhealthy": {
        "english": "A required system is unhealthy. Review the details before relying on the bot.",
        "thai": "ระบบที่จำเป็นมีปัญหา โปรดตรวจสอบรายละเอียดก่อนใช้งานบอต",
    },
    "health_configuration": {"english": "Startup configuration", "thai": "การตั้งค่าเริ่มต้น"},
    "health_configuration_value": {
        "english": "Status: **{status}** • errors: **{errors}** • warnings: **{warnings}**",
        "thai": "สถานะ: **{status}** • ข้อผิดพลาด: **{errors}** • คำเตือน: **{warnings}**",
    },
    "health_database": {"english": "Database and migrations", "thai": "ฐานข้อมูลและการย้ายข้อมูล"},
    "health_database_value": {
        "english": "Status: **{status}** • schema **{schema}/{expected}** • learner records: **{users}**",
        "thai": "สถานะ: **{status}** • สคีมา **{schema}/{expected}** • ระเบียนผู้เรียน: **{users}**",
    },
    "health_commands": {"english": "Command tree", "thai": "โครงสร้างคำสั่ง"},
    "health_commands_value": {
        "english": "Registered **{count}** • undocumented **{undocumented}** • unavailable **{unavailable}**",
        "thai": "ลงทะเบียน **{count}** • ไม่มีเอกสาร **{undocumented}** • ใช้งานไม่ได้ **{unavailable}**",
    },
    "health_rag": {"english": "Knowledge system", "thai": "ระบบคลังความรู้"},
    "health_rag_value": {
        "english": "Status: **{status}** • indexed entries: **{entries}**",
        "thai": "สถานะ: **{status}** • รายการในดัชนี: **{entries}**",
    },
    "health_backup": {"english": "Verified backup", "thai": "ข้อมูลสำรองที่ตรวจสอบแล้ว"},
    "health_runtime": {"english": "Runtime signals", "thai": "สัญญาณขณะทำงาน"},
    "health_runtime_value": {
        "english": "Discord latency: **{latency:.0f} ms** • errors in 24h: **{errors}** • file-authorized admins: **{admins}**",
        "thai": "ความหน่วง Discord: **{latency:.0f} มิลลิวินาที** • ข้อผิดพลาดใน 24 ชม.: **{errors}** • ผู้ดูแลที่อนุญาตในไฟล์: **{admins}**",
    },
    "health_privacy_footer": {
        "english": "No secrets, question text, portfolios, or simulated balances are shown.",
        "thai": "หน้าจอนี้ไม่แสดงความลับ ข้อความคำถาม พอร์ต หรือยอดเงินจำลอง",
    },
}


class Translator:
    """Central catalog interface with explicit fallback and validation."""

    def __init__(
        self,
        catalog: dict[str, dict[str, str]] | None = None,
        default_language: str = "english",
    ):
        self.catalog = catalog if catalog is not None else COPY
        self.default_language = normalize_language(default_language)

    def text(self, key: str, language: object | None = None, **values: Any) -> str:
        normalized = normalize_language(
            self.default_language if language is None else language
        )
        try:
            translations = self.catalog[key]
            template = translations.get(normalized) or translations[self.default_language]
        except KeyError as exc:
            raise KeyError(f"Missing localization: {key}/{normalized}") from exc
        return template.format(**values)

    def has(self, key: str, language: object | None = None) -> bool:
        normalized = normalize_language(
            self.default_language if language is None else language
        )
        return bool(str(self.catalog.get(key, {}).get(normalized, "")).strip())


TRANSLATOR = Translator()


def tr(key: str, language: object = "english", **values: Any) -> str:
    """Compatibility facade for the central translator."""
    return TRANSLATOR.text(key, language, **values)


def catalog_gaps() -> list[str]:
    """Return keys missing a supported language; used by the owner-run audit."""
    return [
        f"{key}:{language}"
        for key, translations in sorted(COPY.items())
        for language in SUPPORTED_LANGUAGES
        if not str(translations.get(language, "")).strip()
    ]
