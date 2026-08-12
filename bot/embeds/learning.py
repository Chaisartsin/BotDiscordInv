"""Learning, tutorial, assessment, mission, and dashboard embeds."""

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
    assessment_prompt_prefix,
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





def tutorial_embed(
    page_index: int,
    experience_level: str,
    language: str = "english",
    reading_mode: str = "simple",
) -> Embed:
    is_thai = language == "thai"
    policy = personalization_policy(experience_level, reading_mode)
    pages = TUTORIAL_PAGES if is_thai else TUTORIAL_PAGES_EN
    page = pages[page_index]
    em = Embed(
        title=f"🎓 {page['title']}",
        description=compact_text(page["description"], policy, 1800),
        color=discord.Color.blurple(),
    )
    em.add_field(
        name="มุมมองการเรียน" if is_thai else "Learning view",
        value=personalization_note(policy, language),
        inline=False,
    )
    if policy.guided_examples and page_index in {1, 2, 3, 4}:
        em.add_field(
            name="ตัวอย่างนำทาง" if is_thai else "Guided example",
            value=guided_example("lesson", language),
            inline=False,
        )
    em.set_footer(
        text=(
            f"บทแนะนำ {page_index + 1}/{len(pages)} • เงินทั้งหมดเป็นเงินจำลอง"
            if is_thai
            else f"Tutorial {page_index + 1}/{len(pages)} • All money is simulated"
        )
    )
    return em


def assessment_state_label(state: str, language: str) -> str:
    labels = {
        "available": {"english": "Available", "thai": "เลือกได้"},
        "introduced": {"english": "Introduced", "thai": "เริ่มเรียนแล้ว"},
        "practiced": {"english": "Practiced", "thai": "ฝึกแล้ว"},
        "demonstrated": {"english": "Demonstrated", "thai": "แสดงความเข้าใจแล้ว"},
        "needs_review": {"english": "Needs review", "thai": "ควรทบทวน"},
    }
    language = "thai" if language == "thai" else "english"
    return labels.get(state, labels["available"])[language]


def localized_assessment_questions(
    question_bank,
    language: str,
    count: int,
    experience_level: str = "beginner",
    *,
    prefer_depth: bool = False,
    ensure_kinds: tuple[str, ...] | None = None,
) -> list[dict]:
    """Choose questions and independently randomize their answer order."""
    rng = random.SystemRandom()
    policy = personalization_policy(experience_level, "standard")
    source = list(question_bank)
    depth_kinds = {"transfer", "numerical", "document"}
    selected: list[dict] = []
    remaining = list(source)
    rng.shuffle(remaining)

    def _kind(item: dict) -> str:
        return str(item.get("kind") or ("applied" if item.get("applied") else "concept"))

    for needed in ensure_kinds or ():
        match = next((item for item in remaining if _kind(item) == needed), None)
        if match is not None:
            selected.append(match)
            remaining.remove(match)

    if prefer_depth:
        remaining.sort(
            key=lambda item: (
                0 if _kind(item) in depth_kinds else 1 if item.get("applied") else 2,
                rng.random(),
            )
        )
    else:
        remaining.sort(
            key=lambda item: (
                0
                if (
                    (policy.experienced and not item.get("applied"))
                    or (policy.beginner and item.get("applied"))
                )
                else 1,
                rng.random(),
            )
        )

    target = min(max(3, int(count)), 5, len(source))
    for item in remaining:
        if len(selected) >= target:
            break
        selected.append(item)

    # Prefer at least one depth question when the bank has them.
    if not any(_kind(item) in depth_kinds for item in selected):
        depth_candidate = next(
            (item for item in source if _kind(item) in depth_kinds),
            None,
        )
        if depth_candidate is not None:
            if len(selected) >= target:
                selected[-1] = depth_candidate
            else:
                selected.append(depth_candidate)

    localized = []
    locale = "thai" if language == "thai" else "english"
    for raw_question in selected[:target]:
        content = raw_question[locale]
        choices = [
            {
                "text": option,
                "explanation": content["explanations"][index],
                "correct": index == int(content["correct"]),
            }
            for index, option in enumerate(content["options"])
        ]
        rng.shuffle(choices)
        kind = _kind(raw_question)
        localized.append(
            {
                "id": raw_question["id"],
                "kind": kind,
                "applied": bool(
                    raw_question.get("applied")
                    or kind in depth_kinds | {"applied", "process"}
                ),
                "question": assessment_prompt_prefix(policy, locale)
                + content["question"],
                "options": tuple(choice["text"] for choice in choices),
                "explanations": tuple(choice["explanation"] for choice in choices),
                "correct": next(
                    index for index, choice in enumerate(choices) if choice["correct"]
                ),
            }
        )
    rng.shuffle(localized)
    return localized


def lesson_embed(lesson_number: int, progress: dict | None = None) -> Embed:
    lesson = LESSONS[lesson_number - 1]
    progress = progress or {}
    language = progress.get("language", "english")
    is_thai = language == "thai"
    policy = personalization_policy(
        progress.get("experience_level"),
        progress.get("reading_mode"),
    )
    localized_terms = lesson_terms(lesson, language)
    terms = "\n".join(
        f"**{term}:** {definition}"
        for term, definition in localized_terms.items()
    )
    group_name = curriculum_group_text(lesson["group"], "title", language)
    state = progress.get("assessment_states", {}).get(str(lesson_number), "available")

    body = compact_text(lesson_text(lesson, "body", language), policy, 2600)
    if policy.define_terms and localized_terms:
        first_term, first_definition = next(iter(localized_terms.items()))
        body += f"\n\n**{first_term}:** {first_definition}"
    em = Embed(
        title=(
            f"📘 บทที่ {lesson_number}: {lesson_text(lesson, 'title', language)}"
            if is_thai
            else f"📘 Lesson {lesson_number}: {lesson_text(lesson, 'title', language)}"
        ),
        description=body,
        color=discord.Color.blue(),
    )
    if policy.familiar:
        em.add_field(
            name="หมวดบทเรียน" if is_thai else "Lesson group",
            value=(
                f"**{group_name}** • ใช้เพื่อจัดหมวดเท่านั้น ไม่ใช่ลำดับบังคับ"
                if is_thai
                else f"**{group_name}** • This is organization only, not a required sequence."
            ),
            inline=False,
        )
    em.add_field(
        name="🎯 เป้าหมาย" if is_thai else "🎯 Objective",
        value=lesson_text(lesson, "objective", language),
        inline=False,
    )
    learning_goal = progress.get("learning_goal", "")
    if lesson_number in goal_related_lessons(learning_goal):
        goal_label = learning_goal_label(learning_goal, language)
        em.add_field(
            name=(
                "🎯 เกี่ยวข้องกับจุดประสงค์ที่เลือก"
                if is_thai
                else "🎯 Related to your selected purpose"
            ),
            value=(
                f"**{goal_label}** • ป้ายนี้แสดงความเกี่ยวข้องเท่านั้น คุณยังเลือกเรียนบทใดก็ได้"
                if is_thai
                else f"**{goal_label}** • This marker only shows relevance; every lesson remains selectable."
            ),
            inline=False,
        )
    em.add_field(
        name=("ตัวอย่างนำทาง" if is_thai else "Guided example")
        if policy.guided_examples
        else ("💡 จุดนำไปใช้" if is_thai else "💡 Practice lens"),
        value=guided_example("lesson", language)
        if policy.guided_examples
        else lesson_text(lesson, "why_it_matters", language),
        inline=False,
    )
    if policy.define_terms:
        em.add_field(
            name="คำศัพท์สำคัญ" if is_thai else "Key terms",
            value=terms,
            inline=False,
        )
    if policy.experienced:
        em.add_field(
            name="โจทย์ประเมิน" if is_thai else "Evaluation challenge",
            value=(
                "เปรียบเทียบหลักฐานที่อาจขัดกัน อธิบายข้อแลกเปลี่ยน และระบุข้อมูลที่จะทำให้ข้อสรุปเปลี่ยน"
                if is_thai
                else "Compare potentially conflicting evidence, explain the trade-offs, and identify what information would change the conclusion."
            ),
            inline=False,
        )
    em.add_field(
        name="การฝึกและหลักฐาน" if is_thai else "Practice and evidence",
        value=(
            (
                f"สถานะส่วนตัว: **{assessment_state_label(state, language)}** • คำถามจะเน้นการเปรียบเทียบหลักฐานและข้อแลกเปลี่ยน"
                if is_thai
                else f"Private state: **{assessment_state_label(state, language)}** • questions emphasize evidence comparison and trade-offs"
            )
            if policy.experienced
            else
            f"สถานะส่วนตัว: **{assessment_state_label(state, language)}**\n"
            f"แต่ละครั้งใช้ **{policy.lesson_question_count} จาก {len(lesson.get('question_bank', ()))} คำถาม** รวมสถานการณ์ประยุกต์ ตัวเลข เอกสาร และการโอนใช้ คุณจะให้คะแนนความมั่นใจก่อนตอบและอธิบายสิ่งที่เปลี่ยนความคิดหลังจบ"
            if is_thai
            else f"Private state: **{assessment_state_label(state, language)}**\n"
            f"Each attempt uses **{policy.lesson_question_count} of {len(lesson.get('question_bank', ()))} questions**, including applied, numerical, document, and transfer items. You rate confidence before each answer and reflect on what changed your mind afterward."
        ),
        inline=False,
    )
    em.set_footer(
        text=(
            "ทุกบทเปิดให้เลือกเสมอ • ทบทวนได้ไม่จำกัดและไม่มีการหัก XP"
            if is_thai
            else "Every lesson is always selectable • Unlimited review never removes XP"
        )
    )
    em.description = (em.description or "") + "\n\n" + personalization_note(
        policy,
        language,
    )
    return em


def learning_path_embed(progress: dict, selected_group: str | None = None) -> Embed:
    language = progress.get("language", "english")
    is_thai = language == "thai"
    completed_lessons = {
        int(number)
        for number in progress.get("completed_lessons", [])
        if str(number).isdigit() and 1 <= int(number) <= len(LESSONS)
    }
    learning_goal = progress.get("learning_goal", "")
    related_lessons = set(goal_related_lessons(learning_goal))
    assessment_states = progress.get("assessment_states", {})
    last_lesson = int(progress.get("last_learning_lesson", 0) or 0)
    if selected_group not in CURRICULUM_GROUPS:
        if 1 <= last_lesson <= len(LESSONS):
            selected_group = LESSONS[last_lesson - 1]["group"]
        else:
            selected_group = next(iter(CURRICULUM_GROUPS))

    group_ids = list(CURRICULUM_GROUPS)
    group_lines = []
    for group_id in group_ids:
        lesson_numbers = lesson_numbers_for_group(group_id)
        finished = sum(number in completed_lessons for number in lesson_numbers)
        marker = status_word(
            "selected" if group_id == selected_group else "available",
            language,
        )
        group_lines.append(
            f"**{curriculum_group_text(group_id, 'title', language)}** — "
            f"{finished}/{len(lesson_numbers)} • {marker}"
        )

    selected_lines = []
    for number in lesson_numbers_for_group(selected_group):
        lesson = LESSONS[number - 1]
        evidence_state = assessment_states.get(str(number), "available")
        state = assessment_state_label(evidence_state, language)
        if number == last_lesson:
            state += " • " + ("จุดที่หยุดไว้" if is_thai else "Stopped here")
        if number in related_lessons:
            state += " • " + ("ตรงกับจุดประสงค์" if is_thai else "Purpose-related")
        selected_lines.append(
            f"**{number}. {lesson_text(lesson, 'title', language)}** — {state}"
        )

    selected_name = curriculum_group_text(selected_group, "title", language)
    em = Embed(
        title="🧭 หลักสูตรการลงทุนสำหรับผู้เริ่มต้น" if is_thai else "🧭 Beginner investing curriculum",
        description="\n".join(group_lines),
        color=discord.Color.gold(),
    )
    em.add_field(
        name=(f"บทในหมวด: {selected_name}" if is_thai else f"Lessons in: {selected_name}"),
        value="\n".join(selected_lines),
        inline=False,
    )
    if learning_goal:
        related_in_group = sorted(
            related_lessons.intersection(lesson_numbers_for_group(selected_group))
        )
        related_text = ", ".join(map(str, related_in_group)) or ("ไม่มีในหมวดนี้" if is_thai else "none in this group")
        em.add_field(
            name="🎯 จุดประสงค์ที่เลือก (ไม่บังคับ)" if is_thai else "🎯 Selected purpose (optional)",
            value=(
                f"**{learning_goal_label(learning_goal, language)}**\nบทที่เกี่ยวข้องในหมวดนี้: **{related_text}** • ทุกบทยังเลือกได้เสมอ"
                if is_thai
                else f"**{learning_goal_label(learning_goal, language)}**\nRelated lessons in this group: **{related_text}** • Every lesson remains selectable."
            ),
            inline=False,
        )
    else:
        em.add_field(
            name="🎯 จุดประสงค์ที่เลือก (ไม่บังคับ)" if is_thai else "🎯 Selected purpose (optional)",
            value=(
                "ยังไม่ได้เลือก • จุดประสงค์เพิ่มป้ายความเกี่ยวข้องเท่านั้นและเอาออกได้ทุกเมื่อ"
                if is_thai
                else "None selected • A purpose only adds relevance markers and can be removed at any time."
            ),
            inline=False,
        )
    em.add_field(
        name="ความคืบหน้า" if is_thai else "Progress",
        value=(
            f"เรียนจบ **{len(completed_lessons)}/{len(LESSONS)}** บท • Learning XP **{int(progress.get('learning_xp', 0))}**\n"
            f"เริ่มเรียน {int(progress.get('assessment_counts', {}).get('introduced', 0))} • ฝึกแล้ว {int(progress.get('assessment_counts', {}).get('practiced', 0))} • "
            f"แสดงความเข้าใจ {int(progress.get('assessment_counts', {}).get('demonstrated', 0))} • ควรทบทวน {int(progress.get('assessment_counts', {}).get('needs_review', 0))}"
            if is_thai
            else f"Completed **{len(completed_lessons)}/{len(LESSONS)}** lessons • Learning XP **{int(progress.get('learning_xp', 0))}**\n"
            f"Introduced {int(progress.get('assessment_counts', {}).get('introduced', 0))} • Practiced {int(progress.get('assessment_counts', {}).get('practiced', 0))} • "
            f"Demonstrated {int(progress.get('assessment_counts', {}).get('demonstrated', 0))} • Needs review {int(progress.get('assessment_counts', {}).get('needs_review', 0))}"
        ),
        inline=False,
    )
    em.add_field(
        name="ความเป็นส่วนตัวของความคืบหน้า" if is_thai else "Private progress",
        value=(
            "ความก้าวหน้านี้เป็นของบัญชีโกลบอลของคุณเท่านั้น สมาชิกอื่นมองไม่เห็น "
            "และติดตามคุณไปทุกเซิร์ฟเวอร์ เลือกอันดับสาธารณะได้ทีละเซิร์ฟเวอร์ใน `/settings`"
            if is_thai
            else "This progress belongs only to your global learner account. Other members cannot see it, "
            "and it follows you across servers. Public ranking stays opt-in per server in `/settings`."
        ),
        inline=False,
    )
    group_page = group_ids.index(selected_group) + 1 if selected_group in group_ids else 1
    em.set_footer(
        text=(
            f"{page_indicator(group_page, len(group_ids), language, label=('หลักสูตร' if is_thai else 'Curriculum'))} • "
            + (
                "เลือกบทอิสระ • Continue where I stopped • Topics to review • Help/Home จากเมนูช่วยเหลือ"
                if is_thai
                else "Free lesson choice • Continue where I stopped • Topics to review • Help/Home from the support menu"
            )
        )
    )
    return em


def mission_reward_text(update: dict, language: str = "thai") -> str:
    lines = []
    if update.get("activity_completed"):
        lines.append(f"🎯 {tr('mission_reward', language)}")
    if update.get("daily_bonus_awarded"):
        lines.append(f"🌟 {tr('mission_bonus', language)}")
    for badge in update.get("new_badges", []):
        lines.append(
            f"🏅 {tr('achievement_unlocked_notice', language, emoji=badge['emoji'], title=badge['title'])}"
        )
    return "\n".join(lines)


def daily_missions_embed(snapshot: dict) -> Embed:
    language = normalize_language(snapshot.get("language", "english"))
    mission_lines = []
    for mission in snapshot["missions"]:
        state = "✅" if mission["completed"] else "⬜"
        mission_lines.append(
            f"{state} {mission['emoji']} **{mission['title']}** — `{mission['command']}`"
        )

    if snapshot["all_completed"]:
        status = tr("missions_complete", language)
        color = discord.Color.green()
    else:
        remaining = snapshot["total"] - snapshot["completed"]
        status = tr("missions_remaining", language, remaining=remaining)
        color = discord.Color.gold()

    em = Embed(
        title=f"🎯 {tr('missions_title', language)}",
        description="\n\n".join(mission_lines),
        color=color,
    )
    em.add_field(
        name=tr("missions_progress_name", language),
        value=tr(
            "missions_progress_value",
            language,
            completed=snapshot["completed"],
            total=snapshot["total"],
            status=status,
        ),
        inline=False,
    )
    em.add_field(
        name=tr("missions_statistics_name", language),
        value=tr(
            "missions_statistics_value",
            language,
            days=snapshot["mission_days_completed"],
            xp=snapshot["learning_xp"],
        ),
        inline=False,
    )
    em.set_footer(
        text=tr("missions_footer", language, date=snapshot["date"])
    )
    return em


def achievements_embed(progress: dict, username: str) -> Embed:
    language = normalize_language(progress.get("language", "english"))
    lines = []
    for badge in progress["achievements"]:
        if badge["unlocked"]:
            state = "✅"
            detail = tr("achievements_unlocked", language)
        else:
            state = "🔒"
            detail = f"{badge['current']}/{badge['target']}"
        lines.append(
            f"{state} {badge['emoji']} **{badge['title']}** — {badge['description']} "
            f"({detail})"
        )

    em = Embed(
        title=f"🏅 {tr('achievements_title', language, name=username)}",
        description="\n\n".join(lines),
        color=discord.Color.gold(),
    )
    em.add_field(
        name=tr("achievements_progress_name", language),
        value=tr(
            "achievements_progress_value",
            language,
            unlocked=progress["unlocked"],
            total=progress["total"],
        ),
        inline=False,
    )
    em.set_footer(text=tr("achievements_footer", language))
    return em


def learning_dashboard_overview_embed(
    snapshot: dict,
    server_name: str,
    language: str = "english",
    experience_level: str = "familiar",
    reading_mode: str = "standard",
) -> Embed:
    """Render a privacy-scoped administrator view of learning activity."""
    language = normalize_language(language)
    is_thai = language == "thai"
    policy = personalization_policy(experience_level, reading_mode)
    students = int(snapshot["registered_students"])
    accuracy = snapshot.get("quiz_accuracy")
    accuracy_text = (
        f"{float(accuracy):.1f}%"
        if accuracy is not None
        else ("ยังไม่มีคำตอบ" if is_thai else "No answers yet")
    )
    em = Embed(
        title=tr("dashboard_title", language),
        description=(
            f"ภาพรวมการเรียนของสมาชิกใน **{server_name}** เท่านั้น\n"
            "แสดงพฤติกรรมการเรียนและการฝึก โดยไม่แสดงเงิน พอร์ต กำไร หรือขาดทุน"
            if is_thai
            else f"Learning activity for members of **{server_name}** only.\n"
            "This view shows learning and practice, never money, portfolios, profit, or loss."
        ),
        color=discord.Color.teal(),
    )
    em.add_field(
        name=tr("dashboard_learners", language),
        value=(
            f"ผู้เรียนที่มีข้อมูล **{students}** คน\n"
            f"จบบทแนะนำ **{snapshot['onboarded_students']}/{students}** คน\n"
            f"มีกิจกรรมภารกิจวันนี้ **{snapshot['active_today']}** คน\n"
            f"จบหลักสูตรพื้นฐาน **{snapshot['course_graduates']}** คน"
            if is_thai
            else f"Learners with data: **{students}**\n"
            f"Tutorial completed: **{snapshot['onboarded_students']}/{students}**\n"
            f"Active in today's missions: **{snapshot['active_today']}**\n"
            f"Core course completed: **{snapshot['course_graduates']}**"
        ),
        inline=False,
    )
    em.add_field(
        name=tr("dashboard_activity", language),
        value=(
            f"บทที่ผ่านรวม **{snapshot['lesson_completions']}**\n"
            f"แบบทดสอบ **{snapshot['quiz_attempts']}** ครั้ง • ถูก **{accuracy_text}**\n"
            f"สถานการณ์จำลอง 5 วัน **{snapshot['simulation_rounds']}**\n"
            f"คำถามมีแหล่งอ้างอิง **{snapshot['rag_questions']}**\n"
            f"วันที่ทำภารกิจครบ **{snapshot['mission_days_completed']}**"
            if is_thai
            else f"Lessons completed: **{snapshot['lesson_completions']}**\n"
            f"Quiz attempts: **{snapshot['quiz_attempts']}** • correct: **{accuracy_text}**\n"
            f"Five-day simulations: **{snapshot['simulation_rounds']}**\n"
            f"Sourced questions: **{snapshot['rag_questions']}**\n"
            f"Completed mission days: **{snapshot['mission_days_completed']}**"
        ),
        inline=False,
    )
    evidence = snapshot.get("assessment_counts", {})
    em.add_field(
        name="หลักฐานการเรียน" if is_thai else "Learning evidence",
        value=(
            f"เริ่มเรียน **{int(evidence.get('introduced', 0))}** • ฝึกแล้ว **{int(evidence.get('practiced', 0))}** • "
            f"แสดงความเข้าใจ **{int(evidence.get('demonstrated', 0))}** • ควรทบทวน **{int(evidence.get('needs_review', 0))}**"
            if is_thai
            else f"Introduced **{int(evidence.get('introduced', 0))}** • Practiced **{int(evidence.get('practiced', 0))}** • "
            f"Demonstrated **{int(evidence.get('demonstrated', 0))}** • Needs review **{int(evidence.get('needs_review', 0))}**"
        ),
        inline=False,
    )

    funnel_lines = [
        (
            f"{'บท' if is_thai else 'Lesson'} {item['lesson_number']}: "
            f"**{item['completed_students']}/{students}** — "
            f"{item['title'][:42]}"
        )
        for item in snapshot["lesson_funnel"]
    ]
    em.add_field(
        name=tr("dashboard_lesson_progress", language),
        value=(
            "\n".join(funnel_lines)
            if funnel_lines
            else ("ยังไม่มีข้อมูลบทเรียน" if is_thai else "No lesson data yet")
        )[:1024],
        inline=False,
    )

    review_topics = snapshot["review_topics"][:4]
    review_lines = [
        (
            f"• **{'บท' if is_thai else 'Lesson'} {item['lesson_number']}: {item['title'][:45]}** — "
            + (
                f"ผิด {item['mistakes']} ครั้ง จาก {item['students']} คน"
                if is_thai
                else f"{item['mistakes']} mistakes across {item['students']} learners"
            )
        )
        for item in review_topics
    ]
    em.add_field(
        name=tr("dashboard_review", language),
        value=(
            "\n".join(review_lines)
            if review_lines
            else ("ยังไม่มีคำตอบผิดที่ต้องทบทวน" if is_thai else "No shared review topic yet")
        )[:1024],
        inline=False,
    )

    support_queue = snapshot["support_queue"][:6]
    support_lines = [
        (
            f"• **{item['username'][:32]}** — "
            f"{'; '.join(item['support_reasons'])[:120]}"
        )
        for item in support_queue
    ]
    em.add_field(
        name=tr("dashboard_support", language),
        value=(
            "\n".join(support_lines)
            if support_lines
            else ("ยังไม่มีสัญญาณที่ต้องติดตาม" if is_thai else "No support signals to follow up")
        )[:1024],
        inline=False,
    )
    em.set_footer(
        text=(
            f"ข้อมูล ณ {snapshot['date']} (Asia/Bangkok) • "
            "Active today หมายถึงทำอย่างน้อยหนึ่งภารกิจวันนี้ • "
            "ใช้ /dashboard student:สมาชิก เพื่อดูรายละเอียด"
            if is_thai
            else f"Data as of {snapshot['date']} (Asia/Bangkok) • Active today means completing at least one mission today • Use /dashboard student:member for details"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    em.description = compact_text(em.description, policy, 900) + "\n" + personalization_note(policy, language)
    if policy.beginner:
        fields = list(em.fields)
        selected = [fields[index] for index in (0, 2, 5) if index < len(fields)]
        em.clear_fields()
        for field in selected:
            em.add_field(name=field.name, value=field.value, inline=field.inline)
        em.add_field(
            name="วิธีใช้" if is_thai else "How to use this",
            value=guided_example("dashboard", language),
            inline=False,
        )
    return em


def learning_student_dashboard_embed(
    metrics: dict,
    display_name: str,
    language: str = "english",
    experience_level: str = "familiar",
    reading_mode: str = "standard",
) -> Embed:
    language = normalize_language(language)
    is_thai = language == "thai"
    policy = personalization_policy(experience_level, reading_mode)
    accuracy = metrics.get("quiz_accuracy")
    accuracy_text = (
        f"{float(accuracy):.1f}%"
        if accuracy is not None
        else ("ยังไม่มีคำตอบ" if is_thai else "No answers yet")
    )
    onboarding = (
        ("จบแล้ว" if metrics["onboarding_complete"] else "ยังไม่จบ")
        if is_thai
        else ("Completed" if metrics["onboarding_complete"] else "Not completed")
    )
    experience = (
        EXPERIENCE_LABELS.get(metrics["experience_level"], metrics["experience_level"])
        if is_thai
        else {
            "beginner": "Beginner",
            "familiar": "Some experience",
            "experienced": "Experienced",
            "returning": "Returning learner",
        }.get(metrics["experience_level"], metrics["experience_level"])
    )
    em = Embed(
        title=tr("student_report_title", language, name=display_name[:80]),
        description=(
            "รายงานนี้แสดงเฉพาะการเรียนและการฝึก "
            "ไม่รวมยอดเงิน พอร์ต หรือผลกำไรขาดทุน"
            if is_thai
            else "This report contains only learning and practice activity. It excludes cash, portfolios, profit, and loss."
        ),
        color=discord.Color.blurple(),
    )
    em.add_field(
        name=tr("student_path", language),
        value=(
            f"บทแนะนำ: **{onboarding}**\n"
            f"ระดับ: **{experience}**\n"
            f"บทเรียน: **{metrics['lesson_progress']}/{metrics['lesson_count']}**\n"
            f"Learning XP: **{metrics['learning_xp']}**\n"
            f"เหรียญที่บันทึก: **{metrics['badge_count']}**"
            if is_thai
            else f"Tutorial: **{onboarding}**\n"
            f"Experience: **{experience}**\n"
            f"Lessons: **{metrics['lesson_progress']}/{metrics['lesson_count']}**\n"
            f"Learning XP: **{metrics['learning_xp']}**\n"
            f"Recorded badges: **{metrics['badge_count']}**"
        ),
        inline=False,
    )
    em.add_field(
        name=tr("student_understanding", language),
        value=(
            f"ทำแบบทดสอบ **{metrics['quiz_attempts']}** ครั้ง\n"
            f"ตอบถูกโดยประมาณ **{accuracy_text}**\n"
            f"ตอบผิด **{metrics['quiz_mistakes']}** ครั้ง\n"
            + (
                f"จุดที่พลาดล่าสุด: **บท {metrics['last_mistake_lesson']}**"
                if metrics["last_mistake_lesson"]
                else "ไม่มีจุดที่พลาดค้างอยู่"
            )
            if is_thai
            else f"Quiz attempts: **{metrics['quiz_attempts']}**\n"
            f"Approximate correct-answer rate: **{accuracy_text}**\n"
            f"Incorrect answers: **{metrics['quiz_mistakes']}**\n"
            + (
                f"Most recent mistake: **lesson {metrics['last_mistake_lesson']}**"
                if metrics["last_mistake_lesson"]
                else "No unresolved mistake is recorded"
            )
        ),
        inline=False,
    )
    evidence = metrics.get("assessment_counts", {})
    em.add_field(
        name="สถานะหลักฐาน" if is_thai else "Evidence states",
        value=(
            f"เริ่มเรียน **{int(evidence.get('introduced', 0))}** • ฝึกแล้ว **{int(evidence.get('practiced', 0))}**\n"
            f"แสดงความเข้าใจ **{int(evidence.get('demonstrated', 0))}** • ควรทบทวน **{int(evidence.get('needs_review', 0))}**"
            if is_thai
            else f"Introduced **{int(evidence.get('introduced', 0))}** • Practiced **{int(evidence.get('practiced', 0))}**\n"
            f"Demonstrated **{int(evidence.get('demonstrated', 0))}** • Needs review **{int(evidence.get('needs_review', 0))}**"
        ),
        inline=False,
    )
    em.add_field(
        name=tr("student_practice", language),
        value=(
            f"สถานการณ์จำลอง 5 วัน **{metrics['simulation_rounds']}**\n"
            f"คำถามที่พบแหล่งอ้างอิง **{metrics['rag_questions']}**\n"
            f"ทำภารกิจครบ **{metrics['mission_days_completed']} วัน**\n"
            f"ภารกิจวันนี้ **{metrics['missions_today']}/3**"
            if is_thai
            else f"Five-day simulations: **{metrics['simulation_rounds']}**\n"
            f"Questions with sources found: **{metrics['rag_questions']}**\n"
            f"Mission days completed: **{metrics['mission_days_completed']}**\n"
            f"Missions today: **{metrics['missions_today']}/3**"
        ),
        inline=False,
    )
    if metrics["support_reasons"]:
        em.add_field(
            name=tr("student_support", language),
            value="\n".join(
                f"• {reason}" for reason in metrics["support_reasons"]
            )[:1024],
            inline=False,
        )
    em.add_field(
        name=tr("student_next", language),
        value=metrics["next_action"][:1024],
        inline=False,
    )
    em.set_footer(
        text=(
            "รายงานสำหรับผู้ดูแล • ใช้ข้อมูลเพื่อช่วยสอน ไม่ใช่ลงโทษหรือจัดอันดับผู้เรียน"
            if is_thai
            else "Administrator report • use this information to support teaching, never to punish or rank learners"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    em.description = compact_text(em.description, policy, 700) + "\n" + personalization_note(policy, language)
    if policy.beginner:
        fields = list(em.fields)
        selected_indices = (0, 2, len(fields) - 1)
        selected = [fields[index] for index in selected_indices if 0 <= index < len(fields)]
        em.clear_fields()
        for field in selected:
            em.add_field(name=field.name, value=field.value, inline=field.inline)
        em.add_field(
            name="วิธีใช้" if is_thai else "How to use this",
            value=guided_example("dashboard", language),
            inline=False,
        )
    return em


