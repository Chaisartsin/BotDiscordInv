"""Administrator Discord views and modals."""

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





class RoleMemberSelect(discord.ui.UserSelect):
    def __init__(self, role_kind: str, action: str, row: int, language: str):
        self.language = normalize_language(language)
        labels = (
            {
                ("admin", "add"): "เพิ่ม Bot Admin",
                ("admin", "remove"): "ลบ Bot Admin",
                ("student", "add"): "เพิ่มผู้เรียน",
                ("student", "remove"): "ลบผู้เรียน",
            }
            if self.language == "thai"
            else {
                ("admin", "add"): "Add Bot Admin",
                ("admin", "remove"): "Remove Bot Admin",
                ("student", "add"): "Add learner role",
                ("student", "remove"): "Remove learner role",
            }
        )
        self.role_kind = role_kind
        self.action = action
        super().__init__(
            placeholder=labels[(role_kind, action)],
            min_values=1,
            max_values=1,
            custom_id=f"role-{role_kind}-{action}",
            row=row,
        )

    async def callback(self, interaction: Interaction):
        guild = interaction.guild
        if guild is None:
            await interaction.response.send_message(
                tr("server_only", self.language),
                ephemeral=True,
            )
            return
        try:
            if self.role_kind == "admin":
                await interaction.response.send_message(
                    (
                        "เพิ่มหรือลบผู้ดูแลจริงได้เฉพาะในไฟล์ BOT_ADMINS.txt"
                        if self.language == "thai"
                        else "Real administrators can be added or removed only in BOT_ADMINS.txt."
                    ),
                    ephemeral=True,
                )
                return
            admin_role, student_role = await ensure_management_roles(guild)
            role = admin_role if self.role_kind == "admin" else student_role
            selected = self.values[0]
            member = guild.get_member(selected.id)
            if member is None or member.bot:
                await interaction.response.send_message(
                    (
                        "โปรดเลือกบัญชีผู้ใช้ที่เป็นสมาชิกของเซิร์ฟเวอร์นี้"
                        if self.language == "thai"
                        else "Select a non-bot member of this server."
                    ),
                    ephemeral=True,
                )
                return
            if self.action == "add":
                await member.add_roles(
                    role,
                    reason=f"Assigned by {interaction.user}",
                )
            else:
                await member.remove_roles(
                    role,
                    reason=f"Removed by {interaction.user}",
                )
            record_admin_audit(
                interaction,
                member.id,
                member.display_name,
                f"role_{self.role_kind}_{self.action}",
                {"role": role.name},
            )
            await interaction.response.edit_message(
                embed=role_management_embed(guild, self.language),
                view=self.view,
            )
        except PermissionError as exc:
            await interaction.response.send_message(
                (
                    str(exc)
                    if self.language == "thai"
                    else "The bot needs Manage Roles permission before it can create or assign roles."
                ),
                ephemeral=True,
            )
        except (Forbidden, HTTPException):
            await interaction.response.send_message(
                (
                    "จัดการบทบาทไม่สำเร็จ โปรดตรวจสิทธิ์ Manage Roles และให้บทบาทของบอตอยู่สูงกว่าบทบาทที่จัดการ"
                    if self.language == "thai"
                    else "The role change failed. Check Manage Roles permission and place the bot role above the managed roles, then try again."
                ),
                ephemeral=True,
            )


class RoleManagementView(FileAdminOwnedView):
    def __init__(self, user_id: int, language: str = "english"):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="dashboard",
        )
        self.language = language
        self.add_item(RoleMemberSelect("student", "add", 0, language))
        self.add_item(RoleMemberSelect("student", "remove", 1, language))
        self.create_roles.label = (
            "สร้างบทบาทและซิงก์ Admin"
            if language == "thai"
            else "Create roles and sync admins"
        )

    @discord.ui.button(
        label="สร้างบทบาทและซิงก์ Admin",
        emoji="🛠️",
        style=discord.ButtonStyle.primary,
        custom_id="role-ensure",
        row=2,
    )
    async def create_roles(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        try:
            admin_role, _ = await ensure_management_roles(interaction.guild)
            sync_result = await sync_bot_admin_display_role(
                interaction.guild,
                admin_role,
            )
            record_admin_audit(
                interaction,
                None,
                None,
                "ensure_management_roles",
                {
                    "admin_role": BOT_ADMIN_ROLE_NAME,
                    "student_role": STUDENT_ROLE_NAME,
                    **sync_result,
                },
            )
            await interaction.response.edit_message(
                embed=role_management_embed(interaction.guild, self.language),
                view=self,
            )
        except PermissionError as exc:
            await interaction.response.send_message(
                (
                    str(exc)
                    if self.language == "thai"
                    else "The bot needs Manage Roles permission before it can create or assign roles."
                ),
                ephemeral=True,
            )
        except (Forbidden, HTTPException):
            await interaction.response.send_message(
                (
                    "สร้างบทบาทไม่สำเร็จ โปรดตรวจสิทธิ์ Manage Roles และลำดับบทบาทของบอต"
                    if self.language == "thai"
                    else "Role creation failed. Check Manage Roles permission and the bot's role position, then try again."
                ),
                ephemeral=True,
            )


class StudentMemberSelect(discord.ui.UserSelect):
    def __init__(self, language: str = "english"):
        self.language = normalize_language(language)
        super().__init__(
            placeholder=(
                "เลือกผู้เรียนที่ต้องการจัดการ"
                if self.language == "thai"
                else "Select a learner to manage"
            ),
            min_values=1,
            max_values=1,
            custom_id="admin-student-select",
            row=0,
        )

    async def callback(self, interaction: Interaction):
        guild = interaction.guild
        selected = self.values[0]
        member = guild.get_member(selected.id) if guild else None
        if member is None or member.bot:
            await interaction.response.send_message(
                (
                    "โปรดเลือกบัญชีผู้ใช้ที่เป็นสมาชิกของเซิร์ฟเวอร์นี้"
                    if self.language == "thai"
                    else "Select a non-bot member of this server."
                ),
                ephemeral=True,
            )
            return
        if managed_student(guild, member.id) is None:
            await interaction.response.send_message(
                (
                    f"สมาชิกนี้ยังไม่มีบทบาท **{STUDENT_ROLE_NAME}**"
                    if self.language == "thai"
                    else f"This member does not have the **{STUDENT_ROLE_NAME}** role."
                ),
                ephemeral=True,
            )
            return
        await interaction.response.edit_message(
            embed=student_admin_embed(member, self.language),
            view=StudentDataControlView(
                interaction.user.id,
                member.id,
                member.name,
                self.language,
            ),
        )


class StudentSelectionView(AdminOwnedView):
    def __init__(self, user_id: int, language: str = "english"):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="dashboard",
        )
        self.add_item(StudentMemberSelect(language))


class MoneyAdjustmentModal(ErrorHandledModal):
    def __init__(
        self,
        student_id: int,
        student_name: str,
        direction: int,
        language: str = "english",
    ):
        self.language = normalize_language(language)
        is_thai = self.language == "thai"
        title = (
            ("เพิ่มเงินจำลอง" if direction > 0 else "หักเงินจำลอง")
            if is_thai
            else ("Add simulated cash" if direction > 0 else "Deduct simulated cash")
        )
        super().__init__(title=title)
        self.student_id = student_id
        self.student_name = student_name
        self.direction = 1 if direction > 0 else -1
        self.amount_input = discord.ui.TextInput(
            label="จำนวนเงิน" if is_thai else "Amount",
            placeholder="เช่น 1000" if is_thai else "For example: 1000",
            required=True,
            max_length=12,
        )
        self.reason_input = discord.ui.TextInput(
            label="เหตุผลสำหรับ audit log" if is_thai else "Reason for the audit log",
            placeholder=(
                "อธิบายสั้น ๆ ว่าทำไมจึงเปลี่ยนยอดเงิน"
                if is_thai
                else "Briefly explain why the balance is changing"
            ),
            required=True,
            max_length=200,
        )
        self.add_item(self.amount_input)
        self.add_item(self.reason_input)

    async def on_submit(self, interaction: Interaction):
        if not is_bot_admin(interaction.user):
            await interaction.response.send_message(
                tr("file_admin_required", self.language),
                ephemeral=True,
            )
            return
        if managed_student(interaction.guild, self.student_id) is None:
            await interaction.response.send_message(
                tr(
                    "student_no_longer_managed",
                    self.language,
                    role=STUDENT_ROLE_NAME,
                ),
                ephemeral=True,
            )
            return
        try:
            amount = int(str(self.amount_input.value).replace(",", "").strip())
        except ValueError:
            await interaction.response.send_message(
                (
                    "จำนวนเงินต้องเป็นเลขจำนวนเต็ม เช่น 1000"
                    if self.language == "thai"
                    else "Enter the amount as a whole number, for example 1000."
                ),
                ephemeral=True,
            )
            return
        if amount <= 0 or amount > 1_000_000_000:
            await interaction.response.send_message(
                (
                    "จำนวนเงินต้องอยู่ระหว่าง 1 ถึง 1,000,000,000"
                    if self.language == "thai"
                    else "The amount must be from 1 to 1,000,000,000."
                ),
                ephemeral=True,
            )
            return
        result = adjust_user_money(
            self.student_id,
            self.student_name,
            store_path,
            amount * self.direction,
        )
        record_admin_audit(
            interaction,
            self.student_id,
            self.student_name,
            "money_add" if self.direction > 0 else "money_deduct",
            {
                "before": result["before"],
                "after": result["after"],
                "applied_delta": result["applied_delta"],
                "reason": str(self.reason_input.value)[:200],
            },
        )
        clamp_note = (
            ("\nยอดถูกจำกัดให้อยู่ในช่วงที่ปลอดภัย" if self.language == "thai" else "\nThe balance was limited to the supported range.")
            if result["clamped"]
            else ""
        )
        await interaction.response.send_message(
            (
                f"อัปเดตเงินจำลองของ **{self.student_name}** แล้ว\n"
                f"${result['before']:,} → **${result['after']:,}**{clamp_note}"
                if self.language == "thai"
                else f"Updated simulated cash for **{self.student_name}**.\n"
                f"${result['before']:,} → **${result['after']:,}**{clamp_note}"
            ),
            ephemeral=True,
        )


class SetLearningStateModal(ErrorHandledModal):
    def __init__(
        self,
        student_id: int,
        student_name: str,
        language: str = "english",
    ):
        self.language = normalize_language(language)
        is_thai = self.language == "thai"
        super().__init__(
            title=(
                "กำหนดความคืบหน้าการเรียน"
                if is_thai
                else "Set learning progress"
            )
        )
        self.student_id = student_id
        self.student_name = student_name
        stats = get_user_stats(student_id, student_name, store_path)
        self.lesson_input = discord.ui.TextInput(
            label=(
                f"บทเรียนที่ผ่าน (0-{len(LESSONS)})"
                if is_thai
                else f"Lessons completed (0-{len(LESSONS)})"
            ),
            default=str(int(stats.get("lesson_progress", 0))),
            required=True,
            max_length=2,
        )
        self.xp_input = discord.ui.TextInput(
            label="Learning XP",
            default=str(int(stats.get("learning_xp", 0))),
            required=True,
            max_length=8,
        )
        self.onboarding_input = discord.ui.TextInput(
            label=(
                "จบบทแนะนำหรือยัง (yes/no)"
                if is_thai
                else "Tutorial completed (yes/no)"
            ),
            default=(
                "yes"
                if int(stats.get("onboarding_complete", 0))
                else "no"
            ),
            required=True,
            max_length=5,
        )
        self.reason_input = discord.ui.TextInput(
            label="เหตุผลสำหรับ audit log" if is_thai else "Reason for the audit log",
            required=True,
            max_length=200,
        )
        for item in (
            self.lesson_input,
            self.xp_input,
            self.onboarding_input,
            self.reason_input,
        ):
            self.add_item(item)

    async def on_submit(self, interaction: Interaction):
        if not is_bot_admin(interaction.user):
            await interaction.response.send_message(
                tr("file_admin_required", self.language),
                ephemeral=True,
            )
            return
        if managed_student(interaction.guild, self.student_id) is None:
            await interaction.response.send_message(
                tr(
                    "student_no_longer_managed",
                    self.language,
                    role=STUDENT_ROLE_NAME,
                ),
                ephemeral=True,
            )
            return
        try:
            lesson_progress = int(str(self.lesson_input.value).strip())
            learning_xp = int(str(self.xp_input.value).replace(",", "").strip())
        except ValueError:
            await interaction.response.send_message(
                (
                    "บทเรียนและ XP ต้องเป็นเลขจำนวนเต็ม"
                    if self.language == "thai"
                    else "Lessons and XP must be whole numbers."
                ),
                ephemeral=True,
            )
            return
        onboarding_value = str(self.onboarding_input.value).strip().lower()
        if onboarding_value not in {"yes", "no", "true", "false", "1", "0"}:
            await interaction.response.send_message(
                (
                    "สถานะบทแนะนำต้องเป็น yes หรือ no"
                    if self.language == "thai"
                    else "Tutorial status must be yes or no."
                ),
                ephemeral=True,
            )
            return
        onboarding_complete = onboarding_value in {"yes", "true", "1"}
        result = set_student_learning_state(
            self.student_id,
            self.student_name,
            store_path,
            lesson_progress=lesson_progress,
            learning_xp=learning_xp,
            onboarding_complete=onboarding_complete,
            lesson_goal=len(LESSONS),
        )
        record_admin_audit(
            interaction,
            self.student_id,
            self.student_name,
            "set_learning_state",
            {
                **result,
                "reason": str(self.reason_input.value)[:200],
            },
        )
        await interaction.response.send_message(
            (
                f"อัปเดตการเรียนของ **{self.student_name}** แล้ว\n"
                f"บทเรียน **{result['lesson_progress']}/{len(LESSONS)}** • "
                f"XP **{result['learning_xp']}** • "
                f"บทแนะนำ **{'จบแล้ว' if result['onboarding_complete'] else 'ยังไม่จบ'}**"
                if self.language == "thai"
                else f"Updated learning data for **{self.student_name}**.\n"
                f"Lessons **{result['lesson_progress']}/{len(LESSONS)}** • "
                f"XP **{result['learning_xp']}** • "
                f"Tutorial **{'completed' if result['onboarding_complete'] else 'not completed'}**"
            ),
            ephemeral=True,
        )


class StudentResetConfirmView(AdminOwnedView):
    def __init__(
        self,
        user_id: int,
        student_id: int,
        student_name: str,
        reset_kind: str,
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=120,
            language=language,
            recovery_command="dashboard",
        )
        self.language = language
        self.student_id = student_id
        self.student_name = student_name
        self.reset_kind = reset_kind
        self.confirm.label = tr("confirm_reset", language)
        self.cancel.label = tr("cancel", language)

    async def interaction_check(self, interaction: Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if managed_student(interaction.guild, self.student_id) is not None:
            return True
        await safe_followup(
            interaction,
            content=tr(
                "student_no_longer_managed",
                self.language,
                role=STUDENT_ROLE_NAME,
            ),
            ephemeral=True,
        )
        return False

    @discord.ui.button(
        label="ยืนยันรีเซ็ต",
        emoji="⚠️",
        style=discord.ButtonStyle.danger,
        custom_id="student-reset-confirm",
    )
    async def confirm(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        actions = {
            "learning": reset_student_learning,
            "portfolio": reset_student_portfolio,
            "simulation": reset_student_simulation,
            "all": reset_student_all,
        }
        action = actions.get(self.reset_kind)
        if action is None:
            await interaction.response.edit_message(
                content=tr("reset_unknown", self.language),
                view=None,
            )
            return
        action(self.student_id, self.student_name, store_path)
        record_admin_audit(
            interaction,
            self.student_id,
            self.student_name,
            f"reset_{self.reset_kind}",
        )
        await interaction.response.edit_message(
            content=(
                f"รีเซ็ตข้อมูล **{self.reset_kind}** ของ **{self.student_name}** แล้ว"
                if self.language == "thai"
                else f"Reset **{self.reset_kind}** data for **{self.student_name}**."
            ),
            view=None,
        )

    @discord.ui.button(
        label="ยกเลิก",
        style=discord.ButtonStyle.secondary,
        custom_id="student-reset-cancel",
    )
    async def cancel(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.edit_message(
            content=tr("reset_cancelled", self.language),
            view=None,
        )


class StudentDataControlView(AdminOwnedView):
    def __init__(
        self,
        user_id: int,
        student_id: int,
        student_name: str,
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="dashboard",
        )
        self.language = language
        self.student_id = student_id
        self.student_name = student_name
        labels = (
            {
                "add_money": "เพิ่มเงินจำลอง",
                "deduct_money": "หักเงินจำลอง",
                "set_learning": "กำหนดการเรียน",
                "reset_learning": "รีเซ็ตการเรียน",
                "reset_portfolio": "รีเซ็ตพอร์ต",
                "reset_simulation": "รีเซ็ตสถิติจำลอง",
                "reset_all": "รีเซ็ตทั้งหมด",
                "refresh": "รีเฟรชข้อมูล",
            }
            if language == "thai"
            else {
                "add_money": "Add simulated cash",
                "deduct_money": "Deduct simulated cash",
                "set_learning": "Set learning progress",
                "reset_learning": "Reset learning",
                "reset_portfolio": "Reset portfolio",
                "reset_simulation": "Reset simulation stats",
                "reset_all": "Reset all learner data",
                "refresh": "Refresh learner data",
            }
        )
        for control, label in labels.items():
            getattr(self, control).label = label

    async def interaction_check(self, interaction: Interaction) -> bool:
        if not await super().interaction_check(interaction):
            return False
        if managed_student(interaction.guild, self.student_id) is not None:
            return True
        await safe_followup(
            interaction,
            content=tr(
                "student_no_longer_managed",
                self.language,
                role=STUDENT_ROLE_NAME,
            ),
            ephemeral=True,
        )
        return False

    def _member(self, interaction: Interaction):
        return (
            interaction.guild.get_member(self.student_id)
            if interaction.guild
            else None
        )

    async def _ask_reset(self, interaction: Interaction, reset_kind: str):
        labels = (
            {
                "learning": "การเรียน ภารกิจ XP และเหรียญ",
                "portfolio": "พอร์ต การซื้อขาย และสมุดบันทึก (คงเงินสดไว้)",
                "simulation": "สถิติสถานการณ์ 5 วัน",
                "all": "ข้อมูลทั้งหมดและกลับไปเริ่มที่ $10,000",
            }
            if self.language == "thai"
            else {
                "learning": "learning, missions, XP, and badges",
                "portfolio": "portfolio, trades, and journal while keeping cash",
                "simulation": "five-day simulation statistics",
                "all": "all learner data and return the balance to $10,000",
            }
        )
        await safe_followup(
            interaction,
            content=(
                f"ยืนยันรีเซ็ต **{labels[reset_kind]}** ของ **{self.student_name}** หรือไม่? การดำเนินการนี้ย้อนกลับไม่ได้"
                if self.language == "thai"
                else f"Reset **{labels[reset_kind]}** for **{self.student_name}**? This action cannot be undone."
            ),
            view=StudentResetConfirmView(
                self.user_id,
                self.student_id,
                self.student_name,
                reset_kind,
                self.language,
            ),
            ephemeral=True,
        )

    @discord.ui.button(
        label="เพิ่มเงิน",
        emoji="➕",
        style=discord.ButtonStyle.success,
        custom_id="student-money-add",
        row=0,
    )
    async def add_money(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(
            MoneyAdjustmentModal(
                self.student_id,
                self.student_name,
                1,
                self.language,
            )
        )

    @discord.ui.button(
        label="หักเงิน",
        emoji="➖",
        style=discord.ButtonStyle.danger,
        custom_id="student-money-deduct",
        row=0,
    )
    async def deduct_money(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(
            MoneyAdjustmentModal(
                self.student_id,
                self.student_name,
                -1,
                self.language,
            )
        )

    @discord.ui.button(
        label="กำหนดการเรียน",
        emoji="🎓",
        style=discord.ButtonStyle.primary,
        custom_id="student-learning-set",
        row=0,
    )
    async def set_learning(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.send_modal(
            SetLearningStateModal(
                self.student_id,
                self.student_name,
                self.language,
            )
        )

    @discord.ui.button(
        label="รีเซ็ตการเรียน",
        style=discord.ButtonStyle.danger,
        custom_id="student-reset-learning",
        row=1,
    )
    async def reset_learning(self, interaction: Interaction, button: discord.ui.Button):
        await self._ask_reset(interaction, "learning")

    @discord.ui.button(
        label="รีเซ็ตพอร์ต",
        style=discord.ButtonStyle.danger,
        custom_id="student-reset-portfolio",
        row=1,
    )
    async def reset_portfolio(self, interaction: Interaction, button: discord.ui.Button):
        await self._ask_reset(interaction, "portfolio")

    @discord.ui.button(
        label="รีเซ็ตสถิติจำลอง",
        style=discord.ButtonStyle.danger,
        custom_id="student-reset-simulation",
        row=1,
    )
    async def reset_simulation(self, interaction: Interaction, button: discord.ui.Button):
        await self._ask_reset(interaction, "simulation")

    @discord.ui.button(
        label="รีเซ็ตทั้งหมด",
        emoji="🗑️",
        style=discord.ButtonStyle.danger,
        custom_id="student-reset-all",
        row=1,
    )
    async def reset_all(self, interaction: Interaction, button: discord.ui.Button):
        await self._ask_reset(interaction, "all")

    @discord.ui.button(
        label="รีเฟรชข้อมูล",
        emoji="🔄",
        style=discord.ButtonStyle.secondary,
        custom_id="student-data-refresh",
        row=2,
    )
    async def refresh(self, interaction: Interaction, button: discord.ui.Button):
        member = self._member(interaction)
        if member is None:
            await interaction.response.send_message(
                tr("member_left_server", self.language),
                ephemeral=True,
            )
            return
        await interaction.response.edit_message(
            embed=student_admin_embed(member, self.language),
            view=self,
        )


class RebuildKnowledgeConfirmView(AdminOwnedView):
    def __init__(self, user_id: int, language: str = "english"):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=120,
            language=language,
            recovery_command="dashboard",
        )
        self.language = language
        self.confirm.label = tr("confirm_rebuild", language)
        self.cancel.label = tr("cancel", language)

    @discord.ui.button(
        label="ยืนยันสร้างดัชนีใหม่",
        emoji="✅",
        style=discord.ButtonStyle.danger,
        custom_id="admin-rebuild-confirm",
    )
    async def confirm(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await rebuildkb(interaction)

    @discord.ui.button(
        label="ยกเลิก",
        emoji="✖️",
        style=discord.ButtonStyle.secondary,
        custom_id="admin-rebuild-cancel",
    )
    async def cancel(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.edit_message(
            content=tr("rebuild_cancelled", self.language),
            embed=None,
            view=None,
        )


class RAGQualityReportView(AdminOwnedView):
    def __init__(self, user_id: int, language: str):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="dashboard",
        )
        self.language = language
        if self.language == "thai":
            self.refresh.label = "รีเฟรชรายงาน"
            self.validate_links.label = "ตรวจลิงก์อ้างอิง"
            self.review_queue.label = "คิวตรวจคำตอบ"
            self.coverage_report.label = "รายงานครอบคลุม EN/TH"

    def _embed(self, interaction: Interaction) -> Embed:
        events = recent_rag_quality_events(
            10_000,
            guild_id=getattr(interaction.guild, "id", None),
        )
        return rag_quality_report_embed(
            summarize_rag_quality(events),
            get_knowledge_governance_status(),
            self.language,
        )

    @discord.ui.button(
        label="Refresh report",
        emoji="🔄",
        style=discord.ButtonStyle.secondary,
        custom_id="rag-quality-refresh",
        row=0,
    )
    async def refresh(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=self._embed(interaction), view=self)

    @discord.ui.button(
        label="Validate citation links",
        emoji="🔗",
        style=discord.ButtonStyle.primary,
        custom_id="rag-quality-validate-links",
        row=0,
    )
    async def validate_links(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if not await consume_user_rate_limit(
            interaction,
            "admin_rag_citation_validation",
            limit=2,
            window_seconds=3600,
        ):
            return
        await interaction.response.defer(ephemeral=True, thinking=True)
        result = await run_blocking(validate_citation_links)
        embed = self._embed(interaction)
        embed.add_field(
            name="ผลตรวจล่าสุด" if self.language == "thai" else "Latest validation",
            value=(
                f"ตรวจแล้ว **{result['total']}** • ใช้งานได้ **{result['valid']}** • "
                f"จำกัดการเข้าถึง **{result['restricted']}** • เสีย **{result['broken']}** • "
                f"ตรวจไม่ได้ชั่วคราว **{result['unavailable']}**"
                if self.language == "thai"
                else f"Checked **{result['total']}** • valid **{result['valid']}** • "
                f"restricted **{result['restricted']}** • broken **{result['broken']}** • "
                f"temporarily unavailable **{result['unavailable']}**"
            ),
            inline=False,
        )
        await interaction.edit_original_response(embed=embed, view=self)

    @discord.ui.button(
        label="Review queues",
        emoji="🗂️",
        style=discord.ButtonStyle.secondary,
        custom_id="rag-quality-review-queue",
        row=1,
    )
    async def review_queue(self, interaction: Interaction, button: discord.ui.Button):
        guild_id = getattr(interaction.guild, "id", None)
        incorrect = open_incorrect_answer_reviews(guild_id=guild_id, limit=8)
        submissions = open_unanswered_submissions(guild_id=guild_id, limit=8)
        is_thai = self.language == "thai"
        incorrect_lines = [
            (
                f"• `{row.get('answer_id', '')}` · {category_label(row.get('category'), self.language)} · "
                f"{str(row.get('timestamp', ''))[:10]} · {str(row.get('review_note') or '—')[:80]}"
            )
            for row in incorrect
        ] or [("ยังไม่มีรายการ" if is_thai else "No open incorrect-answer reviews")]
        submission_lines = [
            (
                f"• {category_label(row.get('category'), self.language)} · "
                f"{str(row.get('timestamp', ''))[:10]} · {str(row.get('sanitized_question', ''))[:90]}"
            )
            for row in submissions
        ] or [("ยังไม่มีรายการ" if is_thai else "No open unanswered submissions")]
        embed = Embed(
            title="🗂️ คิวตรวจ RAG" if is_thai else "🗂️ RAG review queues",
            description=(
                "คิวส่วนตัวสำหรับ File Admin เท่านั้น ไม่แสดงตัวตนผู้เรียนในหน้านี้"
                if is_thai
                else "Private File Admin queues. Learner identity is not shown on this screen."
            ),
            color=discord.Color.dark_gold(),
        )
        embed.add_field(
            name="คำตอบที่รายงานว่าไม่ถูกต้อง" if is_thai else "Incorrect-answer reports",
            value="\n".join(incorrect_lines)[:1024],
            inline=False,
        )
        embed.add_field(
            name="คำถามที่ส่งเมื่อตอบไม่ได้" if is_thai else "Unanswered submissions",
            value="\n".join(submission_lines)[:1024],
            inline=False,
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)

    @discord.ui.button(
        label="EN/TH coverage",
        emoji="🌐",
        style=discord.ButtonStyle.secondary,
        custom_id="rag-quality-coverage",
        row=1,
    )
    async def coverage_report(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        events = recent_rag_quality_events(
            10_000,
            guild_id=getattr(interaction.guild, "id", None),
        )
        summary = summarize_rag_quality(events)
        is_thai = self.language == "thai"
        lines = []
        for key in ("english", "thai"):
            row = summary.get("coverage_reports", {}).get(key, {})
            label = "English" if key == "english" else "ไทย"
            lines.append(
                (
                    f"**{label}:** ทดลอง {int(row.get('attempts', 0))} • "
                    f"ตอบได้ {float(row.get('answer_rate', 0.0)) * 100:.1f}% • "
                    f"คะแนนเฉลี่ย {float(row.get('average_top_score', 0.0)):.3f} • "
                    f"latency {float(row.get('average_latency_ms', 0.0)):.0f} ms • "
                    f"cost ${float(row.get('estimated_cost_usd', 0.0)):.4f}"
                    if is_thai
                    else f"**{label}:** {int(row.get('attempts', 0))} attempts • "
                    f"answer rate {float(row.get('answer_rate', 0.0)) * 100:.1f}% • "
                    f"avg score {float(row.get('average_top_score', 0.0)):.3f} • "
                    f"latency {float(row.get('average_latency_ms', 0.0)):.0f} ms • "
                    f"cost ${float(row.get('estimated_cost_usd', 0.0)):.4f}"
                )
            )
        for row in summary.get("categories", [])[:8]:
            if not row.get("attempts"):
                continue
            eng = row.get("languages", {}).get("english", {})
            thai_row = row.get("languages", {}).get("thai", {})
            lines.append(
                f"• **{category_label(row['category'], self.language)}** — "
                f"EN {int(eng.get('attempts', 0))}/{float(eng.get('answer_rate', 0.0)) * 100:.0f}% · "
                f"TH {int(thai_row.get('attempts', 0))}/{float(thai_row.get('answer_rate', 0.0)) * 100:.0f}%"
            )
        embed = Embed(
            title="🌐 รายงานครอบคลุม English/Thai" if is_thai else "🌐 English/Thai coverage report",
            description="\n".join(lines)[:4000],
            color=discord.Color.dark_teal(),
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


def administrator_health_snapshot(guild=None) -> dict:
    return collect_admin_health(
        startup_validation=STARTUP_VALIDATION,
        command_health=inspect_command_tree(
            bot.tree,
            validate_command_coverage,
        ),
        permission_health=PERMISSIONS.health(guild),
        latency_ms=float(getattr(bot, "latency", 0.0) or 0.0) * 1000,
        ai_initialized=AI is not None,
    )


class AdminHealthView(AdminOwnedView):
    def __init__(self, user_id: int, language: str = "english"):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="dashboard",
        )
        self.language = language
        self.refresh_health.label = tr("health_refresh", language)

    @discord.ui.button(
        label="Refresh health",
        style=discord.ButtonStyle.primary,
        custom_id="admin-health-refresh",
    )
    async def refresh_health(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.defer()
        snapshot = await run_blocking(
            administrator_health_snapshot,
            interaction.guild,
        )
        await interaction.edit_original_response(
            embed=admin_health_embed(snapshot, self.language),
            view=self,
        )


class AdminDashboardView(AdminOwnedView):
    def __init__(self, user_id: int, language: str = "english"):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="dashboard",
        )
        self.language = language
        self.add_item(
            ComplexCommandInfoButton(
                "dashboard",
                user_id,
                row=2,
                language=language,
            )
        )
        self.refresh.label = tr("dashboard_refresh", language)
        self.student_data.label = tr("dashboard_student_data", language)
        self.manage_roles.label = tr("dashboard_roles", language)
        self.student_help.label = tr("dashboard_student_help", language)
        self.audit_log.label = tr("dashboard_audit", language)
        self.rebuild.label = tr("dashboard_rebuild", language)
        self.beta_feedback.label = tr("dashboard_feedback", language)
        self.rag_quality.label = tr("dashboard_rag", language)
        self.health_status.label = tr("dashboard_health", language)
        self.learning_analytics.label = (
            "วิเคราะห์การเรียน" if language == "thai" else "Learning analytics"
        )

    @discord.ui.button(
        label="รีเฟรชภาพรวม",
        emoji="🔄",
        style=discord.ButtonStyle.primary,
        custom_id="admin-dashboard-refresh",
        row=0,
    )
    async def refresh(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await learning_dashboard.callback(interaction)

    @discord.ui.button(
        label="จัดการข้อมูลนักเรียน",
        emoji="🧰",
        style=discord.ButtonStyle.primary,
        custom_id="admin-dashboard-student-data",
        row=0,
    )
    async def student_data(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await safe_followup(
            interaction,
            content=tr("select_learner", self.language),
            view=StudentSelectionView(self.user_id, self.language),
            ephemeral=True,
        )

    @discord.ui.button(
        label="จัดการบทบาท",
        emoji="🛡️",
        style=discord.ButtonStyle.secondary,
        custom_id="admin-dashboard-roles",
        row=0,
    )
    async def manage_roles(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        if not is_bot_admin(interaction.user):
            await interaction.response.send_message(
                tr("file_admin_required", self.language),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            embed=role_management_embed(interaction.guild, self.language),
            view=RoleManagementView(self.user_id, self.language),
            ephemeral=True,
        )

    @discord.ui.button(
        label="วิธีดูรายบุคคล",
        emoji="🎓",
        style=discord.ButtonStyle.secondary,
        custom_id="admin-dashboard-student-help",
        row=1,
    )
    async def student_help(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_message(
            tr("student_report_help", self.language),
            ephemeral=True,
        )

    @discord.ui.button(
        label="Audit log",
        emoji="📜",
        style=discord.ButtonStyle.secondary,
        custom_id="admin-dashboard-audit",
        row=1,
    )
    async def audit_log(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_message(
            embed=admin_audit_embed(
                recent_admin_audit(10, interaction.guild.id),
                self.language,
            ),
            ephemeral=True,
        )

    @discord.ui.button(
        label="สร้างดัชนีความรู้ใหม่",
        emoji="🧠",
        style=discord.ButtonStyle.danger,
        custom_id="admin-dashboard-rebuild",
        row=1,
    )
    async def rebuild(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await safe_followup(
            interaction,
            content=tr("rebuild_prompt", self.language),
            view=RebuildKnowledgeConfirmView(self.user_id, self.language),
            ephemeral=True,
        )


    @discord.ui.button(
        label="Beta feedback",
        emoji="🧪",
        style=discord.ButtonStyle.secondary,
        custom_id="admin-dashboard-feedback",
        row=2,
    )
    async def beta_feedback(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        preferences = get_user_preferences(
            interaction.user.id,
            interaction.user.name,
            store_path,
        )
        entries = recent_beta_feedback(
            200,
            guild_id=getattr(interaction.guild, "id", None),
        )
        await interaction.response.send_message(
            embed=beta_feedback_report_embed(
                entries,
                preferences["language"],
            ),
            ephemeral=True,
        )

    @discord.ui.button(
        label="RAG quality",
        emoji="🧠",
        style=discord.ButtonStyle.secondary,
        custom_id="admin-dashboard-rag-quality",
        row=2,
    )
    async def rag_quality(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        preferences = get_user_preferences(
            interaction.user.id,
            interaction.user.name,
            store_path,
        )
        events = recent_rag_quality_events(
            10_000,
            guild_id=getattr(interaction.guild, "id", None),
        )
        await interaction.response.send_message(
            embed=rag_quality_report_embed(
                summarize_rag_quality(events),
                get_knowledge_governance_status(),
                preferences["language"],
            ),
            view=RAGQualityReportView(
                interaction.user.id,
                preferences["language"],
            ),
            ephemeral=True,
        )

    @discord.ui.button(
        label="System health",
        style=discord.ButtonStyle.secondary,
        custom_id="admin-dashboard-health",
        row=2,
    )
    async def health_status(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.defer(ephemeral=True, thinking=True)
        snapshot = await run_blocking(
            administrator_health_snapshot,
            interaction.guild,
        )
        health_view = AdminHealthView(self.user_id, self.language)
        message = await interaction.edit_original_response(
            embed=admin_health_embed(snapshot, self.language),
            view=health_view,
        )
        health_view.message = message

    @discord.ui.button(
        label="Learning analytics",
        emoji="📈",
        style=discord.ButtonStyle.secondary,
        custom_id="admin-dashboard-learning-analytics",
        row=3,
    )
    async def learning_analytics(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        from .Learning_Analytics import (
            analytics_event_counts,
            build_learning_analytics,
            format_learning_analytics,
        )

        rows = list(get_all_users(store_path).values())
        report = build_learning_analytics(
            rows,
            lesson_count=len(LESSONS),
            event_counts=analytics_event_counts(),
        )
        embed = Embed(
            title=(
                "📈 วิเคราะห์การเรียนแบบไม่ระบุตัวตน"
                if self.language == "thai"
                else "📈 Privacy-safe learning analytics"
            ),
            description=format_learning_analytics(report, self.language)[:4000],
            color=discord.Color.dark_green(),
        )
        embed.set_footer(
            text=(
                "ไม่แสดงชื่อผู้เรียนหรือข้อความสะท้อนความคิด"
                if self.language == "thai"
                else "No learner names or reflection text are included"
            )
        )
        await interaction.response.send_message(embed=embed, ephemeral=True)


