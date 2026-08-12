"""Settings, privacy confirmation, and accessibility views."""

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
    leave_server_membership,
)
from ..User_Data import (
    choose_archived_portfolio,
    get_all_users,
    get_learning_progress,
    get_portfolio_migration_state,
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





class PublicParticipationConfirmView(OwnedView):
    """Confirm before opting into public replies or public rankings."""

    def __init__(
        self,
        user_id: int,
        username: str,
        *,
        kind: str,
        settings_page: str = "core",
    ):
        preferences = personalized_preferences(user_id, username)
        language = normalize_language(preferences.get("language", "english"))
        super().__init__(
            user_id,
            timeout=120,
            language=language,
            recovery_command="settings",
        )
        self.username = username
        self.kind = kind
        self.settings_page = settings_page
        self.language = language
        self.confirm.label = "ยืนยัน" if language == "thai" else "Confirm"
        self.cancel.label = "ยกเลิก" if language == "thai" else "Cancel"

    @discord.ui.button(label="Confirm", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: Interaction, button: discord.ui.Button):
        if self.kind == "privacy_public":
            preferences = set_user_preference(
                self.user_id,
                self.username,
                store_path,
                "privacy_mode",
                "public",
            )
        else:
            preferences = set_ranking_visibility(
                self.user_id,
                self.username,
                store_path,
                "shown",
            )
        preferences["experience_level"] = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        ).get("experience_level", "beginner")
        view = (
            AccessibilityDisplaySettingsView(
                self.user_id,
                self.username,
                preferences,
            )
            if self.settings_page == "display"
            else AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            )
        )
        await interaction.response.edit_message(
            content=None,
            embed=accessibility_settings_embed(preferences),
            view=view,
        )

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        preferences = personalized_preferences(self.user_id, self.username)
        view = (
            AccessibilityDisplaySettingsView(
                self.user_id,
                self.username,
                preferences,
            )
            if self.settings_page == "display"
            else AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            )
        )
        await interaction.response.edit_message(
            content=(
                "ยังไม่เปลี่ยนการตั้งค่าสาธารณะ"
                if self.language == "thai"
                else "Public participation settings were left unchanged."
            ),
            embed=accessibility_settings_embed(preferences),
            view=view,
        )


class PrivacyOnboardingContinueView(OwnedView):
    """Require acknowledgement of the privacy summary before experience selection."""

    def __init__(self, user_id: int, username: str, language: str):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=600,
            language=language,
            recovery_command="start",
        )
        self.username = username
        self.language = language
        self.continue_button.label = (
            "รับทราบ แล้วเลือกประสบการณ์"
            if language == "thai"
            else "I understand — choose experience"
        )

    @discord.ui.button(
        label="I understand — choose experience",
        style=discord.ButtonStyle.primary,
        custom_id="privacy-onboarding-continue",
    )
    async def continue_button(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.edit_message(
            embed=Embed(
                title=(
                    "เลือกระดับประสบการณ์"
                    if self.language == "thai"
                    else "Choose experience mode"
                ),
                description=(
                    "ระดับนี้เปลี่ยนความลึก ตัวเลข ตัวอย่าง และความยากของแบบฝึกเท่านั้น"
                    if self.language == "thai"
                    else "This changes depth, metric density, examples, and practice difficulty only."
                ),
                color=discord.Color.blurple(),
            ),
            view=ExperienceLevelView(self.user_id, self.username, self.language),
        )


class ExportPreviewConfirmView(OwnedView):
    """Show a private export preview before sending the JSON file."""

    def __init__(self, user_id: int, username: str, language: str, guild_id: int):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=120,
            language=language,
            recovery_command="settings",
        )
        self.username = username
        self.language = language
        self.guild_id = int(guild_id)
        self.download.label = (
            "ดาวน์โหลดไฟล์ JSON"
            if language == "thai"
            else "Download JSON file"
        )
        self.cancel.label = "ยกเลิก" if language == "thai" else "Cancel"

    @discord.ui.button(label="Download JSON file", style=discord.ButtonStyle.primary)
    async def download(self, interaction: Interaction, button: discord.ui.Button):
        export_file = File(
            BytesIO(export_personal_data_bytes(self.guild_id, self.user_id)),
            filename=f"invest-learning-data-{self.guild_id}-{self.user_id}.json",
        )
        await interaction.response.edit_message(
            content=(
                "ส่งไฟล์ส่วนตัวแล้ว เก็บไว้ในที่ปลอดภัย"
                if self.language == "thai"
                else "Your private export file was sent. Keep it in a protected place."
            ),
            view=None,
        )
        await safe_followup(
            interaction,
            file=export_file,
            ephemeral=True,
        )

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content=(
                "ยกเลิกการส่งออกแล้ว"
                if self.language == "thai"
                else "Export cancelled."
            ),
            view=None,
        )


class PortfolioArchiveSelect(discord.ui.Select):
    """Let a migrated learner choose which archived portfolio becomes active."""

    def __init__(self, user_id: int, username: str, language: str, archives: list[dict]):
        self.user_id = user_id
        self.username = username
        self.language = normalize_language(language)
        options = []
        for index, archive in enumerate(archives[:25]):
            guild = archive.get("source_guild_id", "?")
            trades = archive.get("portfolio_trade_count", 0)
            money = archive.get("money", 0)
            label = (
                f"พอร์ตจากเซิร์ฟเวอร์ {guild}"
                if self.language == "thai"
                else f"Portfolio from server {guild}"
            )
            options.append(
                discord.SelectOption(
                    label=label[:100],
                    value=str(index),
                    description=f"${int(money):,} • trades {trades}"[:100],
                )
            )
        super().__init__(
            placeholder=(
                "เลือกพอร์ตที่ต้องการใช้ต่อ"
                if self.language == "thai"
                else "Choose which portfolio stays active"
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="portfolio-archive-choice",
            row=3,
        )

    async def callback(self, interaction: Interaction):
        result = choose_archived_portfolio(
            self.user_id,
            self.username,
            store_path,
            int(self.values[0]),
        )
        preferences = personalized_preferences(self.user_id, self.username)
        await interaction.response.edit_message(
            content=(
                f"ตั้งพอร์ตที่เลือกเป็นพอร์ตหลักแล้ว เงินจำลอง ${result['money']:,}"
                if self.language == "thai"
                else f"Active portfolio updated. Simulated cash ${result['money']:,}."
            ),
            embed=accessibility_settings_embed(preferences),
            view=AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
        )


class AccessibilityPreferenceSelect(discord.ui.Select):
    def __init__(
        self,
        user_id: int,
        username: str,
        preference_key: str,
        preferences: dict,
        *,
        settings_page: str = "core",
    ):
        self.user_id = user_id
        self.username = username
        self.preference_key = preference_key
        self.settings_page = settings_page
        language = preferences.get("language", "english")
        definition = preference_definition(preference_key, language)
        current_value = preferences[preference_key]
        options = [
            discord.SelectOption(
                label=option["label"],
                value=value,
                description=option["description"][:100],
                default=value == current_value,
            )
            for value, option in definition["options"].items()
        ]
        super().__init__(
            placeholder=f"{definition['emoji']} {definition['title']}",
            min_values=1,
            max_values=1,
            options=options,
            custom_id=f"accessibility-{preference_key}",
        )

    async def callback(self, interaction: Interaction):
        chosen = self.values[0]
        if (
            self.preference_key == "privacy_mode"
            and chosen == "public"
            and str(get_user_preferences(self.user_id, self.username, store_path).get("privacy_mode"))
            != "public"
        ):
            await interaction.response.send_message(
                content=public_response_confirm_text(
                    get_user_preferences(self.user_id, self.username, store_path).get("language")
                ),
                view=PublicParticipationConfirmView(
                    self.user_id,
                    self.username,
                    kind="privacy_public",
                    settings_page=self.settings_page,
                ),
                ephemeral=True,
            )
            return
        preferences = set_user_preference(
            self.user_id,
            self.username,
            store_path,
            self.preference_key,
            chosen,
        )
        preferences["experience_level"] = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        ).get("experience_level", "beginner")
        if self.settings_page == "display":
            view = AccessibilityDisplaySettingsView(
                self.user_id,
                self.username,
                preferences,
            )
        else:
            view = AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            )
        await interaction.response.edit_message(
            embed=accessibility_settings_embed(preferences),
            view=view,
        )


class DeletePersonalDataConfirmView(OwnedView):
    def __init__(self, user_id: int, username: str, language: str):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=120,
            language=language,
            recovery_command="settings",
        )
        self.username = username
        self.language = language
        self.confirm.label = tr("delete_confirm", language)
        self.leave_server.label = (
            "ออกจากเซิร์ฟเวอร์นี้เท่านั้น"
            if language == "thai"
            else "Leave this server only"
        )
        self.cancel.label = tr("cancel", language)

    @discord.ui.button(
        label="ลบข้อมูลบอตของฉัน",
        emoji="⚠️",
        style=discord.ButtonStyle.danger,
        custom_id="personal-data-delete-confirm",
    )
    async def confirm(self, interaction: Interaction, button: discord.ui.Button):
        guild_id = getattr(interaction.guild, "id", None)
        if guild_id is None:
            await interaction.response.edit_message(
                content=tr("server_only", self.language),
                embed=None,
                view=None,
            )
            return
        result = delete_personal_data(guild_id, self.user_id)
        message = (
            "ลบบัญชีผู้เรียนแบบโกลบอล ความก้าวหน้า พอร์ต ผลตอบรับ และข้อมูลที่เกี่ยวข้องแล้ว ใช้ `/start` หากต้องการเริ่มใหม่"
            if self.language == "thai"
            else (
                "Your global learner account, progress, portfolio, feedback, and related data were deleted. "
                "Use `/start` if you want to begin again."
            )
        )
        if not result["account_deleted"]:
            message += " ไม่พบบัญชีที่บันทึกไว้" if self.language == "thai" else " No saved account was found."
        await interaction.response.edit_message(content=message, embed=None, view=None)

    @discord.ui.button(
        label="Leave this server only",
        style=discord.ButtonStyle.secondary,
        custom_id="personal-data-leave-server",
    )
    async def leave_server(self, interaction: Interaction, button: discord.ui.Button):
        guild_id = getattr(interaction.guild, "id", None)
        if guild_id is None:
            await interaction.response.edit_message(
                content=tr("server_only", self.language),
                embed=None,
                view=None,
            )
            return
        result = leave_server_membership(guild_id, self.user_id)
        message = (
            "ลบการเป็นสมาชิกเซิร์ฟเวอร์นี้แล้ว ความก้าวหน้าแบบโกลบอลยังอยู่ ใช้ `/start` ที่นี่ได้ทุกเมื่อหากต้องการกลับมามีส่วนร่วม"
            if self.language == "thai"
            else (
                "Your membership in this server was removed. Global learning progress is kept. "
                "Use `/start` here anytime if you want to participate again."
            )
        )
        if not result.get("membership_removed"):
            message += (
                " ไม่พบการเป็นสมาชิกในเซิร์ฟเวอร์นี้"
                if self.language == "thai"
                else " No membership in this server was found."
            )
        await interaction.response.edit_message(content=message, embed=None, view=None)

    @discord.ui.button(
        label="ยกเลิก",
        style=discord.ButtonStyle.secondary,
        custom_id="personal-data-delete-cancel",
    )
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content=tr("delete_cancelled", self.language),
            embed=None,
            view=None,
        )


class AccessibilitySettingsView(OwnedView):
    def __init__(self, user_id: int, username: str, preferences: dict):
        language = normalize_language(preferences.get("language", "english"))
        super().__init__(
            user_id,
            timeout=600,
            language=language,
            recovery_command="settings",
        )
        self.username = username
        self.experience_level = personalization_policy(
            preferences.get("experience_level"),
            preferences.get("reading_mode"),
        ).experience_level
        for preference_key in CORE_PREFERENCE_KEYS:
            self.add_item(
                AccessibilityPreferenceSelect(
                    user_id,
                    username,
                    preference_key,
                    preferences,
                    settings_page="core",
                )
            )
        self.language = language
        self.reset.label = (
            "คืนค่าเริ่มต้น" if language == "thai" else "Reset defaults"
        )
        self.export_data.label = (
            "ส่งออกข้อมูล" if language == "thai" else "Export my data"
        )
        self.delete_data.label = (
            "ลบข้อมูลของฉัน" if language == "thai" else "Delete my data"
        )
        self.change_experience.label = (
            "เปลี่ยนระดับ" if language == "thai" else "Change experience"
        )
        self.screen_motion.label = (
            "จอเล็กและการเคลื่อนไหว" if language == "thai" else "Screen & motion"
        )

    @discord.ui.button(
        label="Screen & motion",
        emoji="📱",
        style=discord.ButtonStyle.secondary,
        custom_id="accessibility-screen-motion",
        row=4,
    )
    async def screen_motion(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        preferences = personalized_preferences(self.user_id, self.username)
        await interaction.response.edit_message(
            embed=accessibility_settings_embed(preferences),
            view=AccessibilityDisplaySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
        )

    @discord.ui.button(
        label="Change experience",
        emoji="🧭",
        style=discord.ButtonStyle.primary,
        custom_id="personalization-experience-change",
        row=4,
    )
    async def change_experience(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.edit_message(
            embed=Embed(
                title=(
                    "เลือกระดับประสบการณ์" if self.language == "thai" else "Choose experience mode"
                ),
                description=(
                    "ระดับนี้เปลี่ยนความลึก ตัวเลข ตัวอย่าง และความยากของแบบฝึกเท่านั้น ไม่ล็อกฟีเจอร์หรือเลือกการลงทุนแทนคุณ"
                    if self.language == "thai"
                    else "This changes depth, metric density, examples, and practice difficulty only. It never locks features or chooses investments for you."
                ),
                color=discord.Color.blurple(),
            ),
            view=ExperienceSettingsView(
                self.user_id,
                self.username,
                self.language,
            ),
        )

    @discord.ui.button(
        label="คืนค่าเริ่มต้น",
        emoji="↩️",
        style=discord.ButtonStyle.secondary,
        custom_id="accessibility-reset",
        row=4,
    )
    async def reset(self, interaction: Interaction, button: discord.ui.Button):
        preferences = reset_user_preferences(
            self.user_id,
            self.username,
            store_path,
        )
        set_experience_level(
            self.user_id,
            self.username,
            store_path,
            "beginner",
        )
        preferences["experience_level"] = "beginner"
        await interaction.response.edit_message(
            embed=accessibility_settings_embed(preferences),
            view=AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
        )

    @discord.ui.button(
        label="ส่งออกข้อมูล",
        emoji="📦",
        style=discord.ButtonStyle.secondary,
        custom_id="personal-data-export",
        row=4,
    )
    async def export_data(self, interaction: Interaction, button: discord.ui.Button):
        guild_id = getattr(interaction.guild, "id", None)
        if guild_id is None:
            await interaction.response.send_message(
                tr("server_only", self.language),
                ephemeral=True,
            )
            return
        preview = export_preview_summary(
            export_personal_data(guild_id, self.user_id),
            self.language,
        )
        await interaction.response.send_message(
            content=preview,
            view=ExportPreviewConfirmView(
                self.user_id,
                self.username,
                self.language,
                guild_id,
            ),
            ephemeral=True,
        )

    @discord.ui.button(
        label="ลบข้อมูลของฉัน",
        emoji="🗑️",
        style=discord.ButtonStyle.danger,
        custom_id="personal-data-delete",
        row=4,
    )
    async def delete_data(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            content=deletion_consequences_text(self.language),
            view=DeletePersonalDataConfirmView(
                self.user_id,
                self.username,
                self.language,
            ),
            ephemeral=True,
        )


class AccessibilityDisplaySettingsView(OwnedView):
    """Screen density, motion, and ranking visibility (second settings page)."""

    def __init__(self, user_id: int, username: str, preferences: dict):
        language = normalize_language(preferences.get("language", "english"))
        super().__init__(
            user_id,
            timeout=600,
            language=language,
            recovery_command="settings",
        )
        self.username = username
        self.language = language
        for preference_key in DISPLAY_PREFERENCE_KEYS:
            self.add_item(
                AccessibilityPreferenceSelect(
                    user_id,
                    username,
                    preference_key,
                    preferences,
                    settings_page="display",
                )
            )
        migration = get_portfolio_migration_state(user_id, username, store_path)
        if migration["pending_portfolio_choice"] and migration["archived_portfolios"]:
            self.add_item(
                PortfolioArchiveSelect(
                    user_id,
                    username,
                    language,
                    migration["archived_portfolios"],
                )
            )
        self.back_to_settings.label = (
            "กลับการตั้งค่า" if language == "thai" else "Back to settings"
        )
        ranking_hidden = preferences.get("ranking_visibility", "hidden") != "shown"
        self.toggle_rankings.label = (
            ("แสดงในอันดับ" if ranking_hidden else "ซ่อนจากอันดับทันที")
            if language == "thai"
            else ("Show in rankings" if ranking_hidden else "Hide from rankings now")
        )
        self.toggle_rankings.emoji = "👁️" if ranking_hidden else "🙈"
        self.leave_server_now.label = (
            "ออกจากเซิร์ฟเวอร์นี้" if language == "thai" else "Leave this server"
        )

    @discord.ui.button(
        label="Back to settings",
        style=discord.ButtonStyle.primary,
        custom_id="accessibility-display-back",
        row=2,
    )
    async def back_to_settings(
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
        label="ซ่อนจากอันดับ",
        emoji="🙈",
        style=discord.ButtonStyle.secondary,
        custom_id="ranking-visibility-toggle",
        row=2,
    )
    async def toggle_rankings(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        current = get_user_preferences(
            self.user_id,
            self.username,
            store_path,
        )
        if current.get("ranking_visibility") == "hidden":
            await interaction.response.send_message(
                content=public_ranking_confirm_text(self.language),
                view=PublicParticipationConfirmView(
                    self.user_id,
                    self.username,
                    kind="ranking_shown",
                    settings_page="display",
                ),
                ephemeral=True,
            )
            return
        preferences = set_ranking_visibility(
            self.user_id,
            self.username,
            store_path,
            "hidden",
        )
        preferences["experience_level"] = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        ).get("experience_level", "beginner")
        await interaction.response.edit_message(
            content=(
                "ซ่อนจากอันดับในเซิร์ฟเวอร์นี้แล้ว"
                if self.language == "thai"
                else "You are now hidden from rankings in this server."
            ),
            embed=accessibility_settings_embed(preferences),
            view=AccessibilityDisplaySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
        )

    @discord.ui.button(
        label="Leave this server",
        emoji="🚪",
        style=discord.ButtonStyle.danger,
        custom_id="settings-leave-server-now",
        row=3,
    )
    async def leave_server_now(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                content=(
                    "ใช้คำสั่งนี้ในเซิร์ฟเวอร์เพื่อออกจากการเป็นสมาชิกบอต"
                    if self.language == "thai"
                    else "Use this control inside a server to leave bot membership there."
                ),
                ephemeral=True,
            )
            return
        result = leave_server_membership(guild.id, self.user_id)
        message = (
            "ออกจากเซิร์ฟเวอร์นี้แล้ว ความก้าวหน้าโกลบอลยังอยู่ "
            "และจะไม่ปรากฏบนกระดานที่นี่อีก"
            if self.language == "thai"
            else "You left this server’s bot membership. Global progress remains, "
            "and you no longer appear on this server’s board."
        )
        if not result.get("membership_removed"):
            message += (
                " ไม่พบการเป็นสมาชิกในเซิร์ฟเวอร์นี้"
                if self.language == "thai"
                else " No membership in this server was found."
            )
        await interaction.response.edit_message(content=message, embed=None, view=None)


class ExperienceSettingsView(OwnedView):
    """Change presentation mode without replaying or reopening the tutorial."""

    def __init__(self, user_id: int, username: str, language: str):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=300,
            language=language,
            recovery_command="settings",
        )
        self.username = username
        self.beginner.label = experience_label("beginner", language)
        self.familiar.label = experience_label("familiar", language)
        self.experienced.label = experience_label("experienced", language)

    async def _choose(self, interaction: Interaction, level: str):
        set_experience_level(
            self.user_id,
            self.username,
            store_path,
            level,
        )
        preferences = personalized_preferences(self.user_id, self.username)
        await interaction.response.edit_message(
            embed=accessibility_settings_embed(preferences),
            view=AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
        )

    @discord.ui.button(label="Beginner", style=discord.ButtonStyle.success)
    async def beginner(self, interaction: Interaction, button: discord.ui.Button):
        await self._choose(interaction, "beginner")

    @discord.ui.button(label="Some experience", style=discord.ButtonStyle.primary)
    async def familiar(self, interaction: Interaction, button: discord.ui.Button):
        await self._choose(interaction, "familiar")

    @discord.ui.button(label="Experienced", style=discord.ButtonStyle.secondary)
    async def experienced(self, interaction: Interaction, button: discord.ui.Button):
        await self._choose(interaction, "experienced")


