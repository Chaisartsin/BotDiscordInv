"""Portfolio trade modals and portfolio hub views."""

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
from ..learning.recovery import LearnerSupportSelect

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





class PortfolioTradeConfirmView(OwnedView):
    """Beginner-only review before a simulated portfolio transaction."""

    def __init__(
        self,
        user_id: int,
        username: str,
        language: str,
        action: str,
        symbol: str,
        amount: int | None,
        reason: str | None,
        risk_plan: str | None = None,
    ):
        super().__init__(
            user_id,
            timeout=120,
            language=language,
            recovery_command="portfolio",
        )
        self.username = username
        self.action = action
        self.symbol = symbol
        self.amount = amount
        self.reason = reason
        self.risk_plan = risk_plan
        self.confirm.label = (
            "ยืนยันรายการจำลอง" if self.language == "thai" else "Confirm simulated trade"
        )
        self.cancel.label = "ยกเลิก" if self.language == "thai" else "Cancel"

    @discord.ui.button(label="Confirm simulated trade", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: Interaction, button: discord.ui.Button):
        if self.action == "buy":
            await paper_buy(
                interaction,
                self.symbol,
                int(self.amount or 0),
                self.reason,
                self.risk_plan,
            )
        else:
            await paper_sell(
                interaction,
                self.symbol,
                self.amount,
                self.reason,
            )

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            content="ยกเลิกแล้ว ไม่มีการเปลี่ยนพอร์ต" if self.language == "thai" else "Cancelled. The portfolio was not changed.",
            embed=None,
            view=None,
        )


class BuyTradeModal(ErrorHandledModal):
    def __init__(self, language: str = "english"):
        self.language = normalize_language(language)
        super().__init__(title=tr("modal_buy_title", self.language))
        self.symbol = discord.ui.TextInput(
            label=tr("modal_symbol_label", self.language),
            placeholder=tr("modal_symbol_placeholder", self.language),
            required=True,
            max_length=20,
        )
        self.amount = discord.ui.TextInput(
            label=tr("modal_buy_amount_label", self.language),
            placeholder=tr("modal_buy_amount_placeholder", self.language),
            required=True,
            max_length=12,
        )
        self.reason = discord.ui.TextInput(
            label=tr("modal_buy_reason_label", self.language),
            placeholder=tr("modal_buy_reason_placeholder", self.language),
            required=True,
            max_length=300,
            style=discord.TextStyle.paragraph,
        )
        self.risk_plan = discord.ui.TextInput(
            label=tr("modal_risk_plan_label", self.language),
            placeholder=tr("modal_risk_plan_placeholder", self.language),
            required=True,
            max_length=300,
            style=discord.TextStyle.paragraph,
        )
        for item in (self.symbol, self.amount, self.reason, self.risk_plan):
            self.add_item(item)

    async def on_submit(self, interaction: Interaction):
        try:
            amount = int(str(self.amount.value).replace(",", "").strip())
        except ValueError:
            await interaction.response.send_message(
                tr("error_amount_whole", self.language), ephemeral=True
            )
            return
        symbol = str(self.symbol.value).strip().upper()
        reason = str(self.reason.value or "").strip() or None
        risk_plan = str(self.risk_plan.value or "").strip() or None
        if user_personalization(interaction.user.id, interaction.user.name).beginner:
            await interaction.response.send_message(
                content=(
                    f"ตรวจรายการก่อนซื้อจำลอง: **{symbol}** จำนวน **${amount:,}**\nเหตุผล: {reason}\nแผนความเสี่ยง: {risk_plan}"
                    if self.language == "thai"
                    else f"Review the simulated purchase: **{symbol}** for **${amount:,}**\nReason: {reason}\nRisk plan: {risk_plan}"
                ),
                view=PortfolioTradeConfirmView(
                    interaction.user.id,
                    interaction.user.name,
                    self.language,
                    "buy",
                    symbol,
                    amount,
                    reason,
                    risk_plan,
                ),
                ephemeral=True,
            )
            return
        await paper_buy(interaction, symbol, amount, reason, risk_plan)


class SellTradeModal(ErrorHandledModal):
    def __init__(self, language: str = "english"):
        self.language = normalize_language(language)
        super().__init__(title=tr("modal_sell_title", self.language))
        self.symbol = discord.ui.TextInput(
            label=tr("modal_symbol_label", self.language),
            placeholder=tr("modal_symbol_placeholder", self.language),
            required=True,
            max_length=20,
        )
        self.amount = discord.ui.TextInput(
            label=tr("modal_sell_amount_label", self.language),
            placeholder=tr("modal_sell_amount_placeholder", self.language),
            required=False,
            max_length=12,
        )
        self.reason = discord.ui.TextInput(
            label=tr("modal_sell_reason_label", self.language),
            placeholder=tr("modal_sell_reason_placeholder", self.language),
            required=True,
            max_length=300,
            style=discord.TextStyle.paragraph,
        )
        for item in (self.symbol, self.amount, self.reason):
            self.add_item(item)

    async def on_submit(self, interaction: Interaction):
        raw_amount = str(self.amount.value or "").replace(",", "").strip()
        try:
            amount = int(raw_amount) if raw_amount else None
        except ValueError:
            await interaction.response.send_message(
                tr("error_sale_amount_whole", self.language), ephemeral=True
            )
            return
        symbol = str(self.symbol.value).strip().upper()
        reason = str(self.reason.value or "").strip() or None
        if user_personalization(interaction.user.id, interaction.user.name).beginner:
            amount_text = f"${amount:,}" if amount is not None else (
                "ทั้งหมด" if self.language == "thai" else "all owned units"
            )
            await interaction.response.send_message(
                content=(
                    f"ตรวจรายการก่อนขายสินทรัพย์ที่ถืออยู่: **{symbol}** จำนวน **{amount_text}**\nเหตุผล: {reason}"
                    if self.language == "thai"
                    else f"Review the sale of an owned asset: **{symbol}**, amount **{amount_text}**\nReason: {reason}"
                ),
                view=PortfolioTradeConfirmView(
                    interaction.user.id,
                    interaction.user.name,
                    self.language,
                    "sell",
                    symbol,
                    amount,
                    reason,
                ),
                ephemeral=True,
            )
            return
        await paper_sell(interaction, symbol, amount, reason)


class TradeReflectionModal(ErrorHandledModal):
    """Collect a short, private reflection for an exited journal entry."""

    def __init__(
        self,
        user_id: int,
        username: str,
        journal_id: int,
        language: str = "english",
    ):
        self.user_id = int(user_id)
        self.username = username
        self.journal_id = int(journal_id)
        self.language = "thai" if language == "thai" else "english"
        is_thai = self.language == "thai"
        super().__init__(
            title=(
                f"ทบทวนการเทรด #{self.journal_id}"
                if is_thai
                else f"Reflect on trade #{self.journal_id}"
            )
        )
        self.changed_input = discord.ui.TextInput(
            label="อะไรเปลี่ยนไป?" if is_thai else "What changed?",
            placeholder=(
                "ราคา ข้อมูลบริษัท ข่าว ความเสี่ยง อารมณ์ หรือไม่มี"
                if is_thai
                else "Price, evidence, news, risk, emotion, or nothing"
            ),
            required=True,
            max_length=80,
        )
        self.followed_input = discord.ui.TextInput(
            label="ทำตามแผนเดิมหรือไม่?" if is_thai else "Did you follow the plan?",
            placeholder="ใช่ / บางส่วน / ไม่" if is_thai else "Yes / Partly / No",
            required=True,
            max_length=20,
        )
        self.learned_input = discord.ui.TextInput(
            label="สิ่งที่ฉันเรียนรู้" if is_thai else "What I learned",
            placeholder=(
                "เขียนสิ่งที่จะทำให้ดีขึ้นในการตัดสินใจครั้งหน้า"
                if is_thai
                else "What will improve your next decision?"
            ),
            required=True,
            min_length=3,
            max_length=240,
            style=discord.TextStyle.paragraph,
        )
        self.add_item(self.changed_input)
        self.add_item(self.followed_input)
        self.add_item(self.learned_input)

    async def on_submit(self, interaction: Interaction):
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                "This reflection belongs to another user.",
                ephemeral=True,
            )
            return
        try:
            result = save_trade_reflection(
                self.user_id,
                self.username,
                store_path,
                self.journal_id,
                str(self.changed_input.value),
                str(self.followed_input.value),
                str(self.learned_input.value),
                self.language,
            )
        except ValueError as exc:
            await interaction.response.send_message(
                str(exc),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            embed=trade_reflection_embed(result, self.language),
            ephemeral=True,
        )


class PortfolioTimeSkipView(OwnedView):
    """Let the owner explore short- through long-term portfolio outcomes."""

    def __init__(self, user_id: int, username: str):
        super().__init__(
            user_id,
            timeout=840,
            language=stored_user_language(user_id, username),
            recovery_command="portfolio",
        )
        self.username = username
        self.skip_one_day.label = tr("portfolio_skip_day", self.language)
        self.skip_one_week.label = tr("portfolio_skip_week", self.language)
        self.skip_one_month.label = tr("portfolio_skip_month", self.language)
        self.skip_three_months.label = tr("portfolio_skip_three_months", self.language)
        self.skip_one_year.label = tr("portfolio_skip_year", self.language)
        self.back_to_portfolio.label = tr("portfolio_back_button", self.language)

    async def _advance(
        self,
        interaction: Interaction,
        market_days: int,
        period_label: str,
    ):
        await interaction.response.defer()
        previous_snapshot = PORTFOLIO_INTERACTIONS.snapshot(
            self.user_id,
            self.username,
        )
        time_result = PORTFOLIO_INTERACTIONS.advance(
            self.user_id,
            self.username,
            market_days,
        )
        updated_state = PORTFOLIO_INTERACTIONS.state(
            self.user_id,
            self.username,
        )
        snapshot = PORTFOLIO_INTERACTIONS.snapshot(
            self.user_id,
            self.username,
        )
        await interaction.edit_original_response(
            content=None,
            embed=time_skip_result_embed(
                previous_snapshot,
                snapshot,
                updated_state["realized_pnl"],
                period_label,
                time_result["market_days"],
                time_result,
                self.language,
                user_personalization(self.user_id, self.username),
            ),
            view=self,
        )

    @discord.ui.button(
        label="1 วัน",
        emoji="⏭️",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-skip-1-day",
        row=0,
    )
    async def skip_one_day(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await self._advance(interaction, 1, tr("portfolio_skip_day", self.language))

    @discord.ui.button(
        label="1 สัปดาห์",
        emoji="📅",
        style=discord.ButtonStyle.primary,
        custom_id="portfolio-skip-1-week",
        row=0,
    )
    async def skip_one_week(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await self._advance(interaction, 5, tr("portfolio_skip_week", self.language))

    @discord.ui.button(
        label="1 เดือน",
        emoji="🗓️",
        style=discord.ButtonStyle.success,
        custom_id="portfolio-skip-1-month",
        row=0,
    )
    async def skip_one_month(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await self._advance(interaction, 21, tr("portfolio_skip_month", self.language))

    @discord.ui.button(
        label="3 เดือน",
        emoji="🔭",
        style=discord.ButtonStyle.success,
        custom_id="portfolio-skip-3-months",
        row=0,
    )
    async def skip_three_months(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await self._advance(interaction, 63, tr("portfolio_skip_three_months", self.language))

    @discord.ui.button(
        label="1 ปี",
        emoji="📆",
        style=discord.ButtonStyle.success,
        custom_id="portfolio-skip-1-year",
        row=0,
    )
    async def skip_one_year(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await self._advance(interaction, 252, tr("portfolio_skip_year", self.language))

    @discord.ui.button(
        label="กลับ Portfolio Center",
        emoji="↩️",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-time-back",
        row=1,
    )
    async def back_to_portfolio(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        await interaction.response.edit_message(
            content=None,
            embed=portfolio_hub_embed(
                snapshot,
                self.username,
                state["trade_count"],
                state["realized_pnl"],
                self.language,
                user_personalization(self.user_id, self.username),
            ),
            view=PortfolioHubView(self.user_id, self.username),
        )


class PortfolioHubView(OwnedView):
    """Small four-section entry point for the paper portfolio."""

    def __init__(self, user_id: int, username: str):
        super().__init__(
            user_id,
            timeout=840,
            language=stored_user_language(user_id, username),
            recovery_command="portfolio",
        )
        self.username = username
        self.show_market.label = tr("portfolio_market_button", self.language)
        self.trade_menu.label = tr("portfolio_trade_button", self.language)
        self.review_menu.label = tr("portfolio_review_button", self.language)
        self.time_menu.label = tr("portfolio_time_button", self.language)
        self.add_item(
            LearnerSupportSelect(
                user_id,
                username,
                command_name="portfolio",
                language=self.language,
                row=1,
            )
        )

    @discord.ui.button(
        label="ตลาด",
        emoji="📊",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-hub-market",
        row=0,
    )
    async def show_market(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.edit_message(
            content=None,
            embed=market_overview_embed(
                market_snapshot(state["market_date"]),
                language=self.language,
            ),
            view=PortfolioMarketView(self.user_id, self.username),
        )

    @discord.ui.button(
        label="ซื้อขาย",
        emoji="💱",
        style=discord.ButtonStyle.primary,
        custom_id="portfolio-hub-trade",
        row=0,
    )
    async def trade_menu(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        await interaction.response.edit_message(
            content=None,
            embed=portfolio_section_embed(
                snapshot,
                self.username,
                state["trade_count"],
                state["realized_pnl"],
                section="trade",
                language=self.language,
                policy=user_personalization(self.user_id, self.username),
            ),
            view=PortfolioTradeView(self.user_id, self.username),
        )

    @discord.ui.button(
        label="ทบทวน",
        emoji="🔎",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-hub-review",
        row=0,
    )
    async def review_menu(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        await interaction.response.edit_message(
            content=None,
            embed=portfolio_section_embed(
                snapshot,
                self.username,
                state["trade_count"],
                state["realized_pnl"],
                section="review",
                language=self.language,
                policy=user_personalization(self.user_id, self.username),
            ),
            view=PortfolioReviewView(self.user_id, self.username),
        )

    @discord.ui.button(
        label="ข้ามเวลา",
        emoji="⏩",
        style=discord.ButtonStyle.success,
        custom_id="portfolio-hub-time",
        row=0,
    )
    async def time_menu(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        await interaction.response.edit_message(
            content=None,
            embed=portfolio_section_embed(
                snapshot,
                self.username,
                state["trade_count"],
                state["realized_pnl"],
                section="time",
                language=self.language,
                policy=user_personalization(self.user_id, self.username),
            ),
            view=PortfolioTimeSkipView(self.user_id, self.username),
        )


class PortfolioMarketView(OwnedView):
    """Seven listings per page with focused navigation."""

    def __init__(self, user_id: int, username: str, page: int = 0):
        super().__init__(
            user_id,
            timeout=840,
            language=stored_user_language(user_id, username),
            recovery_command="portfolio",
        )
        self.username = username
        self.page_count = max(1, (len(ASSETS) + 6) // 7)
        self.page = max(0, min(int(page), self.page_count - 1))
        self.previous_page.label = tr("portfolio_previous_button", self.language)
        self.next_page.label = tr("portfolio_next_button", self.language)
        self.trade_menu.label = tr("portfolio_go_trade_button", self.language)
        self.back_to_portfolio.label = tr("portfolio_back_button", self.language)
        self._sync_page_buttons()

    def _sync_page_buttons(self):
        self.previous_page.disabled = self.page <= 0
        self.next_page.disabled = self.page >= self.page_count - 1

    async def _show_page(self, interaction: Interaction):
        self._sync_page_buttons()
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.edit_message(
            content=None,
            embed=market_overview_embed(
                market_snapshot(state["market_date"]),
                self.page,
                language=self.language,
            ),
            view=self,
        )

    @discord.ui.button(
        label="ก่อนหน้า",
        emoji="◀️",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-market-previous",
        row=0,
    )
    async def previous_page(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        self.page = max(0, self.page - 1)
        await self._show_page(interaction)

    @discord.ui.button(
        label="หน้าถัดไป",
        emoji="▶️",
        style=discord.ButtonStyle.primary,
        custom_id="portfolio-market-next",
        row=0,
    )
    async def next_page(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        self.page = min(self.page_count - 1, self.page + 1)
        await self._show_page(interaction)

    @discord.ui.button(
        label="ไปซื้อขาย",
        emoji="💱",
        style=discord.ButtonStyle.primary,
        custom_id="portfolio-market-trade",
        row=1,
    )
    async def trade_menu(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        await interaction.response.edit_message(
            content=None,
            embed=portfolio_section_embed(
                snapshot,
                self.username,
                state["trade_count"],
                state["realized_pnl"],
                section="trade",
                language=self.language,
                policy=user_personalization(self.user_id, self.username),
            ),
            view=PortfolioTradeView(self.user_id, self.username),
        )

    @discord.ui.button(
        label="กลับ Portfolio Center",
        emoji="↩️",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-market-back",
        row=1,
    )
    async def back_to_portfolio(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await show_portfolio_home(
            interaction,
            self.user_id,
            self.username,
        )


class PortfolioTradeActionSelect(discord.ui.Select):
    """Choose a trade direction before opening its tailored questions."""

    def __init__(self, can_sell: bool, language: str = "english"):
        self.language = normalize_language(language)
        is_thai = self.language == "thai"
        options = [
            discord.SelectOption(
                label=tr("portfolio_buy_option", self.language),
                value="buy",
                emoji="➕",
                description=tr("portfolio_buy_option_description", self.language),
            ),
        ]
        if can_sell:
            options.append(
                discord.SelectOption(
                    label=tr("portfolio_sell_option", self.language),
                    value="sell",
                    emoji="➖",
                    description=tr("portfolio_sell_option_description", self.language),
                )
            )
        super().__init__(
            placeholder=tr(
                "portfolio_trade_placeholder_full"
                if can_sell
                else "portfolio_trade_placeholder_buy",
                self.language,
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="portfolio-trade-action",
            row=0,
        )

    async def callback(self, interaction: Interaction):
        modal = (
            BuyTradeModal(self.language)
            if self.values[0] == "buy"
            else SellTradeModal(self.language)
        )
        await interaction.response.send_modal(modal)


class PortfolioTradeView(OwnedView):
    """Focused adaptive Buy/Sell selector."""

    def __init__(self, user_id: int, username: str):
        language = stored_user_language(user_id, username)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="portfolio",
        )
        self.username = username
        state = PORTFOLIO_INTERACTIONS.state(user_id, username)
        can_sell = bool(state.get("holdings"))
        self.add_item(PortfolioTradeActionSelect(can_sell, language))
        self.back_to_portfolio.label = tr("portfolio_back_button", self.language)

    @discord.ui.button(
        label="กลับ Portfolio Center",
        emoji="↩️",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-trade-back",
        row=1,
    )
    async def back_to_portfolio(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await show_portfolio_home(
            interaction,
            self.user_id,
            self.username,
        )


class PortfolioReflectionSelect(discord.ui.Select):
    """Choose a sold journal entry to reflect on."""

    def __init__(
        self,
        user_id: int,
        username: str,
        entries: list[dict],
        language: str = "english",
        journal_ids: list[int] | None = None,
    ):
        self.user_id = int(user_id)
        self.username = username
        self.language = "thai" if language == "thai" else "english"
        allowed_ids = {int(value) for value in journal_ids or []}
        eligible = [
            entry
            for entry in normalize_trade_journal(entries)
            if (
                entry["status"] in {"partial", "closed"}
                and (not allowed_ids or entry["id"] in allowed_ids)
            )
        ]
        options = []
        for entry in reversed(eligible[-25:]):
            reviewed = bool(entry.get("reflection_lesson"))
            status = "Reviewed" if reviewed else "Not reviewed"
            if self.language == "thai":
                status = "ทบทวนแล้ว" if reviewed else "ยังไม่ทบทวน"
            options.append(
                discord.SelectOption(
                    label=f"#{entry['id']} {entry['symbol']} • ${entry['realized_pnl']:+,.2f}"[:100],
                    value=str(entry["id"]),
                    description=status,
                    emoji="✅" if reviewed else "🧠",
                )
            )
        super().__init__(
            placeholder=(
                "เลือกการเทรดเพื่อเขียนสิ่งที่เรียนรู้"
                if self.language == "thai"
                else "Choose a trade to write what you learned"
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="portfolio-reflection-entry",
            row=0,
        )

    async def callback(self, interaction: Interaction):
        await interaction.response.send_modal(
            TradeReflectionModal(
                self.user_id,
                self.username,
                int(self.values[0]),
                self.language,
            )
        )


class PortfolioJournalView(OwnedView):
    """Keep journal review compact: one optional dropdown and one back button."""

    def __init__(
        self,
        user_id: int,
        username: str,
        entries: list[dict],
        language: str = "english",
        journal_ids: list[int] | None = None,
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="portfolio",
        )
        self.username = username
        self.language = language
        allowed_ids = {int(value) for value in journal_ids or []}
        eligible = [
            entry
            for entry in normalize_trade_journal(entries)
            if entry["status"] in {"partial", "closed"}
            and (not allowed_ids or entry["id"] in allowed_ids)
        ]
        if eligible:
            self.add_item(
                PortfolioReflectionSelect(
                    user_id,
                    username,
                    entries,
                    self.language,
                    journal_ids,
                )
            )
        self.back.label = "กลับ Portfolio Center" if self.language == "thai" else "Back to Portfolio Center"

    @discord.ui.button(
        label="Back to Portfolio Center",
        emoji="↩️",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-journal-back",
        row=1,
    )
    async def back(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await show_portfolio_home(
            interaction,
            self.user_id,
            self.username,
        )


class PortfolioReviewView(OwnedView):
    """Focused P&L, risk, statement, and journal controls."""

    def __init__(self, user_id: int, username: str):
        super().__init__(
            user_id,
            timeout=840,
            language=stored_user_language(user_id, username),
            recovery_command="portfolio",
        )
        self.username = username
        self.show_pnl_attribution.label = tr("portfolio_pnl_button", self.language)
        self.check_portfolio_risk.label = tr("portfolio_risk_button", self.language)
        self.show_journal.label = tr("portfolio_journal_button", self.language)
        self.show_monthly_statement.label = tr("portfolio_statement_button", self.language)
        self.back_to_portfolio.label = tr("portfolio_back_button", self.language)

    @discord.ui.button(
        label="ที่มา P&L",
        emoji="🧾",
        style=discord.ButtonStyle.primary,
        custom_id="portfolio-pnl-attribution",
        row=0,
    )
    async def show_pnl_attribution(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        await interaction.response.edit_message(
            content=None,
            embed=portfolio_attribution_embed(
                snapshot,
                self.username,
                self.language,
                user_personalization(self.user_id, self.username),
            ),
            view=self,
        )

    @discord.ui.button(
        label="ตรวจความเสี่ยง",
        emoji="🛡️",
        style=discord.ButtonStyle.danger,
        custom_id="portfolio-risk-check",
        row=0,
    )
    async def check_portfolio_risk(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.defer()
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        analysis = analyze_portfolio_risk(snapshot)
        await interaction.edit_original_response(
            content=None,
            embed=portfolio_risk_embed(
                analysis,
                self.username,
                state["market_date"],
                self.language,
                user_personalization(self.user_id, self.username),
            ),
            view=self,
        )

    @discord.ui.button(
        label="สมุดบันทึก",
        emoji="📝",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-review-journal",
        row=0,
    )
    async def show_journal(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        language = get_user_preferences(
            self.user_id,
            self.username,
            store_path,
        )["language"]
        journal_embed = trade_journal_embed(
            state["trade_journal"],
            snapshot,
            self.username,
            None,
            "all",
            language,
        )
        eligible_count = sum(
            entry["status"] in {"partial", "closed"}
            for entry in normalize_trade_journal(state["trade_journal"])
        )
        if eligible_count:
            journal_embed.description = (
                (journal_embed.description or "")
                + (
                    "\n\nเลือกการเทรดจากเมนูด้านล่างเพื่อบันทึก **สิ่งที่ฉันเรียนรู้** แบบส่วนตัว"
                    if language == "thai"
                    else "\n\nChoose a sold trade below to privately record **What I learned**."
                )
            )
        await interaction.response.edit_message(
            content=None,
            embed=journal_embed,
            view=PortfolioJournalView(
                self.user_id,
                self.username,
                state["trade_journal"],
                language,
            ),
        )

    @discord.ui.button(
        label="รายงานรายเดือน",
        emoji="📄",
        style=discord.ButtonStyle.success,
        custom_id="portfolio-monthly-statement",
        row=0,
    )
    async def show_monthly_statement(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.defer()
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        statement = portfolio_monthly_statement(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
            state["activity_log"],
            state["analysis_started"],
        )
        await interaction.edit_original_response(
            content=None,
            embed=monthly_portfolio_statement_embed(
                statement,
                self.username,
                self.language,
                user_personalization(self.user_id, self.username),
            ),
            view=self,
        )

    @discord.ui.button(
        label="กลับ Portfolio Center",
        emoji="↩️",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-review-back",
        row=0,
    )
    async def back_to_portfolio(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await show_portfolio_home(
            interaction,
            self.user_id,
            self.username,
        )


class PortfolioPostTradeView(OwnedView):
    """Two clear next actions after a completed trade."""

    def __init__(
        self,
        user_id: int,
        username: str,
        journal_ids: list[int] | None = None,
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="portfolio",
        )
        self.username = username
        self.journal_ids = [int(value) for value in journal_ids or []]
        self.language = language
        if self.journal_ids:
            self.time_menu.label = (
                "สิ่งที่ฉันเรียนรู้"
                if self.language == "thai"
                else "What I learned"
            )
            self.time_menu.emoji = "🧠"
            self.time_menu.style = discord.ButtonStyle.primary

    @discord.ui.button(
        label="ข้ามเวลา",
        emoji="⏩",
        style=discord.ButtonStyle.success,
        custom_id="portfolio-post-time",
    )
    async def time_menu(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if self.journal_ids and len(self.journal_ids) == 1:
            await interaction.response.send_modal(
                TradeReflectionModal(
                    self.user_id,
                    self.username,
                    self.journal_ids[0],
                    self.language,
                )
            )
            return
        state = get_portfolio_state(
            self.user_id,
            self.username,
            store_path,
        )
        snapshot = portfolio_snapshot(
            state["holdings"],
            state["cash"],
            state["market_date"],
            state,
        )
        if self.journal_ids:
            journal_embed = trade_journal_embed(
                state["trade_journal"],
                snapshot,
                self.username,
                language=self.language,
            )
            journal_embed.description = (
                (journal_embed.description or "")
                + (
                    "\n\nเลือกการเทรดที่เพิ่งขายเพื่อเขียนสิ่งที่เรียนรู้"
                    if self.language == "thai"
                    else "\n\nChoose the trade you just sold to write what you learned."
                )
            )
            await interaction.response.edit_message(
                content=None,
                embed=journal_embed,
                view=PortfolioJournalView(
                    self.user_id,
                    self.username,
                    state["trade_journal"],
                    self.language,
                    self.journal_ids,
                ),
            )
            return
        await interaction.response.edit_message(
            content=None,
            embed=portfolio_section_embed(
                snapshot,
                self.username,
                state["trade_count"],
                state["realized_pnl"],
                section="time",
                language=self.language,
                policy=user_personalization(self.user_id, self.username),
            ),
            view=PortfolioTimeSkipView(self.user_id, self.username),
        )

    @discord.ui.button(
        label="Portfolio Center",
        emoji="💼",
        style=discord.ButtonStyle.secondary,
        custom_id="portfolio-post-home",
    )
    async def portfolio_home(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await show_portfolio_home(
            interaction,
            self.user_id,
            self.username,
        )


async def show_portfolio_home(
    interaction: Interaction,
    user_id: int,
    username: str,
):
    language = stored_user_language(user_id, username)
    state = get_portfolio_state(user_id, username, store_path)
    snapshot = portfolio_snapshot(
        state["holdings"],
        state["cash"],
        state["market_date"],
        state,
    )
    await interaction.response.edit_message(
        content=None,
        embed=portfolio_hub_embed(
            snapshot,
            username,
            state["trade_count"],
            state["realized_pnl"],
            language,
            user_personalization(user_id, username),
        ),
        view=PortfolioHubView(user_id, username),
    )


