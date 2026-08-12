"""Tutorial, assessment, and curriculum learning views."""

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
    save_tutorial_progress,
    set_experience_level,
    set_ranking_visibility,
    set_user_preference,
)
from ..learning.recovery import (
    LearnerSupportSelect,
    private_progress_explanation,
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





class ExperienceLevelView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=300,
            language=language,
            recovery_command="start",
        )
        self.username = username
        self.language = language
        labels = tuple(
            tr(key, self.language)
            for key in (
                "experience_beginner",
                "experience_familiar",
                "experience_experienced",
            )
        )
        self.beginner.label, self.familiar.label, self.experienced.label = labels
        self.add_item(
            LearnerSupportSelect(
                user_id,
                username,
                command_name="start",
                language=language,
                row=1,
            )
        )

    async def _choose(self, interaction: Interaction, level: str):
        set_experience_level(
            self.user_id,
            self.username,
            store_path,
            level,
        )
        save_tutorial_progress(
            self.user_id,
            self.username,
            store_path,
            page_index=0,
            practice_complete=False,
            checkpoint_index=0,
            started=True,
        )
        view = TutorialView(
            self.user_id,
            self.username,
            level,
            self.language,
            get_user_preferences(
                self.user_id,
                self.username,
                store_path,
            ).get("reading_mode", "simple"),
        )
        await interaction.response.edit_message(
            embed=tutorial_embed(
                0,
                level,
                self.language,
                view.reading_mode,
            ),
            view=view,
        )

    @discord.ui.button(label="มือใหม่", style=discord.ButtonStyle.success)
    async def beginner(self, interaction: Interaction, button: discord.ui.Button):
        await self._choose(interaction, "beginner")

    @discord.ui.button(label="เคยลองมาบ้าง", style=discord.ButtonStyle.primary)
    async def familiar(self, interaction: Interaction, button: discord.ui.Button):
        await self._choose(interaction, "familiar")

    @discord.ui.button(label="มีประสบการณ์", style=discord.ButtonStyle.secondary)
    async def experienced(self, interaction: Interaction, button: discord.ui.Button):
        await self._choose(interaction, "experienced")


class TutorialPracticeButton(discord.ui.Button):
    """One guided tutorial decision; this never changes simulated money."""

    def __init__(self, action: str, label: str, style: discord.ButtonStyle):
        super().__init__(
            label=label,
            style=style,
            custom_id=f"tutorial-practice-{action}",
            row=1,
        )
        self.action = action

    async def callback(self, interaction: Interaction):
        view = self.view
        if isinstance(view, TutorialView):
            await view.handle_practice(interaction, self.action)


class TutorialCheckpointButton(discord.ui.Button):
    """Answer one retry-friendly checkpoint question."""

    def __init__(self, answer_index: int):
        super().__init__(
            label=("A", "B", "C")[answer_index],
            style=discord.ButtonStyle.primary,
            custom_id=f"tutorial-checkpoint-{answer_index}",
            row=1,
        )
        self.answer_index = answer_index

    async def callback(self, interaction: Interaction):
        view = self.view
        if isinstance(view, TutorialView):
            await view.handle_checkpoint_answer(interaction, self.answer_index)


class TutorialView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        experience_level: str,
        language: str = "english",
        reading_mode: str = "simple",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=600,
            language=language,
            recovery_command="start",
        )
        self.username = username
        self.experience_level = experience_level
        self.language = language
        self.reading_mode = reading_mode
        existing_progress = get_learning_progress(user_id, username, store_path)
        page_count = len(TUTORIAL_PAGES_EN if language == "english" else TUTORIAL_PAGES)
        saved_page = int(existing_progress.get("tutorial_page_index", 0) or 0)
        self.page_index = max(0, min(page_count - 1, saved_page))
        self.practice_complete = bool(
            existing_progress.get("tutorial_practice_complete")
            or existing_progress.get("onboarding_complete")
        )
        self.practice_feedback = ""
        self.checkpoint_index = max(
            0,
            int(existing_progress.get("tutorial_checkpoint_index", 0) or 0),
        )
        self.checkpoint_passed = bool(existing_progress.get("onboarding_complete"))
        if self.checkpoint_passed:
            self.practice_complete = True
        practice_labels = (
            ("ลงทุนตอนนี้", "พักเงินสด", "ขอข้อมูลเพิ่ม")
            if self.language == "thai"
            else ("Invest now", "Stay in cash", "Need more information")
        )
        self.practice_buttons = [
            TutorialPracticeButton(
                "invest_now",
                practice_labels[0],
                discord.ButtonStyle.danger,
            ),
            TutorialPracticeButton(
                "stay_in_cash",
                practice_labels[1],
                discord.ButtonStyle.secondary,
            ),
            TutorialPracticeButton(
                "need_more_information",
                practice_labels[2],
                discord.ButtonStyle.success,
            ),
        ]
        self.checkpoint_buttons = [
            TutorialCheckpointButton(index) for index in range(3)
        ]
        self.back_button.label = tr("tutorial_back", self.language)
        self.next_button.label = tr("tutorial_next", self.language)
        self.finish_button.label = tr("tutorial_finish", self.language)
        self.add_item(
            LearnerSupportSelect(
                user_id,
                username,
                command_name="start",
                language=language,
                row=2,
            )
        )
        self._sync_buttons()
        self._persist()

    def _persist(self) -> None:
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        if progress.get("onboarding_complete"):
            return
        save_tutorial_progress(
            self.user_id,
            self.username,
            store_path,
            page_index=self.page_index,
            practice_complete=self.practice_complete,
            checkpoint_index=self.checkpoint_index,
            started=True,
        )

    async def apply_simplified(self, interaction: Interaction):
        self.reading_mode = "simple"
        self._sync_buttons()
        await interaction.response.edit_message(
            embed=self._current_embed(),
            view=self,
        )

    def _sync_buttons(self):
        page_count = len(TUTORIAL_PAGES_EN if self.language == "english" else TUTORIAL_PAGES)
        self.back_button.disabled = self.page_index == 0
        self.next_button.disabled = self.page_index >= page_count - 1
        if self.page_index == 5 and not self.practice_complete:
            self.next_button.disabled = True
        if self.page_index == 7 and not self.checkpoint_passed:
            self.next_button.disabled = True
        self.finish_button.disabled = not (
            self.page_index == page_count - 1 and self.checkpoint_passed
        )

        contextual = self.practice_buttons + self.checkpoint_buttons
        for item in contextual:
            if item in self.children:
                self.remove_item(item)
        if self.page_index == 5:
            for item in self.practice_buttons:
                self.add_item(item)
        elif self.page_index == 7 and not self.checkpoint_passed:
            for item in self.checkpoint_buttons:
                self.add_item(item)

    def _current_embed(self) -> Embed:
        em = tutorial_embed(
            self.page_index,
            self.experience_level,
            self.language,
            self.reading_mode,
        )
        if self.page_index == 5 and self.practice_feedback:
            em.add_field(
                name="ผลการฝึก" if self.language == "thai" else "Practice feedback",
                value=self.practice_feedback,
                inline=False,
            )
        if self.page_index == 7:
            checkpoints = TUTORIAL_CHECKPOINTS[self.language]
            if self.checkpoint_passed:
                em.add_field(
                    name="ผ่านจุดตรวจแล้ว" if self.language == "thai" else "Checkpoint complete",
                    value=(
                        "คุณตอบครบทั้ง 3 ข้อแล้ว กด ถัดไป เพื่อเลือกกิจกรรมด้วยตัวเอง"
                        if self.language == "thai"
                        else "You completed all three questions. Select Next to choose your own activity."
                    ),
                    inline=False,
                )
            else:
                item = checkpoints[self.checkpoint_index]
                options = "\n".join(
                    f"**{label}.** {option}"
                    for label, option in zip(("A", "B", "C"), item["options"])
                )
                em.add_field(
                    name=(
                        f"คำถาม {self.checkpoint_index + 1}/3: {item['question']}"
                        if self.language == "thai"
                        else f"Question {self.checkpoint_index + 1}/3: {item['question']}"
                    ),
                    value=options,
                    inline=False,
                )
        return em

    async def _show_page(self, interaction: Interaction):
        self._persist()
        self._sync_buttons()
        await interaction.response.edit_message(
            embed=self._current_embed(),
            view=self,
        )

    async def handle_practice(self, interaction: Interaction, action: str):
        if self.page_index != 5:
            return
        if action == "invest_now":
            await interaction.response.send_message(
                content=(
                    "โพสต์นี้ไม่มีแหล่งที่มาและใช้คำรับประกัน ลองพักเงินสดหรือขอข้อมูลเพิ่มก่อน การตอบใหม่ไม่มีโทษ"
                    if self.language == "thai"
                    else "The post is unsourced and uses a guarantee. Try staying in cash or requesting more information first; retrying has no penalty."
                ),
                ephemeral=True,
            )
            return
        self.practice_complete = True
        self._persist()
        self.practice_feedback = (
            (
                "การพักเงินสดเป็นการตัดสินใจที่ถูกต้องได้เมื่อหลักฐานยังไม่พอ คุณหลีกเลี่ยงการลงมือเพราะแรงกดดัน และยังกลับมาประเมินใหม่ได้"
                if action == "stay_in_cash"
                else "การขอข้อมูลเพิ่มช่วยตรวจแหล่งข่าว พื้นฐานบริษัท ค่าธรรมเนียม และความเสี่ยงก่อนเปิดรับผลลัพธ์"
            )
            if self.language == "thai"
            else (
                "Staying in cash can be a sound decision when evidence is insufficient. You avoid acting under pressure and can reassess later."
                if action == "stay_in_cash"
                else "Requesting more information lets you check the source, company fundamentals, fees, and risks before taking exposure."
            )
        )
        await self._show_page(interaction)

    async def handle_checkpoint_answer(
        self,
        interaction: Interaction,
        answer_index: int,
    ):
        if self.page_index != 7 or self.checkpoint_passed:
            return
        checkpoints = TUTORIAL_CHECKPOINTS[self.language]
        item = checkpoints[self.checkpoint_index]
        if answer_index != int(item["correct"]):
            await interaction.response.send_message(
                content=(
                    f"ยังไม่ถูก แต่ไม่มีโทษ ลองใหม่ได้ทันที\n\nคำอธิบาย: {item['explanation']}"
                    if self.language == "thai"
                    else f"Not quite, but there is no penalty. Try again now.\n\nExplanation: {item['explanation']}"
                ),
                ephemeral=True,
            )
            return
        self.checkpoint_index += 1
        self._persist()
        if self.checkpoint_index >= len(checkpoints):
            self.checkpoint_passed = True
            # Persist immediately after demonstrated understanding so an
            # expired Discord view never forces the learner to repeat the
            # checkpoint. The final page remains available as orientation.
            complete_onboarding(self.user_id, self.username, store_path)
        await self._show_page(interaction)

    @discord.ui.button(label="ย้อนกลับ", style=discord.ButtonStyle.secondary)
    async def back_button(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        self.page_index = max(0, self.page_index - 1)
        await self._show_page(interaction)

    @discord.ui.button(label="ถัดไป", style=discord.ButtonStyle.primary)
    async def next_button(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if self.page_index == 5 and not self.practice_complete:
            return
        if self.page_index == 7 and not self.checkpoint_passed:
            return
        page_count = len(TUTORIAL_PAGES_EN if self.language == "english" else TUTORIAL_PAGES)
        self.page_index = min(page_count - 1, self.page_index + 1)
        await self._show_page(interaction)

    @discord.ui.button(
        label="จบบทแนะนำ",
        style=discord.ButtonStyle.success,
        disabled=True,
    )
    async def finish_button(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if not self.checkpoint_passed:
            await interaction.response.send_message(
                content=(
                    "กรุณาตอบจุดตรวจสั้น ๆ ให้ครบก่อน ไม่มีโทษสำหรับการลองใหม่"
                    if self.language == "thai"
                    else "Complete the short checkpoint first. Retrying has no penalty."
                ),
                ephemeral=True,
            )
            return
        complete_onboarding(self.user_id, self.username, store_path)
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        is_thai = self.language == "thai"
        em = Embed(
            title="✅ จบบทแนะนำแล้ว" if is_thai else "✅ Tutorial complete",
            description=(
                (
                    "คุณพร้อมเริ่มฝึกโดยไม่มีเงินจริงเกี่ยวข้อง\n\n"
                    "• เปิด `/learn` แล้วเลือกบทที่สนใจจากเมนู\n"
                    "• ใช้ `/simulate` เพื่อเปิดสถานการณ์จำลอง 5 วัน\n"
                    "• กำหนดจำนวนเงิน แล้วฝึกตัดสินใจจากข้อมูลและความเสี่ยง"
                )
                if is_thai
                else (
                    "You are ready to practice without real money.\n\n"
                    "• Open `/learn` and choose a lesson\n"
                    "• Use `/simulate` for a five-day scenario\n"
                    "• Set an amount and practice decisions based on evidence and risk"
                )
            ),
            color=discord.Color.green(),
        )
        em.add_field(
            name="ยอดเงินจำลองปัจจุบัน" if is_thai else "Current simulated cash",
            value=(
                f"**${get_user_money(self.user_id, self.username, store_path):,}** "
                + (
                    "(บัญชีใหม่เริ่มที่ $10,000)"
                    if is_thai
                    else "(new accounts start with $10,000)"
                )
            ),
            inline=False,
        )
        await interaction.response.edit_message(
            embed=em,
            view=LearningHomeView(
                self.user_id,
                self.username,
                progress,
            ),
        )


class AssessmentSession:
    def __init__(
        self,
        *,
        user_id: int,
        username: str,
        language: str,
        questions: list[dict],
        title: str,
        lesson_number: int | None = None,
        selected_group: str | None = None,
        capstone: bool = False,
    ):
        self.user_id = user_id
        self.username = username
        self.language = language
        self.questions = questions
        self.title = title
        self.lesson_number = lesson_number
        self.selected_group = selected_group
        self.capstone = capstone
        self.index = 0
        self.confidence = "unsure"
        self.answers: list[dict] = []

    @property
    def question(self) -> dict:
        return self.questions[self.index]


def assessment_confidence_embed(session: AssessmentSession) -> Embed:
    return Embed(
        title=tr(
            "assessment_confidence_title",
            session.language,
            current=session.index + 1,
            total=len(session.questions),
        ),
        description=tr(
            "assessment_confidence_prompt",
            session.language,
            title=session.title,
        ),
        color=discord.Color.blurple(),
    )


def assessment_question_embed(session: AssessmentSession) -> Embed:
    question = session.question
    confidence_labels = {
        key: tr(f"assessment_confidence_{key}", session.language)
        for key in ("unsure", "low", "medium", "high")
    }
    options = "\n\n".join(
        f"**{label}.** {option}"
        for label, option in zip(("A", "B", "C"), question["options"])
    )
    em = Embed(
        title=tr(
            "assessment_question_title",
            session.language,
            current=session.index + 1,
            total=len(session.questions),
        ),
        description=f"**{question['question']}**\n\n{options}",
        color=discord.Color.blue(),
    )
    em.set_footer(
        text=tr(
            "assessment_question_footer",
            session.language,
            confidence=confidence_labels[session.confidence],
        )
    )
    return em


def assessment_feedback_embed(
    session: AssessmentSession,
    answer_index: int,
) -> Embed:
    question = session.question
    is_correct = answer_index == int(question["correct"])
    em = Embed(
        title=tr(
            "assessment_correct" if is_correct else "assessment_incorrect",
            session.language,
        ),
        description=question["explanations"][answer_index],
        color=discord.Color.green() if is_correct else discord.Color.orange(),
    )
    em.add_field(
        name=tr("assessment_evidence_name", session.language),
        value=tr(
            "assessment_evidence_applied"
            if question["applied"]
            else "assessment_evidence_concept",
            session.language,
        ),
        inline=False,
    )
    return em


async def leave_assessment(
    interaction: Interaction,
    session: AssessmentSession,
) -> None:
    """Leave an unfinished practice without completion, XP, or a state penalty."""
    progress = get_learning_progress(
        session.user_id,
        session.username,
        store_path,
    )
    await interaction.response.edit_message(
        embed=learning_path_embed(progress, session.selected_group),
        view=LearningHomeView(
            session.user_id,
            session.username,
            progress,
            selected_group=session.selected_group,
        ),
    )


class AssessmentConfidenceView(OwnedView):
    def __init__(self, session: AssessmentSession):
        super().__init__(
            session.user_id,
            timeout=600,
            language=session.language,
            recovery_command="learn",
        )
        self.session = session
        labels = tuple(
            tr(f"assessment_confidence_{key}", session.language)
            for key in ("unsure", "low", "medium", "high")
        )
        for button, label in zip(self.children, labels):
            button.label = label
        self.cancel.label = tr("assessment_leave", session.language)

    async def choose(self, interaction: Interaction, confidence: str):
        self.session.confidence = confidence
        await interaction.response.edit_message(
            embed=assessment_question_embed(self.session),
            view=AssessmentQuestionView(self.session),
        )

    @discord.ui.button(label="Not sure", style=discord.ButtonStyle.secondary)
    async def unsure(self, interaction: Interaction, button: discord.ui.Button):
        await self.choose(interaction, "unsure")

    @discord.ui.button(label="Low", style=discord.ButtonStyle.secondary)
    async def low(self, interaction: Interaction, button: discord.ui.Button):
        await self.choose(interaction, "low")

    @discord.ui.button(label="Medium", style=discord.ButtonStyle.primary)
    async def medium(self, interaction: Interaction, button: discord.ui.Button):
        await self.choose(interaction, "medium")

    @discord.ui.button(label="High", style=discord.ButtonStyle.primary)
    async def high(self, interaction: Interaction, button: discord.ui.Button):
        await self.choose(interaction, "high")

    @discord.ui.button(label="Leave practice", style=discord.ButtonStyle.secondary, row=1)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await leave_assessment(interaction, self.session)


class AssessmentQuestionView(OwnedView):
    def __init__(self, session: AssessmentSession):
        super().__init__(
            session.user_id,
            timeout=600,
            language=session.language,
            recovery_command="learn",
        )
        self.session = session
        self.cancel.label = tr("assessment_leave", session.language)

    async def answer(self, interaction: Interaction, answer_index: int):
        question = self.session.question
        is_correct = answer_index == int(question["correct"])
        self.session.answers.append(
            {
                "question_id": question["id"],
                "correct": is_correct,
                "applied": bool(question["applied"]),
                "kind": str(question.get("kind") or ("applied" if question.get("applied") else "concept")),
                "confidence": self.session.confidence,
            }
        )
        if self.session.lesson_number is not None:
            record_quiz_attempt(
                self.session.user_id,
                self.session.username,
                store_path,
                lesson_number=self.session.lesson_number,
                correct=is_correct,
            )
        await interaction.response.edit_message(
            embed=assessment_feedback_embed(self.session, answer_index),
            view=AssessmentFeedbackView(self.session),
        )

    @discord.ui.button(label="A", style=discord.ButtonStyle.secondary)
    async def answer_a(self, interaction: Interaction, button: discord.ui.Button):
        await self.answer(interaction, 0)

    @discord.ui.button(label="B", style=discord.ButtonStyle.secondary)
    async def answer_b(self, interaction: Interaction, button: discord.ui.Button):
        await self.answer(interaction, 1)

    @discord.ui.button(label="C", style=discord.ButtonStyle.secondary)
    async def answer_c(self, interaction: Interaction, button: discord.ui.Button):
        await self.answer(interaction, 2)

    @discord.ui.button(label="Leave practice", style=discord.ButtonStyle.secondary, row=1)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await leave_assessment(interaction, self.session)


class AssessmentFeedbackView(OwnedView):
    def __init__(self, session: AssessmentSession):
        super().__init__(
            session.user_id,
            timeout=600,
            language=session.language,
            recovery_command="learn",
        )
        self.session = session
        is_last = session.index >= len(session.questions) - 1
        self.continue_button.label = tr(
            "assessment_finish" if is_last else "assessment_next",
            session.language,
        )
        self.cancel.label = tr("assessment_leave", session.language)

    @discord.ui.button(label="Next question", style=discord.ButtonStyle.success)
    async def continue_button(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if self.session.index < len(self.session.questions) - 1:
            self.session.index += 1
            self.session.confidence = "unsure"
            await interaction.response.edit_message(
                embed=assessment_confidence_embed(self.session),
                view=AssessmentConfidenceView(self.session),
            )
            return
        await interaction.response.send_modal(
            AssessmentReflectionModal(self.session)
        )

    @discord.ui.button(label="Leave practice", style=discord.ButtonStyle.secondary, row=1)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await leave_assessment(interaction, self.session)


class AssessmentReflectionModal(ErrorHandledModal):
    def __init__(self, session: AssessmentSession):
        self.session = session
        super().__init__(title=tr("assessment_reflection_title", session.language))
        self.reflection = discord.ui.TextInput(
            label=tr("assessment_reflection_label", session.language),
            placeholder=tr("assessment_reflection_placeholder", session.language),
            required=True,
            min_length=15,
            max_length=500,
            style=discord.TextStyle.paragraph,
        )
        self.add_item(self.reflection)

    async def on_submit(self, interaction: Interaction):
        reflection = str(self.reflection.value or "").strip()
        if self.session.capstone:
            result = record_capstone_assessment(
                self.session.user_id,
                self.session.username,
                store_path,
                self.session.answers,
                reflection,
            )
            mission_text = ""
        else:
            result = record_lesson_assessment(
                self.session.user_id,
                self.session.username,
                store_path,
                int(self.session.lesson_number),
                self.session.answers,
                reflection,
            )
            mission_update = record_learning_activity(
                self.session.user_id,
                self.session.username,
                store_path,
                "lesson",
                lesson_goal=len(LESSONS),
            )
            mission_text = mission_reward_text(mission_update, self.session.language)
        progress = get_learning_progress(
            self.session.user_id,
            self.session.username,
            store_path,
        )
        is_thai = self.session.language == "thai"
        status = assessment_state_label(result["state"], self.session.language)
        xp_part_labels = {
            "completed_practice": "จบการฝึก" if is_thai else "Completed practice",
            "application": "คำถามประยุกต์" if is_thai else "Application evidence",
            "reflection": "การสะท้อน" if is_thai else "Reflection",
            "demonstrated": "แสดงความเข้าใจ" if is_thai else "Demonstrated understanding",
            "delayed_review": "ทบทวนตามกำหนด" if is_thai else "Delayed review",
        }
        xp_lines = [
            f"{xp_part_labels.get(label, label)}: +{xp} XP"
            for label, xp in result.get("xp_parts", [])
        ]
        if result.get("capstone_bonus"):
            xp_lines.append(
                ("การสาธิตท้ายหลักสูตร" if is_thai else "Capstone demonstration")
                + f": +{result['capstone_bonus']} XP"
            )
        if mission_text:
            xp_lines.append(mission_text)
        em = Embed(
            title=("บันทึกการฝึกแล้ว" if is_thai else "Practice recorded"),
            description=(
                f"**{self.session.title}**\n\nตอบถูก **{result['correct']}/{result['total']}** • สถานะ **{status}**\n"
                + (
                    "การจบสถานการณ์และหลักฐานความเข้าใจถูกเก็บแยกกัน คุณทบทวนได้ไม่จำกัดโดยไม่มีการหัก XP"
                    if self.session.capstone
                    else "การจบบทและหลักฐานความเข้าใจถูกเก็บแยกกัน คุณทบทวนได้ไม่จำกัดโดยไม่มีการหัก XP"
                )
                if is_thai
                else f"**{self.session.title}**\n\nCorrect **{result['correct']}/{result['total']}** • state **{status}**\n"
                + (
                    "Capstone completion and evidence of understanding are stored separately. Review is unlimited and never removes XP."
                    if self.session.capstone
                    else "Lesson completion and evidence of understanding are stored separately. Review is unlimited and never removes XP."
                )
            ),
            color=discord.Color.green() if not result["needs_review"] else discord.Color.orange(),
        )
        em.add_field(
            name="Learning XP",
            value="\n".join(xp_lines) or ("ทบทวนครั้งนี้ไม่มี XP เพิ่ม แต่ไม่มีโทษ" if is_thai else "This review added no XP and applied no penalty."),
            inline=False,
        )
        confidence_labels = {
            "unsure": "ยังไม่แน่ใจ" if is_thai else "Not sure",
            "low": "ต่ำ" if is_thai else "Low",
            "medium": "ปานกลาง" if is_thai else "Medium",
            "high": "สูง" if is_thai else "High",
        }
        confidence_lines = []
        for key, values in result.get("confidence_summary", {}).items():
            if values.get("answers"):
                confidence_lines.append(
                    f"**{confidence_labels[key]}:** {values.get('correct', 0)}/{values['answers']}"
                )
        em.add_field(
            name="ความมั่นใจกับคำตอบ" if is_thai else "Confidence and answers",
            value=" • ".join(confidence_lines) or "—",
            inline=False,
        )
        em.add_field(
            name="ทบทวนครั้งถัดไป" if is_thai else "Next delayed review",
            value=(
                f"**{result['next_review_on']}** • หากถึงวันดังกล่าว บทจะปรากฏในรายการส่วนตัว ‘หัวข้อที่ควรทบทวน’"
                if is_thai
                else f"**{result['next_review_on']}** • When due, this appears in your private Topics to review list."
            ),
            inline=False,
        )
        await interaction.response.edit_message(
            embed=em,
            view=LearningHomeView(
                self.session.user_id,
                self.session.username,
                progress,
                selected_group=self.session.selected_group,
            ),
        )


class LessonQuizView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        lesson_number: int,
    ):
        super().__init__(
            user_id,
            timeout=600,
            language=stored_user_language(user_id, username),
            recovery_command="learn",
        )
        self.username = username
        self.lesson_number = lesson_number
        progress = get_learning_progress(user_id, username, store_path)
        self.policy = personalization_policy(
            progress.get("experience_level"),
            progress.get("reading_mode"),
        )
        state = progress.get("assessment_states", {}).get(str(lesson_number), "introduced")
        self.prefer_depth = state in {"needs_review", "practiced", "demonstrated"}
        self.require_depth = bool(LESSONS[lesson_number - 1].get("tier") == "core")
        self.start_practice.label = tr(
            "button_delayed_review"
            if state == "needs_review"
            else "button_review_practice"
            if state in {"practiced", "demonstrated"}
            else "button_start_practice",
            self.language,
        )
        self.show_terms.label = tr("button_view_terms", self.language)
        self.back_to_curriculum.label = tr("button_back_curriculum", self.language)
        self.add_item(
            LearnerSupportSelect(
                user_id,
                username,
                command_name="learn",
                language=self.language,
                row=1,
            )
        )

    @discord.ui.button(label="Start practice", style=discord.ButtonStyle.success)
    async def start_practice(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        lesson = LESSONS[self.lesson_number - 1]
        session = AssessmentSession(
            user_id=self.user_id,
            username=self.username,
            language=self.language,
            questions=localized_assessment_questions(
                lesson["question_bank"],
                self.language,
                self.policy.lesson_question_count,
                self.policy.experience_level,
                prefer_depth=self.prefer_depth,
                ensure_kinds=("transfer",) if self.require_depth else None,
            ),
            title=lesson_text(lesson, "title", self.language),
            lesson_number=self.lesson_number,
            selected_group=lesson["group"],
        )
        await interaction.response.edit_message(
            embed=assessment_confidence_embed(session),
            view=AssessmentConfidenceView(session),
        )

    @discord.ui.button(label="View key terms", style=discord.ButtonStyle.primary)
    async def show_terms(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        lesson = LESSONS[self.lesson_number - 1]
        terms = "\n".join(
            f"• **{term}:** {definition}"
            for term, definition in lesson_terms(lesson, self.language).items()
        )
        if self.policy.show_optional_advanced:
            terms += (
                "\n\n**มุมมองขั้นสูงแบบเลือกอ่าน:** เปรียบเทียบแนวคิดนี้กับทางเลือกอื่น แล้วระบุข้อแลกเปลี่ยนและหลักฐานที่ยังขาด"
                if self.language == "thai"
                else "\n\n**Optional advanced lens:** Compare this concept with an alternative, then identify the trade-off and the evidence still missing."
            )
        elif self.policy.experienced:
            terms += (
                "\n\n**คำถามประเมิน:** หลักฐานใดอาจหักล้างข้อสรุปนี้ และเกณฑ์เปรียบเทียบใดเหมาะที่สุด?"
                if self.language == "thai"
                else "\n\n**Evaluation question:** What evidence could falsify this conclusion, and which comparison standard is most appropriate?"
            )
        await interaction.response.send_message(content=terms, ephemeral=True)

    @discord.ui.button(label="Back to curriculum", style=discord.ButtonStyle.secondary)
    async def back_to_curriculum(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        progress = get_learning_progress(self.user_id, self.username, store_path)
        selected_group = LESSONS[self.lesson_number - 1]["group"]
        await interaction.response.edit_message(
            embed=learning_path_embed(progress, selected_group),
            view=LearningHomeView(
                self.user_id,
                self.username,
                progress,
                selected_group=selected_group,
            ),
        )


def capstone_intro_embed(progress: dict) -> Embed:
    language = progress.get("language", "english")
    is_thai = language == "thai"
    record = normalize_assessment_record(progress.get("capstone_assessment", {}))
    state = learning_state(record, bangkok_date_key()) if record["sessions"] else "available"
    return Embed(
        title="สถานการณ์สรุปท้ายหลักสูตร" if is_thai else "Curriculum capstone scenario",
        description=(
            "คำถามสรุป 5 ข้อจากคลังสถานการณ์ รวมการโอนใช้ การคิดเชิงตัวเลข และกระบวนการตัดสินใจ คุณให้คะแนนความมั่นใจก่อนทุกข้อและสะท้อนสิ่งที่เปลี่ยนความคิดตอนจบ\n\n"
            f"สถานะส่วนตัว: **{assessment_state_label(state, language)}** • เปิดทำได้ทุกเมื่อและทบทวนได้ไม่จำกัด"
            if is_thai
            else "Five questions drawn from a deeper bank spanning transfer, numerical reasoning, and decision process. You rate confidence before every answer and reflect on what changed your mind at the end.\n\n"
            f"Private state: **{assessment_state_label(state, language)}** • available at any time with unlimited review"
        ),
        color=discord.Color.dark_gold(),
    )


class CapstoneStartView(OwnedView):
    def __init__(self, user_id: int, username: str, progress: dict):
        language = progress.get("language", "english")
        super().__init__(user_id, timeout=600, language=language, recovery_command="learn")
        self.username = username
        self.start_capstone.label = tr("button_start_capstone", language)
        self.back_to_curriculum.label = tr("button_back_curriculum", language)

    @discord.ui.button(label="Start 5-question capstone", style=discord.ButtonStyle.success)
    async def start_capstone(self, interaction: Interaction, button: discord.ui.Button):
        progress = get_learning_progress(self.user_id, self.username, store_path)
        questions = localized_assessment_questions(
            CAPSTONE_QUESTIONS,
            self.language,
            5,
            progress.get("experience_level", "beginner"),
            prefer_depth=True,
            ensure_kinds=("transfer", "numerical"),
        )
        session = AssessmentSession(
            user_id=self.user_id,
            username=self.username,
            language=self.language,
            questions=questions,
            title="สถานการณ์สรุปท้ายหลักสูตร" if self.language == "thai" else "Curriculum capstone scenario",
            selected_group=None,
            capstone=True,
        )
        await interaction.response.edit_message(
            embed=assessment_confidence_embed(session),
            view=AssessmentConfidenceView(session),
        )

    @discord.ui.button(label="Back to curriculum", style=discord.ButtonStyle.secondary)
    async def back_to_curriculum(self, interaction: Interaction, button: discord.ui.Button):
        progress = get_learning_progress(self.user_id, self.username, store_path)
        await interaction.response.edit_message(
            embed=learning_path_embed(progress),
            view=LearningHomeView(self.user_id, self.username, progress),
        )


def topics_to_review_embed(progress: dict) -> Embed:
    language = progress.get("language", "english")
    is_thai = language == "thai"
    topics = list(progress.get("topics_to_review", []))
    capstone_record = normalize_assessment_record(
        progress.get("capstone_assessment", {})
    )
    capstone_state = (
        learning_state(capstone_record, bangkok_date_key())
        if capstone_record["sessions"]
        else "available"
    )
    em = Embed(
        title="หัวข้อที่ควรทบทวน (ส่วนตัว)" if is_thai else "Topics to review (private)",
        description=(
            "รายการนี้ใช้คำตอบและกำหนดทบทวนของคุณเท่านั้น ไม่ใช่การลงโทษหรือการจัดอันดับ"
            if is_thai
            else "This list uses only your answers and review dates. It is not a penalty or ranking."
        ),
        color=discord.Color.orange(),
    )
    if not topics and capstone_state != "needs_review":
        em.add_field(
            name="สถานะ" if is_thai else "Status",
            value=(
                "ยังไม่มีหัวข้อครบกำหนด คุณยังเปิดทบทวนบทใดก็ได้ทุกเมื่อ"
                if is_thai
                else "Nothing is currently due. You may still review any lesson at any time."
            ),
            inline=False,
        )
    for item in topics[:20]:
        number = int(item["lesson_number"])
        lesson = LESSONS[number - 1]
        score = (
            f"{item['best_correct']}/{item['best_total']}"
            if item.get("best_total")
            else "—"
        )
        em.add_field(
            name=f"{number}. {lesson_text(lesson, 'title', language)}"[:256],
            value=(
                f"ผลดีที่สุด {score} • กำหนด {item.get('next_review_on') or 'ตอนนี้'} • เปิด `/learn` แล้วเลือกบทนี้"
                if is_thai
                else f"Best result {score} • due {item.get('next_review_on') or 'now'} • open `/learn` and select this lesson"
            ),
            inline=False,
        )
    if capstone_state == "needs_review":
        score = (
            f"{capstone_record['best_correct']}/{capstone_record['best_total']}"
            if capstone_record["best_total"]
            else "—"
        )
        em.add_field(
            name="สถานการณ์สรุปท้ายหลักสูตร" if is_thai else "Curriculum capstone scenario",
            value=(
                f"ผลดีที่สุด {score} • กำหนด {capstone_record['next_review_on'] or 'ตอนนี้'} • เปิดจากปุ่มสถานการณ์สรุป"
                if is_thai
                else f"Best result {score} • due {capstone_record['next_review_on'] or 'now'} • open from the Capstone scenario button"
            ),
            inline=False,
        )
    em.set_footer(
        text="แสดงสูงสุด 20 หัวข้อ • รายการนี้เห็นเฉพาะคุณ" if is_thai else "Up to 20 topics shown • only you can see this list"
    )
    return em


class CurriculumGroupSelect(discord.ui.Select):
    def __init__(
        self,
        user_id: int,
        username: str,
        progress: dict,
        selected_group: str,
    ):
        self.user_id = user_id
        self.username = username
        self.progress = progress
        self.selected_group = selected_group
        language = progress.get("language", "english")
        is_thai = language == "thai"
        completed = {
            int(number)
            for number in progress.get("completed_lessons", [])
            if str(number).isdigit()
        }
        options = []
        for group_id in CURRICULUM_GROUPS:
            lesson_numbers = lesson_numbers_for_group(group_id)
            finished = sum(number in completed for number in lesson_numbers)
            options.append(
                discord.SelectOption(
                    label=curriculum_group_text(group_id, "title", language)[:100],
                    value=group_id,
                    description=(
                        f"เรียนจบ {finished}/{len(lesson_numbers)} • ทุกบทเลือกได้"
                        if is_thai
                        else f"Completed {finished}/{len(lesson_numbers)} • every lesson is selectable"
                    )[:100],
                    default=group_id == selected_group,
                )
            )
        super().__init__(
            placeholder=(
                "เลือกหมวดเพื่อจัดรายการบทเรียน"
                if is_thai
                else "Choose a group to organize the lesson list"
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="learning-curriculum-group-select",
            row=0,
        )

    async def callback(self, interaction: Interaction):
        selected_group = self.values[0]
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.edit_message(
            embed=learning_path_embed(progress, selected_group),
            view=LearningHomeView(
                self.user_id,
                self.username,
                progress,
                selected_group=selected_group,
            ),
        )


class LessonSelect(discord.ui.Select):
    def __init__(
        self,
        user_id: int,
        username: str,
        progress: dict,
        selected_group: str,
    ):
        self.user_id = user_id
        self.username = username
        self.progress = progress
        self.selected_group = selected_group
        language = progress.get("language", "english")
        is_thai = language == "thai"
        related_lessons = set(
            goal_related_lessons(progress.get("learning_goal", ""))
        )
        assessment_states = progress.get("assessment_states", {})
        options = [
            discord.SelectOption(
                label=(
                    f"บท {number}: {lesson_text(LESSONS[number - 1], 'title', language)}"
                    if is_thai
                    else f"Lesson {number}: {lesson_text(LESSONS[number - 1], 'title', language)}"
                )[:100],
                value=str(number),
                description=(
                    (
                        ("เกี่ยวข้องกับจุดประสงค์ • " if is_thai else "Purpose-related • ")
                        if number in related_lessons
                        else ""
                    )
                    + assessment_state_label(
                        assessment_states.get(str(number), "available"),
                        language,
                    )
                    + " • "
                    + lesson_text(LESSONS[number - 1], "objective", language)
                )[:100],
                emoji=(
                    "🔄" if assessment_states.get(str(number)) == "needs_review"
                    else "✅" if assessment_states.get(str(number)) == "demonstrated"
                    else "🧩" if assessment_states.get(str(number)) == "practiced"
                    else "📖" if assessment_states.get(str(number)) == "introduced"
                    else "🎯" if number in related_lessons
                    else "📘"
                ),
            )
            for number in lesson_numbers_for_group(selected_group)
        ]
        super().__init__(
            placeholder="เลือกบทเรียนใดก็ได้ในหมวดนี้" if is_thai else "Choose any lesson in this group",
            min_values=1,
            max_values=1,
            options=options,
            custom_id="learning-lesson-select",
            row=1,
        )

    async def callback(self, interaction: Interaction):
        lesson_number = int(self.values[0])
        record_lesson_open(
            self.user_id,
            self.username,
            store_path,
            lesson_number,
        )
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.edit_message(
            embed=lesson_embed(lesson_number, progress),
            view=LessonQuizView(
                self.user_id,
                self.username,
                lesson_number,
            ),
        )


class LearningGoalSelect(discord.ui.Select):
    def __init__(
        self,
        user_id: int,
        username: str,
        progress: dict,
        selected_group: str,
    ):
        self.user_id = user_id
        self.username = username
        self.selected_group = selected_group
        selected_goal = progress.get("learning_goal", "")
        language = progress.get("language", "english")
        is_thai = language == "thai"
        options = [
            discord.SelectOption(
                label=goal["thai" if is_thai else "english"][:100],
                value=goal_id,
                description=tr(
                    "goal_related_description",
                    language,
                    count=len(goal["lessons"]),
                )[:100],
                emoji="🎯",
                default=goal_id == selected_goal,
            )
            for goal_id, goal in LEARNING_GOALS.items()
        ]
        options.append(
            discord.SelectOption(
                label=tr("goal_remove", language)[:100],
                value="remove",
                description=tr("goal_remove_description", language)[:100],
                emoji="✖️",
                default=not bool(selected_goal),
            )
        )
        selected_label = learning_goal_label(selected_goal, language)
        super().__init__(
            placeholder=(
                tr(
                    "goal_selected_placeholder",
                    language,
                    goal=selected_label,
                )[:150]
                if selected_label
                else tr("goal_select_placeholder", language)
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="learning-goal-select",
            row=2,
        )

    async def callback(self, interaction: Interaction):
        selected = "" if self.values[0] == "remove" else self.values[0]
        set_learning_goal(
            self.user_id,
            self.username,
            store_path,
            selected,
        )
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.edit_message(
            embed=learning_path_embed(progress, self.selected_group),
            view=LearningHomeView(
                self.user_id,
                self.username,
                progress,
                selected_group=self.selected_group,
            ),
        )


class LearningHomeView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        progress: dict,
        selected_group: str | None = None,
    ):
        super().__init__(
            user_id,
            timeout=600,
            language=stored_user_language(user_id, username),
            recovery_command="learn",
        )
        self.username = username
        self.progress = progress
        last_lesson = int(progress.get("last_learning_lesson", 0) or 0)
        if selected_group not in CURRICULUM_GROUPS:
            selected_group = (
                LESSONS[last_lesson - 1]["group"]
                if 1 <= last_lesson <= len(LESSONS)
                else next(iter(CURRICULUM_GROUPS))
            )
        self.selected_group = selected_group
        self.add_item(
            CurriculumGroupSelect(
                user_id,
                username,
                progress,
                selected_group,
            )
        )
        self.add_item(
            LessonSelect(
                user_id,
                username,
                progress,
                selected_group,
            )
        )
        self.add_item(
            LearningGoalSelect(
                user_id,
                username,
                progress,
                selected_group,
            )
        )
        self.add_item(
            LearnerSupportSelect(
                user_id,
                username,
                command_name="learn",
                language=self.language,
                row=4,
            )
        )
        if not 1 <= last_lesson <= len(LESSONS):
            self.continue_lesson_button.disabled = True
        self.continue_lesson_button.label = tr("button_continue_lesson", self.language)
        self.show_path.label = tr("button_view_curriculum", self.language)
        self.daily_missions.label = tr("button_daily_missions", self.language)
        self.achievements.label = tr("button_achievements", self.language)
        self.capstone.label = tr("button_capstone", self.language)

    @discord.ui.button(
        label="Continue where I stopped",
        emoji="▶️",
        style=discord.ButtonStyle.success,
        custom_id="learning-continue-lesson",
        row=3,
    )
    async def continue_lesson_button(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        lesson_number = int(progress.get("last_learning_lesson", 0) or 0)
        if not 1 <= lesson_number <= len(LESSONS):
            await interaction.response.send_message(
                (
                    "ยังไม่มีบทที่ค้างไว้ เลือกบทใดก็ได้จากเมนูเพื่อเริ่ม"
                    if self.language == "thai"
                    else "There is no unfinished lesson yet. Choose any lesson from the menu to begin."
                ),
                ephemeral=True,
            )
            return
        await interaction.response.edit_message(
            embed=lesson_embed(lesson_number, progress),
            view=LessonQuizView(
                self.user_id,
                self.username,
                lesson_number,
            ),
        )

    @discord.ui.button(
        label="View curriculum",
        style=discord.ButtonStyle.secondary,
        row=3,
    )
    async def show_path(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.edit_message(
            embed=learning_path_embed(progress, self.selected_group),
            view=LearningHomeView(
                self.user_id,
                self.username,
                progress,
                selected_group=self.selected_group,
            ),
        )

    @discord.ui.button(
        label="Capstone scenario",
        style=discord.ButtonStyle.primary,
        custom_id="learning-capstone",
        row=3,
    )
    async def capstone(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.edit_message(
            embed=capstone_intro_embed(progress),
            view=CapstoneStartView(self.user_id, self.username, progress),
        )

    @discord.ui.button(
        label="ภารกิจวันนี้",
        emoji="🎯",
        style=discord.ButtonStyle.secondary,
        custom_id="learning-missions",
        row=3,
    )
    async def daily_missions(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        snapshot = get_daily_missions(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.edit_message(
            embed=daily_missions_embed(snapshot),
            view=self,
        )

    @discord.ui.button(
        label="เหรียญ",
        emoji="🏅",
        style=discord.ButtonStyle.secondary,
        custom_id="learning-achievements",
        row=3,
    )
    async def achievements(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        progress = get_achievement_progress(
            self.user_id,
            self.username,
            store_path,
            lesson_goal=len(LESSONS),
        )
        await interaction.response.edit_message(
            embed=achievements_embed(progress, self.username),
            view=self,
        )


