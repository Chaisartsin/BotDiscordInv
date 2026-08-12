"""Simulation decision views and related modals."""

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
from ..Async_Offload import run_blocking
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
from ..learning.recovery import LearnerSupportSelect
from ..Simulation_Process import format_rubric_summary
from ..Trade_Journal import process_outcome_message as _process_outcome_message_fallback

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





class FirstSimulationSurveyModal(ErrorHandledModal):
    """Optional one-time survey shown after a learner's first simulation."""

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
                "ประเมินการจำลองครั้งแรก"
                if is_thai
                else "Rate Your First Simulation"
            )
        )
        self.rating_input = discord.ui.TextInput(
            label=(
                "เข้าใจง่ายเพียงใด 1–5"
                if is_thai
                else "How easy was it? 1–5"
            ),
            placeholder="1 = very difficult, 5 = very easy",
            required=True,
            min_length=1,
            max_length=1,
        )
        self.details_input = discord.ui.TextInput(
            label=(
                "สิ่งที่สับสนหรือมีประโยชน์ (ไม่บังคับ)"
                if is_thai
                else "What was confusing or useful? (optional)"
            ),
            placeholder=(
                "File Admin เห็นบัญชีและเซิร์ฟเวอร์ของคุณ"
                if is_thai
                else "File Admins can see your account and server"
            ),
            style=discord.TextStyle.paragraph,
            required=False,
            max_length=800,
        )
        self.add_item(self.rating_input)
        self.add_item(self.details_input)

    async def on_submit(self, interaction: Interaction):
        is_thai = self.language == "thai"
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                (
                    "แบบสำรวจนี้เป็นของผู้ใช้อื่น"
                    if is_thai
                    else "This survey belongs to another user."
                ),
                ephemeral=True,
            )
            return
        details = str(self.details_input.value or "").strip() or (
            "ไม่มีความคิดเห็นเพิ่มเติม"
            if is_thai
            else "No written comment provided."
        )
        try:
            entry = record_beta_feedback(
                user_id=interaction.user.id,
                username=str(interaction.user),
                guild_id=getattr(interaction.guild, "id", None),
                guild_name=getattr(interaction.guild, "name", None),
                language=self.language,
                area="/simulate — first completion",
                details=details,
                ease_rating=str(self.rating_input.value),
                bot_version=BOT_VERSION,
            )
        except FeedbackError:
            await interaction.response.send_message(
                (
                    "โปรดให้คะแนนเป็นจำนวนเต็มตั้งแต่ 1 ถึง 5"
                    if is_thai
                    else "Use a whole-number rating from 1 to 5."
                ),
                ephemeral=True,
            )
            return
        except OSError:
            await interaction.response.send_message(
                (
                    "บันทึกแบบสำรวจไม่ได้ในขณะนี้ โปรดลองอีกครั้งภายหลัง"
                    if is_thai
                    else "The survey could not be saved right now. Please try again later."
                ),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            (
                f"ขอบคุณ บันทึกแบบสำรวจส่วนตัวแล้ว • รหัส `{entry['feedback_id']}`"
                if is_thai
                else f"Thank you. Your private survey was saved • ID `{entry['feedback_id']}`"
            ),
            ephemeral=True,
        )


class FirstSimulationSurveyView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="simulate",
        )
        self.username = username
        self.language = language
        if self.language == "english":
            self.open_survey.label = "Rate first simulation"

    @discord.ui.button(
        label="ประเมินการจำลองครั้งแรก",
        emoji="🧪",
        style=discord.ButtonStyle.secondary,
        custom_id="first-simulation-survey",
    )
    async def open_survey(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_modal(
            FirstSimulationSurveyModal(
                self.user_id,
                self.username,
                self.language,
            )
        )


class SimulationResultSupportView(OwnedView):
    """Post-result accessibility journey: simplify, glossary, optional survey."""

    def __init__(
        self,
        user_id: int,
        username: str,
        language: str,
        explanation_text: str,
        *,
        include_first_survey: bool = False,
        private: bool = True,
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="simulate",
        )
        self.username = username
        self.language = language
        self.explanation_text = explanation_text or ""
        self.private = bool(private)
        self.include_first_survey = bool(include_first_survey)
        self.simplify_explanation.label = (
            "อธิบายให้ง่ายขึ้น" if language == "thai" else "Repeat more simply"
        )
        self.open_glossary.label = (
            "เปิดคำศัพท์" if language == "thai" else "Open glossary"
        )
        if self.include_first_survey:
            self.open_survey.label = (
                "ประเมินการจำลองครั้งแรก"
                if language == "thai"
                else "Rate first simulation"
            )
        else:
            self.remove_item(self.open_survey)

    @discord.ui.button(
        label="Repeat more simply",
        style=discord.ButtonStyle.primary,
        custom_id="simulation-result-simplify",
        row=0,
    )
    async def simplify_explanation(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                tr("view_owned_by_another", self.language),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            content=make_simpler_explanation(self.explanation_text, self.language),
            ephemeral=True,
        )

    @discord.ui.button(
        label="Open glossary",
        style=discord.ButtonStyle.secondary,
        custom_id="simulation-result-glossary",
        row=0,
    )
    async def open_glossary(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                tr("view_owned_by_another", self.language),
                ephemeral=True,
            )
            return
        await interaction.response.send_modal(GlossarySearchModal(self.language))

    @discord.ui.button(
        label="ประเมินการจำลองครั้งแรก",
        emoji="🧪",
        style=discord.ButtonStyle.secondary,
        custom_id="first-simulation-survey",
        row=1,
    )
    async def open_survey(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_modal(
            FirstSimulationSurveyModal(
                self.user_id,
                self.username,
                self.language,
            )
        )


class SimulationChoiceConfirmView(OwnedView):
    """One additional reversible check for beginner exposure decisions."""

    def __init__(self, parent):
        super().__init__(
            parent.user_id,
            timeout=120,
            language=parent.language,
            recovery_command="simulate",
        )
        self.parent = parent
        self.confirm.label = "ยืนยันซื้อจำลอง" if self.language == "thai" else "Confirm simulated Buy"
        self.cancel.label = "ยกเลิก" if self.language == "thai" else "Cancel"

    @discord.ui.button(label="Confirm simulated Buy", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=self.parent.private, thinking=False)
        await self.parent._handle_choice(interaction, "Buy")

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content=(
                "ยกเลิกแล้ว คุณยังเลือกพักเงินสดหรือขอข้อมูลเพิ่มได้"
                if self.language == "thai"
                else "Cancelled. You can still Stay in Cash or request more information."
            ),
            embed=None,
            view=None,
        )


class SimulationReasonModal(ErrorHandledModal):
    """Capture structured pre-decision reasoning for the six-part process rubric."""

    def __init__(self, parent: "InvestView"):
        super().__init__(
            title=(
                "เหตุผลก่อนตัดสินใจ"
                if parent.language == "thai"
                else "Reason before deciding"
            )[:45],
        )
        self.parent = parent
        is_thai = parent.language == "thai"
        self.evidence_input = discord.ui.TextInput(
            label=("หลักฐานที่เห็น" if is_thai else "Evidence you see")[:45],
            style=discord.TextStyle.short,
            required=True,
            max_length=120,
            placeholder=(
                "เช่น รายได้ +8% แต่คำสั่งซื้อชะลอ"
                if is_thai
                else "Example: revenue +8%, but new orders slowed"
            )[:100],
            default=(parent.learner_evidence or "")[:120],
        )
        self.uncertainty_input = discord.ui.TextInput(
            label=("ความไม่แน่นอน" if is_thai else "Uncertainty / downside")[:45],
            style=discord.TextStyle.short,
            required=True,
            max_length=120,
            placeholder=(
                "เช่น อาจขาดทุนได้หากคู่แข่งลดราคาต่อ"
                if is_thai
                else "Example: I could be wrong if competitors keep cutting prices"
            )[:100],
            default=(parent.learner_uncertainty or "")[:120],
        )
        self.risk_input = discord.ui.TextInput(
            label=("ขนาดสถานะ/ความเสี่ยง" if is_thai else "Position size / risk")[:45],
            style=discord.TextStyle.short,
            required=True,
            max_length=120,
            placeholder=(
                "เช่น ใช้ไม่เกิน 20% ของเงินจำลอง"
                if is_thai
                else "Example: keep size under 20% of simulated cash"
            )[:100],
            default=(parent.learner_risk_plan or "")[:120],
        )
        self.reason_input = discord.ui.TextInput(
            label=("สรุปเหตุผล" if is_thai else "Overall reason")[:45],
            style=discord.TextStyle.paragraph,
            required=True,
            max_length=280,
            placeholder=(
                "สรุปสั้น ๆ ว่าทำไมเลือกซื้อ พักเงินสด หรือยังอยากได้ข้อมูลเพิ่ม"
                if is_thai
                else "Briefly say why you Buy, Stay in Cash, or still want more information."
            )[:100],
            default=(parent.learner_reason or "")[:280],
        )
        self.add_item(self.evidence_input)
        self.add_item(self.uncertainty_input)
        self.add_item(self.risk_input)
        self.add_item(self.reason_input)

    async def on_submit(self, interaction: Interaction):
        if interaction.user.id != self.parent.user_id:
            await interaction.response.send_message(
                tr("view_owned_by_another", self.parent.language),
                ephemeral=True,
            )
            return
        self.parent.learner_evidence = str(self.evidence_input.value or "").strip()
        self.parent.learner_uncertainty = str(self.uncertainty_input.value or "").strip()
        self.parent.learner_risk_plan = str(self.risk_input.value or "").strip()
        self.parent.learner_reason = str(self.reason_input.value or "").strip()
        await interaction.response.send_message(
            content=(
                "บันทึกหลักฐาน ความไม่แน่นอน แผนความเสี่ยง และเหตุผลแล้ว "
                "คุณยังเลือกซื้อ พักเงินสด หรือขอข้อมูลเพิ่มได้"
                if self.parent.language == "thai"
                else "Saved evidence, uncertainty, risk plan, and reason. "
                "You can still Buy, Stay in Cash, or request more information."
            ),
            ephemeral=True,
        )


class InvestView(ErrorHandledView):
    def __init__(
        self,
        ai_client,
        model_id: str,
        user_id: int,
        username: str,
        money: int,
        scenario: Scenario,
        store_path: str,
        requested_amount: int,
        trend: str,
        clamped_note: str | None,
        graph_png_path: str,
        graph_csv_path: str,
        text_only: bool = False,
        private: bool = True,
        language: str = "english",
        experience_level: str = "beginner",
        reading_mode: str = "simple",
        position_limit: int | None = None,
        business: str | None = None,
        holdings_count: int = 0,
    ):
        language = normalize_language(language)
        super().__init__(
            timeout=240,
            language=language,
            recovery_command="simulate",
        )
        self.ai = ai_client
        self.model_id = model_id
        self.user_id = user_id
        self.username = username
        self.money = money
        self.scenario = scenario
        self.store_path = store_path
        self.requested_amount = requested_amount
        self.trend = trend
        self.clamped_note = clamped_note
        self.graph_png_path = graph_png_path
        self.graph_csv_path = graph_csv_path
        self.text_only = bool(text_only)
        self.private = bool(private)
        self.language = language
        self.policy = personalization_policy(experience_level, reading_mode)
        self.position_limit = (
            int(position_limit)
            if position_limit is not None
            else int(requested_amount)
        )
        self.business = business or scenario.business or ""
        self.holdings_count = max(0, int(holdings_count))
        self.detail_expanded = not self.policy.beginner
        self.learner_reason = ""
        self.learner_evidence = ""
        self.learner_uncertainty = ""
        self.learner_risk_plan = ""
        self.image_attachment_name = (
            Path(graph_png_path).name if graph_png_path else None
        )
        self.preferences = get_user_preferences(
            user_id,
            username,
            store_path,
        )
        if self.language == "thai":
            self.buy.label = "ซื้อ"
            self.stay_in_cash.label = "พักเงินสด"
            self.need_more_information.label = "ขอข้อมูลเพิ่ม"
            self.show_more_detail.label = (
                "ซ่อนรายละเอียด" if self.detail_expanded else "ดูรายละเอียดเพิ่ม"
            )
            self.write_reason.label = "เขียนเหตุผล"
        else:
            self.show_more_detail.label = (
                "Hide detail" if self.detail_expanded else "Show more detail"
            )
        self.add_item(
            LearnerSupportSelect(
                user_id,
                username,
                command_name="simulate",
                language=self.language,
                row=2,
            )
        )

        self.round_finished = False
        self.news_shown = False
        self.analysis_done = False
        self._cached_news = None  # {items, brief}

    def build_open_embed(self) -> Embed:
        is_thai = self.language == "thai"
        policy = self.policy
        scenario = self.scenario
        summary = compact_text(scenario.summary, policy, 1800)
        if not self.detail_expanded and policy.beginner:
            summary = compact_text(scenario.summary, policy, 900)
        em = Embed(
            title=f"📈 {scenario.name} — {scenario.sector}",
            description=summary,
            color=discord.Color.blue(),
        )
        em.add_field(
            name="ป้ายข้อมูล" if is_thai else "Data label",
            value=f"**{fictional_data_label(self.language)}**",
            inline=False,
        )
        if scenario.generation_status == "service_unavailable":
            em.add_field(
                name=(
                    "โหมดสำรองชั่วคราว"
                    if is_thai
                    else "Temporary fallback mode"
                ),
                value=(
                    "บริการสร้างเนื้อหาด้วย AI ไม่พร้อมใช้งานในขณะนี้ "
                    "ระบบจึงใช้สถานการณ์สำรองมาตรฐานเพื่อฝึกแยกข้อเท็จจริง ภาวะตลาด และผลเสีย "
                    "ฟีเจอร์อื่นและข้อมูลที่บันทึกไว้ไม่ได้รับผลกระทบ"
                    if is_thai
                    else "AI generation is unavailable right now, so this exercise uses the standard local fallback scenario "
                    "to practise separating facts, market conditions, and downside risk. "
                    "Other features and saved progress are unaffected."
                ),
                inline=False,
            )
        em.add_field(
            name=(
                beginner_view_title(self.language)
                if not self.detail_expanded
                else detail_view_title(self.language)
            ),
            value=(
                "แสดงเฉพาะข้อเท็จจริงหลักก่อนตัดสินใจ กด **ดูรายละเอียดเพิ่ม** เมื่อพร้อม"
                if is_thai and not self.detail_expanded
                else "Showing essential facts first. Press **Show more detail** when ready."
                if not self.detail_expanded
                else "กำลังแสดงรายละเอียดเพิ่มสำหรับรอบนี้"
                if is_thai
                else "Showing extra detail for this round."
            ),
            inline=False,
        )
        em.add_field(
            name="ความยาก" if is_thai else "Difficulty",
            value=scenario.stars,
            inline=True,
        )
        em.add_field(
            name="บริษัททำอะไร" if is_thai else "What the company does",
            value=self.business or ("ไม่ระบุ" if is_thai else "Not specified"),
            inline=False,
        )
        em.add_field(
            name="ขนาดสถานะ" if is_thai else "Position size",
            value=f"${self.requested_amount:,}",
            inline=True,
        )
        if self.detail_expanded:
            em.add_field(
                name="ยอดเงิน" if is_thai else "Cash",
                value=f"${self.money:,}",
                inline=True,
            )
            em.add_field(
                name="เพดานลงทุน" if is_thai else "Position limit",
                value=f"${self.position_limit:,}",
                inline=True,
            )
            em.add_field(
                name="กรอบเวลาจำลอง" if is_thai else "Simulation period",
                value="5 วันตลาด" if is_thai else "5 market days",
                inline=True,
            )
        em.add_field(
            name="ขนาดสถานะ ≠ ผลขาดทุน" if is_thai else "Position size ≠ possible loss",
            value=(
                "ขนาดสถานะคือมูลค่าที่เปิดรับ ไม่ใช่จำนวนที่ต้องขาดทุนแน่นอน ผลขาดทุนขึ้นกับเส้นทางราคา ต้นทุน และแผนความเสี่ยง"
                if is_thai
                else "Position size is the amount exposed, not a guaranteed loss amount. Possible loss depends on the price path, costs, and risk plan."
            ),
            inline=False,
        )
        em.add_field(
            name=(
                "สถานะสถานการณ์ และการถือครองพอร์ต"
                if is_thai
                else "Scenario position vs portfolio holdings"
            ),
            value=scenario_vs_portfolio_text(self.holdings_count, self.language),
            inline=False,
        )
        em.add_field(
            name="เช็กลิสต์ก่อนตัดสินใจ" if is_thai else "Pre-decision checklist",
            value=pre_decision_checklist(self.language),
            inline=False,
        )
        em.add_field(
            name=(
                "ทางเลือกที่ป้องกันได้"
                if is_thai
                else "Defensible actions"
            ),
            value=(
                f"**{', '.join(scenario.defensible_actions)}** — ไม่มีคำตอบเดียวที่ถูกเสมอ "
                "คะแนนมาจากกระบวนการ 6 ส่วน ไม่ใช่จากกำไร/ขาดทุน"
                if is_thai
                else f"**{', '.join(scenario.defensible_actions)}** — there is no single always-correct action. "
                "Scoring uses the six-part process rubric, not P&L."
            ),
            inline=False,
        )
        if scenario.scenario_seed is not None and self.detail_expanded:
            condition = MARKET_CONDITIONS[scenario.market_condition]
            em.add_field(
                name="เมล็ดแบบฝึก" if is_thai else "Exercise seed",
                value=f"`{scenario.scenario_seed}`",
                inline=True,
            )
            em.add_field(
                name="ภาวะตลาด" if is_thai else "Market condition",
                value=(
                    condition["thai"]
                    if is_thai
                    else condition["english"]
                ),
                inline=True,
            )
        elif scenario.scenario_seed is not None:
            condition = MARKET_CONDITIONS[scenario.market_condition]
            em.add_field(
                name="ภาวะตลาด" if is_thai else "Market condition",
                value=(
                    condition["thai"]
                    if is_thai
                    else condition["english"]
                ),
                inline=True,
            )
        if self.learner_reason or self.learner_evidence:
            saved = "\n".join(
                part
                for part in (
                    f"{'หลักฐาน' if is_thai else 'Evidence'}: {self.learner_evidence}"
                    if self.learner_evidence
                    else "",
                    f"{'ความไม่แน่นอน' if is_thai else 'Uncertainty'}: {self.learner_uncertainty}"
                    if self.learner_uncertainty
                    else "",
                    f"{'ความเสี่ยง' if is_thai else 'Risk'}: {self.learner_risk_plan}"
                    if self.learner_risk_plan
                    else "",
                    f"{'สรุป' if is_thai else 'Reason'}: {self.learner_reason}"
                    if self.learner_reason
                    else "",
                )
                if part
            )
            em.add_field(
                name="เหตุผลที่บันทึกไว้" if is_thai else "Saved reasoning",
                value=_clip_text(saved, 400),
                inline=False,
            )
        if policy.guided_examples:
            em.add_field(
                name="ตัวอย่างนำทาง" if is_thai else "Guided example",
                value=guided_example("simulation", self.language),
                inline=False,
            )
        em.add_field(
            name=("กราฟสั้น" if is_thai else "Short chart alt"),
            value=chart_short_alternative(
                company=scenario.name,
                trend=self.trend,
                language=self.language,
            ),
            inline=False,
        )
        em.add_field(
            name=(
                "คำอธิบายกราฟแบบข้อความ"
                if is_thai
                else "Chart in text"
            ),
            value=chart_extended_alternative(
                company=scenario.name,
                trend=self.trend,
                language=self.language,
            ),
            inline=False,
        )
        if self.detail_expanded:
            em.add_field(
                name="มุมมอง" if is_thai else "Personalized view",
                value=personalization_note(policy, self.language),
                inline=False,
            )
        if self.clamped_note:
            em.add_field(
                name="หมายเหตุ" if is_thai else "Note",
                value=self.clamped_note,
                inline=False,
            )
        em.set_footer(text=fictional_data_label(self.language))
        append_recovery_footer(em, self.language, "simulate")
        show_image = (
            bool(self.image_attachment_name)
            and not self.text_only
            and not prefers_reduced_motion(self.preferences)
        )
        if show_image:
            em.set_image(url=f"attachment://{self.image_attachment_name}")
        if prefers_compact(self.preferences):
            limit_embed_fields(em, 8)
        return _fit_embed_total(em)

    def _sync_detail_button_label(self):
        if self.language == "thai":
            self.show_more_detail.label = (
                "ซ่อนรายละเอียด" if self.detail_expanded else "ดูรายละเอียดเพิ่ม"
            )
        else:
            self.show_more_detail.label = (
                "Hide detail" if self.detail_expanded else "Show more detail"
            )

    async def _require_tutorial(self, interaction: Interaction) -> bool:
        progress = get_learning_progress(
            self.user_id,
            self.username,
            self.store_path,
        )
        if progress["onboarding_complete"]:
            return True
        await safe_followup(
            interaction,
            content=tr("simulation_tutorial_required", self.language),
            ephemeral=True,
        )
        return False

    def _lock_main_buttons(self):
        for child in self.children:
            if (
                isinstance(child, discord.ui.Button)
                and child.custom_id
                not in {"read_news", "command-info-simulate"}
            ):
                child.disabled = True

    async def _send_news_embed(self, interaction: Interaction, news: dict):
        items = news.get("items", [])
        shown = items[:7] if len(items) >= 5 else items
        lines = [
            f"• **{_clip_text(i.get('headline', ''), 180)}** — "
            f"{_clip_text(i.get('blurb', ''), 420)}"
            for i in shown
            if isinstance(i, dict) and str(i.get("headline", "")).strip()
        ]
        separation_notice = (
            "⚠️ **เนื้อหาสมมติในห้องปฏิบัติการข่าวสมมติ — ไม่ใช่ข่าวจริง ไม่มีแหล่งข่าวภายนอก และห้ามใช้เป็นข้อมูลซื้อขาย**\n\n"
            if self.language == "thai"
            else "⚠️ **Fictional News Lab — not real news, not externally sourced, and not trading information.**\n\n"
        )
        if news.get("generation_status") == "service_unavailable":
            separation_notice += (
                "**โหมดสำรอง:** บริการ AI ไม่พร้อมใช้งาน จึงแสดงข่าวฝึกพื้นฐานที่สร้างในระบบแทน\n\n"
                if self.language == "thai"
                else "**Fallback mode:** AI is unavailable, so locally generated basic practice news is shown instead.\n\n"
            )
        disclaimer = analysis_access_notice(self.language)
        empty_news = "ไม่มีข่าวสมมติ" if self.language == "thai" else "No fictional news is available."
        room_for_news = max(
            0,
            4096 - len(separation_notice) - len(disclaimer) - 4,
        )
        news_body = _clip_text("\n".join(lines) or empty_news, room_for_news)
        description = separation_notice + news_body + disclaimer

        embed = Embed(
            title=(
                "🧪 ห้องปฏิบัติการข่าวสมมติ"
                if self.language == "thai"
                else "🧪 Fictional News Lab"
            ),
            description=description,
            color=discord.Color.dark_teal(),
        )
        embed.set_footer(text=fictional_data_label(self.language))

        view = NewsAnalysisView(self)
        await safe_followup(
            interaction,
            embed=embed,
            view=view,
            ephemeral=self.private,
        )

    async def _handle_choice(self, interaction: Interaction, choice: str):
        if interaction.user.id != self.user_id:
            await safe_followup(
                interaction,
                content=tr("view_owned_by_another", self.language),
                ephemeral=True,
            )
            return
        if not await self._require_tutorial(interaction):
            return

        if choice == "Read News":
            if not self.news_shown:
                batches = []
                for _ in range(3):
                    try:
                        batches.append(
                            await run_blocking(
                                generate_news,
                                self.ai,
                                self.scenario,
                                model_id=self.model_id,
                                language=self.language,
                            )
                        )
                    except Exception:
                        pass
                if not batches:
                    batches = [
                        {
                            "items": [],
                            "brief": {"bias": "mixed", "pros": [], "cons": [], "signals": []},
                        }
                    ]

                seen = set()
                merged = []
                company = (
                    self.scenario.name.split(" — ")[0]
                    if " — " in self.scenario.name
                    else self.scenario.name
                )
                company_low = company.lower()

                def score_item(it):
                    h = (it.get("headline") or "").lower()
                    b = (it.get("blurb") or "").lower()
                    s = 0
                    if company_low in h:
                        s += 3
                    if company_low in b:
                        s += 2
                    if self.scenario.sector and (
                        self.scenario.sector.lower() in h
                        or self.scenario.sector.lower() in b
                    ):
                        s += 1
                    return s

                for batch in batches:
                    for it in batch.get("items", []):
                        h = (it.get("headline") or "").strip()
                        if not h or h in seen:
                            continue
                        seen.add(h)
                        blurb = (it.get("blurb") or "").strip()
                        if company_low not in blurb.lower():
                            it["blurb"] = (
                                f"{blurb} (เกี่ยวข้องกับ {company})"
                                if self.language == "thai" and blurb
                                else f"อัปเดตเกี่ยวกับ {company}"
                                if self.language == "thai"
                                else f"{blurb} (related to {company})"
                                if blurb
                                else f"Update related to {company}"
                            )
                        merged.append(it)

                merged.sort(key=score_item, reverse=True)
                if len(merged) < 5:
                    try:
                        extra = (
                            await run_blocking(
                                generate_news,
                                self.ai,
                                self.scenario,
                                model_id=self.model_id,
                                language=self.language,
                            )
                        ).get("items", [])
                        for it in extra:
                            h = (it.get("headline") or "").strip()
                            if h and h not in seen:
                                seen.add(h)
                                blurb = (it.get("blurb") or "").strip()
                                if company_low not in blurb.lower():
                                    it["blurb"] = (
                                        f"{blurb} (เกี่ยวข้องกับ {company})"
                                        if self.language == "thai" and blurb
                                        else f"อัปเดตเกี่ยวกับ {company}"
                                        if self.language == "thai"
                                        else f"{blurb} (related to {company})"
                                        if blurb
                                        else f"Update related to {company}"
                                    )
                                merged.append(it)
                    except Exception:
                        pass
                    merged.sort(key=score_item, reverse=True)

                target_n = 7 if len(merged) >= 7 else max(5, len(merged))
                merged = merged[:target_n]

                brief = {}
                for b in batches:
                    if b.get("brief"):
                        brief = b["brief"]
                        break
                self._cached_news = {
                    "items": merged,
                    "brief": brief
                    or {"bias": "mixed", "pros": [], "cons": [], "signals": []},
                    "generation_status": (
                        "service_unavailable"
                        if batches
                        and all(
                            batch.get("generation_status") == "service_unavailable"
                            for batch in batches
                        )
                        else "generated"
                    ),
                }
                self.news_shown = True

            await self._send_news_embed(interaction, self._cached_news)
            return

        if self.round_finished:
            await safe_followup(
                interaction,
                content=(
                    "คุณเลือกไปแล้ว เริ่มรอบใหม่ด้วย `/simulate`"
                    if self.language == "thai"
                    else "You already made a choice. Use `/simulate` to start a new round."
                ),
                ephemeral=True,
            )
            return

        # simulate trade – uses invested amount inside simulate_outcome
        previous_rounds = int(
            get_user_stats(
                self.user_id,
                self.username,
                self.store_path,
            ).get("rounds", 0)
        )
        is_first_simulation = previous_rounds == 0

        try:
            completion = SIMULATION_INTERACTIONS.complete_choice(
                user_id=self.user_id,
                username=self.username,
                choice=choice,
                scenario=self.scenario,
                money=self.money,
                requested_amount=self.requested_amount,
                lesson_goal=len(LESSONS),
                reason=self.learner_reason,
                evidence=self.learner_evidence,
                uncertainty=self.learner_uncertainty,
                risk_plan=self.learner_risk_plan,
                news_shown=self.news_shown,
                analysis_done=self.analysis_done,
                position_limit=self.position_limit,
            )
        except ValueError:
            await safe_followup(
                interaction,
                content=tr("simulation_session_changed", self.language),
                ephemeral=True,
            )
            return
        new_money = completion["money"]
        pnl = completion["pnl"]
        size = completion["size"]
        meta = completion["meta"]
        new_badges = completion["new_badges"]
        market_return = float(meta.get("market_return", 0.0))
        daily_returns = [
            float(value) for value in meta.get("daily_returns", [])
        ]

        self.money = new_money
        mission_update = completion.get("mission_update")
        simulation_mission_text = (
            mission_reward_text(mission_update, self.language) if mission_update else ""
        )

        self.round_finished = True
        self._lock_main_buttons()
        try:
            if interaction.message:
                await interaction.message.edit(view=self)
        except (NotFound, HTTPException):
            pass

        scope_labels = (
            {"company": "บริษัท", "sector": "กลุ่มธุรกิจ", "market": "ตลาด"}
            if self.language == "thai"
            else {"company": "company", "sector": "sector", "market": "market"}
        )
        event_labels = [
            (
                f"{'วันที่' if self.language == 'thai' else 'Day'} {int(event.get('day', 0))} "
                f"[{scope_labels.get(event.get('scope', 'company'), event.get('scope', 'company'))}]: "
                f"{event.get('label', '') if self.language == 'thai' else event.get('label_english', event.get('label', ''))}"
            )
            for event in meta.get("events", [])
        ]
        market_context = (
            f"{meta.get('regime_label', 'ไม่ทราบสภาวะตลาด') if self.language == 'thai' else meta.get('regime_label_english', 'unknown market condition')}, "
            f"{'บริษัท' if self.language == 'thai' else 'company'} {market_return * 100:+.2f}% {'ใน 5 วัน' if self.language == 'thai' else 'over five days'}; "
            f"{'ดัชนีตลาดกว้าง' if self.language == 'thai' else 'broad benchmark'} {float(meta.get('benchmark_return', 0.0)) * 100:+.2f}%; "
            + "; ".join(event_labels)
        )
        tip_reason = generate_tip_and_reason(
            self.ai,
            self.scenario,
            choice,
            pnl,
            size,
            self.trend,
            model_id=self.model_id,
            market_context=market_context,
            language=self.language,
        )
        invested = max(1, int(size))
        pnl_pct = (pnl / invested) * 100.0
        sign = "+" if pnl >= 0 else "-"
        pnl_pct_str = f"{sign}{abs(pnl_pct):.2f}%"
        pnl_abs_str = f"{sign}${abs(pnl):,}"
        market_sign = "+" if market_return >= 0 else "-"
        market_return_str = f"{market_sign}{abs(market_return * 100):.2f}%"

        costs = meta.get("costs", {})
        total_cost = float(costs.get("total", 0.0))
        gross_pnl = float(meta.get("gross_pnl", pnl))
        gross_sign = "+" if gross_pnl >= 0 else "-"
        gross_pnl_str = f"{gross_sign}${abs(gross_pnl):,.2f}"
        position_labels = (
            {"Long": "สถานะซื้อ", "Cash": "เงินสด (พักเงินสด)"}
            if self.language == "thai"
            else {"Long": "Long (Buy)", "Cash": "Cash (Stay in Cash)"}
        )
        position_label = position_labels.get(
            meta.get("position_side", ""),
            meta.get("position_side", "ไม่ทราบ"),
        )

        day_path = movement_timeline(
            daily_returns,
            meta.get("events", []),
            self.language,
            compact=True,
        )
        timeline_text = movement_timeline(
            daily_returns,
            meta.get("events", []),
            self.language,
            compact=False,
        )
        event_text = "\n".join(
            f"• {label}" for label in event_labels
        ) or ("• ไม่มีเหตุการณ์เฉพาะ" if self.language == "thai" else "• No specific event")

        desc = [
            (
                "ผลลัพธ์ของรอบจำลองคำนวณจากเส้นทางตลาดและต้นทุน โดยไม่มีคำตอบเดียวที่ถูกเสมอ และไม่มีโบนัสแอบแฝงจากตัวเลือกนี้"
                if self.language == "thai"
                else "The simulated result comes from the market path and costs. There is no single always-correct action and no hidden bonus for either choice."
            ),
            (
                f"**เหตุการณ์สำคัญในตลาดจำลอง**\n{event_text}"
                if self.language == "thai"
                else f"**Important simulated events**\n{event_text}"
            ),
            tip_reason,
        ]
        if self.scenario.lesson:
            desc.append(
                f"**{'บทเรียนรอบนี้' if self.language == 'thai' else 'Lesson lens'}:** {self.scenario.lesson}"
            )
        persistent_desc = []
        if new_badges:
            unlocked_text = "\n".join(
                f"🏅 **{badge['emoji']} {badge['title']}**"
                for badge in new_badges
            )
            persistent_desc.append(
                f"**{'เหรียญที่ปลดล็อก' if self.language == 'thai' else 'Badges unlocked'}**\n{unlocked_text}"
            )
        if simulation_mission_text:
            persistent_desc.append(simulation_mission_text)
            
        if self.clamped_note:
            persistent_desc.append(self.clamped_note)

        display_choice = (
            "พักเงินสด"
            if self.language == "thai" and choice == "Hold"
            else "Stay in Cash"
            if choice == "Hold"
            else choice
        )
        embed = Embed(
            title=(
                f"📊 ผลจำลอง 5 วัน: {display_choice}"
                if self.language == "thai"
                else f"📊 Five-day simulation result: {display_choice}"
            ),
            description=(
                compact_text("\n\n".join(desc), self.policy, 3500)
                + ("\n\n" + "\n\n".join(persistent_desc) if persistent_desc else "")
            )[:4000],
            color=(
                discord.Color.green()
                if pnl > 0
                else discord.Color.red()
                if pnl < 0
                else discord.Color.light_grey()
            ),
        )
        embed.add_field(
            name="ป้ายข้อมูล" if self.language == "thai" else "Data label",
            value=f"**{fictional_data_label(self.language)}**",
            inline=False,
        )
        embed.add_field(
            name="P&L สุทธิ" if self.language == "thai" else "Net P&L",
            value=f"{pnl_pct_str} ({pnl_abs_str})",
            inline=True,
        )
        embed.add_field(
            name="ตลาด 5 วัน" if self.language == "thai" else "Five-day market move",
            value=market_return_str,
            inline=True,
        )
        embed.add_field(
            name=(
                "สถานะในสถานการณ์"
                if self.language == "thai"
                else "Scenario position"
            ),
            value=position_label,
            inline=True,
        )
        embed.add_field(
            name="ขนาดสถานะ" if self.language == "thai" else "Position size",
            value=f"${size:,}",
            inline=True,
        )
        embed.add_field(
            name=(
                "สถานะสถานการณ์ และการถือครองพอร์ต"
                if self.language == "thai"
                else "Scenario position vs portfolio holdings"
            ),
            value=scenario_vs_portfolio_text(self.holdings_count, self.language),
            inline=False,
        )
        embed.add_field(
            name=(
                "ไทม์ไลน์การเคลื่อนไหว"
                if self.language == "thai"
                else "What moved the price"
            ),
            value=_clip_text(timeline_text, 900),
            inline=False,
        )
        embed.add_field(
            name=(
                "ต้นทุนจำลองแบบเข้าใจง่าย"
                if self.language == "thai"
                else "Plain-language costs"
            ),
            value=_clip_text(
                plain_cost_explanations(costs, choice, self.language),
                900,
            ),
            inline=False,
        )
        if self.detail_expanded or not self.policy.beginner:
            embed.add_field(
                name="P&L ก่อนต้นทุน" if self.language == "thai" else "P&L before costs",
                value=gross_pnl_str,
                inline=True,
            )
            embed.add_field(
                name="ต้นทุนจำลอง" if self.language == "thai" else "Simulated costs",
                value=f"-${total_cost:,.2f}",
                inline=True,
            )
            condition = MARKET_CONDITIONS.get(meta.get("regime"), {})
            embed.add_field(
                name="สภาวะตลาด" if self.language == "thai" else "Market condition",
                value=(
                    f"{meta.get('regime_label', 'ไม่ทราบ')}\n{condition.get('explanation_thai', '')}"
                    if self.language == "thai"
                    else f"{meta.get('regime_label_english', 'Unknown')}\n{condition.get('explanation', '')}"
                ),
                inline=False,
            )
            embed.add_field(
                name="เทียบดัชนีตลาดกว้าง" if self.language == "thai" else "Broad-market comparison",
                value=(
                    f"{'บริษัท' if self.language == 'thai' else 'Company'}: **{market_return * 100:+.2f}%**\n"
                    f"{'ดัชนี' if self.language == 'thai' else 'Benchmark'}: **{float(meta.get('benchmark_return', 0.0)) * 100:+.2f}%**\n"
                    f"{'ผลต่าง' if self.language == 'thai' else 'Difference'}: **{float(meta.get('benchmark_relative_return', 0.0)) * 100:+.2f}%**"
                ),
                inline=True,
            )
        risk_adjusted = meta.get("risk_adjusted_return")
        if self.policy.show_deep_metrics:
            embed.add_field(
                name=(
                    "ความเสี่ยงของเส้นทาง 5 วัน"
                    if self.language == "thai"
                    else "Five-day path risk"
                ),
                value=(
                    f"{'Drawdown สูงสุด' if self.language == 'thai' else 'Maximum drawdown'}: **{abs(float(meta.get('max_drawdown', 0.0))) * 100:.2f}%**\n"
                    f"{'Volatility ต่อปี' if self.language == 'thai' else 'Annualized volatility'}: **{float(meta.get('annualized_volatility', 0.0)) * 100:.2f}%**\n"
                    f"{'ผลตอบแทนปรับความเสี่ยง' if self.language == 'thai' else 'Risk-adjusted return'}: **{float(risk_adjusted):+.2f}**\n"
                    f"{formula_explanation('risk_adjusted_return', self.policy, self.language)}"
                    if risk_adjusted is not None
                    else (
                        f"{'Drawdown สูงสุด' if self.language == 'thai' else 'Maximum drawdown'}: **{abs(float(meta.get('max_drawdown', 0.0))) * 100:.2f}%**\n"
                        + (
                            "ผลตอบแทนปรับความเสี่ยง: **ยังคำนวณไม่ได้**"
                            if self.language == "thai"
                            else "Risk-adjusted return: **not available**"
                        )
                    )
                ),
                inline=False,
            )
            embed.add_field(
                name="เมล็ดผลลัพธ์จำลอง" if self.language == "thai" else "Outcome seed",
                value=(
                    f"`{meta.get('simulation_seed')}` • "
                    + (
                        "ใช้เมล็ดเดียวกันเพื่อทำเส้นทางตลาดซ้ำ"
                        if self.language == "thai"
                        else "reuse this seed to reproduce the market path"
                    )
                ),
                inline=False,
            )
        embed.add_field(
            name=(
                "เส้นทางผลตอบแทนรายวัน"
                if self.language == "thai"
                else "Daily return path"
            ),
            value=day_path,
            inline=False,
        )
        embed.add_field(
            name=(
                "ตารางเส้นทางรายวัน"
                if self.language == "thai"
                else "Daily path table"
            ),
            value=daily_path_table(daily_returns, self.language),
            inline=False,
        )
        embed.add_field(
            name=(
                "กราฟสั้น"
                if self.language == "thai"
                else "Short chart alt"
            ),
            value=chart_short_alternative(
                company=self.scenario.name,
                trend=self.trend,
                language=self.language,
                ),
            inline=False,
        )
        embed.add_field(
            name=(
                "คำอธิบายกราฟแบบข้อความ"
                if self.language == "thai"
                else "Chart in text"
            ),
            value=chart_extended_alternative(
                company=self.scenario.name,
                trend=self.trend,
                language=self.language,
                change_pct=float(market_return),
            ),
            inline=False,
        )
        embed.add_field(
            name="ยอดเงินใหม่" if self.language == "thai" else "New simulated cash",
            value=f"${new_money:,}",
            inline=True,
        )
        decision_has_reason = bool(str(self.learner_reason or "").strip())
        process = completion.get("process") or {}
        simulation_quality = str(process.get("quality") or (
            "strong" if decision_has_reason else "needs_review"
        ))
        outcome_message_fn = process_outcome_message or _process_outcome_message_fallback
        process_note = outcome_message_fn(
            simulation_quality,
            pnl,
            self.language,
        )
        embed.add_field(
            name=(
                "รูบริกกระบวนการ 6 ส่วน"
                if self.language == "thai"
                else "Six-part process rubric"
            ),
            value=_clip_text(format_rubric_summary(process, self.language), 900),
            inline=False,
        )
        embed.add_field(
            name=(
                "เปรียบเทียบเหตุผลกับเหตุการณ์"
                if self.language == "thai"
                else "Reasoning vs later events"
            ),
            value=_clip_text(
                reasoning_comparison(
                    self.learner_reason,
                    meta.get("events", []),
                    choice,
                    self.language,
                ),
                900,
            ),
            inline=False,
        )
        defensible = ", ".join(
            getattr(self.scenario, "defensible_actions", ()) or ("Buy", "Hold")
        )
        embed.add_field(
            name=(
                "กระบวนการตัดสินใจ ≠ P&L"
                if self.language == "thai"
                else "Decision process ≠ P&L"
            ),
            value=(
                (
                    f"**คุณภาพกระบวนการ: {simulation_quality}** • XP กระบวนการ "
                    f"**{int(completion.get('process_xp', process.get('xp', 0)))}**\n"
                    f"ทางเลือกที่ป้องกันได้ในรอบนี้: {defensible}\n{process_note}"
                )
                if self.language == "thai"
                else (
                    f"**Process quality: {simulation_quality}** • process XP "
                    f"**{int(completion.get('process_xp', process.get('xp', 0)))}**\n"
                    f"Defensible actions this round: {defensible}\n{process_note}"
                )
            ),
            inline=False,
        )
        embed.add_field(
            name=(
                "เตือนเรื่องโชคกับเหตุผล"
                if self.language == "thai"
                else "Luck vs reasoning reminder"
            ),
            value=luck_vs_process_reminder(self.language),
            inline=False,
        )
        embed.set_footer(text=fictional_data_label(self.language))
        append_recovery_footer(embed, self.language, "simulate")
        if prefers_compact(self.preferences):
            limit_embed_fields(embed, 8)
        _fit_embed_total(embed)

        # Plot the exact market path used by the P&L calculation.
        outcome_path = generate_outcome_graph(
            self.graph_csv_path,
            market_return,
            self.scenario.name,
            self.scenario.sector,
            fallback_png_path=self.graph_png_path,
            daily_returns=daily_returns,
        )
        show_image = not self.text_only and not prefers_reduced_motion(
            self.preferences
        )
        outcome_file = (
            None
            if not show_image
            else _file_from_path(outcome_path)
        )
        support_source = "\n\n".join(
            part for part in (timeline_text, tip_reason, process_note) if part
        )
        result_view = SimulationResultSupportView(
            self.user_id,
            self.username,
            self.language,
            support_source,
            include_first_survey=is_first_simulation,
            private=self.private,
        )
        if outcome_file:
            embed.set_image(url=f"attachment://{outcome_file.filename}")
            await safe_followup(
                interaction,
                embed=embed,
                ephemeral=self.private,
                file=outcome_file,
                view=result_view,
            )
        else:
            await safe_followup(
                interaction,
                embed=embed,
                ephemeral=self.private,
                view=result_view,
            )

    async def run_paid_analysis(self, interaction: Interaction):
        if interaction.user.id != self.user_id:
            await safe_followup(
                interaction,
                content=tr("view_owned_by_another", self.language),
                ephemeral=True,
            )
            return
        if not await self._require_tutorial(interaction):
            return
        if not self.news_shown or not self._cached_news:
            await safe_followup(
                interaction,
                content=(
                    "ยังไม่มีข่าวสำหรับการวิเคราะห์ โปรดกด **อ่านข่าว** ก่อน"
                    if self.language == "thai"
                    else "There is no news to analyze yet. Choose **Read News** first."
                ),
                ephemeral=True,
            )
            return
        if self.analysis_done:
            await safe_followup(
                interaction,
                content=(
                    "คุณวิเคราะห์ข่าวในรอบนี้แล้ว ใช้ `/simulate` เพื่อเริ่มรอบใหม่"
                    if self.language == "thai"
                    else "You already analyzed the news in this round. Use `/simulate` to start a new round."
                ),
                ephemeral=True,
            )
            return

        current_money = get_user_money(
            self.user_id,
            self.username,
            self.store_path,
        )
        self.money = current_money
        self.analysis_done = True

        brief = self._cached_news.get("brief", {})
        pros = brief.get("pros", [])[:5]
        cons = brief.get("cons", [])[:5]
        sigs = brief.get("signals", [])[:5]
        bias = brief.get("bias", "mixed")

        tip_reason = generate_tip_and_reason(
            self.ai,
            self.scenario,
            "Analyze",
            0,
            max(1, int(self.requested_amount)),
            self.trend,
            model_id=self.model_id,
            language=self.language,
        )

        rec_hints = (
            {
                "bullish": "แนวโน้มข่าวเอียงเชิงบวก: ฝึกเปรียบเทียบ Buy กับการรอหลักฐานยืนยันเพิ่ม",
                "bearish": "แนวโน้มข่าวเอียงเชิงลบ: ฝึกเปรียบเทียบการพักเงินสดกับการขอข้อมูลเพิ่ม",
                "mixed": "แนวโน้มผสม: ฝึกเปรียบเทียบการพักเงินสด การลดขนาดสถานะ และการขอข้อมูลเพิ่ม",
            }
            if self.language == "thai"
            else {
                "bullish": "Positive news bias: practice comparing Buy with waiting for more confirming evidence.",
                "bearish": "Negative news bias: practice comparing Stay in Cash with requesting more information.",
                "mixed": "Mixed news bias: practice comparing Stay in Cash, a smaller position, and requesting more information.",
            }
        )
        rec_hint = rec_hints.get(
            bias,
            "แนวโน้มไม่ชัด: ฝึกรอหลักฐานยืนยันเพิ่ม"
            if self.language == "thai"
            else "Unclear bias: practice waiting for more confirming evidence.",
        )

        sections = [
            (
                "⚠️ **การวิเคราะห์นี้ใช้ข่าวสถานการณ์สมมติที่ AI สร้าง ไม่มีแหล่งข่าวภายนอก และไม่ใช่ข่าวจริง**"
                if self.language == "thai"
                else "⚠️ **This analysis uses AI-generated fictional scenario news with no external news source. It is not real news.**"
            )
        ]
        if pros:
            sections.append(
                ("**ปัจจัยหนุน**\n" if self.language == "thai" else "**Supporting factors**\n")
                + "\n".join(f"• {p}" for p in pros)
            )
        if cons:
            sections.append(
                ("**ปัจจัยกดดัน**\n" if self.language == "thai" else "**Risk factors**\n")
                + "\n".join(f"• {c}" for c in cons)
            )
        if sigs:
            sections.append(
                ("**สัญญาณที่ควรจับตา**\n" if self.language == "thai" else "**Signals to monitor**\n")
                + "\n".join(f"• {s}" for s in sigs)
            )

        bias_display = (
            {"bullish": "เชิงบวก", "bearish": "เชิงลบ", "mixed": "ผสม"}.get(bias, bias)
            if self.language == "thai"
            else bias
        )
        sections.append(
            f"**{'แนวโน้มข่าวรวม' if self.language == 'thai' else 'Overall news bias'}:** {bias_display}"
        )
        sections.append(
            f"**{'แนวทางฝึกตัดสินใจ' if self.language == 'thai' else 'Decision-practice lens'}:** {rec_hint}"
        )
        sections.append(
            (
                "**เหตุผลทิศทางกราฟ**\n"
                if self.language == "thai"
                else "**Why the simulated path moved**\n"
            )
            + tip_reason
        )
        final_notice = (
            f"การดูคำอธิบายเชิงลึกไม่มีค่าธรรมเนียมเงินจำลอง | เงินจำลองคงเหลือ: **${self.money:,}**\n"
            "เพื่อการศึกษาเท่านั้น ไม่ใช่คำแนะนำการลงทุนจริง"
            if self.language == "thai"
            else f"Deeper explanation is free of simulated fees | remaining simulated cash: **${self.money:,}**\n"
            "For education only; this is not personal financial advice."
        )
        analysis_body = "\n\n".join(sections)
        room_for_body = max(0, 4096 - len(final_notice) - 2)
        description = _clip_text(analysis_body, room_for_body) + "\n\n" + final_notice

        em = Embed(
            title=(
                "🧪 วิเคราะห์ข่าวสถานการณ์สมมติ"
                if self.language == "thai"
                else "🧪 Fictional scenario-news analysis"
            ),
            description=description,
            color=discord.Color.dark_orange(),
        )
        em.set_footer(text=fictional_data_label(self.language))
        await safe_followup(
            interaction,
            embed=em,
            ephemeral=self.private,
        )

    @discord.ui.button(label="Buy", style=discord.ButtonStyle.primary, row=0)
    async def buy(self, interaction: Interaction, button: discord.ui.Button):
        if self.policy.requires_complex_confirmation:
            await interaction.response.send_message(
                content=(
                    f"ตรวจอีกครั้ง: เปิดสถานะจำลอง **${self.requested_amount:,}** หรือไม่? ขนาดสถานะไม่ใช่ผลขาดทุนที่แน่นอน"
                    if self.language == "thai"
                    else f"Check once more: open a **${self.requested_amount:,}** simulated position? Position size is not a guaranteed loss amount."
                ),
                view=SimulationChoiceConfirmView(self),
                ephemeral=True,
            )
            return
        if not interaction.response.is_done():
            await interaction.response.defer(
                ephemeral=self.private,
                thinking=False,
            )
        await self._handle_choice(interaction, "Buy")

    @discord.ui.button(label="Stay in Cash", style=discord.ButtonStyle.secondary, row=0)
    async def stay_in_cash(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if not interaction.response.is_done():
            await interaction.response.defer(
                ephemeral=self.private,
                thinking=False,
            )
        await self._handle_choice(interaction, "Hold")

    @discord.ui.button(
        label="Need More Information",
        style=discord.ButtonStyle.success,
        custom_id="read_news",
        row=0,
    )
    async def need_more_information(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if not interaction.response.is_done():
            await interaction.response.defer(
                ephemeral=self.private,
                thinking=False,
            )
        await self._handle_choice(interaction, "Read News")

    @discord.ui.button(
        label="Show more detail",
        style=discord.ButtonStyle.secondary,
        custom_id="simulation-show-detail",
        row=1,
    )
    async def show_more_detail(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                tr("view_owned_by_another", self.language),
                ephemeral=True,
            )
            return
        if self.round_finished:
            await interaction.response.send_message(
                content=(
                    "รอบนี้จบแล้ว ใช้ `/simulate` เพื่อเริ่มรอบใหม่"
                    if self.language == "thai"
                    else "This round is finished. Use `/simulate` to start a new one."
                ),
                ephemeral=True,
            )
            return
        self.detail_expanded = not self.detail_expanded
        self._sync_detail_button_label()
        await interaction.response.edit_message(
            embed=self.build_open_embed(),
            view=self,
        )

    @discord.ui.button(
        label="Write my reason",
        style=discord.ButtonStyle.secondary,
        custom_id="simulation-write-reason",
        row=1,
    )
    async def write_reason(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                tr("view_owned_by_another", self.language),
                ephemeral=True,
            )
            return
        if self.round_finished:
            await interaction.response.send_message(
                content=(
                    "รอบนี้จบแล้ว ไม่สามารถแก้เหตุผลก่อนตัดสินใจได้"
                    if self.language == "thai"
                    else "This round is finished, so the pre-decision reason cannot be changed."
                ),
                ephemeral=True,
            )
            return
        await interaction.response.send_modal(SimulationReasonModal(self))


class PaidAnalysisConfirmView(OwnedView):
    def __init__(self, parent):
        super().__init__(
            parent.user_id,
            timeout=120,
            language=parent.language,
            recovery_command="simulate",
        )
        self.parent = parent
        self.confirm.label = (
            "เปิดคำอธิบายเพิ่ม"
            if self.language == "thai"
            else "Open deeper look"
        )
        self.cancel.label = "ยกเลิก" if self.language == "thai" else "Cancel"

    @discord.ui.button(label="Open deeper look", style=discord.ButtonStyle.primary)
    async def confirm(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=self.parent.private, thinking=False)
        await self.parent.run_paid_analysis(interaction)

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="Cancelled." if self.language == "english" else "ยกเลิกแล้ว",
            view=None,
        )


class NewsAnalysisView(ErrorHandledView):
    def __init__(self, parent: InvestView):
        super().__init__(
            timeout=120,
            language=parent.language,
            recovery_command="simulate",
        )
        self.parent = parent
        self.analyze.label = (
            "อธิบายข่าวเพิ่ม (ฟรี)"
            if parent.language == "thai"
            else "Explain the news (free)"
        )

    @discord.ui.button(
        label="Explain the news",
        style=discord.ButtonStyle.primary,
    )
    async def analyze(self, interaction: Interaction, button: discord.ui.Button):
        if self.parent.policy.requires_complex_confirmation:
            await interaction.response.send_message(
                content=(
                    "เปิดคำอธิบายเชิงลึกเพิ่มหรือไม่? ไม่มีค่าธรรมเนียมเงินจำลอง และการยกเลิกไม่กระทบแบบฝึก"
                    if self.parent.language == "thai"
                    else "Open a deeper explanation? There is no simulated fee, and cancelling does not affect the exercise."
                ),
                view=PaidAnalysisConfirmView(self.parent),
                ephemeral=True,
            )
            return
        if not interaction.response.is_done():
            await interaction.response.defer(
                ephemeral=self.parent.private,
                thinking=False,
            )
        await self.parent.run_paid_analysis(interaction)
        for child in self.children:
            if isinstance(child, discord.ui.Button):
                child.disabled = True
        try:
            if interaction.message:
                await interaction.message.edit(view=self)
        except (NotFound, HTTPException):
            pass

# ------------------- lifecycle -------------------
