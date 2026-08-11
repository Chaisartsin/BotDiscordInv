"""Settings and accessibility embeds."""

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





def accessibility_settings_embed(preferences: dict) -> Embed:
    language = preferences.get("language", "english")
    is_thai = language == "thai"
    policy = personalization_policy(
        preferences.get("experience_level"),
        preferences.get("reading_mode"),
    )
    em = Embed(
        title="♿ User Experience & Accessibility",
        description=(
            (
                "ปรับภาษา วิธีอ่าน การแสดงกราฟ ความหนาแน่นของหน้าจอ การเคลื่อนไหว และความเป็นส่วนตัวให้เหมาะกับคุณ "
                "การตั้งค่าจะถูกบันทึกและใช้กับคำสั่งครั้งถัดไป"
            )
            if is_thai
            else (
                "Choose your language, reading style, chart display, screen density, "
                "motion preference, privacy, and public-ranking visibility. "
                "Your choices are saved and used by future commands."
            )
        ),
        color=discord.Color.teal(),
    )
    em.add_field(
        name="🧭 ระดับประสบการณ์" if is_thai else "🧭 Experience mode",
        value=(
            f"**{experience_label(policy.experience_level, language)}**\n"
            + personalization_note(policy, language)
        ),
        inline=False,
    )
    for key in PREFERENCE_DEFINITIONS:
        definition = preference_definition(key, language)
        value = preferences[key]
        option = preference_option(key, value, language)
        em.add_field(
            name=f"{definition['emoji']} {definition['title']}",
            value=f"**{option['label']}**\n{option['description']}",
            inline=False,
        )
    em.add_field(
        name="รองรับเสมอ" if is_thai else "Always supported",
        value=(
            (
                "• กราฟมีคำอธิบายสั้นและยาวเป็นข้อความ พร้อมตารางเมื่ออ่านรูปไม่ได้\n"
                "• สถานะบวก/ลบมีคำว่า ขึ้น/ลง/ทรงตัว ไม่ใช้สีหรืออีโมจิอย่างเดียว\n"
                "• จอเล็กใช้เลย์เอาต์กระชับ และทุกหน้าหลายตอนมีหมายเลขหน้า\n"
                "• ปุ่มเรียงลำดับคงที่ มีคำสั่งกู้คืนเมื่อหมดอายุ และมีปุ่มอธิบายใหม่/ศัพท์"
            )
            if is_thai
            else (
                "• Charts include short and extended text alternatives, plus tables when images are hard to read\n"
                "• Gains and losses use Up/Down/Flat words, not color or emoji alone\n"
                "• Compact layouts reduce phone scrolling and multi-page screens show page numbers\n"
                "• Buttons keep a consistent order, expired controls name a recovery command, and results offer simplify/glossary shortcuts"
            )
        ),
        inline=False,
    )
    ranking_hidden = preferences.get("ranking_visibility", "hidden") != "shown"
    em.add_field(
        name=(
            "🏆 การแสดงในอันดับสาธารณะ"
            if is_thai
            else "🏆 Public ranking visibility"
        ),
        value=(
            (
                "**ซ่อนอยู่** — ชื่อของคุณไม่ปรากฏในอันดับ การเปลี่ยนทำได้ที่ **จอเล็กและการเคลื่อนไหว**"
                if ranking_hidden
                else "**แสดงอยู่** — เปิด **จอเล็กและการเคลื่อนไหว** เพื่อซ่อนจากอันดับสาธารณะได้ทุกเมื่อ"
            )
            if is_thai
            else (
                "**Hidden** — your name is excluded from learning and simulated-value rankings. Change this under **Screen and motion**."
                if ranking_hidden
                else "**Shown** — open **Screen and motion** anytime to hide yourself from public rankings."
            )
        ),
        inline=False,
    )
    em.set_footer(
        text=(
            "เมนูนี้เป็นส่วนตัว • ใช้ /settings เพื่อกลับมาเปลี่ยนได้ทุกเมื่อ"
            if is_thai
            else "This menu is private • Use /settings to change it at any time"
        )
    )
    return em


