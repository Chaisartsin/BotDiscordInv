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
    get_server_settings,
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
    # Community boards stay private messages by default; public channel replies
    # remain a separate opt-in preference.
    private = True
    _ = get_user_money(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    guild = interaction.guild
    settings = get_server_settings(guild.id if guild is not None else None)
    board_enabled = bool(settings.get("public_leaderboard", False))
    all_users = get_all_users(store_path) if guild is not None else {}
    # Prefer durable memberships over the privileged members cache so joining
    # never depends on seeing other learners' presence.
    member_ids = set(all_users.keys()) if guild is not None else set()
    board = build_learning_leaderboard(
        all_users,
        len(LESSONS),
        category,
        interaction.user.id,
        member_ids,
        board_enabled=board_enabled,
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
            f"วันที่มีแผน {entry['prepared_risk_plans']}"
            if is_thai
            else f"**{entry['risk_planning_score']:.1f}/100** • "
            f"{entry['prepared_risk_plans']} planned risk days"
        )
    if category == "participation":
        return (
            f"**{entry['participation_score']:.1f}/100** • "
            f"วันที่เข้าร่วม {entry['mission_days_completed']}"
            if is_thai
            else f"**{entry['participation_score']:.1f}/100** • "
            f"{entry['mission_days_completed']} participation days"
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
    """Expose only score totals — never balances, holdings, or written text."""
    if category == "lessons":
        return (
            f"**{entry['lessons_completed']}/{entry['lesson_count']} บท**"
            if is_thai
            else f"**{entry['lessons_completed']}/{entry['lesson_count']} lessons**"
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
    title = (
        f"{definition['emoji']} อันดับ{category_label}"
        if is_thai
        else f"{definition['emoji']} {category_label} leaderboard"
    )
    description = (
        "อันดับนี้วัดเฉพาะกิจกรรมในเซิร์ฟเวอร์นี้ และไม่ใช้กำไร ยอดเงิน หรือรายการถือครอง "
        "ค่าเริ่มต้นคือซ่อนตัว และเซิร์ฟเวอร์ต้องเปิดกระดานเอง"
        if is_thai
        else "This board measures only activity inside this server. Profit, balances, "
        "and holdings are never shown. Participation is hidden by default, and the "
        "server must opt in to enable the board."
    )
    color = discord.Color.blurple()
    em = Embed(title=title, description=description, color=color)

    if not board.get("board_enabled", True):
        ranking_text = (
            "เซิร์ฟเวอร์นี้ยังไม่ได้เปิดกระดานการเรียนสาธารณะ "
            "ผู้ดูแลสามารถเปิดได้ใน `/server-settings`"
            if is_thai
            else "This server has not enabled the public learning board. "
            "A Manage Server member can turn it on in `/server-settings`."
        )
    elif not board.get("board_available", True):
        needed = int(board.get("min_participants") or 3)
        opted = int(board.get("opted_in_count") or 0)
        ranking_text = (
            f"ยังไม่แสดงอันดับจนกว่าจะมีผู้เลือกแสดงอย่างน้อย **{needed}** คน "
            f"(ตอนนี้ {opted} คน) เพื่อลดการระบุตัวตน"
            if is_thai
            else f"Rankings stay hidden until at least **{needed}** learners opt in "
            f"(currently {opted}) so individuals are harder to single out."
        )
    else:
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
    elif board.get("board_available"):
        metric = _leaderboard_metric_text(caller, category, is_thai)
        caller_text = (
            f"**อันดับ {board['caller_rank']}/{board['visible_count']}** • {metric}"
            if is_thai
            else f"**Rank {board['caller_rank']}/{board['visible_count']}** • {metric}"
        )
    else:
        metric = _leaderboard_metric_text(caller, category, is_thai)
        caller_text = (
            f"**เลือกแสดงแล้ว** • ผลส่วนตัวของคุณ: {metric}"
            if is_thai
            else f"**Opted in** • Your private result: {metric}"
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
    else:
        score_explanations = {
            "lessons": (
                "นับเฉพาะบทเรียนที่จบในเซิร์ฟเวอร์นี้"
                if is_thai
                else "Counts only lessons completed while active in this server."
            ),
            "reflection": (
                "ให้คะแนนคุณภาพการทบทวนสูงสุดหนึ่งครั้งต่อวัน ในเซิร์ฟเวอร์นี้เท่านั้น"
                if is_thai
                else "Scores at most one reflection quality credit per day in this server."
            ),
            "risk_planning": (
                "นับวันที่เขียนแผนความเสี่ยงเฉพาะเจาะจงในเซิร์ฟเวอร์นี้ โดยมีผลตอบแทนลดลงเมื่อทำซ้ำ"
                if is_thai
                else "Counts distinct days with a specific risk plan in this server, with diminishing returns."
            ),
            "participation": (
                "นับวันที่เข้าร่วมกิจกรรมในเซิร์ฟเวอร์นี้ ไม่ใช้ยอดคลิกหรือกำไร"
                if is_thai
                else "Counts distinct participation days in this server. Click volume and profit never count."
            ),
        }
        em.add_field(
            name="วิธีคิดคะแนน" if is_thai else "How this score works",
            value=score_explanations[category][:1024],
            inline=False,
        )
    em.add_field(
        name="หลักความปลอดภัย" if is_thai else "Safety rule",
        value=(
            "ไม่แสดงยอดเงิน รายการถือครอง ข้อความแผน หรือข้อความทบทวน "
            "การเข้าร่วมเซิร์ฟเวอร์ใหม่ไม่เปิดเผยข้อมูลข้ามเซิร์ฟเวอร์ • "
            "ซ่อนตัวหรือออกจากเซิร์ฟเวอร์ได้ทันทีใน `/settings`"
            if is_thai
            else "Balances, holdings, written plans, and reflections are never shown. "
            "Joining a server never exposes cross-server learning data. "
            "Hide yourself or leave this server immediately in `/settings`."
        ),
        inline=False,
    )
    em.set_footer(
        text=(
            f"เลือกแสดง {board['visible_count']} คน • ซ่อน {board['hidden_count']} คน • "
            f"ขั้นต่ำ {board.get('min_participants', 3)} คนก่อนแสดงกระดาน • "
            "เปลี่ยนได้ใน /settings"
            if is_thai
            else f"{board['visible_count']} opted in • {board['hidden_count']} hidden • "
            f"min {board.get('min_participants', 3)} before the board displays • "
            "Change visibility any time in /settings"
        )
    )
    append_recovery_footer(em, language, "profile")
    return em

