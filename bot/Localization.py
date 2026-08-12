"""Central English/Thai interface copy for shared and audited bot surfaces."""

from __future__ import annotations

import os
from string import Formatter
from typing import Any


SUPPORTED_LANGUAGES = ("english", "thai")
DEVELOPMENT_MODE = os.getenv("INVEST_BOT_ENV", "development").strip().lower() != "production"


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
        "english": "These controls expired to keep your session safe. Your saved progress was not changed.\n• Run `/{command}` again to reopen\n• Tutorial and lesson progress resume automatically\n• Use Learning Home → **Continue where I stopped** after `/learn`",
        "thai": "ตัวควบคุมหมดอายุเพื่อความปลอดภัย ความคืบหน้าที่บันทึกไว้ไม่เปลี่ยน\n• ใช้ `/{command}` อีกครั้งเพื่อเปิดใหม่\n• บทแนะนำและบทเรียนจะกลับมาจุดที่ค้างไว้ให้เอง\n• หลัง `/learn` ใช้ Learning Home → **Continue where I stopped**",
    },
    "controls_recovery_footer": {
        "english": "If controls expire, run /{command} again — saved progress and tutorial resume stay intact.",
        "thai": "หากตัวควบคุมหมดอายุ ให้ใช้ /{command} อีกครั้ง — ความคืบหน้าและการต่อบทแนะนำยังอยู่ครบ",
    },
    "start_resume_description": {
        "english": "Resuming your tutorial from page **{page}**. Progress was saved after each step.",
        "thai": "กำลังเปิดบทแนะนำต่อจากหน้า **{page}** ระบบบันทึกความคืบหน้าหลังทุกขั้นตอน",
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
        "english": "The learning score combines this server’s lessons (40%), reflection quality (25%), risk-plan days (20%), and participation days (15%). Profit, balances, holdings, and other servers are never included.",
        "thai": "คะแนนการเรียนรวมบทเรียนในเซิร์ฟเวอร์นี้ 40% คุณภาพการทบทวน 25% วันที่มีแผนความเสี่ยง 20% และวันที่เข้าร่วม 15% โดยไม่รวมกำไร ยอดเงิน รายการถือครอง หรือเซิร์ฟเวอร์อื่น",
    },
    "this_command": {"english": "this command", "thai": "คำสั่งนี้"},
    "onboarding_dm_required": {
        "english": "Open a server where the bot is installed and use `/start` to begin learning.",
        "thai": "เปิดเซิร์ฟเวอร์ที่ติดตั้งบอต แล้วใช้ `/start` เพื่อเริ่มเรียน",
    },
    "onboarding_server_required": {
        "english": "Before using **/{command}**, complete the `/start` tutorial if that feature requires it.",
        "thai": "ก่อนใช้ **/{command}** หากฟีเจอร์นั้นต้องการ ให้จบบทแนะนำใน `/start` ก่อน",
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
    "health_backup_unavailable": {"english": "Backup directory is unavailable.", "thai": "ไม่สามารถเข้าถึงโฟลเดอร์ข้อมูลสำรอง"},
    "health_backup_missing": {"english": "No verified backup was found.", "thai": "ยังไม่พบข้อมูลสำรองที่ตรวจสอบแล้ว"},
    "health_backup_unreadable": {"english": "The latest backup could not be inspected.", "thai": "ไม่สามารถตรวจข้อมูลสำรองล่าสุดได้"},
    "health_backup_age": {"english": "Latest verified backup: **{hours:.1f} hours old**", "thai": "ข้อมูลสำรองที่ตรวจล่าสุดมีอายุ **{hours:.1f} ชั่วโมง**"},
    "health_label_healthy": {"english": "healthy", "thai": "สมบูรณ์"},
    "health_label_attention": {"english": "attention", "thai": "ควรตรวจสอบ"},
    "health_label_unhealthy": {"english": "unhealthy", "thai": "มีปัญหา"},
    "health_label_ready": {"english": "ready", "thai": "พร้อม"},
    "health_runtime": {"english": "Runtime signals", "thai": "สัญญาณขณะทำงาน"},
    "health_runtime_value": {
        "english": "Discord latency: **{latency:.0f} ms** • errors in 24h: **{errors}** • AI client: **{ai}** • file-authorized admins: **{admins}**",
        "thai": "ความหน่วง Discord: **{latency:.0f} มิลลิวินาที** • ข้อผิดพลาดใน 24 ชม.: **{errors}** • ไคลเอนต์ AI: **{ai}** • ผู้ดูแลที่อนุญาตในไฟล์: **{admins}**",
    },
    "health_privacy_footer": {
        "english": "No secrets, question text, portfolios, or simulated balances are shown.",
        "thai": "หน้าจอนี้ไม่แสดงความลับ ข้อความคำถาม พอร์ต หรือยอดเงินจำลอง",
    },
    "mission_lesson_title": {
        "english": "Complete or review one lesson",
        "thai": "เรียนหรือทบทวน 1 บท",
    },
    "mission_simulation_title": {
        "english": "Complete one five-day simulation",
        "thai": "จบสถานการณ์จำลอง 5 วัน 1 รอบ",
    },
    "mission_question_title": {
        "english": "Ask one question supported by the knowledge base",
        "thai": "ถามคำถามที่พบแหล่งความรู้ 1 ข้อ",
    },
    "missions_title": {"english": "Daily learning missions", "thai": "ภารกิจเรียนรู้รายวัน"},
    "missions_complete": {
        "english": "All missions are complete today. Return after midnight in Asia/Bangkok.",
        "thai": "ทำครบวันนี้แล้ว กลับมาใหม่หลังเที่ยงคืนเวลา Asia/Bangkok",
    },
    "missions_remaining": {
        "english": "**{remaining}** missions remain for today's completion bonus.",
        "thai": "เหลืออีก **{remaining}** ภารกิจเพื่อรับโบนัสครบวัน",
    },
    "missions_progress_name": {"english": "Today's progress", "thai": "ความคืบหน้าวันนี้"},
    "missions_progress_value": {
        "english": "**{completed}/{total}** missions • {status}\nEach mission: +25 XP • complete all three: +75 XP",
        "thai": "**{completed}/{total}** ภารกิจ • {status}\nแต่ละภารกิจ: +25 XP • ทำครบสามภารกิจ: +75 XP",
    },
    "missions_statistics_name": {"english": "Learning record", "thai": "สถิติการเรียน"},
    "missions_statistics_value": {
        "english": "Completed all missions on **{days} days** • total Learning XP **{xp}**",
        "thai": "ทำครบแล้ว **{days} วัน** • Learning XP รวม **{xp}**",
    },
    "missions_footer": {
        "english": "Date {date} (Asia/Bangkok) • XP is a learning marker, not money",
        "thai": "วันที่ {date} (Asia/Bangkok) • XP เป็นเครื่องหมายการเรียน ไม่ใช่เงินจริง",
    },
    "mission_reward": {
        "english": "Daily learning mission completed: **+25 Learning XP**",
        "thai": "ภารกิจรายวันสำเร็จ: **+25 Learning XP**",
    },
    "mission_bonus": {
        "english": "All three daily missions completed: **+75 Learning XP bonus**",
        "thai": "ทำครบทั้ง 3 ภารกิจ: **โบนัส +75 Learning XP**",
    },
    "achievement_unlocked_notice": {
        "english": "Achievement unlocked: **{emoji} {title}**",
        "thai": "ปลดล็อกเหรียญ: **{emoji} {title}**",
    },
    "achievements_title": {
        "english": "Learning achievements — {name}",
        "thai": "เหรียญการเรียนรู้ — {name}",
    },
    "achievements_unlocked": {"english": "Unlocked", "thai": "ปลดล็อกแล้ว"},
    "achievements_progress_name": {"english": "Progress", "thai": "ความคืบหน้า"},
    "achievements_progress_value": {
        "english": "Unlocked **{unlocked}/{total}** achievements",
        "thai": "ปลดล็อกแล้ว **{unlocked}/{total}** เหรียญ",
    },
    "achievements_footer": {
        "english": "Achievements recognize learning behaviour, not who earns the highest simulated profit.",
        "thai": "เหรียญวัดพฤติกรรมการเรียน ไม่ได้วัดว่าใครทำกำไรจำลองได้มากกว่า",
    },
    "achievement_welcome_title": {"english": "A sound beginning", "thai": "เริ่มต้นอย่างถูกวิธี"},
    "achievement_welcome_description": {"english": "Complete the new-user tutorial", "thai": "จบบทแนะนำสำหรับผู้ใช้ใหม่"},
    "achievement_first_lesson_title": {"english": "First investing step", "thai": "ก้าวแรกของนักลงทุน"},
    "achievement_first_lesson_description": {"english": "Complete the first lesson", "thai": "ผ่านบทเรียนแรก"},
    "achievement_simulation_regular_title": {"english": "Consistent simulator", "thai": "นักจำลองต่อเนื่อง"},
    "achievement_simulation_regular_description": {"english": "Complete five five-day simulations", "thai": "จบสถานการณ์ลงทุนจำลอง 5 วันครบ 5 รอบ"},
    "achievement_first_simulation_title": {"english": "First scenario", "thai": "สถานการณ์แรก"},
    "achievement_first_simulation_description": {"english": "Complete the first simulation", "thai": "จบรอบลงทุนจำลองครั้งแรก"},
    "achievement_curious_learner_title": {"english": "Curious learner", "thai": "นักค้นคว้า"},
    "achievement_curious_learner_description": {"english": "Ask five questions supported by the knowledge base", "thai": "ถามคำถามที่พบแหล่งความรู้ครบ 5 ข้อ"},
    "achievement_foundation_graduate_title": {"english": "Foundation graduate", "thai": "จบหลักสูตรพื้นฐาน"},
    "achievement_foundation_graduate_description": {"english": "Complete every beginner lesson", "thai": "ผ่านบทเรียนพื้นฐานครบทุกบท"},
    "achievement_consistent_student_title": {"english": "Consistent learner", "thai": "เรียนอย่างสม่ำเสมอ"},
    "achievement_consistent_student_description": {"english": "Complete all daily missions on three days", "thai": "ทำภารกิจรายวันครบ 3 วัน"},
    "achievement_market_apprentice_title": {"english": "Market apprentice", "thai": "ฝึกอ่านตลาด"},
    "achievement_market_apprentice_description": {"english": "Complete ten investment simulations", "thai": "จบสถานการณ์ลงทุนจำลอง 10 รอบ"},
    "goal_select_placeholder": {"english": "Optional purpose — change or remove at any time", "thai": "จุดประสงค์เสริม — เปลี่ยนหรือลบได้ทุกเมื่อ"},
    "goal_remove": {"english": "Remove my learning purpose", "thai": "เอาจุดประสงค์การเรียนออก"},
    "goal_remove_description": {"english": "Keep every lesson available without purpose markers", "thai": "ทุกบทยังเปิดอยู่โดยไม่แสดงป้ายจุดประสงค์"},
    "goal_related_description": {
        "english": "Marks {count} related lessons • locks nothing",
        "thai": "ทำเครื่องหมาย {count} บทที่เกี่ยวข้อง • ไม่ล็อกบทอื่น",
    },
    "goal_selected_placeholder": {"english": "Purpose: {goal}", "thai": "จุดประสงค์: {goal}"},
    "assessment_leave": {"english": "Leave practice", "thai": "ออกจากการฝึก"},
    "assessment_confidence_unsure": {"english": "Not sure", "thai": "ยังไม่แน่ใจ"},
    "assessment_confidence_low": {"english": "Low", "thai": "ต่ำ"},
    "assessment_confidence_medium": {"english": "Medium", "thai": "ปานกลาง"},
    "assessment_confidence_high": {"english": "High", "thai": "สูง"},
    "assessment_next": {"english": "Next question", "thai": "คำถามถัดไป"},
    "assessment_finish": {"english": "Reflect and finish", "thai": "สะท้อนและจบ"},
    "assessment_reflection_title": {"english": "What changed your mind?", "thai": "อะไรเปลี่ยนความคิดของคุณ?"},
    "assessment_reflection_label": {"english": "Evidence or reasoning now seen differently", "thai": "หลักฐานหรือเหตุผลที่เห็นต่างไป"},
    "assessment_reflection_placeholder": {
        "english": "If nothing changed, explain what evidence confirmed your view",
        "thai": "ถ้าไม่เปลี่ยน ให้อธิบายว่าหลักฐานใดยืนยันความคิดเดิม",
    },
    "assessment_confidence_title": {
        "english": "Confidence before answering • {current}/{total}",
        "thai": "ความมั่นใจก่อนตอบ • {current}/{total}",
    },
    "assessment_confidence_prompt": {
        "english": "**{title}**\n\nBefore seeing the choices, how confident are you about this topic? This never affects completion or XP; it helps compare confidence with understanding.",
        "thai": "**{title}**\n\nก่อนเห็นตัวเลือก คุณมั่นใจกับหัวข้อนี้แค่ไหน? คะแนนนี้ไม่มีผลต่อการจบหรือ XP และช่วยเปรียบเทียบความมั่นใจกับความเข้าใจ",
    },
    "assessment_question_title": {"english": "Question {current}/{total}", "thai": "คำถาม {current}/{total}"},
    "assessment_question_footer": {
        "english": "Confidence before answering: {confidence} • Wrong answers have no penalty",
        "thai": "ความมั่นใจก่อนตอบ: {confidence} • คำตอบผิดไม่มีโทษ",
    },
    "assessment_correct": {"english": "That answer is correct", "thai": "คำตอบนี้ถูกต้อง"},
    "assessment_incorrect": {"english": "That answer is not correct yet", "thai": "คำตอบนี้ยังไม่ถูก"},
    "assessment_evidence_name": {"english": "Evidence recorded", "thai": "หลักฐานที่บันทึก"},
    "assessment_evidence_applied": {
        "english": "Applied scenario • contributes to the learning state, but one answer never decides it alone",
        "thai": "สถานการณ์ประยุกต์ • ใช้เป็นส่วนหนึ่งของสถานะการเรียน แต่คำตอบเดียวไม่ตัดสินสถานะ",
    },
    "assessment_evidence_concept": {
        "english": "Concept question • combined with other answers and reflection; one answer never decides the state",
        "thai": "คำถามแนวคิด • ใช้ร่วมกับคำตอบอื่นและการสะท้อน โดยคำตอบเดียวไม่ตัดสินสถานะ",
    },
    "button_continue_lesson": {"english": "Continue where I stopped", "thai": "เรียนต่อจากจุดที่หยุด"},
    "button_view_curriculum": {"english": "View curriculum", "thai": "ดูหลักสูตร"},
    "button_daily_missions": {"english": "Today's missions", "thai": "ภารกิจวันนี้"},
    "button_achievements": {"english": "Achievements", "thai": "เหรียญการเรียน"},
    "button_glossary": {"english": "Glossary", "thai": "คำศัพท์"},
    "button_capstone": {"english": "Capstone scenario", "thai": "สถานการณ์สรุป"},
    "button_topics_review": {"english": "Topics to review", "thai": "หัวข้อที่ควรทบทวน"},
    "button_start_practice": {"english": "Start 3-question practice", "thai": "เริ่มฝึก 3 คำถาม"},
    "button_review_practice": {"english": "Review 3 questions", "thai": "ทบทวน 3 คำถาม"},
    "button_delayed_review": {"english": "Start delayed review", "thai": "เริ่มทบทวนตามกำหนด"},
    "button_view_terms": {"english": "View key terms", "thai": "ดูคำศัพท์สำคัญ"},
    "button_back_curriculum": {"english": "Back to curriculum", "thai": "กลับไปเลือกบท"},
    "button_start_capstone": {"english": "Start 5-question capstone", "thai": "เริ่มสถานการณ์ 5 ข้อ"},
    "command_help_description": {"english": "Open the Command Center to browse every bot command", "thai": "เปิดศูนย์คำสั่งเพื่อดูคำสั่งทั้งหมดของบอต"},
    "command_about_description": {"english": "View the bot overview, purpose, features, and version", "thai": "ดูภาพรวม จุดประสงค์ ความสามารถ และเวอร์ชันของบอต"},
    "command_settings_description": {"english": "Choose language, charts, reading style, and privacy", "thai": "เลือกภาษา กราฟ รูปแบบการอ่าน และความเป็นส่วนตัว"},
    "command_start_description": {"english": "Join as a learner and begin the new-user tutorial", "thai": "เข้าร่วมเป็นผู้เรียนและเริ่มบทแนะนำผู้ใช้ใหม่"},
    "command_learn_description": {"english": "Open lessons and learning progress", "thai": "เปิดบทเรียนและความคืบหน้าการเรียน"},
    "command_portfolio_description": {"english": "Open your persistent simulated portfolio", "thai": "เปิดพอร์ตจำลองต่อเนื่องของคุณ"},
    "command_simulate_description": {"english": "Start a five-day investment scenario with simulated money", "thai": "เริ่มสถานการณ์ลงทุนห้าวันด้วยเงินจำลอง"},
    "command_research_description": {"english": "Ask sourced questions, rate answers, and open Fictional News Lab", "thai": "ถามคำถามมีแหล่งอ้างอิง ให้คะแนนคำตอบ และเปิดห้องปฏิบัติการข่าวสมมติ"},
    "command_dashboard_description": {"english": "Administer learners, roles, data, and the knowledge system", "thai": "จัดการผู้เรียน บทบาท ข้อมูล และระบบคลังความรู้"},
    "command_profile_description": {"english": "View learning and simulated-investing statistics", "thai": "ดูสถิติการเรียนและการลงทุนจำลอง"},
    "option_help_command": {"english": "A command name or old alias, such as portfolio, research, or invest", "thai": "ชื่อคำสั่งหรือชื่อเดิม เช่น portfolio, research หรือ invest"},
    "option_portfolio_user": {"english": "User whose portfolio to view; leave blank for yourself", "thai": "ผู้ใช้ที่ต้องการดูพอร์ต หรือเว้นว่างเพื่อดูของคุณ"},
    "option_dashboard_student": {"english": "Learner report to open; leave blank for the overview", "thai": "ผู้เรียนที่ต้องการเปิดรายงาน หรือเว้นว่างเพื่อดูภาพรวม"},
    "option_profile_user": {"english": "User whose profile to view; leave blank for yourself", "thai": "ผู้ใช้ที่ต้องการดูโปรไฟล์ หรือเว้นว่างเพื่อดูของคุณ"},
    "start_server_required": {
        "english": "Use `/start` in a server where the bot is installed to begin learning.",
        "thai": "ใช้ `/start` ในเซิร์ฟเวอร์ที่ติดตั้งบอตเพื่อเริ่มเรียน",
    },
    "start_ready_status": {
        "english": "✅ Ready — no Student role or admin setup required",
        "thai": "✅ พร้อมแล้ว — ไม่ต้องมีบทบาท Student หรือการตั้งค่าโดยแอดมิน",
    },
    "start_role_permission_detail": {
        "english": "The Student role could not be assigned: {error}\nAsk the File Admin to check the bot's Manage Roles permission.",
        "thai": "ยังมอบบทบาทนักเรียนไม่ได้: {error}\nโปรดแจ้ง File Admin ให้ตรวจสิทธิ์ Manage Roles ของบอต",
    },
    "start_role_permission": {
        "english": "The Student role could not be assigned. Ask the File Admin to grant Manage Roles and place the bot role above Invest Student.",
        "thai": "ยังมอบบทบาทนักเรียนไม่ได้ โปรดให้ File Admin เปิดสิทธิ์ Manage Roles และวางบทบาทบอตไว้เหนือ Invest Student",
    },
    "start_role_assigned": {"english": "Assigned the **{role}** role", "thai": "มอบบทบาท **{role}** แล้ว"},
    "start_role_existing": {"english": "You already have the **{role}** role", "thai": "คุณมีบทบาท **{role}** อยู่แล้ว"},
    "start_replay_status": {
        "english": "You completed the tutorial before, but you can replay it or change your experience level.",
        "thai": "คุณเคยจบบทแนะนำแล้ว แต่สามารถเรียนซ้ำหรือเปลี่ยนระดับประสบการณ์ได้",
    },
    "start_new_status": {
        "english": "Choose your experience so the bot can begin at the right level.",
        "thai": "เลือกประสบการณ์ของคุณเพื่อให้บอตเริ่มอธิบายจากระดับที่เหมาะสม",
    },
    "start_title": {"english": "Start learning to invest", "thai": "เริ่มต้นเรียนรู้การลงทุน"},
    "start_description": {
        "english": "{role_status}\nHelp, bot information, and settings are available now. Lessons, portfolio tools, and simulations unlock after the tutorial. Your progress follows you across servers.\n\n{status}\n\nYour simulated cash is **${money:,}**. New accounts begin with **$10,000** and no real money is involved. The tutorial has nine stages, guided practice, and a retry-friendly checkpoint.",
        "thai": "{role_status}\nคำสั่งช่วยเหลือ ข้อมูลบอต และการตั้งค่าใช้ได้แล้ว บทเรียน พอร์ต และแบบจำลองจะเปิดหลังจบบทแนะนำ ความก้าวหน้าของคุณติดตามไปทุกเซิร์ฟเวอร์\n\n{status}\n\nยอดเงินจำลองของคุณคือ **${money:,}** บัญชีใหม่เริ่มที่ **$10,000** และไม่มีเงินจริงเกี่ยวข้อง บทแนะนำมี 9 ช่วง แบบฝึกมีผู้ช่วย และจุดตรวจที่ลองใหม่ได้",
    },
    "start_access_name": {"english": "Access status", "thai": "สถานะการเข้าใช้"},
    "start_access_value": {
        "english": "Server setup: **not required**\nTutorial: **{tutorial_status}**",
        "thai": "การตั้งค่าเซิร์ฟเวอร์: **ไม่จำเป็น**\nบทแนะนำ: **{tutorial_status}**",
    },
    "command_server_settings_description": {
        "english": "Optional server defaults for join messages and leaderboards",
        "thai": "ตั้งค่าเสริมของเซิร์ฟเวอร์สำหรับข้อความต้อนรับและกระดานอันดับ",
    },
    "option_server_join_acknowledgement": {
        "english": "compact (default), silent, or full",
        "thai": "compact (ค่าเริ่มต้น), silent หรือ full",
    },
    "option_server_public_leaderboard": {
        "english": "Enable the opt-in learning board in this server (off by default)",
        "thai": "เปิดกระดานการเรียนแบบเลือกแสดงในเซิร์ฟเวอร์นี้ (ปิดเป็นค่าเริ่มต้น)",
    },
    "server_settings_permission": {
        "english": "Only members with **Manage Server** (or a file-authorized bot operator) can change server settings.",
        "thai": "เฉพาะสมาชิกที่มีสิทธิ์ **Manage Server** (หรือผู้ดูแลบอตที่อนุญาตในไฟล์) เท่านั้นที่เปลี่ยนการตั้งค่าเซิร์ฟเวอร์ได้",
    },
    "server_settings_title": {
        "english": "Server settings",
        "thai": "การตั้งค่าเซิร์ฟเวอร์",
    },
    "server_settings_description": {
        "english": "These options are optional. The bot already works with safe defaults and no administrator setup.",
        "thai": "ตัวเลือกเหล่านี้เป็นแบบเสริม บอตทำงานด้วยค่าเริ่มต้นที่ปลอดภัยโดยไม่ต้องตั้งค่าแอดมิน",
    },
    "server_settings_join_name": {
        "english": "Join acknowledgement",
        "thai": "ข้อความเมื่อบอตเข้าเซิร์ฟเวอร์",
    },
    "server_settings_leaderboard_name": {
        "english": "Public leaderboard allowed",
        "thai": "อนุญาตกระดานอันดับสาธารณะ",
    },
    "server_settings_footer": {
        "english": "Learners still control their own ranking visibility in /settings.",
        "thai": "ผู้เรียนยังควบคุมการแสดงอันดับของตนเองใน /settings",
    },
    "status_complete": {"english": "complete", "thai": "เสร็จแล้ว"},
    "status_incomplete": {"english": "not complete", "thai": "ยังไม่เสร็จ"},
    "start_experience_name": {"english": "Choose your experience", "thai": "เลือกระดับประสบการณ์"},
    "start_experience_value": {
        "english": "• **Beginner:** New to basic terms\n• **Some experience:** Understands buying, staying in cash, and selling owned assets\n• **Experienced:** Wants a quick refresher",
        "thai": "• **มือใหม่:** ยังไม่รู้คำศัพท์พื้นฐาน\n• **เคยลองมาบ้าง:** เข้าใจการซื้อ การพักเงินสด และการขายสินทรัพย์ที่ถืออยู่\n• **มีประสบการณ์:** ต้องการทบทวนแบบกระชับ",
    },
    "simulation_disclaimer_footer": {
        "english": "All money and companies in the exercises are simulated",
        "thai": "เงินและบริษัททั้งหมดในแบบฝึกเป็นข้อมูลจำลอง",
    },
    "learn_tutorial_title": {"english": "Begin with the tutorial", "thai": "เริ่มจากบทแนะนำก่อน"},
    "learn_tutorial_description": {
        "english": "Choose your experience, then the bot will explain simulation decisions, evidence, and protecting capital.",
        "thai": "เลือกประสบการณ์ของคุณ แล้วบอตจะอธิบายการตัดสินใจในแบบจำลอง การใช้หลักฐาน และการปกป้องเงินทุน",
    },
    "missions_tutorial_required": {
        "english": "Complete the `/start` tutorial before opening daily missions.",
        "thai": "จบบทแนะนำด้วย `/start` ก่อนเปิดภารกิจรายวัน",
    },
    "lessons_tutorial_required": {
        "english": "Complete the `/start` tutorial before opening lessons.",
        "thai": "จบบทแนะนำด้วย `/start` ก่อนเปิดบทเรียน",
    },
    "lesson_number_invalid": {
        "english": "The lesson number must be from 1 to {count}.",
        "thai": "หมายเลขบทเรียนต้องอยู่ระหว่าง 1 ถึง {count}",
    },
    "portfolio_market_button": {"english": "Market", "thai": "ตลาด"},
    "portfolio_trade_button": {"english": "Trade", "thai": "ซื้อขาย"},
    "portfolio_review_button": {"english": "Review", "thai": "ทบทวน"},
    "portfolio_time_button": {"english": "Advance time", "thai": "ข้ามเวลา"},
    "portfolio_previous_button": {"english": "Previous", "thai": "ก่อนหน้า"},
    "portfolio_next_button": {"english": "Next page", "thai": "หน้าถัดไป"},
    "portfolio_go_trade_button": {"english": "Open trading", "thai": "ไปซื้อขาย"},
    "portfolio_back_button": {"english": "Back to Portfolio Center", "thai": "กลับศูนย์พอร์ต"},
    "portfolio_pnl_button": {"english": "P&L sources", "thai": "ที่มา P&L"},
    "portfolio_risk_button": {"english": "Risk check", "thai": "ตรวจความเสี่ยง"},
    "portfolio_journal_button": {"english": "Decision journal", "thai": "สมุดบันทึก"},
    "portfolio_statement_button": {"english": "Monthly statement", "thai": "รายงานรายเดือน"},
    "portfolio_skip_day": {"english": "1 day", "thai": "1 วัน"},
    "portfolio_skip_week": {"english": "1 week", "thai": "1 สัปดาห์"},
    "portfolio_skip_month": {"english": "1 month", "thai": "1 เดือน"},
    "portfolio_skip_three_months": {"english": "3 months", "thai": "3 เดือน"},
    "portfolio_skip_year": {"english": "1 year", "thai": "1 ปี"},
    "portfolio_buy_option": {"english": "Buy an asset", "thai": "ซื้อสินทรัพย์"},
    "portfolio_buy_option_description": {"english": "Enter an amount, reason, and risk plan", "thai": "กรอกจำนวนเงิน เหตุผลซื้อ และแผนความเสี่ยง"},
    "portfolio_sell_option": {"english": "Sell an owned asset", "thai": "ขายสินทรัพย์ที่ถืออยู่"},
    "portfolio_sell_option_description": {"english": "Available only for a current portfolio holding", "thai": "ใช้ได้เฉพาะสินทรัพย์ที่มีอยู่ในพอร์ต"},
    "portfolio_trade_placeholder_full": {"english": "Choose Buy or sell an owned asset", "thai": "เลือกซื้อหรือขายสินทรัพย์ที่ถืออยู่"},
    "portfolio_trade_placeholder_buy": {"english": "Choose Buy; no positions are available to sell", "thai": "เลือกซื้อ ขณะนี้ยังไม่มีสถานะให้ขาย"},
    "experience_beginner": {"english": "Beginner", "thai": "มือใหม่"},
    "experience_familiar": {"english": "Some experience", "thai": "เคยลองมาบ้าง"},
    "experience_experienced": {"english": "Experienced", "thai": "มีประสบการณ์"},
    "tutorial_back": {"english": "Back", "thai": "ย้อนกลับ"},
    "tutorial_next": {"english": "Next", "thai": "ถัดไป"},
    "tutorial_finish": {"english": "Finish tutorial", "thai": "จบบทแนะนำ"},
    "market_dividend": {"english": "simulated dividend {yield_pct:.1f}%/year", "thai": "ปันผลจำลอง {yield_pct:.1f}%/ปี"},
    "market_company_event": {"english": "Company event: {event}", "thai": "เหตุการณ์บริษัท: {event}"},
    "market_asset_description": {"english": "Activity: {description}", "thai": "ลักษณะกิจการ: {description}"},
    "market_title": {"english": "Simulated asset market — page {page}/{pages}", "thai": "ตลาดสินทรัพย์จำลอง — หน้า {page}/{pages}"},
    "market_empty": {"english": "No simulated assets are available.", "thai": "ยังไม่มีสินทรัพย์จำลองในตลาด"},
    "market_condition_name": {"english": "Market condition and benchmark", "thai": "ภาวะตลาดและดัชนีอ้างอิง"},
    "market_condition_value": {
        "english": "Condition: **{condition}** — {explanation}\nSimulated broad-market benchmark: **{benchmark:,.2f}**",
        "thai": "ภาวะ: **{condition}** — {explanation}\nดัชนีตลาดกว้างจำลอง: **{benchmark:,.2f}**",
    },
    "market_no_data": {"english": "No market data is available.", "thai": "ยังไม่มีข้อมูลตลาด"},
    "market_get_started_name": {"english": "How to begin a portfolio", "thai": "วิธีเริ่มสร้างพอร์ต"},
    "market_get_started_value": {
        "english": "Open `/portfolio` → **Trade**, then choose **Buy an asset**.\nUse `/portfolio` to track cash, portfolio value, and remaining unrealized profit or loss.",
        "thai": "เปิด `/portfolio` → **ซื้อขาย** แล้วเลือก **ซื้อสินทรัพย์**\nใช้ `/portfolio` เพื่อติดตามเงินสด มูลค่าพอร์ต และกำไรหรือขาดทุนที่ยังไม่ขาย",
    },
    "market_unknown_date": {"english": "unknown", "thai": "ไม่ทราบ"},
    "market_footer": {
        "english": "Showing {count} companies/assets • prices at {date} (Asia/Bangkok) • all data is simulated",
        "thai": "แสดง {count} บริษัท/สินทรัพย์ • ราคา ณ {date} (Asia/Bangkok) • ข้อมูลทั้งหมดเป็นการจำลอง",
    },
    "portfolio_title": {"english": "Simulated portfolio — {name}", "thai": "พอร์ตจำลอง — {name}"},
    "portfolio_headline": {
        "english": "Net worth **${net_worth:,.2f}** • today **${daily_change:+,.2f}** • versus benchmark **{relative:+.2f}%**",
        "thai": "มูลค่ารวม **${net_worth:,.2f}** • วันนี้ **${daily_change:+,.2f}** • เทียบดัชนี **{relative:+.2f}%**",
    },
    "portfolio_account_name": {"english": "Account summary", "thai": "สรุปบัญชี"},
    "portfolio_account_value": {
        "english": "Cash: **${cash:,.2f}** ({cash_pct:.1f}%)\nAsset value: **${market_value:,.2f}**\nRemaining unrealized P&L: **${unrealized:+,.2f}**\nRealized P&L: **${realized:+,.2f}**\nDividends received: **${dividends:,.2f}** • cash interest: **${interest:,.2f}**\nStock splits processed: **{splits}**\nTransactions: **{trades}**",
        "thai": "เงินสด: **${cash:,.2f}** ({cash_pct:.1f}%)\nมูลค่าสินทรัพย์: **${market_value:,.2f}**\nกำไร/ขาดทุนที่ยังไม่ขาย: **${unrealized:+,.2f}**\nกำไร/ขาดทุนที่รับรู้แล้ว: **${realized:+,.2f}**\nเงินปันผลรับแล้ว: **${dividends:,.2f}** • ดอกเบี้ยเงินสด: **${interest:,.2f}**\nการแตกหุ้นที่ดำเนินการ: **{splits}**\nธุรกรรม: **{trades}**",
    },
    "portfolio_benchmark_name": {"english": "Simulated broad market", "thai": "ตลาดกว้างจำลอง"},
    "portfolio_benchmark_value": {
        "english": "Current condition: **{condition}**\n{symbol}: **{value:,.2f}** ({change:+.2f}% today)\nPortfolio: **{portfolio:+.2f}% today** • difference: **{relative:+.2f}%**",
        "thai": "ภาวะปัจจุบัน: **{condition}**\n{symbol}: **{value:,.2f}** ({change:+.2f}% วันนี้)\nพอร์ต: **{portfolio:+.2f}% วันนี้** • ผลต่าง: **{relative:+.2f}%**",
    },
    "portfolio_position_value": {
        "english": "Holding **{quantity:.4f} units** • value **${market_value:,.2f}**\nAverage cost ${average_cost:,.2f} • current price ${price:,.2f}\nUnrealized **${unrealized:+,.2f} ({unrealized_pct:+.2f}%)** • allocation {allocation:.1f}%",
        "thai": "ถือ **{quantity:.4f} หน่วย** • มูลค่า **${market_value:,.2f}**\nต้นทุนเฉลี่ย ${average_cost:,.2f} • ราคาปัจจุบัน ${price:,.2f}\nคงค้าง **${unrealized:+,.2f} ({unrealized_pct:+.2f}%)** • สัดส่วน {allocation:.1f}%",
    },
    "portfolio_empty_name": {"english": "No assets held", "thai": "ยังไม่มีสินทรัพย์"},
    "portfolio_empty_value": {"english": "Open `/portfolio`, choose **Market**, then **Trade**.", "thai": "เปิด `/portfolio` แล้วเลือก **ตลาด** จากนั้นเลือก **ซื้อขาย**"},
    "portfolio_footer": {
        "english": "Valued at {date} • simulated assets, not real financial advice",
        "thai": "ประเมินราคา ณ {date} • เป็นสินทรัพย์จำลอง ไม่ใช่คำแนะนำทางการเงินจริง",
    },
    "portfolio_center_title": {"english": "Portfolio Center — {name}", "thai": "ศูนย์พอร์ต — {name}"},
    "portfolio_choose_name": {"english": "Choose a section", "thai": "เลือกส่วนที่ต้องการ"},
    "portfolio_choose_value": {
        "english": "📊 **Market** — view simulated asset prices\n💱 **Trade** — open Buy or owned-asset Sell\n🔎 **Review** — inspect P&L, risk, statements, or the journal\n⏩ **Advance time** — select a simulated period",
        "thai": "📊 **ตลาด** — ดูราคาสินทรัพย์จำลอง\n💱 **ซื้อขาย** — เปิดซื้อหรือขายสินทรัพย์ที่ถืออยู่\n🔎 **ทบทวน** — ตรวจ P&L ความเสี่ยง รายงาน หรือสมุดบันทึก\n⏩ **ข้ามเวลา** — เลือกช่วงเวลาจำลอง",
    },
    "portfolio_section_trade_title": {"english": "Trade", "thai": "ซื้อขาย"},
    "portfolio_section_trade_value": {"english": "Choose **Buy an asset** or, when available, **Sell an owned asset**. Each form asks only the information needed for that action.", "thai": "เลือก **ซื้อสินทรัพย์** หรือ **ขายสินทรัพย์ที่ถืออยู่** เมื่อมีสถานะ แบบฟอร์มจะถามเฉพาะข้อมูลที่จำเป็น"},
    "portfolio_section_review_title": {"english": "Portfolio review", "thai": "ทบทวนพอร์ต"},
    "portfolio_section_review_value": {"english": "Choose **P&L sources**, **Risk check**, **Monthly statement**, or the **Decision journal**.", "thai": "เลือก **ที่มา P&L**, **ตรวจความเสี่ยง**, **รายงานรายเดือน** หรือ **สมุดบันทึก**"},
    "portfolio_section_time_title": {"english": "Advance simulated time", "thai": "ข้ามเวลาจำลอง"},
    "portfolio_section_time_value": {"english": "Choose one period from one day to one year. The result shows cash income, splits, benchmark comparison, inflation, and path risk.", "thai": "เลือกช่วงเวลาตั้งแต่ 1 วันถึง 1 ปี ผลลัพธ์จะแสดงรายได้เงินสด การแตกหุ้น ดัชนี เงินเฟ้อ และความเสี่ยงระหว่างทาง"},
    "portfolio_section_guidance": {"english": "This section", "thai": "ส่วนนี้"},
    "glossary_not_found": {
        "english": "No glossary term matched **{term}**. Open `/research` and choose **Search glossary** to browse all terms.",
        "thai": "ไม่พบคำศัพท์ที่ตรงกับ **{term}** เปิด `/research` แล้วเลือก **ค้นคำศัพท์** เพื่อดูทั้งหมด",
    },
    "glossary_title": {"english": "Investing glossary", "thai": "คำศัพท์การลงทุน"},
    "glossary_partial_footer": {
        "english": "Showing {shown} of {total} terms",
        "thai": "แสดง {shown} จาก {total} คำ",
    },
    "glossary_complete_footer": {
        "english": "Found {total} terms • search again from the glossary button in /research",
        "thai": "พบ {total} คำ • ค้นเพิ่มเติมผ่านปุ่มคำศัพท์ใน /research",
    },
    "modal_glossary_title": {"english": "Search the investing glossary", "thai": "ค้นคำศัพท์การลงทุน"},
    "modal_glossary_label": {"english": "Term or search words", "thai": "คำศัพท์หรือคำค้น"},
    "modal_glossary_placeholder": {"english": "For example: risk, stock, portfolio, or leave blank", "thai": "เช่น ความเสี่ยง หุ้น พอร์ต หรือเว้นว่างเพื่อดูทั้งหมด"},
    "modal_question_title": {"english": "Ask the educational knowledge base", "thai": "ถามคลังความรู้เพื่อการศึกษา"},
    "modal_question_label": {"english": "Investing question", "thai": "คำถามการลงทุน"},
    "modal_question_placeholder": {"english": "For example: How does SET TRI differ from SET Index?", "thai": "เช่น SET TRI ต่างจาก SET Index อย่างไร"},
    "modal_buy_title": {"english": "Buy a simulated asset", "thai": "ซื้อสินทรัพย์จำลอง"},
    "modal_sell_title": {"english": "Sell a simulated asset", "thai": "ขายสินทรัพย์จำลอง"},
    "modal_symbol_label": {"english": "Asset symbol", "thai": "สัญลักษณ์สินทรัพย์"},
    "modal_symbol_placeholder": {"english": "For example: SIMVALUE", "thai": "เช่น SIMVALUE"},
    "modal_buy_amount_label": {"english": "Simulated amount", "thai": "จำนวนเงินจำลอง"},
    "modal_buy_amount_placeholder": {"english": "Minimum 10; for example: 1000", "thai": "ขั้นต่ำ 10 เช่น 1000"},
    "modal_buy_reason_label": {"english": "Why buy this asset?", "thai": "ทำไมจึงต้องการซื้อสินทรัพย์นี้?"},
    "modal_buy_reason_placeholder": {"english": "What evidence or reasoning supports the purchase?", "thai": "ข้อมูลหรือเหตุผลใดสนับสนุนการซื้อ"},
    "modal_risk_plan_label": {"english": "When will you review or sell?", "thai": "จะทบทวนหรือขายเมื่อใด?"},
    "modal_risk_plan_placeholder": {"english": "For example: 8% loss, one month, or thesis changes", "thai": "เช่น ขาดทุน 8% ถือ 1 เดือน หรือสมมติฐานเปลี่ยน"},
    "modal_sell_amount_label": {"english": "Value to sell", "thai": "มูลค่าที่ต้องการขาย"},
    "modal_sell_amount_placeholder": {"english": "Leave blank to sell the full position", "thai": "เว้นว่างเพื่อขายทั้งหมด"},
    "modal_sell_reason_label": {"english": "Why sell now?", "thai": "ทำไมจึงต้องการขายตอนนี้?"},
    "modal_sell_reason_placeholder": {"english": "For example: goal reached, risk increased, or thesis changed", "thai": "เช่น ถึงเป้าหมาย ความเสี่ยงเพิ่ม หรือแผนเดิมเปลี่ยน"},
    "error_amount_whole": {"english": "The amount must be a whole number, for example 1000.", "thai": "จำนวนเงินต้องเป็นเลขจำนวนเต็ม เช่น 1000"},
    "error_amount_positive": {"english": "The amount must be greater than zero.", "thai": "จำนวนเงินต้องมากกว่าศูนย์"},
    "error_simulation_no_cash": {"english": "This account has no positive simulated cash available for a new position. Ask an administrator to reset the simulation balance if needed.", "thai": "บัญชีนี้ไม่มีเงินสดจำลองที่เป็นบวกสำหรับเปิดสถานะใหม่ หากจำเป็นให้ติดต่อผู้ดูแลเพื่อรีเซ็ตยอดจำลอง"},
    "portfolio_tutorial_required": {
        "english": "Complete the `/start` tutorial before opening portfolio tools. The checkpoint can be retried and does not permanently restrict you.",
        "thai": "โปรดทำบทแนะนำใน `/start` ให้เสร็จก่อนเปิดเครื่องมือพอร์ต คุณลองทำจุดตรวจความรู้ใหม่ได้และระบบจะไม่จำกัดคุณถาวร",
    },
    "simulation_tutorial_required": {
        "english": "Complete the `/start` tutorial before continuing this simulation. Reopen `/simulate` after the checkpoint is passed.",
        "thai": "โปรดทำบทแนะนำใน `/start` ให้เสร็จก่อนทำสถานการณ์จำลองต่อ เมื่อผ่านจุดตรวจความรู้แล้วให้เปิด `/simulate` ใหม่",
    },
    "simulation_session_changed": {
        "english": "Your tutorial or simulated cash changed after this exercise opened, so the result was not applied. Run `/simulate` again to use the current account state.",
        "thai": "สถานะบทแนะนำหรือยอดเงินจำลองเปลี่ยนหลังเปิดแบบฝึกนี้ ระบบจึงยังไม่บันทึกผล โปรดใช้ `/simulate` ใหม่เพื่อใช้สถานะบัญชีล่าสุด",
    },
    "error_sale_amount_whole": {"english": "The sale value must be a whole number, or leave it blank to sell the full position.", "thai": "มูลค่าที่ขายต้องเป็นเลขจำนวนเต็ม หรือเว้นว่างเพื่อขายทั้งหมด"},
    "modal_simulation_title": {"english": "Five-day simulation", "thai": "สถานการณ์จำลองห้าวัน"},
    "modal_simulation_amount_label": {"english": "Simulated position size", "thai": "ขนาดสถานะจำลอง"},
    "modal_simulation_amount_placeholder": {"english": "For example: 1000", "thai": "เช่น 1000"},
    "modal_simulation_seed_label": {"english": "Class scenario seed (optional)", "thai": "เมล็ดแบบฝึกชั้นเรียน (ไม่บังคับ)"},
    "modal_simulation_seed_placeholder": {"english": "For example: class-a-week-1 or 4821", "thai": "เช่น class-a-week-1 หรือ 4821"},
    "research_ask_button": {"english": "Ask a sourced question", "thai": "ถามคำถามมีแหล่งอ้างอิง"},
    "research_news_button": {"english": "Open Fictional News Lab", "thai": "เปิดห้องปฏิบัติการข่าวสมมติ"},
    "research_glossary_button": {"english": "Search glossary", "thai": "ค้นคำศัพท์"},
    "research_thai_topics_button": {"english": "Browse Thai-market topics", "thai": "ดูหัวข้อตลาดไทย"},
    "research_home_button": {"english": "Research home", "thai": "หน้าหลักค้นคว้า"},
    "rag_helpful_button": {"english": "Helpful", "thai": "มีประโยชน์"},
    "rag_unclear_button": {"english": "Unclear", "thai": "ไม่ชัดเจน"},
    "rag_incorrect_button": {"english": "Incorrect", "thai": "ไม่ถูกต้อง"},
    "rag_feedback_saved": {
        "english": "Your private rating was saved. Only the rating, question category, and opaque answer ID are retained.",
        "thai": "บันทึกคะแนนส่วนตัวแล้ว ระบบเก็บเฉพาะคะแนน หมวดคำถาม และรหัสคำตอบที่ไม่เปิดเผยเนื้อหา",
    },
    "research_title": {"english": "Research Center", "thai": "ศูนย์ค้นคว้า"},
    "research_description": {
        "english": "Ask sourced educational questions, open Fictional News Lab, or search beginner terms from one screen.",
        "thai": "ถามความรู้ที่มีแหล่งอ้างอิง เปิดห้องปฏิบัติการข่าวสมมติ หรือค้นคำศัพท์สำหรับผู้เริ่มต้นจากหน้าจอเดียว",
    },
    "research_ask_name": {"english": "Ask a sourced question", "thai": "ถามคำถามที่มีแหล่งอ้างอิง"},
    "research_ask_value": {
        "english": "Use **Ask a sourced question** to enter a question. The bot answers from approved knowledge and says when the available evidence is insufficient.",
        "thai": "ใช้ **ถามคำถามที่มีแหล่งอ้างอิง** เพื่อพิมพ์คำถาม บอตตอบจากคลังความรู้ที่อนุมัติและบอกเมื่อหลักฐานไม่เพียงพอ",
    },
    "research_explore_name": {"english": "Explore", "thai": "สำรวจข้อมูล"},
    "research_explore_value": {
        "english": "• **Fictional News Lab:** practice scenarios with no live-news source\n• **Glossary:** short definitions for beginners\n• **Thai-market topics:** bilingual examples involving SET and the Thai SEC",
        "thai": "• **ห้องปฏิบัติการข่าวสมมติ:** สถานการณ์ฝึกที่ไม่มีแหล่งข่าวสด\n• **คำศัพท์:** คำอธิบายสั้นสำหรับผู้เริ่มต้น\n• **หัวข้อตลาดไทย:** ตัวอย่างสองภาษาเกี่ยวกับ SET และ ก.ล.ต.",
    },
    "education_not_advice_footer": {
        "english": "Educational information • not personal financial advice",
        "thai": "ข้อมูลเพื่อการศึกษา • ไม่ใช่คำแนะนำทางการเงินส่วนบุคคล",
    },
    "thai_topics_title": {"english": "Thai-market topic examples", "thai": "ตัวอย่างหัวข้อตลาดไทย"},
    "thai_topics_description": {
        "english": "Choose **Ask a sourced question** and use these examples as a starting point.",
        "thai": "เลือก **ถามคำถามที่มีแหล่งอ้างอิง** แล้วใช้ตัวอย่างเหล่านี้เป็นจุดเริ่มต้น",
    },
    "thai_topics_market_name": {"english": "Markets and products", "thai": "ตลาดและผลิตภัณฑ์"},
    "thai_topics_market_value": {
        "english": "• How does SET TRI differ from SET Index?\n• Does buying a stock on its XD date receive the dividend?\n• Can a DR have currency risk?\n• What risks do leveraged ETFs have?",
        "thai": "• SET TRI ต่างจาก SET Index อย่างไร\n• ซื้อหุ้นวัน XD ได้ปันผลไหม\n• DR มีความเสี่ยงค่าเงินหรือไม่\n• ETF แบบ Leveraged มีความเสี่ยงอะไร",
    },
    "thai_topics_protection_name": {"english": "Investor protection", "thai": "การคุ้มครองผู้ลงทุน"},
    "thai_topics_protection_value": {
        "english": "• What is SEC Check First used for?\n• What should be checked in a Fund Fact Sheet?\n• How can a Thai digital-asset licence be checked?\n• What are common investment-scam warning signs?",
        "thai": "• SEC Check First ใช้ทำอะไร\n• Fund Fact Sheet ต้องดูอะไร\n• ตรวจใบอนุญาตสินทรัพย์ดิจิทัลไทยอย่างไร\n• สัญญาณเตือนกลโกงลงทุนมีอะไรบ้าง",
    },
}


DISCORD_TEXT_LIMITS: dict[str, int] = {
    "goal_select_placeholder": 150,
    "goal_selected_placeholder": 150,
    "goal_remove": 100,
    "goal_remove_description": 100,
    "assessment_leave": 80,
    "assessment_confidence_unsure": 80,
    "assessment_confidence_low": 80,
    "assessment_confidence_medium": 80,
    "assessment_confidence_high": 80,
    "assessment_next": 80,
    "assessment_finish": 80,
    "assessment_reflection_title": 45,
    "assessment_reflection_label": 45,
    "assessment_reflection_placeholder": 100,
    "button_continue_lesson": 80,
    "button_view_curriculum": 80,
    "button_daily_missions": 80,
    "button_achievements": 80,
    "button_glossary": 80,
    "button_capstone": 80,
    "button_topics_review": 80,
    "button_start_practice": 80,
    "button_review_practice": 80,
    "button_delayed_review": 80,
    "button_view_terms": 80,
    "button_back_curriculum": 80,
    "button_start_capstone": 80,
    "modal_glossary_title": 45,
    "modal_glossary_label": 45,
    "modal_glossary_placeholder": 100,
    "modal_question_title": 45,
    "modal_question_label": 45,
    "modal_question_placeholder": 100,
    "modal_buy_title": 45,
    "modal_sell_title": 45,
    "modal_symbol_label": 45,
    "modal_symbol_placeholder": 100,
    "modal_buy_amount_label": 45,
    "modal_buy_amount_placeholder": 100,
    "modal_buy_reason_label": 45,
    "modal_buy_reason_placeholder": 100,
    "modal_risk_plan_label": 45,
    "modal_risk_plan_placeholder": 100,
    "modal_sell_amount_label": 45,
    "modal_sell_amount_placeholder": 100,
    "modal_sell_reason_label": 45,
    "modal_sell_reason_placeholder": 100,
    "modal_simulation_title": 45,
    "modal_simulation_amount_label": 45,
    "modal_simulation_amount_placeholder": 100,
    "modal_simulation_seed_label": 45,
    "modal_simulation_seed_placeholder": 100,
    "research_ask_button": 80,
    "research_news_button": 80,
    "research_glossary_button": 80,
    "research_thai_topics_button": 80,
    "research_home_button": 80,
    "rag_helpful_button": 80,
    "rag_unclear_button": 80,
    "rag_incorrect_button": 80,
    "experience_beginner": 80,
    "experience_familiar": 80,
    "experience_experienced": 80,
    "tutorial_back": 80,
    "tutorial_next": 80,
    "tutorial_finish": 80,
    "portfolio_market_button": 80,
    "portfolio_trade_button": 80,
    "portfolio_review_button": 80,
    "portfolio_time_button": 80,
    "portfolio_previous_button": 80,
    "portfolio_next_button": 80,
    "portfolio_go_trade_button": 80,
    "portfolio_back_button": 80,
    "portfolio_pnl_button": 80,
    "portfolio_risk_button": 80,
    "portfolio_journal_button": 80,
    "portfolio_statement_button": 80,
    "portfolio_skip_day": 80,
    "portfolio_skip_week": 80,
    "portfolio_skip_month": 80,
    "portfolio_skip_three_months": 80,
    "portfolio_skip_year": 80,
    "portfolio_buy_option": 100,
    "portfolio_buy_option_description": 100,
    "portfolio_sell_option": 100,
    "portfolio_sell_option_description": 100,
    "portfolio_trade_placeholder_full": 150,
    "portfolio_trade_placeholder_buy": 150,
}


def _format_fields(template: str) -> set[str]:
    return {
        field_name.split(".", 1)[0].split("[", 1)[0]
        for _, field_name, _, _ in Formatter().parse(template)
        if field_name
    }


class Translator:
    """Central catalog interface that never falls through to another language."""

    def __init__(
        self,
        catalog: dict[str, dict[str, str]] | None = None,
        default_language: str = "english",
        development: bool | None = None,
    ):
        self.catalog = catalog if catalog is not None else COPY
        self.default_language = normalize_language(default_language)
        self.development = DEVELOPMENT_MODE if development is None else bool(development)
        self.missing_requests: set[str] = set()

    def text(self, key: str, language: object | None = None, **values: Any) -> str:
        normalized = normalize_language(
            self.default_language if language is None else language
        )
        translations = self.catalog.get(key, {})
        template = str(translations.get(normalized, "") or "").strip()
        if not template:
            missing = f"{key}:{normalized}"
            self.missing_requests.add(missing)
            if self.development:
                return f"⟦MISSING {missing}⟧"
            raise KeyError(f"Missing localization: {key}/{normalized}")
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


def missing_content_marker(key: str, language: object) -> str:
    """Record missing structured content without borrowing another language."""
    normalized = normalize_language(language)
    missing = f"{key}:{normalized}"
    TRANSLATOR.missing_requests.add(missing)
    if TRANSLATOR.development:
        return f"⟦MISSING {missing}⟧"
    raise KeyError(f"Missing localized content: {key}/{normalized}")


def catalog_gaps() -> list[str]:
    """Return keys missing a supported language; used by the owner-run audit."""
    return [
        f"{key}:{language}"
        for key, translations in sorted(COPY.items())
        for language in SUPPORTED_LANGUAGES
        if not str(translations.get(language, "")).strip()
    ]


def catalog_report() -> dict[str, list[str] | int]:
    """Return deterministic developer findings for parity, placeholders, and limits."""
    missing = catalog_gaps()
    placeholder_mismatches = []
    length_violations = []
    for key, translations in sorted(COPY.items()):
        english = str(translations.get("english", "") or "")
        thai = str(translations.get("thai", "") or "")
        if english and thai and _format_fields(english) != _format_fields(thai):
            placeholder_mismatches.append(
                f"{key}: english={sorted(_format_fields(english))}, thai={sorted(_format_fields(thai))}"
            )
        limit = DISCORD_TEXT_LIMITS.get(key)
        if limit is None and (
            (key.startswith("command_") and key.endswith("_description"))
            or key.startswith("option_")
        ):
            limit = 100
        if limit:
            for language in SUPPORTED_LANGUAGES:
                size = len(str(translations.get(language, "") or ""))
                if size > limit:
                    length_violations.append(f"{key}:{language} is {size}/{limit}")
    return {
        "keys": len(COPY),
        "missing": missing,
        "placeholder_mismatches": placeholder_mismatches,
        "length_violations": length_violations,
        "runtime_missing_requests": sorted(TRANSLATOR.missing_requests),
    }
