"""Help, command-center, and about embeds."""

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
from ..Command_Center import (
    CATEGORIES,
    CATEGORY_BY_ID,
    COMMAND_BY_NAME,
    commands_for_category,
    find_command,
)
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





COMPLEX_COMMAND_GUIDES = {
    "learn": {
        "emoji": "🎓",
        "english": {
            "title": "How /learn works",
            "description": (
                "Use this learning hub to study investing concepts before or alongside "
                "the simulations. You decide which topic to open, and every lesson stays available."
            ),
            "fields": (
                (
                    "Choose a lesson",
                    "Every lesson stays available. Use the lesson dropdown to choose freely, "
                    "or **Continue where I stopped** to reopen an unfinished lesson.",
                ),
                (
                    "Progress tools",
                    "An optional purpose marks related lessons without ranking or locking them. "
                    "You can change or remove it at any time. Missions, achievements, and the "
                    "glossary remain available from this hub.",
                ),
                (
                    "What changes",
                    "Passing a new quiz saves lesson progress and XP. Reviewing a completed lesson "
                    "does not award the same XP again. Lessons never spend real or simulated cash.",
                ),
            ),
        },
        "thai": {
            "title": "วิธีใช้ /learn",
            "description": "ศูนย์นี้ใช้เรียนแนวคิดการลงทุนก่อนหรือระหว่างฝึกจำลอง คุณเลือกบทใดก็ได้ด้วยตัวเองและทุกบทยังเปิดเสมอ",
            "fields": (
                (
                    "เลือกบทเรียน",
                    "ทุกบทเปิดให้เลือกเสมอ ใช้เมนูเพื่อเลือกได้อย่างอิสระ หรือกด **Continue where I stopped** เพื่อกลับไปยังบทที่ยังเรียนไม่จบ",
                ),
                (
                    "เครื่องมือติดตาม",
                    "จุดประสงค์เป็นตัวเลือกและแสดงเพียงบทที่เกี่ยวข้อง ไม่จัดอันดับหรือบังคับเส้นทาง เปลี่ยนหรือลบได้ทุกเมื่อ ส่วนภารกิจ เหรียญ และคำศัพท์ยังอยู่ในศูนย์นี้",
                ),
                (
                    "ข้อมูลอะไรจะเปลี่ยน",
                    "การผ่านแบบทดสอบใหม่จะบันทึกบทและ XP การทบทวนบทเดิมไม่ให้ XP ซ้ำ และบทเรียนไม่ใช้เงินจริงหรือเงินจำลอง",
                ),
            ),
        },
    },
    "portfolio": {
        "emoji": "💼",
        "english": {
            "title": "How /portfolio works",
            "description": (
                "This is your persistent simulated account. Its cash, fractional units, trade "
                "journal, and market date remain saved between commands."
            ),
            "fields": (
                (
                    "Market and fractional units",
                    "The market lists fictional assets. When you buy by dollar amount, the bot "
                    "calculates units as **amount ÷ current simulated price** and records the trade immediately.",
                ),
                (
                    "Profit and loss",
                    "**Unrealized P&L** is the changing value of units you still own. **Realized P&L** "
                    "is recorded when you sell. Selling returns the simulated proceeds to cash.",
                ),
                (
                    "Review and time skip",
                    "**Review** reconciles price movement, fees, slippage, dividends, realized sales, "
                    "and open positions. It also shows sector/type allocation, similar-behaviour warnings, "
                    "single-company stress tests, benchmark comparisons, an optional monthly statement, "
                    "and your decision journal. **Time skip** "
                    "moves the fictional date without buying or selling for you. It credits dividends "
                    "and cash interest, applies value-neutral stock splits, and compares the result with "
                    "a fictional broad-market benchmark. Longer skips also show inflation-adjusted return, "
                    "drawdown, volatility, and risk-adjusted return with plain-language explanations.",
                ),
                (
                    "Different from /simulate",
                    "Portfolio trades create saved holdings. A `/simulate` choice is a temporary five-day "
                    "exercise and does not create a portfolio holding.",
                ),
            ),
        },
        "thai": {
            "title": "วิธีใช้ /portfolio",
            "description": "นี่คือบัญชีจำลองแบบต่อเนื่อง เงินสด หน่วยย่อย สมุดบันทึก และวันที่ตลาดจะถูกบันทึกไว้",
            "fields": (
                (
                    "ตลาดและหน่วยย่อย",
                    "ตลาดมีสินทรัพย์สมมติ เมื่อซื้อด้วยจำนวนเงิน บอตคำนวณหน่วยเป็น **จำนวนเงิน ÷ ราคาจำลองปัจจุบัน** และบันทึกทันที",
                ),
                (
                    "กำไรและขาดทุน",
                    "**กำไร/ขาดทุนที่ยังไม่ขาย** คือมูลค่าที่เปลี่ยนของหน่วยที่ถืออยู่ ส่วน **กำไร/ขาดทุนที่รับรู้แล้ว** เกิดเมื่อขาย",
                ),
                (
                    "ทบทวนและข้ามเวลา",
                    "**ทบทวน** ใช้กระทบยอดที่มาของ P&L ดูการจัดสรรตามภาคส่วนและประเภท "
                    "เตือนสินทรัพย์ที่มีพฤติกรรมคล้ายกัน ทดสอบบริษัทลดลง 10%, 25% หรือ 50% "
                    "เทียบดัชนี เปิดรายงานรายเดือนเมื่อเลือก และดูสมุดบันทึก ส่วน **ข้ามเวลา** ไม่ซื้อหรือขายแทนคุณ "
                    "แต่จะเพิ่มเงินปันผลและดอกเบี้ยเป็นเงินสด ดำเนินการแตกหุ้นโดยไม่เปลี่ยนมูลค่าพื้นฐาน "
                    "เทียบดัชนีตลาดกว้าง และอธิบายผลหลังเงินเฟ้อ Drawdown ความผันผวน และผลตอบแทนปรับความเสี่ยง",
                ),
                (
                    "ต่างจาก /simulate",
                    "การซื้อในพอร์ตสร้างสินทรัพย์ที่บันทึกต่อเนื่อง แต่ตัวเลือกใน `/simulate` เป็นแบบฝึกห้าวันและไม่สร้างสินทรัพย์ในพอร์ต",
                ),
            ),
        },
    },
    "simulate": {
        "emoji": "🧪",
        "english": {
            "title": "How /simulate works",
            "description": (
                "This command runs one fictional five-market-day exercise. Study the company, "
                "choose an action, and then compare your reasoning with the simulated outcome."
            ),
            "fields": (
                (
                    "Your three choices",
                    "**Buy** creates temporary long exposure, **Stay in Cash** takes no market position, "
                    "and **Need More Information** opens fictional evidence before deciding. None of these creates a saved portfolio holding.",
                ),
                (
                    "Amount and result",
                    "The amount is the temporary position size for this round. After five days, P&L "
                    "and simulated trading costs change your shared simulated cash balance.",
                ),
                (
                    "News and analysis",
                    "News is fictional reading practice. Entering an optional classroom seed makes the "
                    "company, core news, market condition, and outcome reproducible; leaving it blank "
                    "creates a new exercise. Deeper news explanation is free because seeking evidence is part of learning.",
                ),
                (
                    "Why outcomes can surprise you",
                    "Growth, recession, inflation, panic, and recovery affect the broad market. Sector "
                    "events and company-specific events can point in different directions, so related "
                    "companies can move together without producing identical results.",
                ),
            ),
        },
        "thai": {
            "title": "วิธีใช้ /simulate",
            "description": "คำสั่งนี้เป็นแบบฝึกตลาดจำลองห้าวัน อ่านข้อมูลบริษัท เลือกการกระทำ แล้วเปรียบเทียบเหตุผลกับผลลัพธ์",
            "fields": (
                (
                    "สามตัวเลือก",
                    "**Buy** คือสถานะ Long ชั่วคราว **พักเงินสด** คือไม่เปิดสถานะตลาด และ **ขอข้อมูลเพิ่ม** เปิดหลักฐานสมมติก่อนตัดสินใจ ตัวเลือกเหล่านี้ไม่สร้างสินทรัพย์ในพอร์ต",
                ),
                (
                    "จำนวนเงินและผลลัพธ์",
                    "จำนวนเงินคือขนาดสถานะชั่วคราว หลังห้าวัน กำไร/ขาดทุนและต้นทุนจำลองจะเปลี่ยนยอดเงินสดจำลองที่ใช้ร่วมกัน",
                ),
                (
                    "ข่าวและการวิเคราะห์",
                    "ข่าวเป็นเรื่องสมมติสำหรับฝึกอ่าน ใส่เมล็ดแบบฝึกชั้นเรียนเพื่อให้บริษัท ข่าวหลัก ภาวะตลาด "
                    "และผลลัพธ์ทำซ้ำได้ หรือเว้นว่างเพื่อสร้างแบบฝึกใหม่ "
                    "คำอธิบายข่าวเชิงลึกไม่มีค่าธรรมเนียม เพราะการหาหลักฐานเป็นส่วนหนึ่งของการเรียนรู้",
                ),
                (
                    "ทำไมผลอาจไม่ตรงข่าว",
                    "ภาวะเติบโต ถดถอย เงินเฟ้อ ตื่นตระหนก และฟื้นตัวกระทบตลาดรวม "
                    "ขณะที่เหตุการณ์ระดับกลุ่มและเฉพาะบริษัทอาจไปคนละทิศ บริษัทที่เกี่ยวข้องจึงคล้ายกันแต่ไม่เหมือนกันทั้งหมด",
                ),
            ),
        },
    },
    "research": {
        "emoji": "📚",
        "english": {
            "title": "How /research works",
            "description": "Use this center to ask educational questions and inspect the knowledge behind an answer.",
            "fields": (
                (
                    "Grounded questions",
                    "The tutor searches approved RAG datasets first and answers from retrieved sources. "
                    "If the evidence is insufficient, it should say so instead of inventing an answer.",
                ),
                (
                    "External AI processing",
                    "Your research question may be sent to an external AI provider for processing. "
                    "Approved local sources are still used for citations; anonymous quality logs omit question and answer text.",
                ),
                (
                    "Sources and limits",
                    "Supported answers show each source's entry version, review date, and citation status. "
                    "The result is general education, not personal advice or a profit promise.",
                ),
                (
                    "Other tools",
                    "**Glossary** explains terms and **Thai topics** opens SET/SEC examples. **AI practice "
                    "news** is fictional, has no external source, and is visually separated from sourced answers.",
                ),
            ),
        },
        "thai": {
            "title": "วิธีใช้ /research",
            "description": "ศูนย์นี้ใช้ถามความรู้เพื่อการศึกษาและตรวจแหล่งข้อมูลที่รองรับคำตอบ",
            "fields": (
                (
                    "คำถามที่อิงแหล่งข้อมูล",
                    "ครูลงทุนจะค้นชุดข้อมูล RAG ที่อนุมัติก่อนและตอบจากข้อมูลที่พบ หากหลักฐานไม่พอ ระบบควรบอกว่าไม่พอแทนการเดา",
                ),
                (
                    "การประมวลผลด้วย AI ภายนอก",
                    "คำถามวิจัยอาจถูกส่งไปยังผู้ให้บริการ AI ภายนอก ระบบยังอ้างอิงแหล่งในคลังที่อนุมัติ และบันทึกคุณภาพแบบไม่ระบุตัวตนไม่เก็บข้อความคำถาม/คำตอบ",
                ),
                (
                    "แหล่งอ้างอิงและข้อจำกัด",
                    "คำตอบที่รองรับจะแสดงเวอร์ชัน วันที่ทบทวน และสถานะลิงก์ของแหล่งอ้างอิง เนื้อหาเป็นความรู้ทั่วไป ไม่ใช่คำแนะนำเฉพาะบุคคลหรือการรับประกันกำไร",
                ),
                (
                    "เครื่องมืออื่น",
                    "**คำศัพท์** อธิบายคำสำคัญ และ **หัวข้อไทย** แสดงตัวอย่าง SET/ก.ล.ต. **ข่าวฝึกจาก AI** เป็นเรื่องสมมติ ไม่มีแหล่งข่าวภายนอก และแยกจากคำตอบที่มีแหล่งอ้างอิงอย่างชัดเจน",
                ),
            ),
        },
    },
    "dashboard": {
        "emoji": "🛠️",
        "english": {
            "title": "How /dashboard works",
            "description": "This private control center is only for user IDs authorized in BOT_ADMINS.txt.",
            "fields": (
                (
                    "Student controls",
                    "Select a student to inspect learning data, adjust simulated cash, set learning "
                    "state, or reset learning, portfolio, simulation, or all student data.",
                ),
                (
                    "Safety",
                    "Reset actions require confirmation. Money controls affect simulated balances only. "
                    "Administrative actions are written to the audit log.",
                ),
                (
                    "Roles and knowledge",
                    "Role tools manage Invest Student and the display-only admin role. Rebuilding the "
                    "knowledge index validates versioned, reviewed local datasets. **RAG quality** shows "
                    "weak and unanswered categories by language and can validate citation links.",
                ),
                (
                    "Closed beta feedback",
                    "The **Beta feedback** report shows private submissions from this server only. "
                    "Reports include the submitting account so File Admins can investigate confusing or broken flows.",
                ),
            ),
        },
        "thai": {
            "title": "วิธีใช้ /dashboard",
            "description": "ศูนย์ควบคุมส่วนตัวนี้ใช้ได้เฉพาะ Discord ID ที่ได้รับอนุญาตใน BOT_ADMINS.txt",
            "fields": (
                (
                    "ควบคุมนักเรียน",
                    "เลือกนักเรียนเพื่อตรวจข้อมูล เพิ่มหรือหักเงินจำลอง กำหนดสถานะการเรียน หรือรีเซ็ตการเรียน พอร์ต สถิติจำลอง หรือทั้งหมด",
                ),
                (
                    "ความปลอดภัย",
                    "การรีเซ็ตต้องยืนยัน การปรับเงินมีผลเฉพาะเงินจำลอง และการทำงานของผู้ดูแลจะถูกบันทึกใน audit log",
                ),
                (
                    "บทบาทและคลังความรู้",
                    "เครื่องมือบทบาทจัดการ Invest Student และบทบาทแสดงผู้ดูแล การสร้างดัชนีใหม่ตรวจเวอร์ชันและวันที่ทบทวน ส่วน **RAG quality** แสดงหมวดอ่อน คำถามที่ตอบไม่ได้ ผลแยกภาษา และตรวจลิงก์อ้างอิง",
                ),
                (
                    "ผลตอบรับ Closed Beta",
                    "รายงาน **Beta feedback** แสดงเฉพาะข้อความส่วนตัวจากเซิร์ฟเวอร์นี้ และมีบัญชีผู้ส่งเพื่อให้ File Admin ตรวจสอบจุดที่สับสนหรือทำงานผิดพลาดได้",
                ),
            ),
        },
    },
}


def complex_command_info_embed(
    command_name: str,
    language: str = "english",
) -> Embed:
    guide = COMPLEX_COMMAND_GUIDES.get(command_name)
    if guide is None:
        raise ValueError(f"Unknown complex command guide: {command_name}")
    language = "thai" if language == "thai" else "english"
    content = guide[language]
    em = Embed(
        title=f"{guide['emoji']} ℹ️ {content['title']}",
        description=content["description"],
        color=discord.Color.teal(),
    )
    for name, value in content["fields"]:
        em.add_field(name=name, value=value, inline=False)
    em.set_footer(
        text=(
            "หน้าข้อมูลนี้เป็นส่วนตัวและไม่เปลี่ยนข้อมูลของคุณ"
            if language == "thai"
            else "This information panel is private and does not change your data"
        )
    )
    return em


def prefers_private(preferences: dict) -> bool:
    return preferences.get("privacy_mode") == "private"


def interaction_prefers_private(interaction: Interaction) -> bool:
    """Use the saved setting; new users inherit the private default."""
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    return prefers_private(preferences)


def _category_copy(category, language: str) -> tuple[str, str]:
    if language == "thai":
        return category.title, category.description
    return CATEGORY_ENGLISH_COPY.get(
        category.id,
        (category.title, category.description),
    )


def _command_copy(command, language: str) -> tuple[str, str]:
    if language == "thai":
        return command.summary, command.details
    return COMMAND_ENGLISH_COPY.get(
        command.name,
        (command.summary, command.details),
    )


def command_center_overview_embed(
    include_admin: bool = True,
    language: str = "english",
) -> Embed:
    is_thai = language == "thai"
    visible_commands = [
        command
        for command in COMMAND_BY_NAME.values()
        if include_admin or not command.admin_only
    ]
    em = Embed(
        title=(
            "🧭 Command Center — ศูนย์รวมคำสั่ง"
            if is_thai
            else "🧭 Command Center"
        ),
        description=(
            (
                f"รวมคำสั่งที่คุณใช้ได้ **{len(visible_commands)} คำสั่ง** ของ {BOT_NAME}\n"
                "เลือกหมวดจากเมนูด้านล่าง หรือใช้ `/help command:ชื่อคำสั่ง` เพื่อเปิดคำอธิบายแบบละเอียด"
            )
            if is_thai
            else (
                f"Browse all **{len(visible_commands)} commands** available to you.\n"
                "Choose a category below or use `/help command:name` for a detailed guide."
            )
        ),
        color=discord.Color.blurple(),
    )
    for category in CATEGORIES:
        commands_in_category = [
            command
            for command in commands_for_category(category.id)
            if include_admin or not command.admin_only
        ]
        if not commands_in_category:
            continue
        lines = [
            f"**/{command.name}** — {_command_copy(command, language)[0]}"
            for command in commands_in_category
        ]
        category_title, _ = _category_copy(category, language)
        em.add_field(
            name=f"{category.emoji} {category_title}",
            value="\n".join(lines) or (
                "ยังไม่มีคำสั่งในหมวดนี้" if is_thai else "No commands in this category"
            ),
            inline=False,
        )
    em.set_footer(
        text=(
            "ทุกจำนวนเงินเป็นเงินจำลอง • เมนูนี้เพิ่มคำสั่งใหม่ได้จากทะเบียนส่วนกลาง"
            if is_thai
            else "All money is simulated • This menu expands from the central command registry"
        )
    )
    return em


def command_category_embed(
    category_id: str,
    include_admin: bool = True,
    language: str = "english",
) -> Embed:
    category = CATEGORY_BY_ID.get(category_id)
    if category is None:
        return command_center_overview_embed(include_admin, language)

    visible_commands = [
        command
        for command in commands_for_category(category.id)
        if include_admin or not command.admin_only
    ]
    if not visible_commands:
        return command_center_overview_embed(include_admin, language)

    category_title, category_description = _category_copy(category, language)
    em = Embed(
        title=f"{category.emoji} {category_title}",
        description=category_description,
        color=discord.Color.blue(),
    )
    for command in visible_commands:
        summary, details = _command_copy(command, language)
        access = (
            ("\n🔐 สำหรับผู้ดูแลที่อยู่ใน BOT_ADMINS.txt" if language == "thai" else "\n🔐 Requires BOT_ADMINS.txt authorization")
            if command.admin_only
            else ""
        )
        em.add_field(
            name=command.usage,
            value=f"{summary}\n{details}{access}",
            inline=False,
        )
    em.set_footer(
        text=(
            "เลือกหมวดอื่นจากเมนู • กดหน้าหลักเพื่อดูคำสั่งทั้งหมด"
            if language == "thai"
            else "Choose another category below • Select Home to see every command"
        )
    )
    return em


def command_detail_embed(
    command_name: str,
    include_admin: bool = True,
    language: str = "english",
) -> Embed:
    command = find_command(command_name)
    if command is None or (command.admin_only and not include_admin):
        return command_center_overview_embed(include_admin, language)
    category = CATEGORY_BY_ID[command.category]
    summary, details = _command_copy(command, language)
    category_title, _ = _category_copy(category, language)
    access = (
        (
            "Discord ต้องแสดงคำสั่งให้ผู้ดูแล และ Discord ID ต้องอยู่ใน `BOT_ADMINS.txt`"
            if language == "thai"
            else "Discord must expose the command to administrators and the user ID must be in `BOT_ADMINS.txt`."
        )
        if command.admin_only
        else (
            "ผู้ใช้ทุกคนสามารถเปิดคำสั่งนี้ได้"
            if language == "thai"
            else "Available to every enrolled student."
        )
    )
    em = Embed(
        title=(
            f"📖 คู่มือ /{command.name}"
            if language == "thai"
            else f"📖 /{command.name} guide"
        ),
        description=summary,
        color=discord.Color.dark_teal(),
    )
    em.add_field(name="วิธีใช้" if language == "thai" else "Usage", value=f"`{command.usage}`", inline=False)
    em.add_field(name="ทำอะไร" if language == "thai" else "What it does", value=details, inline=False)
    em.add_field(
        name="หมวด" if language == "thai" else "Category",
        value=f"{category.emoji} {category_title}",
        inline=True,
    )
    em.add_field(name="สิทธิ์ใช้งาน" if language == "thai" else "Access", value=access, inline=True)
    em.set_footer(
        text=(
            "ใช้ /help เพื่อกลับไปดูทุกคำสั่ง หรือเลือกหมวดจากเมนูด้านล่าง"
            if language == "thai"
            else "Use /help to return to all commands, or choose a category below"
        )
    )
    return em


def bot_introduction_embed(
    server_name: str | None = None,
    language: str = "english",
) -> Embed:
    if language != "thai":
        location_text = (
            f"in **{server_name}**" if server_name else "in this server"
        )
        em = Embed(
            title=f"👋 Welcome to {BOT_NAME}",
            description=(
                f"{BOT_NAME} is an educational investment simulator {location_text}. "
                "Learn, make decisions, and make mistakes without using real money.\n\n"
                "The goal is not to guarantee profit. It is to teach you to examine evidence, "
                "manage risk, and explain your reasoning before acting."
            ),
            color=discord.Color.blurple(),
        )
        em.add_field(
            name="🎓 What you will learn",
            value=(
                "• Stocks, returns, and risk\n"
                "• Reading company news and price charts\n"
                "• Choosing a simulated position size\n"
                "• Diversification and trading psychology"
            ),
            inline=False,
        )
        em.add_field(
            name="🧪 What you can do",
            value=(
                "• Complete a guided tutorial and beginner lessons\n"
                "• Practice five-day scenarios with the companies in the simulated market\n"
                "• Choose Buy, Stay in Cash, or Need More Information and inspect daily returns\n"
                "• Build a persistent simulated portfolio with fractional units\n"
                "• Fast-forward from one day to one year and inspect income, benchmark, inflation, and risk\n"
                "• Record trade reasons and risk plans\n"
                "• Ask grounded investing questions with cited sources\n"
                "• Keep replies private by default or change privacy in `/settings`"
            ),
            inline=False,
        )
        em.add_field(
            name="🚀 Getting started",
            value=(
                "1. Use `/start` to receive the Invest Student role and begin the tutorial\n"
                "2. Use `/settings` to choose English or Thai and adjust accessibility\n"
                "3. Use `/learn` for lessons or `/simulate` for a five-day scenario\n"
                "4. Use `/portfolio` to explore the market and manage simulated holdings"
            ),
            inline=False,
        )
        em.add_field(
            name="🛡️ Important",
            value=(
                "Money, companies, events, and outcomes in simulation mode are fictional. "
                "AI-generated news is not real market news. This bot provides general "
                "education, not personalized financial advice."
            ),
            inline=False,
        )
        em.add_field(
            name="Version",
            value=(
                f"**v{BOT_VERSION} — {BOT_RELEASE_NAME}**\n"
                "Beta: core systems work, while rules, content, and realism continue to improve."
            ),
            inline=False,
        )
        em.set_footer(text="Start with /start • Commands: /help • Bot information: /about")
        return em

    location_text = (
        f"ในเซิร์ฟเวอร์ **{server_name}**" if server_name else "ในเซิร์ฟเวอร์นี้"
    )
    em = Embed(
        title=f"👋 ยินดีต้อนรับ {BOT_NAME}",
        description=(
            f"{BOT_NAME} คือบอตจำลองการลงทุนเพื่อการศึกษา {location_text} "
            "ผู้เล่นสามารถเรียนรู้ ทดลองตัดสินใจ และทำผิดพลาดได้โดยไม่ใช้เงินจริง\n\n"
            "เป้าหมายของบอตไม่ใช่การรับประกันกำไร แต่คือการสอนให้ผู้เล่นอ่านข้อมูล "
            "คิดเรื่องความเสี่ยง และอธิบายเหตุผลก่อนตัดสินใจ"
        ),
        color=discord.Color.blurple(),
    )
    em.add_field(
        name="🎓 สิ่งที่คุณจะได้เรียนรู้",
        value=(
            "• พื้นฐานหุ้น ผลตอบแทน และความเสี่ยง\n"
            "• วิธีอ่านข่าวบริษัทและกราฟราคา\n"
            "• การกำหนดขนาดเงินลงทุน\n"
            "• การกระจายความเสี่ยงและจิตวิทยาการซื้อขาย"
        ),
        inline=False,
    )
    em.add_field(
        name="🧪 สิ่งที่คุณสามารถทำได้",
        value=(
            "• เรียนบทแนะนำและหลักสูตรแบบทีละขั้น\n"
            "• เล่นสถานการณ์ 5 วันกับบริษัทเดียวกับที่อยู่ในตลาดจำลอง\n"
            "• เลือก Buy, พักเงินสด หรือขอข้อมูลเพิ่ม แล้วดูผลตอบแทนรายวัน\n"
            "• ทำภารกิจรายวัน สะสม XP และปลดล็อกเหรียญ\n"
            "• ถามเรื่องลงทุน รวมถึง SET และ ก.ล.ต. จากคลังความรู้พร้อมแหล่งอ้างอิง\n"
            "• สร้างพอร์ตสินทรัพย์จำลองที่เก็บสถานะต่อเนื่อง\n"
            "• เลือกข้าม 1 วันถึง 1 ปี แล้วดูรายได้เงินสด ดัชนี เงินเฟ้อ และความเสี่ยง\n"
            "• บันทึกเหตุผล แผนความเสี่ยง และผลลัพธ์ของแต่ละดีล\n"
            "• ตรวจการกระจุกตัว การกระจาย และความผันผวนของพอร์ต\n"
            "• เลือกบทเรียนใดก็ได้ด้วยตัวเองจากเมนู\n"
            "• ให้ผู้ดูแลที่ยืนยันจากไฟล์จัดการนักเรียนพร้อม audit log\n"
            "• ใช้คำตอบส่วนตัวเป็นค่าเริ่มต้น หรือเลือกสาธารณะใน `/settings`\n"
            "• เลือกข้อความล้วนและภาษาอ่านง่าย\n"
            "• ค้นหาทุกความสามารถจาก `/help` Command Center"
        ),
        inline=False,
    )
    em.add_field(
        name="🚀 เริ่มต้นอย่างไร",
        value=(
            "1. ใช้ `/start` เพื่อรับบทบาท Invest Student และเริ่มบทแนะนำ\n"
            "2. ใช้ `/settings` เพื่อปรับการอ่านและการแสดงผล\n"
            "3. ใช้ `/learn` เพื่อดูเส้นทางการเรียน\n"
            "4. เปิด `/learn` แล้วกด **ภารกิจวันนี้** เพื่อดูเป้าหมายฝึก\n"
            "5. ใช้ `/simulate` เพื่อเปิดสถานการณ์จำลอง 5 วันโดยตรง\n"
            "6. กำหนดขนาดสถานะ แล้วเลือก Buy พักเงินสด หรือขอข้อมูลเพิ่ม"
        ),
        inline=False,
    )
    em.add_field(
        name="🛡️ ข้อควรรู้",
        value=(
            "เงิน บริษัท เหตุการณ์ และผลลัพธ์ในโหมดจำลองไม่ใช่เงินจริง "
            "ข่าวที่สร้างโดย AI ต้องไม่ถูกมองเป็นข่าวการเงินจริง "
            "บอตนี้ให้ความรู้ทั่วไปและไม่ใช่คำแนะนำทางการเงินส่วนบุคคล"
        ),
        inline=False,
    )
    em.add_field(
        name="เวอร์ชัน",
        value=(
            f"**v{BOT_VERSION} — {BOT_RELEASE_NAME}**\n"
            "สถานะ Beta: ระบบหลักใช้งานได้ แต่กติกา เนื้อหา และความสมจริงยังพัฒนาต่อ"
        ),
        inline=False,
    )
    em.set_footer(
        text="เริ่มเรียนด้วย /start • ดูคำสั่งด้วย /help • ข้อมูลบอต /about"
    )
    return em


