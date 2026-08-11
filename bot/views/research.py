"""Research modals and RAG feedback views."""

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





class GlossarySearchModal(ErrorHandledModal):
    def __init__(self, language: str = "english"):
        self.language = normalize_language(language)
        super().__init__(title=tr("modal_glossary_title", self.language))
        self.query = discord.ui.TextInput(
            label=tr("modal_glossary_label", self.language),
            placeholder=tr("modal_glossary_placeholder", self.language),
            required=False,
            max_length=100,
        )
        self.add_item(self.query)

    async def on_submit(self, interaction: Interaction):
        await glossary(interaction, str(self.query.value or ""))


class AskInvestModal(ErrorHandledModal):
    def __init__(self, language: str = "english"):
        self.language = normalize_language(language)
        super().__init__(title=tr("modal_question_title", self.language))
        disclosure = rag_external_ai_disclosure(self.language)
        self.question = discord.ui.TextInput(
            label=tr("modal_question_label", self.language),
            placeholder=(disclosure[:100]),
            required=True,
            min_length=3,
            max_length=500,
            style=discord.TextStyle.paragraph,
        )
        self.add_item(self.question)

    async def on_submit(self, interaction: Interaction):
        await askinvest(interaction, str(self.question.value))


class InvestAmountModal(ErrorHandledModal):
    def __init__(self, language: str = "english"):
        self.language = normalize_language(language)
        super().__init__(title=tr("modal_simulation_title", self.language))
        self.amount = discord.ui.TextInput(
            label=tr("modal_simulation_amount_label", self.language),
            placeholder=tr("modal_simulation_amount_placeholder", self.language),
            required=True,
            max_length=12,
        )
        self.scenario_seed = discord.ui.TextInput(
            label=tr("modal_simulation_seed_label", self.language),
            placeholder=tr("modal_simulation_seed_placeholder", self.language),
            required=False,
            max_length=64,
        )
        self.add_item(self.amount)
        self.add_item(self.scenario_seed)

    async def on_submit(self, interaction: Interaction):
        try:
            amount = int(str(self.amount.value).replace(",", "").strip())
        except ValueError:
            await interaction.response.send_message(
                tr("error_amount_whole", self.language), ephemeral=True
            )
            return
        await invest(
            interaction,
            amount,
            str(self.scenario_seed.value or "").strip() or None,
        )


class ResearchHubView(OwnedView):
    def __init__(self, user_id: int, language: str = "english"):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="research",
        )
        self.language = language
        self.add_item(
            ComplexCommandInfoButton("research", user_id, row=1)
        )
        self.ask_question.label = tr("research_ask_button", language)
        self.today_news.label = tr("research_news_button", language)
        self.search_glossary.label = tr("research_glossary_button", language)
        self.thailand_topics.label = tr("research_thai_topics_button", language)
        self.home.label = tr("research_home_button", language)

    @discord.ui.button(
        label="ถามคำถาม",
        emoji="💬",
        style=discord.ButtonStyle.primary,
        custom_id="research-ask",
    )
    async def ask_question(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_modal(AskInvestModal(self.language))

    @discord.ui.button(
        label="ข่าวฝึกจาก AI",
        emoji="🧪",
        style=discord.ButtonStyle.secondary,
        custom_id="research-news",
    )
    async def today_news(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await dailynews(interaction)

    @discord.ui.button(
        label="ค้นคำศัพท์",
        emoji="📚",
        style=discord.ButtonStyle.secondary,
        custom_id="research-glossary",
    )
    async def search_glossary(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_modal(GlossarySearchModal(self.language))

    @discord.ui.button(
        label="หัวข้อไทย",
        emoji="🇹🇭",
        style=discord.ButtonStyle.success,
        custom_id="research-thailand",
    )
    async def thailand_topics(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.edit_message(
            embed=research_topics_embed(self.language),
            view=self,
        )

    @discord.ui.button(
        label="หน้าหลัก",
        emoji="🏠",
        style=discord.ButtonStyle.secondary,
        custom_id="research-home",
    )
    async def home(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.edit_message(
            embed=research_hub_embed(self.language),
            view=self,
        )


class RAGIncorrectReviewModal(ErrorHandledModal):
    """Optional sanitized note when a learner marks an answer incorrect."""

    def __init__(self, parent: "RAGAnswerFeedbackView"):
        super().__init__(
            title=(
                "รายงานคำตอบไม่ถูกต้อง"
                if parent.language == "thai"
                else "Report incorrect answer"
            )[:45],
        )
        self.parent = parent
        self.note_input = discord.ui.TextInput(
            label=(
                "หมายเหตุสั้น ๆ (ไม่บังคับ)"
                if parent.language == "thai"
                else "Short optional note"
            )[:45],
            style=discord.TextStyle.paragraph,
            required=False,
            max_length=180,
            placeholder=(
                "เช่น ตัวเลขไม่ตรงแหล่ง หรือสรุปเกินหลักฐาน"
                if parent.language == "thai"
                else "Example: a number did not match the source, or the claim went beyond the evidence."
            )[:100],
        )
        self.add_item(self.note_input)

    async def on_submit(self, interaction: Interaction):
        await self.parent._record(
            interaction,
            "incorrect",
            review_note=str(self.note_input.value or ""),
        )


class RAGUnansweredSubmitModal(ErrorHandledModal):
    """Confirm an optional sanitized unanswered-question submission."""

    def __init__(
        self,
        user_id: int,
        language: str,
        category: str,
        question: str,
        failure_reason: str,
    ):
        language = normalize_language(language)
        super().__init__(
            title=(
                "ส่งคำถามที่ตอบไม่ได้"
                if language == "thai"
                else "Submit unanswered question"
            )[:45],
        )
        self.user_id = int(user_id)
        self.language = language
        self.category = category
        self.question = question
        self.failure_reason = failure_reason
        self.confirm_input = discord.ui.TextInput(
            label=(
                "พิมพ์ YES เพื่อยืนยันการส่งแบบทำความสะอาด"
                if language == "thai"
                else "Type YES to confirm sanitized submission"
            )[:45],
            required=True,
            max_length=8,
            placeholder="YES",
        )
        self.add_item(self.confirm_input)

    async def on_submit(self, interaction: Interaction):
        if str(self.confirm_input.value or "").strip().upper() != "YES":
            await interaction.response.send_message(
                (
                    "ยกเลิกแล้ว ไม่ได้ส่งคำถาม"
                    if self.language == "thai"
                    else "Cancelled. The question was not submitted."
                ),
                ephemeral=True,
            )
            return
        record_unanswered_question_submission(
            user_id=self.user_id,
            guild_id=getattr(interaction.guild, "id", None),
            language=self.language,
            category=self.category,
            question=self.question,
            failure_reason=self.failure_reason,
        )
        await interaction.response.send_message(
            (
                "ส่งคำถามแบบทำความสะอาดแล้ว อีเมล เบอร์โทร URL และแท็กผู้ใช้ถูกลบออก "
                "ผู้ดูแลจะเห็นเฉพาะข้อความสั้น ๆ เพื่อเติมคลังความรู้"
                if self.language == "thai"
                else "Sanitized question submitted. Emails, phone numbers, URLs, and user mentions were removed. "
                "Admins only see a short triage note for knowledge-base improvement."
            ),
            ephemeral=True,
        )


class RAGAnswerFeedbackView(OwnedView):
    """Collect one private quality mark without storing question or answer text."""

    def __init__(
        self,
        user_id: int,
        answer_id: str,
        category: str,
        language: str,
        *,
        question: str = "",
        answered: bool = True,
        failure_reason: str = "",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="research",
        )
        self.answer_id = answer_id
        self.category = category
        self.language = language
        self.question = question
        self.answered = bool(answered)
        self.failure_reason = failure_reason
        self.helpful.label = tr("rag_helpful_button", self.language)
        self.unclear.label = tr("rag_unclear_button", self.language)
        self.incorrect.label = tr("rag_incorrect_button", self.language)
        if self.answered:
            self.remove_item(self.submit_gap)
        else:
            self.remove_item(self.helpful)
            self.remove_item(self.unclear)
            self.incorrect.label = (
                "รายงานช่องว่างความรู้"
                if self.language == "thai"
                else "Report knowledge gap"
            )
            self.submit_gap.label = (
                "ส่งคำถามแบบทำความสะอาด"
                if self.language == "thai"
                else "Submit sanitized question"
            )

    async def _record(
        self,
        interaction: Interaction,
        rating: str,
        *,
        review_note: str = "",
    ) -> None:
        record_rag_answer_feedback(
            answer_id=self.answer_id,
            user_id=self.user_id,
            guild_id=getattr(interaction.guild, "id", None),
            language=self.language,
            category=self.category,
            rating=rating,
            review_note=review_note,
        )
        for item in self.children:
            item.disabled = True
        if interaction.response.is_done():
            await interaction.edit_original_response(view=self)
            await interaction.followup.send(
                tr("rag_feedback_saved", self.language),
                ephemeral=True,
            )
        else:
            await interaction.response.edit_message(view=self)
            await interaction.followup.send(
                tr("rag_feedback_saved", self.language),
                ephemeral=True,
            )

    @discord.ui.button(
        label="Helpful",
        emoji="👍",
        style=discord.ButtonStyle.success,
        custom_id="rag-answer-helpful",
        row=0,
    )
    async def helpful(self, interaction: Interaction, button: discord.ui.Button):
        await self._record(interaction, "helpful")

    @discord.ui.button(
        label="Unclear",
        emoji="❓",
        style=discord.ButtonStyle.secondary,
        custom_id="rag-answer-unclear",
        row=0,
    )
    async def unclear(self, interaction: Interaction, button: discord.ui.Button):
        await self._record(interaction, "unclear")

    @discord.ui.button(
        label="Incorrect",
        emoji="⚠️",
        style=discord.ButtonStyle.danger,
        custom_id="rag-answer-incorrect",
        row=0,
    )
    async def incorrect(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(RAGIncorrectReviewModal(self))

    @discord.ui.button(
        label="Submit sanitized question",
        style=discord.ButtonStyle.primary,
        custom_id="rag-answer-submit-gap",
        row=1,
    )
    async def submit_gap(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(
            RAGUnansweredSubmitModal(
                self.user_id,
                self.language,
                self.category,
                self.question,
                self.failure_reason,
            )
        )


