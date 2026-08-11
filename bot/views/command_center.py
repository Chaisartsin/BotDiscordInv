"""Command center views and shared info button."""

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
from ..embeds.command_center import _category_copy, _command_copy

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





class ComplexCommandInfoButton(discord.ui.Button):
    """Reusable private help button for a complex command's main screen."""

    def __init__(
        self,
        command_name: str,
        owner_id: int,
        *,
        row: int | None = None,
        language: str = "english",
    ):
        self.command_name = command_name
        self.owner_id = int(owner_id)
        super().__init__(
            label="ข้อมูล" if normalize_language(language) == "thai" else "Info",
            emoji="ℹ️",
            style=discord.ButtonStyle.secondary,
            custom_id=f"command-info-{command_name}",
            row=row,
        )

    async def callback(self, interaction: Interaction):
        if interaction.user.id != self.owner_id:
            await safe_followup(
                interaction,
                content=tr(
                    "view_owned_by_another",
                    interaction_language(interaction),
                ),
                ephemeral=True,
            )
            return
        preferences = get_user_preferences(
            interaction.user.id,
            interaction.user.name,
            store_path,
        )
        try:
            from .Learning_Analytics import record_analytics_event

            record_analytics_event(f"help:{self.command_name}")
        except Exception:
            pass
        await safe_followup(
            interaction,
            embed=complex_command_info_embed(
                self.command_name,
                preferences["language"],
            ),
            ephemeral=True,
        )


class CommandCategorySelect(discord.ui.Select):
    def __init__(self, include_admin: bool, language: str = "english"):
        self.include_admin = include_admin
        self.language = "thai" if language == "thai" else "english"
        options = [
            discord.SelectOption(
                label=_category_copy(category, self.language)[0],
                value=category.id,
                emoji=category.emoji,
                description=_category_copy(category, self.language)[1][:100],
            )
            for category in CATEGORIES
            if include_admin
            or any(
                not command.admin_only
                for command in commands_for_category(category.id)
            )
        ]
        super().__init__(
            placeholder=(
                "เลือกหมวดคำสั่งเพื่อดูรายละเอียด"
                if self.language == "thai"
                else "Choose a command category"
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="command-center-category",
        )

    async def callback(self, interaction: Interaction):
        await interaction.response.edit_message(
            embed=command_category_embed(
                self.values[0],
                self.include_admin,
                self.language,
            ),
            view=self.view,
        )


class BetaFeedbackModal(ErrorHandledModal):
    """Collect one private, identity-linked closed-beta report."""

    def __init__(
        self,
        user_id: int,
        username: str,
        language: str = "english",
    ):
        self.user_id = int(user_id)
        self.username = username
        self.language = "thai" if language == "thai" else "english"
        is_thai = self.language == "thai"
        super().__init__(
            title=(
                "ส่งผลตอบรับช่วง Closed Beta"
                if is_thai
                else "Send Closed Beta Feedback"
            )
        )
        self.area_input = discord.ui.TextInput(
            label="คำสั่งหรือส่วนที่พบ" if is_thai else "Command or area",
            placeholder=(
                "เช่น /portfolio, บทเรียน, ภาษา"
                if is_thai
                else "For example: /portfolio, lessons, language"
            ),
            required=True,
            max_length=80,
        )
        self.details_input = discord.ui.TextInput(
            label=(
                "รายละเอียด (บันทึกบัญชีและเซิร์ฟเวอร์)"
                if is_thai
                else "Feedback (account/server recorded)"
            ),
            placeholder=(
                "บอกสิ่งที่สับสน ข้อผิดพลาด หรือสิ่งที่ควรปรับปรุง"
                if is_thai
                else "Describe confusion, a problem, or an improvement"
            ),
            style=discord.TextStyle.paragraph,
            required=True,
            min_length=15,
            max_length=1000,
        )
        self.rating_input = discord.ui.TextInput(
            label=(
                "ความง่าย 1–5 (ไม่บังคับ)"
                if is_thai
                else "Ease rating 1–5 (optional)"
            ),
            placeholder="1 = very difficult, 5 = very easy",
            required=False,
            max_length=1,
        )
        for item in (
            self.area_input,
            self.details_input,
            self.rating_input,
        ):
            self.add_item(item)

    async def on_submit(self, interaction: Interaction):
        is_thai = self.language == "thai"
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                (
                    "แบบฟอร์มนี้เป็นของผู้ใช้อื่น"
                    if is_thai
                    else "This feedback form belongs to another user."
                ),
                ephemeral=True,
            )
            return
        try:
            entry = record_beta_feedback(
                user_id=interaction.user.id,
                username=str(interaction.user),
                guild_id=getattr(interaction.guild, "id", None),
                guild_name=getattr(interaction.guild, "name", None),
                language=self.language,
                area=str(self.area_input.value),
                details=str(self.details_input.value),
                ease_rating=str(self.rating_input.value),
                bot_version=BOT_VERSION,
            )
        except FeedbackError as exc:
            await interaction.response.send_message(
                (
                    "ส่งไม่ได้ โปรดกรอกหัวข้อและรายละเอียด และใช้คะแนนจำนวนเต็ม 1–5 เท่านั้น"
                    if is_thai
                    else f"Feedback was not saved: {exc}"
                ),
                ephemeral=True,
            )
            return
        except OSError:
            await interaction.response.send_message(
                (
                    "บันทึกผลตอบรับไม่ได้ในขณะนี้ โปรดลองอีกครั้งภายหลัง"
                    if is_thai
                    else "Feedback could not be saved right now. Please try again later."
                ),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            (
                f"ขอบคุณ บันทึกผลตอบรับแบบส่วนตัวแล้ว • รหัส `{entry['feedback_id']}`\n"
                "File Admin ของบอตสามารถดูบัญชี เซิร์ฟเวอร์ และข้อความนี้เพื่อใช้ติดตามช่วง beta"
                if is_thai
                else (
                    f"Thank you. Your private feedback was saved • ID `{entry['feedback_id']}`\n"
                    "Bot File Admins can see the account, server, and message for beta follow-up."
                )
            ),
            ephemeral=True,
        )


class CommandCenterView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        include_admin: bool = False,
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=600,
            language=language,
            recovery_command="help",
        )
        self.username = username
        self.include_admin = include_admin
        self.language = language
        if self.language == "english":
            self.home.label = "Home"
            self.about_bot.label = "About"
            self.open_settings.label = "Settings"
            self.open_feedback.label = "Feedback"
        self.add_item(CommandCategorySelect(include_admin, self.language))

    @discord.ui.button(
        label="หน้าหลัก",
        emoji="🏠",
        style=discord.ButtonStyle.primary,
        custom_id="command-center-home",
    )
    async def home(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            embed=command_center_overview_embed(
                self.include_admin,
                self.language,
            ),
            view=self,
        )

    @discord.ui.button(
        label="เกี่ยวกับบอต",
        emoji="ℹ️",
        style=discord.ButtonStyle.secondary,
        custom_id="command-center-about",
    )
    async def about_bot(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        guild_name = interaction.guild.name if interaction.guild else None
        preferences = personalized_preferences(self.user_id, self.username)
        await interaction.response.edit_message(
            embed=bot_introduction_embed(
                guild_name,
                preferences["language"],
            ),
            view=self,
        )

    @discord.ui.button(
        label="การตั้งค่า",
        emoji="⚙️",
        style=discord.ButtonStyle.secondary,
        custom_id="command-center-settings",
    )
    async def open_settings(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        preferences = personalized_preferences(self.user_id, self.username)
        await interaction.response.edit_message(
            embed=accessibility_settings_embed(preferences),
            view=AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
        )

    @discord.ui.button(
        label="ผลตอบรับ",
        emoji="🧪",
        style=discord.ButtonStyle.secondary,
        custom_id="command-center-feedback",
    )
    async def open_feedback(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_modal(
            BetaFeedbackModal(
                self.user_id,
                self.username,
                self.language,
            )
        )



