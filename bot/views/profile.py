"""Profile and leaderboard views."""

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





class ProfileHubView(OwnedView):
    def __init__(self, user_id: int, username: str, language: str = "english"):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="profile",
        )
        self.username = username
        self.my_profile.label = tr("profile_my", language)
        self.show_leaderboard.label = tr("profile_leaderboard", language)
        self.learning_path.label = tr("profile_learning", language)

    @discord.ui.button(
        label="โปรไฟล์ของฉัน",
        emoji="👤",
        style=discord.ButtonStyle.primary,
        custom_id="profile-home",
    )
    async def my_profile(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await profile.callback(interaction)

    @discord.ui.button(
        label="อันดับการเรียน",
        emoji="🏆",
        style=discord.ButtonStyle.success,
        custom_id="profile-leaderboard",
    )
    async def show_leaderboard(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await leaderboard(interaction)

    @discord.ui.button(
        label="เส้นทางการเรียน",
        emoji="🎓",
        style=discord.ButtonStyle.secondary,
        custom_id="profile-learning",
    )
    async def learning_path(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await learn.callback(interaction)


class LeaderboardCategorySelect(discord.ui.Select):
    def __init__(self, user_id: int, username: str, category: str, language: str):
        self.user_id = int(user_id)
        self.username = username
        self.language = "thai" if language == "thai" else "english"
        options = []
        for key, definition in LEADERBOARD_CATEGORIES.items():
            label = definition["thai"] if self.language == "thai" else definition["label"]
            description = (
                "เลือกดูอันดับการเรียนหมวดนี้"
                if self.language == "thai"
                else "View this server-local learning ranking"
            )
            options.append(
                discord.SelectOption(
                    label=label[:100],
                    value=key,
                    emoji=definition["emoji"],
                    description=description[:100],
                    default=key == category,
                )
            )
        super().__init__(
            placeholder=(
                "เลือกหมวดอันดับ"
                if self.language == "thai"
                else "Choose a ranking category"
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="learning-leaderboard-category",
            row=0,
        )

    async def callback(self, interaction: Interaction):
        board, language, private = leaderboard_state(
            interaction,
            self.values[0],
        )
        await interaction.response.edit_message(
            embed=learning_leaderboard_embed(
                board,
                language,
                user_personalization(self.user_id, self.username),
            ),
            view=LeaderboardView(
                self.user_id,
                self.username,
                board["category"],
                language,
            ),
        )


class LeaderboardView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        category: str = "learning",
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="profile",
        )
        self.username = username
        self.language = language
        self.category = category if category in LEADERBOARD_CATEGORIES else "learning"
        self.add_item(
            LeaderboardCategorySelect(
                user_id,
                username,
                self.category,
                self.language,
            )
        )
        self.back.label = (
            "กลับโปรไฟล์" if self.language == "thai" else "Back to profile"
        )
        self.hide_rankings.label = (
            "ซ่อนจากอันดับทันที" if self.language == "thai" else "Hide from rankings now"
        )

    @discord.ui.button(
        label="Hide from rankings now",
        emoji="🙈",
        style=discord.ButtonStyle.danger,
        custom_id="learning-leaderboard-hide",
        row=1,
    )
    async def hide_rankings(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        set_ranking_visibility(
            self.user_id,
            self.username,
            store_path,
            "hidden",
        )
        board, language, _private = leaderboard_state(interaction, self.category)
        await interaction.response.edit_message(
            content=(
                "ซ่อนจากกระดานนี้แล้ว"
                if language == "thai"
                else "You are now hidden from this board."
            ),
            embed=learning_leaderboard_embed(
                board,
                language,
                user_personalization(self.user_id, self.username),
            ),
            view=LeaderboardView(
                self.user_id,
                self.username,
                board["category"],
                language,
            ),
        )

    @discord.ui.button(
        label="Back to profile",
        emoji="↩️",
        style=discord.ButtonStyle.secondary,
        custom_id="learning-leaderboard-back",
        row=1,
    )
    async def back(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await profile.callback(interaction)


