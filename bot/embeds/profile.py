"""Leaderboard helpers and embeds."""

from __future__ import annotations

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





def leaderboard_state(
    interaction: Interaction,
    category: str = "learning",
) -> tuple[dict, str, bool]:
    """Build a server-scoped board while retaining the caller's private result."""
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    private = prefers_private(preferences)
    _ = get_user_money(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    all_users = get_all_users(store_path)
    member_ids = None
    if interaction.guild is not None:
        member_ids = {
            member.id
            for member in interaction.guild.members
            if not member.bot
        }
    board = build_learning_leaderboard(
        all_users,
        len(LESSONS),
        category,
        interaction.user.id,
        member_ids,
    )
    return board, preferences["language"], private


def _leaderboard_metric_text(entry: dict, category: str, is_thai: bool) -> str:
    if category == "lessons":
        return (
            f"**{entry['lessons_completed']}/{entry['lesson_count']} บท** "
            f"({entry['lesson_score']:.1f}%)"
            if is_thai
            else f"**{entry['lessons_completed']}/{entry['lesson_count']} lessons** "
            f"({entry['lesson_score']:.1f}%)"
        )
    if category == "reflection":
        return (
            f"**{entry['reflection_score']:.1f}/100** • "
            f"ทบทวนคุณภาพสูง {entry['strong_reflections']}/{entry['reflection_count']}"
            if is_thai
            else f"**{entry['reflection_score']:.1f}/100** • "
            f"{entry['strong_reflections']}/{entry['reflection_count']} strong reflections"
        )
    if category == "risk_planning":
        return (
            f"**{entry['risk_planning_score']:.1f}/100** • "
            f"มีแผน {entry['prepared_risk_plans']}/{entry['planned_entries']} รายการ"
            if is_thai
            else f"**{entry['risk_planning_score']:.1f}/100** • "
            f"{entry['prepared_risk_plans']}/{entry['planned_entries']} positions planned"
        )
    if category == "diversification":
        if not entry.get("risk_has_positions"):
            return (
                "**ยังประเมินไม่ได้** • ยังไม่มีสินทรัพย์"
                if is_thai
                else "**Not assessed yet** • no holdings"
            )
        detail = (
            f"สัดส่วนใหญ่สุด {entry['largest_position_pct']:.1f}% • "
            f"กลุ่มพฤติกรรมสูงสุด {entry['similar_group_pct']:.1f}%"
            if is_thai
            else f"largest position {entry['largest_position_pct']:.1f}% • "
            f"largest behaviour group {entry['similar_group_pct']:.1f}%"
        )
        return f"**{entry['diversification_score']:.1f}/100** • {detail}"
    if category == "participation":
        return (
            f"**{entry['participation_score']:.1f}/100** • "
            f"ทำภารกิจ {entry['mission_days_completed']} วัน"
            if is_thai
            else f"**{entry['participation_score']:.1f}/100** • "
            f"{entry['mission_days_completed']} mission days completed"
        )
    if category == "net_worth":
        return (
            f"**${entry['net_worth']:,.2f}** • เพื่อความบันเทิงเท่านั้น"
            if is_thai
            else f"**${entry['net_worth']:,.2f}** • entertainment only"
        )
    return (
        f"**{entry['learning_score']:.1f}/100** • "
        f"บทเรียน {entry['lessons_completed']}/{entry['lesson_count']}"
        if is_thai
        else f"**{entry['learning_score']:.1f}/100** • "
        f"lessons {entry['lessons_completed']}/{entry['lesson_count']}"
    )


def _leaderboard_public_metric_text(
    entry: dict,
    category: str,
    is_thai: bool,
) -> str:
    """Expose only the minimum score needed for a public ranking row."""
    if category == "lessons":
        return (
            f"**{entry['lessons_completed']}/{entry['lesson_count']} บท**"
            if is_thai
            else f"**{entry['lessons_completed']}/{entry['lesson_count']} lessons**"
        )
    if category == "net_worth":
        return (
            f"**${entry['net_worth']:,.2f}** • เพื่อความบันเทิงเท่านั้น"
            if is_thai
            else f"**${entry['net_worth']:,.2f}** • entertainment only"
        )
    field = LEADERBOARD_CATEGORIES[category]["field"]
    return f"**{entry[field]:.1f}/100**"


def learning_leaderboard_embed(
    board: dict,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    policy = policy or personalization_policy("familiar", "standard")
    is_thai = language == "thai"
    category = board["category"]
    definition = board["definition"]
    category_label = definition["thai"] if is_thai else definition["label"]
    entertainment = bool(definition.get("entertainment"))
    title = (
        "🎮 อันดับมูลค่าจำลอง — เพื่อความบันเทิงเท่านั้น"
        if entertainment and is_thai
        else "🎮 Simulated net worth — entertainment only"
        if entertainment
        else f"{definition['emoji']} อันดับ{category_label}"
        if is_thai
        else f"{definition['emoji']} {category_label} leaderboard"
    )
    if entertainment:
        description = (
            "มุมมองเสริมนี้ไม่มีผลต่ออันดับการเรียน XP เหรียญ หรือความก้าวหน้า "
            "กำไรชั่วคราวไม่ใช่หลักฐานว่าตัดสินใจได้ดี"
            if is_thai
            else "This optional view does not affect learning rank, XP, badges, or "
            "progress. A temporary gain is not evidence of a sound decision."
        )
        color = discord.Color.orange()
    else:
        description = (
            "อันดับหลักวัดความก้าวหน้าทางการเรียนและคุณภาพกระบวนการตัดสินใจ "
            "ไม่ใช้กำไร ผลตอบแทน อัตราชนะ หรือมูลค่าพอร์ต"
            if is_thai
            else "The primary ranking measures learning progress and decision process. "
            "Profit, returns, win rate, and net worth are never scoring inputs."
        )
        color = discord.Color.blurple()

    entries = board["entries"][:10]
    if entries:
        lines = []
        for entry in entries:
            crown = "👑 " if entry["rank"] == 1 else ""
            lines.append(
                f"{crown}**#{entry['rank']} {entry['username']}** — "
                f"{_leaderboard_public_metric_text(entry, category, is_thai)}"
            )
        ranking_text = "\n".join(lines)
    else:
        ranking_text = (
            "ยังไม่มีผู้เรียนที่เลือกแสดงในอันดับนี้"
            if is_thai
            else "No learners are currently visible in this ranking."
        )

    em = Embed(title=title, description=description, color=color)
    em.add_field(
        name=(f"10 อันดับแรก — {category_label}" if is_thai else f"Top 10 — {category_label}"),
        value=ranking_text[:1024],
        inline=False,
    )

    caller = board.get("caller")
    if caller is None:
        caller_text = "ยังไม่มีข้อมูลของคุณ" if is_thai else "You do not have ranking data yet."
    elif caller["ranking_visibility"] == "hidden":
        metric = _leaderboard_metric_text(caller, category, is_thai)
        caller_text = (
            f"**ซ่อนจากสาธารณะ** • ผลส่วนตัวของคุณ: {metric}"
            if is_thai
            else f"**Hidden from public rankings** • Your private result: {metric}"
        )
    else:
        metric = _leaderboard_metric_text(caller, category, is_thai)
        caller_text = (
            f"**อันดับ {board['caller_rank']}/{board['visible_count']}** • {metric}"
            if is_thai
            else f"**Rank {board['caller_rank']}/{board['visible_count']}** • {metric}"
        )
    em.add_field(
        name="สถานะของคุณ" if is_thai else "Your status",
        value=caller_text[:1024],
        inline=False,
    )

    if category == "learning":
        em.add_field(
            name="วิธีคิดคะแนนการเรียน" if is_thai else "How the learning score works",
            value=formula_explanation("learning_score", policy, language),
            inline=False,
        )
    elif not entertainment:
        score_explanations = {
            "lessons": (
                "นับบทเรียนที่จบจากทุกบทที่เลือกเอง"
                if is_thai
                else "Counts completed lessons from the lessons each learner chose."
            ),
            "reflection": (
                "ให้คะแนนการทบทวนกระบวนการสูงสุด 3 ครั้ง ตามความครบถ้วนของหลักฐาน แผน และบทเรียนที่ได้"
                if is_thai
                else "Scores up to three process reflections for the quality of evidence, plan review, and lessons learned."
            ),
            "risk_planning": (
                "นับสถานะที่มีแผนความเสี่ยงเฉพาะเจาะจง สูงสุด 3 แผนเพื่อได้คะแนนเต็ม"
                if is_thai
                else "Counts positions with a specific risk plan; three prepared plans earn full credit."
            ),
            "diversification": (
                "ประเมินการกระจายตามจำนวนสถานะ ประเภทสินทรัพย์ กลุ่มธุรกิจ การกระจุกตัว และพฤติกรรมร่วม"
                if is_thai
                else "Assesses positions, asset types, sectors, concentration, and shared behaviour factors."
            ),
            "participation": (
                "นับวันที่ทำภารกิจและความหลากหลายของกิจกรรมการเรียน ไม่มีการหักคะแนนเมื่อขาดช่วง"
                if is_thai
                else "Counts completed mission days and learning-activity breadth; missing a streak never removes points."
            ),
        }
        em.add_field(
            name="วิธีคิดคะแนน" if is_thai else "How this score works",
            value=score_explanations[category][:1024],
            inline=False,
        )
    if not entertainment:
        em.add_field(
            name="หลักความปลอดภัย" if is_thai else "Safety rule",
            value=(
                "การถือกระจุกตัวหรือสินทรัพย์ที่เคลื่อนไหวคล้ายกันลดได้เฉพาะคะแนนการกระจาย "
                "กำไรชั่วคราวไม่สามารถชดเชยหรือเพิ่มอันดับการเรียน • อันดับสาธารณะ"
                "แสดงเฉพาะคะแนน ไม่แสดงรายการถือครอง ข้อความแผน หรือข้อความทบทวน"
                if is_thai
                else "Concentration and similarly behaving holdings can only lower the "
                "diversification score. Temporary gains cannot offset this or raise a learning rank. "
                "Public rows show scores, never holdings or written plans and reflections."
            ),
            inline=False,
        )
    em.set_footer(
        text=(
            f"แสดง {board['visible_count']} คน • ซ่อน {board['hidden_count']} คน • "
            "เปลี่ยนการแสดงผลได้ทุกเมื่อใน /settings"
            if is_thai
            else f"{board['visible_count']} visible • {board['hidden_count']} hidden • "
            "Change your visibility any time in /settings"
        )
    )
    append_recovery_footer(em, language, "profile")
    return em


