"""Administrator embeds."""

from __future__ import annotations

import re
from io import BytesIO
from pathlib import Path
from typing import Any

import discord
from discord import Embed, File, Interaction, app_commands
from discord.errors import Forbidden, HTTPException, NotFound

from ..Views_Modals import (
    AdminOwnedView,
    ErrorHandledModal,
    ErrorHandledView,
    FileAdminOwnedView,
    OwnedView,
)
from ..Localization import normalize_language, tr
from ..Accessibility import (
    CORE_PREFERENCE_KEYS,
    DISPLAY_PREFERENCE_KEYS,
    PREFERENCE_DEFINITIONS,
    preference_definition,
    preference_option,
)
from ..Privacy_Communication import (
    deletion_consequences_text,
    export_preview_summary,
    public_ranking_confirm_text,
    public_response_confirm_text,
    rag_external_ai_disclosure,
)
from ..Data_Management import (
    delete_personal_data,
    export_personal_data,
    export_personal_data_bytes,
)
from ..User_Data import (
    get_all_users,
    get_learning_progress,
    get_user_money,
    get_user_preferences,
    get_user_stats,
    reset_user_preferences,
    set_experience_level,
    set_ranking_visibility,
    set_user_preference,
)
from ..Personalization import (
    PersonalizationPolicy,
    compact_text,
    experience_label,
    formula_explanation,
    guided_example,
    personalization_note,
    personalization_policy,
)
from ..Command_Center import CATEGORIES, commands_for_category
from ..ui_common import *  # noqa: F403

# Bindable globals assigned by Main after import.
store_path = None
safe_followup = None
interaction_language = None
stored_user_language = None
personalized_preferences = None
user_personalization = None
prefers_private = None
append_recovery_footer = None
PORTFOLIO_INTERACTIONS = None
SIMULATION_INTERACTIONS = None
BOT_VERSION = ""
BOT_NAME = ""
BOT_RELEASE_NAME = ""
BOT_ADMIN_ROLE_NAME = "Invest Bot Admin"
STUDENT_ROLE_NAME = "Invest Student"
AI = None
MODEL_ID = None
DATA_DIR = None
LESSONS = None
CURRICULUM_GROUPS = None
CAPSTONE_QUESTIONS = None
MARKET_CONDITIONS = None
ASSETS = None
STRUCTURED_LOGGER = None
PERMISSIONS = None
QUANTITY_DISPLAY_EPSILON = 1e-8

# Cross-links filled by Main.configure_extracted_ui()
ExperienceLevelView = None
TutorialView = None
LearningHomeView = None
AccessibilitySettingsView = None
accessibility_settings_embed = None
glossary = None
paper_buy = None
paper_sell = None
show_portfolio_home = None
profile = None
learning_dashboard = None
ComplexCommandInfoButton = None
GlossarySearchModal = None
AskInvestModal = None
PortfolioHubView = None
PortfolioTradeConfirmView = None
BuyTradeModal = None
SellTradeModal = None
TradeReflectionModal = None
InvestView = None
PaidAnalysisConfirmView = None
SimulationChoiceConfirmView = None
SimulationReasonModal = None
FirstSimulationSurveyModal = None
NewsAnalysisView = None
AssessmentSession = None
AssessmentConfidenceView = None
AssessmentQuestionView = None
AssessmentFeedbackView = None
AssessmentReflectionModal = None
LessonQuizView = None
CapstoneStartView = None
CurriculumGroupSelect = None
LessonSelect = None
LearningGoalSelect = None
make_simpler_explanation = None
chart_short_alternative = None
chart_extended_alternative = None
daily_path_table = None
prefers_compact = None
prefers_reduced_motion = None
limit_embed_fields = None
status_word = None
page_indicator = None
direction_status = None
CHART_COLORS = None
fictional_data_label = None
beginner_view_title = None
detail_view_title = None
pre_decision_checklist = None
scenario_vs_portfolio_text = None
movement_timeline = None
plain_cost_explanations = None
reasoning_comparison = None
luck_vs_process_reminder = None
analysis_access_notice = None
process_outcome_message = None
generate_outcome_graph = None
_file_from_path = None
_fit_embed_total = None
_clip_text = None
generate_tip_and_reason = None
record_admin_audit = None
load_bot_admin_ids = None
is_bot_admin = None
management_role = None
administrator_health_snapshot = None
admin_health_embed = None
collect_admin_health = None
inspect_command_tree = None
validate_command_coverage = None
recent_rag_quality_events = None
summarize_rag_quality = None
get_knowledge_governance_status = None
validate_citation_links = None
recent_beta_feedback = None
category_label = None
record_analytics_event = None
analytics_event_counts = None
build_learning_analytics = None
format_learning_analytics = None
TUTORIAL_PAGES = None
TUTORIAL_PAGES_EN = None
GLOSSARY = None
GLOSSARY_ENGLISH = None
Scenario = None
leave_assessment = None
assessment_confidence_embed = None
assessment_question_embed = None
assessment_feedback_embed = None
capstone_intro_embed = None
topics_to_review_embed = None
lesson_numbers_for_group = None
curriculum_group_text = None
lesson_text = None
goal_related_lessons = None
learning_goal_label = None
normalize_learning_goal = None

time_skip_result_embed = None
portfolio_hub_embed = None
portfolio_section_embed = None
market_overview_embed = None
portfolio_attribution_embed = None
portfolio_risk_embed = None
monthly_portfolio_statement_embed = None
trade_journal_embed = None
trade_reflection_embed = None
trade_receipt_embed = None
complex_command_info_embed = None
command_center_overview_embed = None
command_category_embed = None
bot_introduction_embed = None
research_hub_embed = None
tutorial_embed = None
lesson_embed = None
learning_path_embed = None
assessment_state_label = None
localized_assessment_questions = None
mission_reward_text = None
daily_missions_embed = None
achievements_embed = None
_fit_lines = None
_fit_lines_with_count = None
_fit_embed_total = None
_clip_text = None
_file_from_path = None
show_portfolio_home = None
paper_buy = None
paper_sell = None
glossary = None
profile = None
learning_dashboard = None
leave_assessment = None
assessment_confidence_embed = None
assessment_question_embed = None
assessment_feedback_embed = None
capstone_intro_embed = None
topics_to_review_embed = None
administrator_health_snapshot = None
admin_health_embed = None
rag_quality_report_embed = None
role_management_embed = None
student_admin_embed = None
beta_feedback_report_embed = None
CATEGORY_ENGLISH_COPY = None
COMMAND_ENGLISH_COPY = None





def role_management_embed(
    guild: discord.Guild,
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    is_thai = language == "thai"
    admin_role = management_role(guild, BOT_ADMIN_ROLE_NAME)
    student_role = management_role(guild, STUDENT_ROLE_NAME)
    file_admins_in_guild = sum(
        guild.get_member(user_id) is not None
        for user_id in load_bot_admin_ids()
    )
    em = Embed(
        title=(
            "บทบาทของ Invest Learning Bot"
            if is_thai
            else "Invest Learning Bot roles"
        ),
        description=(
            "สิทธิ์ dashboard มาจากไฟล์ `BOT_ADMINS.txt` เท่านั้น "
            f"พบผู้ดูแลจากไฟล์ในเซิร์ฟเวอร์นี้ **{file_admins_in_guild} คน**"
            if is_thai
            else "Dashboard access comes only from `BOT_ADMINS.txt`. "
            f"This server contains **{file_admins_in_guild}** file-authorized administrators."
        ),
        color=discord.Color.dark_teal(),
    )
    em.add_field(
        name=BOT_ADMIN_ROLE_NAME,
        value=(
            (
                f"ป้ายแสดงผลสร้างแล้ว • ซิงก์ **{len(admin_role.members)} คน**"
                if admin_role
                else "ยังไม่ได้สร้าง"
            )
            if is_thai
            else (
                f"Display role created • **{len(admin_role.members)} members** synchronized"
                if admin_role
                else "Not created"
            )
        ),
        inline=False,
    )
    em.add_field(
        name=STUDENT_ROLE_NAME,
        value=(
            (
                f"สร้างแล้ว • สมาชิก **{len(student_role.members)}** คน"
                if student_role
                else "ยังไม่ได้สร้าง"
            )
            if is_thai
            else (
                f"Created • **{len(student_role.members)} members**"
                if student_role
                else "Not created"
            )
        ),
        inline=False,
    )
    em.add_field(
        name="ขอบเขตสิทธิ์" if is_thai else "Permission boundaries",
        value=(
            "• File Admin: เปิด dashboard และจัดการข้อมูลนักเรียน\n"
            "• Invest Bot Admin: ป้าย Discord ที่ซิงก์จากไฟล์ ไม่มีสิทธิ์ด้วยตัวเอง\n"
            "• Student: ถูกนับและแสดงใน dashboard เมื่อมีบทบาท Student\n"
            "• เพิ่ม/ลบผู้ดูแลจริงโดยแก้ `BOT_ADMINS.txt` หนึ่ง Discord ID ต่อบรรทัด"
            if is_thai
            else "• File Admin: opens the dashboard and manages learner data\n"
            "• Invest Bot Admin: a synchronized Discord label; it grants no access by itself\n"
            "• Student: included in the dashboard while holding the Student role\n"
            "• Add or remove real administrators in `BOT_ADMINS.txt`, one Discord ID per line"
        ),
        inline=False,
    )
    em.set_footer(
        text=(
            "บอตต้องมี Manage Roles และบทบาทของบอตต้องอยู่สูงกว่าบทบาทที่สร้าง"
            if is_thai
            else "The bot needs Manage Roles, and its own role must be above the roles it manages"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    return em


def student_admin_embed(
    student: discord.Member,
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    is_thai = language == "thai"
    stats = get_user_stats(student.id, student.name, store_path)
    snapshot = portfolio_snapshot(
        stats.get("portfolio_holdings", {}),
        int(stats.get("money", 0)),
        stats.get("portfolio_market_date"),
        stats,
    )
    em = Embed(
        title=(
            f"จัดการข้อมูลผู้เรียน — {student.display_name[:70]}"
            if is_thai
            else f"Manage learner data — {student.display_name[:70]}"
        ),
        description=(
            f"ID: `{student.id}` • การเปลี่ยนแปลงทุกครั้งถูกบันทึกใน audit log\n"
            "ปุ่มรีเซ็ตต้องยืนยันอีกครั้งก่อนดำเนินการ"
            if is_thai
            else f"ID: `{student.id}` • every change is recorded in the audit log.\n"
            "Reset actions require a separate confirmation."
        ),
        color=discord.Color.orange(),
    )
    em.add_field(
        name="บัญชีจำลอง" if is_thai else "Simulated account",
        value=(
            f"เงินสด **${int(stats.get('money', 0)):,}**\n"
            f"สถานการณ์ 5 วัน **{int(stats.get('rounds', 0))} รอบ**\n"
            f"ชนะ/แพ้ **{int(stats.get('wins', 0))}/{int(stats.get('losses', 0))}**"
            if is_thai
            else f"Cash **${int(stats.get('money', 0)):,}**\n"
            f"Five-day scenarios **{int(stats.get('rounds', 0))}**\n"
            f"Wins/losses **{int(stats.get('wins', 0))}/{int(stats.get('losses', 0))}**"
        ),
        inline=False,
    )
    em.add_field(
        name="การเรียน" if is_thai else "Learning",
        value=(
            f"บทแนะนำ **{'จบแล้ว' if int(stats.get('onboarding_complete', 0)) else 'ยังไม่จบ'}**\n"
            f"บทเรียน **{int(stats.get('lesson_progress', 0))}/{len(LESSONS)}**\n"
            f"Learning XP **{int(stats.get('learning_xp', 0))}**"
            if is_thai
            else f"Tutorial **{'completed' if int(stats.get('onboarding_complete', 0)) else 'not completed'}**\n"
            f"Lessons **{int(stats.get('lesson_progress', 0))}/{len(LESSONS)}**\n"
            f"Learning XP **{int(stats.get('learning_xp', 0))}**"
        ),
        inline=False,
    )
    em.add_field(
        name="พอร์ตจำลอง" if is_thai else "Simulated portfolio",
        value=(
            f"มูลค่ารวม **${snapshot['net_worth']:,.2f}**\n"
            f"สินทรัพย์ **{snapshot['position_count']} รายการ**\n"
            f"ธุรกรรม **{int(stats.get('portfolio_trade_count', 0))}**"
            if is_thai
            else f"Total value **${snapshot['net_worth']:,.2f}**\n"
            f"Assets **{snapshot['position_count']}**\n"
            f"Trades **{int(stats.get('portfolio_trade_count', 0))}**"
        ),
        inline=False,
    )
    append_recovery_footer(em, language, "dashboard")
    return em


def admin_audit_embed(
    entries: list[dict],
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    is_thai = language == "thai"
    em = Embed(
        title=(
            "การเปลี่ยนแปลงล่าสุดของผู้ดูแล"
            if is_thai
            else "Recent administrator changes"
        ),
        color=discord.Color.dark_gold(),
    )
    if not entries:
        em.description = (
            "ยังไม่มีการเปลี่ยนแปลงข้อมูลโดยผู้ดูแล"
            if is_thai
            else "No administrator data changes have been recorded."
        )
        append_recovery_footer(em, language, "dashboard")
        return em
    lines = []
    for entry in reversed(entries):
        timestamp = str(entry.get("timestamp", ""))[:19].replace("T", " ")
        student = entry.get("student_name") or ("ระบบ" if is_thai else "System")
        details = entry.get("details") or {}
        detail_text = ", ".join(
            f"{key}={value}" for key, value in list(details.items())[:4]
        )
        lines.append(
            f"• `{timestamp}` **{entry.get('admin_name', 'Admin')}** → "
            f"**{student}**: `{entry.get('action', 'unknown')}`"
            + (f" ({detail_text})" if detail_text else "")
        )
    em.description = "\n".join(lines)[:4000]
    em.set_footer(
        text=(
            "เวลา UTC • แสดงสูงสุด 10 รายการล่าสุด"
            if is_thai
            else "Times are UTC • showing up to 10 recent entries"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    return em


def _feedback_excerpt(value: object, limit: int) -> str:
    text = discord.utils.escape_mentions(str(value or "").strip())
    # Avoid discord.py 2.7's Python 3.13-deprecated positional ``re.sub`` call
    # while keeping administrator feedback from injecting Markdown formatting.
    text = re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~])", r"\\\1", text)
    return text[:limit] or "—"


def beta_feedback_report_embed(
    entries: list[dict],
    language: str = "english",
) -> Embed:
    """Render a private, server-filtered closed-beta report."""
    language = normalize_language(language)
    is_thai = language == "thai"
    summary = summarize_beta_feedback(entries)
    average = summary["average_ease"]
    average_text = f"{average:.1f}/5" if average is not None else "—"
    top_areas = ", ".join(
        f"{_feedback_excerpt(area, 35)} ({count})"
        for area, count in summary["top_areas"]
    ) or "—"
    em = Embed(
        title=(
            "🧪 รายงานผลตอบรับช่วง Closed Beta"
            if is_thai
            else "🧪 Closed Beta Feedback Report"
        ),
        description=(
            (
                f"รายการในเซิร์ฟเวอร์นี้ **{summary['total']}** • "
                f"คะแนนความง่ายเฉลี่ย **{average_text}** จาก {summary['rated']} คะแนน\n"
                f"หัวข้อที่พบบ่อย: {top_areas}"
            )
            if is_thai
            else (
                f"Entries for this server **{summary['total']}** • "
                f"average ease **{average_text}** from {summary['rated']} ratings\n"
                f"Common areas: {top_areas}"
            )
        ),
        color=discord.Color.teal(),
    )
    if not entries:
        em.add_field(
            name="สถานะ" if is_thai else "Status",
            value=(
                "ยังไม่มีผลตอบรับจากเซิร์ฟเวอร์นี้"
                if is_thai
                else "No feedback has been submitted from this server yet."
            ),
            inline=False,
        )
    for entry in entries[:8]:
        rating = entry.get("ease_rating")
        rating_text = f"{rating}/5" if rating in {1, 2, 3, 4, 5} else "—"
        timestamp = str(entry.get("timestamp", ""))[:16].replace("T", " ")
        report_id = _feedback_excerpt(entry.get("feedback_id"), 16)
        area = _feedback_excerpt(entry.get("area"), 80)
        author = _feedback_excerpt(entry.get("username"), 80)
        # Eight entries share Discord's 6,000-character aggregate embed limit.
        details = _feedback_excerpt(entry.get("details"), 450)
        em.add_field(
            name=f"#{report_id} • {area} • {rating_text}",
            value=f"{details}\n{author} • {timestamp} UTC"[:1024],
            inline=False,
        )
    em.set_footer(
        text=(
            "ส่วนตัว • เฉพาะ File Admin • แสดงสูงสุด 8 รายการล่าสุดจาก 200 รายการ"
            if is_thai
            else "Private • File Admin only • newest 8 shown from up to 200 entries"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    return em


def rag_quality_report_embed(
    summary: dict,
    governance: dict,
    language: str = "english",
) -> Embed:
    """Render private retrieval quality without exposing stored question text."""
    language = normalize_language(language)
    is_thai = language == "thai"
    total = int(summary.get("queries", 0))
    answered = int(summary.get("answered", 0))
    unanswered = int(summary.get("unanswered", 0))
    answer_rate = answered / total * 100.0 if total else 0.0
    em = Embed(
        title="🧠 รายงานคุณภาพ RAG" if is_thai else "🧠 RAG Quality Report",
        description=(
            f"คำถาม **{total}** • ตอบจากหลักฐานสำเร็จ **{answered}** ({answer_rate:.1f}%) • ตอบไม่ได้ **{unanswered}**"
            if is_thai
            else f"Questions **{total}** • grounded answers **{answered}** ({answer_rate:.1f}%) • unanswered **{unanswered}**"
        ),
        color=discord.Color.dark_blue(),
    )
    language_lines = []
    for key in ("english", "thai"):
        row = summary.get("languages", {}).get(key, {})
        label = "English" if key == "english" else "ไทย"
        language_lines.append(
            (
                f"**{label}:** ทดลองค้น {int(row.get('attempts', 0))} ครั้ง • "
                f"อัตราตอบได้ {float(row.get('answer_rate', 0.0)) * 100:.1f}% • "
                f"คะแนนผลลัพธ์แรกเฉลี่ย {float(row.get('average_top_score', 0.0)):.3f}"
                if is_thai
                else f"**{label}:** {int(row.get('attempts', 0))} attempts • "
                f"answer rate {float(row.get('answer_rate', 0.0)) * 100:.1f}% • "
                f"average top score {float(row.get('average_top_score', 0.0)):.3f}"
            )
        )
    em.add_field(
        name="แยกตามภาษา" if is_thai else "Language retrieval",
        value="\n".join(language_lines),
        inline=False,
    )

    weak_lines = []
    for row in summary.get("weak_categories", [])[:5]:
        label = category_label(row["category"], language)
        weak_lines.append(
            (
                f"• **{label}** — ตอบไม่ได้ {row['unanswered']}/{row['attempts']} • "
                f"คะแนน {row['average_top_score']:.3f} • "
                f"ไม่ชัดเจน {row['unclear']} / ไม่ถูกต้อง {row['incorrect']}"
                if is_thai
                else f"• **{label}** — {row['unanswered']}/{row['attempts']} unanswered • "
                f"score {row['average_top_score']:.3f} • "
                f"unclear {row['unclear']} / incorrect {row['incorrect']}"
            )
        )
    em.add_field(
        name="พื้นที่ค้นคืนอ่อน" if is_thai else "Weak retrieval areas",
        value=("\n".join(weak_lines) or ("ยังไม่มีข้อมูล" if is_thai else "No retrieval data yet."))[:1024],
        inline=False,
    )

    unanswered_lines = []
    for row in summary.get("unanswered_topics", [])[:6]:
        reasons = ", ".join(
            f"{reason} {count}"
            for reason, count in sorted(row.get("failure_reasons", {}).items())
        ) or ("ไม่ทราบ" if is_thai else "unknown")
        last_seen = str(row.get("last_unanswered", ""))[:10] or "—"
        unanswered_lines.append(
            f"• **{category_label(row['category'], language)}:** {row['unanswered']} • {reasons} • {last_seen}"
        )
    em.add_field(
        name="หมวดคำถามที่ตอบไม่ได้" if is_thai else "Unanswered question categories",
        value=("\n".join(unanswered_lines) or ("ยังไม่มีคำถามที่ตอบไม่ได้" if is_thai else "No unanswered questions recorded."))[:1024],
        inline=False,
    )

    feedback = summary.get("feedback", {})
    em.add_field(
        name="คะแนนคำตอบแบบส่วนตัว" if is_thai else "Private answer ratings",
        value=(
            f"มีประโยชน์ **{int(feedback.get('helpful', 0))}** • "
            f"ไม่ชัดเจน **{int(feedback.get('unclear', 0))}** • "
            f"ไม่ถูกต้อง **{int(feedback.get('incorrect', 0))}**\n"
            f"คิวตรวจคำตอบไม่ถูกต้อง **{int(summary.get('open_incorrect_reviews', 0))}** • "
            f"คำถามที่ส่งมาเมื่อตอบไม่ได้ **{int(summary.get('open_unanswered_submissions', 0))}**"
            if is_thai
            else f"Helpful **{int(feedback.get('helpful', 0))}** • "
            f"Unclear **{int(feedback.get('unclear', 0))}** • "
            f"Incorrect **{int(feedback.get('incorrect', 0))}**\n"
            f"Open incorrect-answer reviews **{int(summary.get('open_incorrect_reviews', 0))}** • "
            f"Open unanswered submissions **{int(summary.get('open_unanswered_submissions', 0))}**"
        ),
        inline=False,
    )
    em.add_field(
        name="ต้นทุนและเวลาตอบ" if is_thai else "Cost and latency",
        value=(
            f"เวลาตอบเฉลี่ย **{float(summary.get('average_latency_ms', 0.0)):.0f} ms** • "
            f"ต้นทุนโดยประมาณ **${float(summary.get('estimated_cost_usd', 0.0)):.4f}**"
            if is_thai
            else f"Average latency **{float(summary.get('average_latency_ms', 0.0)):.0f} ms** • "
            f"Estimated cost **${float(summary.get('estimated_cost_usd', 0.0)):.4f}**"
        ),
        inline=False,
    )
    category_lines = []
    for row in summary.get("categories", [])[:6]:
        if not row.get("attempts"):
            continue
        eng = row.get("languages", {}).get("english", {})
        thai_row = row.get("languages", {}).get("thai", {})
        category_lines.append(
            f"• **{category_label(row['category'], language)}** — "
            f"EN {float(eng.get('answer_rate', 0.0)) * 100:.0f}% / "
            f"TH {float(thai_row.get('answer_rate', 0.0)) * 100:.0f}% • "
            f"latency {float(row.get('average_latency_ms', 0.0)):.0f} ms"
        )
    em.add_field(
        name="แดชบอร์ดตามหมวด" if is_thai else "Per-category dashboard",
        value=("\n".join(category_lines) or ("ยังไม่มีข้อมูล" if is_thai else "No category data yet."))[:1024],
        inline=False,
    )

    reviews = governance.get("review_counts", {})
    links = governance.get("link_counts", {})
    versions = ", ".join(governance.get("versions", [])) or "—"
    owners = ", ".join(
        f"{owner} ({count})"
        for owner, count in sorted((governance.get("owner_counts") or {}).items())
    ) or "curriculum-owner"
    warning_lines = []
    for warning in governance.get("review_expiry_warnings", [])[:5]:
        warning_lines.append(
            f"• `{warning.get('id', '')}` owner `{warning.get('source_owner', '')}` "
            f"due {warning.get('review_due_on', '—')} ({warning.get('days_remaining')}d)"
        )
    warning_block = (
        "\n".join(warning_lines)
        if warning_lines
        else ("ไม่มีรายการใกล้หมดอายุ" if is_thai else "No upcoming review warnings")
    )
    em.add_field(
        name="การกำกับคลังความรู้" if is_thai else "Knowledge governance",
        value=(
            f"รายการ **{int(governance.get('entries', 0))}** • เวอร์ชัน **{versions}**\n"
            f"ผู้รับผิดชอบ: {owners}\n"
            f"ทบทวน: ปัจจุบัน {int(reviews.get('current', 0))} • ล้าสมัย {int(reviews.get('outdated', 0))} • ไม่ถูกต้อง {int(reviews.get('invalid', 0))}\n"
            f"ลิงก์: ใช้ได้ {int(links.get('valid', 0))} • จำกัด {int(links.get('restricted', 0))} • เสีย {int(links.get('broken', 0))} • ตรวจไม่ได้ {int(links.get('unavailable', 0))} • ยังไม่ตรวจ {int(links.get('not_checked', 0))}\n"
            f"รายการที่ถูกแจ้งเตือน **{int(governance.get('outdated_entries', 0))}** • "
            f"ใกล้ครบกำหนดทบทวน **{int(governance.get('review_expiry_warning_count', 0))}** "
            f"(หน้าต่าง {int(governance.get('review_warning_days', 45))} วัน)\n"
            f"{warning_block}"
            if is_thai
            else f"Entries **{int(governance.get('entries', 0))}** • versions **{versions}**\n"
            f"Owners: {owners}\n"
            f"Review: current {int(reviews.get('current', 0))} • outdated {int(reviews.get('outdated', 0))} • invalid {int(reviews.get('invalid', 0))}\n"
            f"Links: valid {int(links.get('valid', 0))} • restricted {int(links.get('restricted', 0))} • broken {int(links.get('broken', 0))} • unavailable {int(links.get('unavailable', 0))} • not checked {int(links.get('not_checked', 0))}\n"
            f"Flagged entries **{int(governance.get('outdated_entries', 0))}** • "
            f"review due soon **{int(governance.get('review_expiry_warning_count', 0))}** "
            f"(window {int(governance.get('review_warning_days', 45))} days)\n"
            f"{warning_block}"
        )[:1024],
        inline=False,
    )
    em.set_footer(
        text=(
            "ส่วนตัว • เฉพาะ File Admin • เก็บผลค้นคืนแบบไม่บันทึกข้อความคำถามหรือคำตอบ "
            "ยกเว้นการส่งคำถามที่ตอบไม่ได้แบบสมัครใจซึ่งถูกทำความสะอาดแล้ว"
            if is_thai
            else "Private • File Admin only • retrieval telemetry stores no question or answer text "
            "except optional sanitized unanswered submissions"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    return em


