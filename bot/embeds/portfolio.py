"""Portfolio, market, trade, and time-skip embeds."""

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





def portfolio_hub_embed(
    snapshot: dict,
    username: str,
    trade_count: int,
    realized_pnl: float,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    language = normalize_language(language)
    em = portfolio_overview_embed(
        snapshot,
        username,
        trade_count,
        realized_pnl,
        language,
        policy,
    )
    em.title = "💼 " + tr("portfolio_center_title", language, name=username)
    em.add_field(
        name=tr("portfolio_choose_name", language),
        value=tr("portfolio_choose_value", language),
        inline=False,
    )
    return em


def portfolio_section_embed(
    snapshot: dict,
    username: str,
    trade_count: int,
    realized_pnl: float,
    *,
    section: str,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    language = normalize_language(language)
    section_icons = {
        "trade": "💱",
        "review": "🔎",
        "time": "⏩",
    }
    title = tr(f"portfolio_section_{section}_title", language)
    guidance = tr(f"portfolio_section_{section}_value", language)
    em = portfolio_overview_embed(
        snapshot,
        username,
        trade_count,
        realized_pnl,
        language,
        policy,
    )
    em.title = f"{section_icons[section]} {title}"
    em.add_field(
        name=tr("portfolio_section_guidance", language),
        value=guidance,
        inline=False,
    )
    return em


def market_overview_embed(
    quotes: list[dict],
    page: int = 0,
    per_page: int = 7,
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    page_size = max(1, int(per_page))
    page_count = max(1, (len(quotes) + page_size - 1) // page_size)
    current_page = max(0, min(int(page), page_count - 1))
    start = current_page * page_size
    shown_quotes = quotes[start:start + page_size]
    lines = []
    for quote in shown_quotes:
        content = quote.get("localized", {}).get(language, {})
        status = direction_status(float(quote["change_pct"]), language)
        direction = "🟢" if quote["change_pct"] >= 0 else "🔴"
        income_text = (
            " • " + tr(
                "market_dividend",
                language,
                yield_pct=quote["dividend_yield"] * 100,
            )
            if quote.get("dividend_yield", 0.0) > 0
            else ""
        )
        event = quote.get("company_event")
        event_label = (
            event.get("label_thai")
            if language == "thai" and event
            else event.get("label") if event else ""
        )
        event_text = (
            "\n🏢 " + tr("market_company_event", language, event=event_label)
            if event
            else ""
        )
        lines.append(
            f"{direction} **{status}** • **{quote['symbol']} — {content.get('name', quote['name'])}**\n"
            f"${quote['price']:,.2f} ({quote['change_pct']:+.2f}%) • "
            f"{content.get('asset_class', '')} / {content.get('sector', '')}{income_text}\n"
            f"{tr('market_asset_description', language, description=content.get('description', ''))}{event_text}"
        )
    em = Embed(
        title="🏦 " + tr(
            "market_title",
            language,
            page=current_page + 1,
            pages=page_count,
        ),
        description="\n\n".join(lines) or tr("market_empty", language),
        color=discord.Color.dark_blue(),
    )
    em.add_field(
        name="🌍 " + tr("market_condition_name", language),
        value=(
            tr(
                "market_condition_value",
                language,
                condition=shown_quotes[0]["market_condition"][language],
                explanation=shown_quotes[0]["market_condition"][
                    "explanation_thai" if language == "thai" else "explanation"
                ],
                benchmark=benchmark_quote(shown_quotes[0]["date"])["value"],
            )
            if shown_quotes
            else tr("market_no_data", language)
        ),
        inline=False,
    )
    em.add_field(
        name=tr("market_get_started_name", language),
        value=tr("market_get_started_value", language),
        inline=False,
    )
    market_date = quotes[0]["date"] if quotes else tr("market_unknown_date", language)
    em.set_footer(
        text=tr(
            "market_footer",
            language,
            count=len(shown_quotes),
            date=market_date,
        )
    )
    return em


def portfolio_overview_embed(
    snapshot: dict,
    username: str,
    trade_count: int,
    realized_pnl: float,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    language = normalize_language(language)
    policy = policy or personalization_policy("familiar", "standard")
    unrealized = snapshot["unrealized_pnl"]
    em = Embed(
        title="💼 " + tr("portfolio_title", language, name=username),
        description=tr(
            "portfolio_headline",
            language,
            net_worth=snapshot["net_worth"],
            daily_change=snapshot["daily_change"],
            relative=snapshot["benchmark_relative_daily"] * 100,
        ),
        color=discord.Color.gold(),
    )
    account_value = (
        (
            f"เงินสด **${snapshot['cash']:,.2f}** • สินทรัพย์ **${snapshot['market_value']:,.2f}**\n"
            f"ผลที่ยังไม่ขาย **${unrealized:+,.2f}** • ผลที่ขายแล้ว **${realized_pnl:+,.2f}**"
            if language == "thai"
            else f"Cash **${snapshot['cash']:,.2f}** • assets **${snapshot['market_value']:,.2f}**\n"
            f"Unrealized **${unrealized:+,.2f}** • realized **${realized_pnl:+,.2f}**"
        )
        if policy.beginner
        else tr(
            "portfolio_account_value",
            language,
            cash=snapshot["cash"],
            cash_pct=snapshot["cash_allocation_pct"],
            market_value=snapshot["market_value"],
            unrealized=unrealized,
            realized=realized_pnl,
            dividends=snapshot["dividends_received"],
            interest=snapshot["cash_interest_received"],
            splits=snapshot["stock_split_count"],
            trades=trade_count,
        )
    )
    em.add_field(
        name=tr("portfolio_account_name", language),
        value=account_value,
        inline=False,
    )
    condition = snapshot["market_condition"]
    benchmark = snapshot["benchmark"]
    if not policy.beginner:
        em.add_field(
            name="🌍 " + tr("portfolio_benchmark_name", language),
            value=tr(
            "portfolio_benchmark_value",
            language,
            condition=condition[language],
            symbol=benchmark["symbol"],
            value=benchmark["value"],
            change=benchmark["change_pct"],
            portfolio=snapshot["daily_return"] * 100,
            relative=snapshot["benchmark_relative_daily"] * 100,
            ),
            inline=False,
        )
    if snapshot["positions"]:
        position_limit = 3 if policy.beginner else 6 if policy.familiar else len(snapshot["positions"])
        for position in snapshot["positions"][:position_limit]:
            content = position.get("localized", {}).get(language, {})
            average_cost = (
                position["cost_basis"] / position["quantity"]
                if position["quantity"] > 0
                else 0.0
            )
            em.add_field(
                name=f"{position['symbol']} — {content.get('name', position['name'])}",
                value=tr(
                    "portfolio_position_value",
                    language,
                    quantity=position["quantity"],
                    market_value=position["market_value"],
                    average_cost=average_cost,
                    price=position["price"],
                    unrealized=position["unrealized_pnl"],
                    unrealized_pct=position["unrealized_pct"],
                    allocation=position["allocation_pct"],
                ),
                inline=False,
            )
    else:
        em.add_field(
            name=tr("portfolio_empty_name", language),
            value=tr("portfolio_empty_value", language),
            inline=False,
        )
    if policy.guided_examples:
        em.add_field(
            name="ตัวอย่างนำทาง" if language == "thai" else "Guided example",
            value=guided_example("portfolio", language),
            inline=False,
        )
    elif policy.show_deep_metrics and snapshot["positions"]:
        largest = snapshot["positions"][0]
        em.add_field(
            name="มุมเปรียบเทียบเชิงลึก" if language == "thai" else "Deeper comparison",
            value=(
                f"สถานะใหญ่สุด **{largest['symbol']} {largest['allocation_pct']:.1f}%** • ภาคส่วน **{len(snapshot['sector_allocation'])}** • ประเภทสินทรัพย์ **{len(snapshot['asset_type_allocation'])}**"
                if language == "thai"
                else f"Largest position **{largest['symbol']} {largest['allocation_pct']:.1f}%** • sectors **{len(snapshot['sector_allocation'])}** • asset types **{len(snapshot['asset_type_allocation'])}**"
            ),
            inline=False,
        )
    em.description = (em.description or "") + "\n" + personalization_note(policy, language)
    em.set_footer(
        text=tr("portfolio_footer", language, date=snapshot["date"])
    )
    return em


def portfolio_attribution_embed(
    snapshot: dict,
    username: str,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    language = normalize_language(language)
    policy = policy or personalization_policy("familiar", "standard")
    attribution = snapshot["pnl_attribution"]
    basis = max(1.0, float(attribution.get("basis", 0.0)))

    if language == "english":
        result = float(attribution["investment_result"])
        allocations = snapshot.get("localized_allocations", {}).get(
            "english",
            {
                "sector": snapshot["sector_allocation"],
                "asset_type": snapshot["asset_type_allocation"],
            },
        )
        em = Embed(
            title=f"🧾 Profit and loss sources — {username}",
            description=(
                f"Tracked investment result: **${result:+,.2f} "
                f"({result / basis * 100:+.2f}%)**\n"
                "Percentages use the tracked cost basis. Source rows reconcile the result and should not be added to the realized/unrealized view again."
            ),
            color=discord.Color.green() if result > 0.005 else discord.Color.red() if result < -0.005 else discord.Color.light_grey(),
        )
        labels = (
            ("Price movement", "price_movement"),
            ("Fees", "fees"),
            ("Dividends", "dividends"),
            ("Spread", "spread"),
            ("Simulated slippage", "slippage"),
            ("Cash interest", "cash_interest"),
        )
        labels = tuple(policy.take_metrics(labels))
        em.add_field(
            name="Sources that reconcile to the result",
            value="\n".join(
                f"• {label}: **${float(attribution[key]):+,.2f} ({float(attribution[key]) / basis * 100:+.2f}%)**"
                for label, key in labels
            ),
            inline=False,
        )
        if policy.beginner:
            em.add_field(
                name="Realized and remaining",
                value=(
                    f"Realized sales: **${float(attribution['realized_sales']):+,.2f}**\n"
                    f"Remaining unrealized: **${float(attribution['remaining_unrealized']):+,.2f}**"
                ),
                inline=False,
            )
            em.add_field(
                name="Guided example",
                value=guided_example("portfolio", language),
                inline=False,
            )
            em.set_footer(text="Core figures only • use Review after changing experience mode for deeper analysis")
            return em
        realized = float(attribution["realized_sales"])
        remaining = float(attribution["remaining_unrealized"])
        em.add_field(
            name="Realized sales and remaining positions",
            value=f"Realized sales: **${realized:+,.2f}**\nRemaining unrealized positions: **${remaining:+,.2f}**",
            inline=False,
        )
        sector_lines = [
            f"• {item['name']}: **${item['market_value']:,.2f}** • {item['invested_pct']:.1f}% invested"
            for item in allocations["sector"][:8]
        ] or ["• No assets held"]
        type_lines = [
            f"• {item['name']}: **${item['market_value']:,.2f}** • {item['invested_pct']:.1f}% invested"
            for item in allocations["asset_type"][:8]
        ] or ["• No assets held"]
        em.add_field(name="Sector allocation", value="\n".join(sector_lines)[:1024], inline=False)
        em.add_field(name="Asset-type allocation", value="\n".join(type_lines)[:1024], inline=False)
        em.add_field(
            name="Broad-market comparison today",
            value=(
                f"Portfolio: **{snapshot['daily_return'] * 100:+.2f}%** • "
                f"{snapshot['benchmark']['symbol']}: **{snapshot['benchmark']['change_pct']:+.2f}%**\n"
                f"Difference: **{snapshot['benchmark_relative_daily'] * 100:+.2f}%**"
            ),
            inline=False,
        )
        em.set_footer(text=f"Reconciliation difference ${float(attribution.get('reconciliation_difference', 0.0)):+.4f} • simulated account")
        return em

    def source_line(label: str, value: float) -> str:
        return (
            f"• {label}: **${value:+,.2f} "
            f"({value / basis * 100:+.2f}%)**"
        )

    result = float(attribution["investment_result"])
    em = Embed(
        title=f"🧾 ที่มากำไร/ขาดทุน — {username}",
        description=(
            f"ผลการลงทุนสุทธิที่ติดตาม: **${result:+,.2f} "
            f"({result / basis * 100:+.2f}%)**\n"
            "เปอร์เซ็นต์ในส่วนแหล่งที่มาเทียบกับต้นทุนสะสมของสถานะที่ขายแล้วและที่ยังถืออยู่"
        ),
        color=(
            discord.Color.green()
            if result > 0.005
            else discord.Color.red()
            if result < -0.005
            else discord.Color.light_grey()
        ),
    )
    source_lines = [
        source_line("การเคลื่อนไหวของราคา", attribution["price_movement"]),
        source_line("ค่าธรรมเนียม", attribution["fees"]),
        source_line("Spread", attribution["spread"]),
        source_line("Slippage จำลอง", attribution["slippage"]),
        source_line("เงินปันผล", attribution["dividends"]),
        source_line("ดอกเบี้ยเงินสด", attribution["cash_interest"]),
    ]
    source_lines = policy.take_metrics(source_lines)
    if abs(float(attribution.get("rounding_adjustment", 0.0))) > 0.0001:
        source_lines.append(
            source_line("การปัดเศษเงินสด", attribution["rounding_adjustment"])
        )
    em.add_field(
        name="แหล่งที่มาที่รวมกันเป็นผลสุทธิ",
        value="\n".join(source_lines),
        inline=False,
    )
    if policy.beginner:
        em.add_field(
            name="ผลที่ขายแล้วและที่ยังถือ",
            value=(
                f"ขายแล้ว: **${float(attribution['realized_sales']):+,.2f}**\n"
                f"ยังไม่ขาย: **${float(attribution['remaining_unrealized']):+,.2f}**"
            ),
            inline=False,
        )
        em.add_field(
            name="ตัวอย่างนำทาง",
            value=guided_example("portfolio", language),
            inline=False,
        )
        em.set_footer(text="แสดงเฉพาะตัวเลขหลัก • เปลี่ยนระดับประสบการณ์เพื่อเปิดการวิเคราะห์ลึกขึ้น")
        return em
    realized = float(attribution["realized_sales"])
    realized_basis = float(attribution.get("realized_cost_basis", 0.0))
    remaining = float(attribution["remaining_unrealized"])
    remaining_basis = float(attribution.get("remaining_cost_basis", 0.0))
    realized_pct = (
        f"{realized / realized_basis * 100:+.2f}%"
        if realized_basis > 0
        else "ยังไม่มีฐานต้นทุนการขายที่ติดตาม"
    )
    remaining_pct = (
        f"{remaining / remaining_basis * 100:+.2f}%"
        if remaining_basis > 0
        else "ยังไม่มีสถานะคงเหลือ"
    )
    em.add_field(
        name="ผลที่รับรู้แล้วและที่ยังไม่ขาย",
        value=(
            f"ยอดขายที่รับรู้แล้ว: **${realized:+,.2f} ({realized_pct})**\n"
            f"สถานะคงเหลือที่ยังไม่ขาย: **${remaining:+,.2f} ({remaining_pct})**\n"
            "สองบรรทัดนี้เป็นมุมมองสถานะและรวมต้นทุนแล้ว จึงไม่ต้องนำไปบวกกับแหล่งที่มาด้านบนอีก"
        ),
        inline=False,
    )
    allocations = snapshot.get("localized_allocations", {}).get(
        "thai",
        {
            "sector": snapshot["sector_allocation"],
            "asset_type": snapshot["asset_type_allocation"],
        },
    )
    sector_lines = [
        (
            f"• {item['name']}: **${item['market_value']:,.2f}** • "
            f"{item['invested_pct']:.1f}% ของเงินลงทุน / {item['account_pct']:.1f}% ของบัญชี"
        )
        for item in allocations["sector"][:8]
    ] or ["• ยังไม่มีสินทรัพย์"]
    type_lines = [
        (
            f"• {item['name']}: **${item['market_value']:,.2f}** • "
            f"{item['invested_pct']:.1f}% ของเงินลงทุน / {item['account_pct']:.1f}% ของบัญชี"
        )
        for item in allocations["asset_type"][:8]
    ] or ["• ยังไม่มีสินทรัพย์"]
    em.add_field(name="การจัดสรรตามภาคส่วน", value="\n".join(sector_lines)[:1024], inline=False)
    em.add_field(name="การจัดสรรตามประเภทสินทรัพย์", value="\n".join(type_lines)[:1024], inline=False)
    benchmark = snapshot["benchmark"]
    relative_pct = float(snapshot["benchmark_relative_daily"])
    em.add_field(
        name="เทียบดัชนีตลาดกว้างวันนี้",
        value=(
            f"พอร์ต: **{snapshot['daily_return'] * 100:+.2f}%** • "
            f"{benchmark['symbol']}: **{benchmark['change_pct']:+.2f}%**\n"
            f"ผลต่าง: **${snapshot['net_worth'] * relative_pct:+,.2f} "
            f"({relative_pct * 100:+.2f}%)**"
        ),
        inline=False,
    )
    difference = float(attribution.get("reconciliation_difference", 0.0))
    em.set_footer(
        text=(
            f"ตรวจสอบสมการแล้ว • ผลต่างจากการกระทบยอด ${difference:+.4f} • "
            "ข้อมูลก่อนระบบนี้เริ่มถูกจัดเป็นฐานเปิดเดิม"
        )
    )
    return em


def monthly_portfolio_statement_embed(
    statement: dict,
    username: str,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    language = normalize_language(language)
    policy = policy or personalization_policy("familiar", "standard")
    basis = max(1.0, float(statement["capital_base"]))

    if language == "english":
        result = float(statement["investment_result"])
        coverage = "full simulated month" if statement["full_month_coverage"] else f"detailed tracking began {statement['tracking_started']}"
        em = Embed(
            title=f"📄 Monthly portfolio statement — {username}",
            description=(
                f"**{statement['period_start']} to {statement['period_end']}** • {coverage}\n"
                f"Tracked investment result: **${result:+,.2f} ({statement['portfolio_return'] * 100:+.2f}%)**"
            ),
            color=discord.Color.dark_teal(),
        )
        rows = (
            ("Price movement", "gross_price_movement"), ("Fees", "fees"),
            ("Spread", "spread"), ("Slippage", "slippage"),
            ("Dividends", "dividends"), ("Cash interest", "cash_interest"),
        )
        rows = tuple(policy.take_metrics(rows))
        em.add_field(
            name="Sources of the monthly result",
            value="\n".join(
                f"• {label}: **${float(statement[key]):+,.2f} ({float(statement[key]) / basis * 100:+.2f}%)**"
                for label, key in rows
            ),
            inline=False,
        )
        if policy.beginner:
            em.set_footer(text="Core monthly figures • simulated statement, not a real financial statement")
            return em
        em.add_field(
            name="Sales and ending positions",
            value=(
                f"Realized sales: **${statement['realized_sales']:+,.2f}**\n"
                f"Remaining unrealized: **${statement['remaining_unrealized']:+,.2f}**\n"
                f"Activity: **{statement['buy_count']} buys** • **{statement['sell_count']} sells**"
            ),
            inline=False,
        )
        em.add_field(
            name="Broad-market comparison",
            value=(
                f"Portfolio: **{statement['portfolio_return'] * 100:+.2f}%** • "
                f"benchmark: **{statement['benchmark_return'] * 100:+.2f}%** • "
                f"difference: **{statement['benchmark_relative_return'] * 100:+.2f}%**"
            ),
            inline=False,
        )
        em.set_footer(text="Generated only when requested • simulated statement, not a real financial statement")
        return em

    def line(label: str, value: float) -> str:
        return f"• {label}: **${value:+,.2f} ({value / basis * 100:+.2f}%)**"

    result = float(statement["investment_result"])
    coverage = (
        "ครอบคลุมเต็มเดือนจำลอง"
        if statement["full_month_coverage"]
        else f"เริ่มติดตามรายละเอียดเมื่อ {statement['tracking_started']}"
    )
    em = Embed(
        title=f"📄 รายงานพอร์ตรายเดือน — {username}",
        description=(
            f"ช่วง **{statement['period_start']} ถึง {statement['period_end']}** • {coverage}\n"
            f"ผลการลงทุนในช่วงที่ติดตาม: **${result:+,.2f} "
            f"({statement['portfolio_return'] * 100:+.2f}%)**"
        ),
        color=discord.Color.dark_teal(),
    )
    em.add_field(
        name="ที่มาของผลประจำเดือน",
        value="\n".join(
            policy.take_metrics([
                line("ราคา", statement["gross_price_movement"]),
                line("ค่าธรรมเนียม", statement["fees"]),
                line("Spread", statement["spread"]),
                line("Slippage", statement["slippage"]),
                line("เงินปันผล", statement["dividends"]),
                line("ดอกเบี้ยเงินสด", statement["cash_interest"]),
            ])
        ),
        inline=False,
    )
    if policy.beginner:
        em.set_footer(text="ตัวเลขรายเดือนหลัก • เป็นรายงานจำลอง ไม่ใช่ใบแจ้งยอดเงินจริง")
        return em
    realized_pct = statement.get("realized_sales_pct")
    remaining_pct = statement.get("remaining_unrealized_pct")
    em.add_field(
        name="ยอดขายและสถานะปลายเดือน",
        value=(
            f"ยอดขายที่รับรู้ในช่วงนี้: **${statement['realized_sales']:+,.2f}**"
            + (
                f" **({realized_pct * 100:+.2f}%)**"
                if realized_pct is not None
                else " (ยังไม่มีการขาย)"
            )
            + f"\nคงเหลือที่ยังไม่ขาย: **${statement['remaining_unrealized']:+,.2f}**"
            + (
                f" **({remaining_pct * 100:+.2f}%)**"
                if remaining_pct is not None
                else " (ยังไม่มีสถานะ)"
            )
            + f"\nกิจกรรม: ซื้อ **{statement['buy_count']}** • ขาย **{statement['sell_count']}**"
        ),
        inline=False,
    )
    em.add_field(
        name="เทียบดัชนีตลาดกว้าง",
        value=(
            f"พอร์ต: **${result:+,.2f} ({statement['portfolio_return'] * 100:+.2f}%)**\n"
            f"ดัชนีบนฐานเดียวกัน: **${statement['benchmark_money']:+,.2f} "
            f"({statement['benchmark_return'] * 100:+.2f}%)**\n"
            f"ผลต่าง: **${statement['benchmark_relative_money']:+,.2f} "
            f"({statement['benchmark_relative_return'] * 100:+.2f}%)**"
        ),
        inline=False,
    )
    ending = statement["ending_snapshot"]
    sector_lines = [
        f"• {item['name']}: ${item['market_value']:,.2f} ({item['invested_pct']:.1f}%)"
        for item in ending["sector_allocation"][:6]
    ] or ["• ยังไม่มีสินทรัพย์"]
    type_lines = [
        f"• {item['name']}: ${item['market_value']:,.2f} ({item['invested_pct']:.1f}%)"
        for item in ending["asset_type_allocation"][:6]
    ] or ["• ยังไม่มีสินทรัพย์"]
    em.add_field(name="ภาคส่วนปลายเดือน", value="\n".join(sector_lines), inline=True)
    em.add_field(name="ประเภทสินทรัพย์ปลายเดือน", value="\n".join(type_lines), inline=True)
    em.set_footer(
        text=(
            "รายงานสร้างเมื่อผู้ใช้เลือกเท่านั้น • เป็นข้อมูลบัญชีจำลอง ไม่ใช่ใบแจ้งยอดเงินจริง"
        )
    )
    return em


def portfolio_risk_embed(
    analysis: dict,
    username: str,
    market_date: str,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    language = normalize_language(language)
    policy = policy or personalization_policy("familiar", "standard")
    if language == "english":
        em = Embed(
            title=f"🛡️ Portfolio risk check — {username}",
            description=(
                "No positions are available to assess. Open **Market** in `/portfolio` to compare simulated assets."
                if not analysis["has_positions"]
                else f"Diversification score **{analysis['score']}/100**. A higher score means broader exposure; it never guarantees profit or prevents loss."
            ),
            color=discord.Color.light_grey() if not analysis["has_positions"] else discord.Color.blue(),
        )
        if analysis["has_positions"]:
            em.add_field(
                name="Diversification summary",
                value=(
                    f"Positions: **{analysis['position_count']}** • effective positions: **{analysis['effective_positions']:.2f}**\n"
                    f"Asset types: **{analysis['asset_class_count']}** • sectors: **{analysis['sector_count']}**\n"
                    f"Largest position: **{analysis['largest_position']} {analysis['largest_position_pct']:.1f}%** • cash: **{analysis['cash_pct']:.1f}%**"
                ),
                inline=False,
            )
            warning_lines = [
                f"• {item.get('message_en', item.get('message', str(item)))}"
                if isinstance(item, dict)
                else f"• {item}"
                for item in analysis.get("warnings", [])
            ]
            warning_lines = policy.take_metrics(warning_lines)
            if warning_lines:
                em.add_field(name="Risk observations", value="\n".join(warning_lines)[:1024], inline=False)
            if not policy.beginner:
                em.add_field(
                    name="Volatility and allocation depth",
                    value=(
                        f"Estimated volatility: **{analysis['weighted_volatility'] * 100.0:.1f}% annualized** • "
                        f"tier: **{analysis['volatility_tier'].replace('_', ' ')}**\n"
                        f"High-volatility exposure: **{analysis['high_volatility_weight_pct']:.1f}%** • "
                        f"cash: **{analysis['cash_pct']:.1f}%**"
                    ),
                    inline=False,
                )
                behavior_lines = [
                    (
                        f"• **{item['name']} {item['weight_pct']:.1f}%** — "
                        f"{', '.join(item['symbols'])}"
                    )
                    for item in analysis.get("behavior_groups", [])[:5]
                ]
                if behavior_lines:
                    em.add_field(
                        name="Different names, shared behavior",
                        value=(
                            "\n".join(behavior_lines)
                            + "\nThese holdings may react to the same drivers, so names alone do not prove diversification."
                        )[:1024],
                        inline=False,
                    )
                stress = analysis.get("single_company_stress")
                if stress:
                    stress_lines = [
                        (
                            f"• Down {scenario['drop_pct']}% → account **-${scenario['loss']:,.2f} "
                            f"({scenario['portfolio_impact_pct']:.2f}%)**"
                        )
                        for scenario in stress["scenarios"]
                    ]
                    em.add_field(
                        name=f"If {stress['symbol']} falls",
                        value=(
                            f"Current exposure: **${stress['market_value']:,.2f} "
                            f"({stress['account_pct']:.1f}% of the account)**\n"
                            + "\n".join(stress_lines)
                        )[:1024],
                        inline=False,
                    )
                benchmark = analysis.get("benchmark_comparison", {})
                em.add_field(
                    name="Broad-market comparison",
                    value=(
                        f"Portfolio: **{float(benchmark.get('portfolio_return', 0.0)) * 100:+.2f}%** • "
                        f"{benchmark.get('benchmark_symbol', 'SIMBROAD')}: "
                        f"**{float(benchmark.get('benchmark_return', 0.0)) * 100:+.2f}%**\n"
                        f"Difference: **${float(benchmark.get('relative_money', 0.0)):+,.2f} "
                        f"({float(benchmark.get('relative_return', 0.0)) * 100:+.2f}%)**"
                    ),
                    inline=False,
                )
                if policy.show_deep_metrics:
                    em.add_field(
                        name="Evaluation lens",
                        value=(
                            "Compare concentration, shared behavior, volatility, and benchmark-relative results. "
                            "Explain which metric changes your conclusion and which uncertainty remains."
                        ),
                        inline=False,
                    )
        if policy.guided_examples:
            em.add_field(name="Guided example", value=guided_example("portfolio", language), inline=False)
        em.set_footer(text=f"Simulated data at {market_date} • educational explanation, not personal advice")
        return em
    if not analysis["has_positions"]:
        em = Embed(
            title=f"🛡️ ตรวจความเสี่ยงพอร์ตของ {username}",
            description=(
                "ยังไม่มีสินทรัพย์ให้วิเคราะห์ "
                "เริ่มจากเปรียบเทียบสินทรัพย์จำลองด้วยปุ่ม **ตลาด** ใน `/portfolio`"
            ),
            color=discord.Color.light_grey(),
        )
        em.add_field(
            name="ขั้นตอนเรียนรู้",
            value="\n".join(
                f"{index}. {action}"
                for index, action in enumerate(
                    analysis["learning_actions"],
                    start=1,
                )
            ),
            inline=False,
        )
        em.set_footer(
            text="เป็นข้อเสนอแนะเพื่อการเรียนรู้ ไม่ใช่คำแนะนำทางการเงินส่วนบุคคล"
        )
        return em

    score = analysis["score"]
    if score >= 80:
        color = discord.Color.green()
    elif score >= 60:
        color = discord.Color.blue()
    elif score >= 40:
        color = discord.Color.orange()
    else:
        color = discord.Color.red()
    volatility_labels = {
        "low": "ต่ำ",
        "moderate": "ปานกลาง",
        "high": "สูง",
        "very_high": "สูงมาก",
        "not_available": "ยังประเมินไม่ได้",
    }
    severity_icons = {
        "high": "❗",
        "watch": "⚠️",
        "good": "✅",
        "info": "ℹ️",
    }

    em = Embed(
        title=f"🛡️ ตรวจความเสี่ยงพอร์ตของ {username}",
        description=(
            f"คะแนนการกระจาย **{score}/100 — "
            f"{analysis['score_label']}**\n"
            "คะแนนสูงหมายถึงกระจายกว้างขึ้น ไม่ได้หมายความว่าจะมีกำไรหรือไม่ขาดทุน"
        ),
        color=color,
    )
    em.add_field(
        name="ภาพรวมการกระจาย",
        value=(
            f"สถานะ: **{analysis['position_count']}** • "
            f"จำนวนสถานะเชิงประสิทธิผล: "
            f"**{analysis['effective_positions']:.2f}**\n"
            f"ประเภทสินทรัพย์: **{analysis['asset_class_count']}** • "
            f"ภาคส่วน: **{analysis['sector_count']}**\n"
            f"สถานะใหญ่สุด: **{analysis['largest_position']} "
            f"{analysis['largest_position_pct']:.1f}%** "
            "ของเงินที่ลงทุน"
        ),
        inline=False,
    )
    if policy.beginner:
        warning_lines = [
            f"• {item.get('message', str(item))}" if isinstance(item, dict) else f"• {item}"
            for item in analysis.get("warnings", [])[:2]
        ]
        if warning_lines:
            em.add_field(
                name="จุดที่ควรสังเกต",
                value="\n".join(warning_lines)[:1024],
                inline=False,
            )
        em.add_field(name="ตัวอย่างนำทาง", value=guided_example("portfolio", language), inline=False)
        em.set_footer(text=f"ข้อมูลจำลอง ณ {market_date} • คำอธิบายเพื่อการเรียน ไม่ใช่คำแนะนำส่วนบุคคล")
        return em
    em.add_field(
        name="ตัวชี้วัดความผันผวน",
        value=(
            f"ระดับโดยประมาณ: "
            f"**{volatility_labels[analysis['volatility_tier']]}**\n"
            f"ความผันผวนถ่วงน้ำหนัก: "
            f"**{analysis['weighted_volatility'] * 100.0:.1f}% ต่อปี**\n"
            f"เงินสด: **{analysis['cash_pct']:.1f}%** ของมูลค่ารวม"
        ),
        inline=False,
    )
    class_lines = [
        f"• {item['name']}: **${item['market_value']:,.2f} ({item['weight_pct']:.1f}%)**"
        for item in analysis["asset_classes"][:5]
    ]
    sector_lines = [
        f"• {item['name']}: **${item['market_value']:,.2f} ({item['weight_pct']:.1f}%)**"
        for item in analysis["sectors"][:5]
    ]
    em.add_field(
        name="ประเภทสินทรัพย์",
        value="\n".join(class_lines)[:1024],
        inline=True,
    )
    em.add_field(
        name="ภาคส่วน",
        value="\n".join(sector_lines)[:1024],
        inline=True,
    )
    behavior_lines = [
        (
            f"• {item['name']}: **${item['market_value']:,.2f} "
            f"({item['weight_pct']:.1f}%)** — {', '.join(item['symbols'])}"
        )
        for item in analysis.get("behavior_groups", [])[:5]
    ]
    if behavior_lines:
        em.add_field(
            name="ชื่อแตกต่าง แต่มีปัจจัยร่วม",
            value=(
                "\n".join(behavior_lines)
                + "\nกลุ่มเหล่านี้อาจเคลื่อนไหวคล้ายกัน จึงไม่ควรนับชื่ออย่างเดียวเป็นการกระจาย"
            )[:1024],
            inline=False,
        )
    stress = analysis.get("single_company_stress")
    if stress:
        stress_lines = [
            (
                f"• ลด {scenario['drop_pct']}% → พอร์ตลด **${scenario['loss']:,.2f} "
                f"({scenario['portfolio_impact_pct']:.2f}%)** • "
                f"มูลค่าคงเหลือ ${scenario['stressed_net_worth']:,.2f}"
            )
            for scenario in stress["scenarios"]
        ]
        em.add_field(
            name=f"สถานการณ์ถ้า {stress['symbol']} ลดลง",
            value=(
                f"สถานะนี้มีมูลค่า **${stress['market_value']:,.2f} "
                f"({stress['account_pct']:.1f}% ของบัญชี)**\n"
                + "\n".join(stress_lines)
            ),
            inline=False,
        )
    benchmark = analysis.get("benchmark_comparison", {})
    em.add_field(
        name="เทียบดัชนีตลาดกว้างวันนี้",
        value=(
            f"พอร์ต: **{float(benchmark.get('portfolio_return', 0.0)) * 100:+.2f}%** • "
            f"{benchmark.get('benchmark_symbol', 'SIMBROAD')}: "
            f"**{float(benchmark.get('benchmark_return', 0.0)) * 100:+.2f}%**\n"
            f"ผลต่าง: **${float(benchmark.get('relative_money', 0.0)):+,.2f} "
            f"({float(benchmark.get('relative_return', 0.0)) * 100:+.2f}%)**"
        ),
        inline=False,
    )
    observation_lines = [
        (
            f"{severity_icons.get(item['severity'], '•')} "
            f"**{item['title']}** — {item['detail']}"
        )
        for item in analysis["observations"]
    ]
    em.add_field(
        name="สิ่งที่ระบบสังเกต",
        value="\n".join(observation_lines)[:1024],
        inline=False,
    )
    action_lines = [
        f"{index}. {action}"
        for index, action in enumerate(
            analysis["learning_actions"],
            start=1,
        )
    ]
    em.add_field(
        name="แบบฝึกหัดถัดไป",
        value="\n".join(action_lines)[:1024],
        inline=False,
    )
    em.set_footer(
        text=(
            f"ประเมิน ณ {market_date} • ใช้ปัจจัยร่วมของตลาดและกลุ่มเพื่อเตือนพฤติกรรมคล้ายกัน "
            "• ไม่ใช่คำแนะนำทางการเงิน"
        )
    )
    return em


def trade_receipt_embed(
    receipt: dict,
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    is_thai = language == "thai"
    is_buy = receipt["side"] == "BUY"
    side_label = (
        ("ซื้อ" if is_buy else "ขาย")
        if is_thai
        else ("Buy" if is_buy else "Sell")
    )
    em = Embed(
        title=(
            f"ยืนยันการ{side_label} {receipt['symbol']}"
            if is_thai
            else f"{side_label} completed — {receipt['symbol']}"
        ),
        description=(
            f"{receipt['name']} • สินทรัพย์จำลอง\n"
            f"ดำเนินรายการที่ราคา **${receipt['execution_price']:,.2f}** ต่อหน่วย"
            if is_thai
            else f"{receipt['name']} • simulated asset\n"
            f"Executed at **${receipt['execution_price']:,.2f}** per unit"
        ),
        color=discord.Color.blue() if is_buy else discord.Color.orange(),
    )
    em.add_field(
        name="รายละเอียด" if is_thai else "Transaction details",
        value=(
            f"จำนวน: **{receipt['quantity']:.4f} หน่วย**\n"
            f"มูลค่าซื้อขาย: **${receipt['gross_amount']:,.2f}**\n"
            f"ค่าธรรมเนียม: **${receipt['commission']:,.2f}**\n"
            f"Spread: **${receipt.get('spread_cost', 0.0):,.2f}** • "
            f"Slippage: **${receipt.get('slippage_cost', 0.0):,.2f}**\n"
            f"ราคากลาง: **${receipt['price']:,.2f}**"
            if is_thai
            else f"Quantity: **{receipt['quantity']:.4f} units**\n"
            f"Trade value: **${receipt['gross_amount']:,.2f}**\n"
            f"Fee: **${receipt['commission']:,.2f}**\n"
            f"Spread cost: **${receipt.get('spread_cost', 0.0):,.2f}** • "
            f"slippage cost: **${receipt.get('slippage_cost', 0.0):,.2f}**\n"
            f"Reference price: **${receipt['price']:,.2f}**"
        ),
        inline=False,
    )
    em.add_field(
        name="หลังทำรายการ" if is_thai else "After the transaction",
        value=(
            f"เงินสด: **${receipt['new_cash']:,}**\n"
            f"คงเหลือ: **{receipt['remaining_quantity']:.4f} หน่วย**"
            if is_thai
            else f"Cash: **${receipt['new_cash']:,}**\n"
            f"Remaining position: **{receipt['remaining_quantity']:.4f} units**"
        ),
        inline=False,
    )
    if not is_buy:
        realized_fees = (
            float(receipt.get("sold_fee_basis", 0.0))
            + float(receipt.get("commission", 0.0))
        )
        realized_spread = (
            float(receipt.get("sold_spread_basis", 0.0))
            + float(receipt.get("spread_cost", 0.0))
        )
        realized_slippage = (
            float(receipt.get("sold_slippage_basis", 0.0))
            + float(receipt.get("slippage_cost", 0.0))
        )
        em.add_field(
            name="ผลที่รับรู้จากส่วนที่ขาย" if is_thai else "Realized result from the sale",
            value=(
                f"สุทธิ: **${receipt['realized_pnl']:+,.2f}**\n"
                f"ราคา: **${receipt.get('realized_price_movement', 0.0):+,.2f}** • "
                f"ค่าธรรมเนียม: **-${realized_fees:,.2f}**\n"
                f"Spread: **-${realized_spread:,.2f}** • "
                f"Slippage: **-${realized_slippage:,.2f}** • "
                f"ปัดเศษ: **${receipt.get('rounding_adjustment', 0.0):+,.2f}**"
                if is_thai
                else f"Net: **${receipt['realized_pnl']:+,.2f}**\n"
                f"Price movement: **${receipt.get('realized_price_movement', 0.0):+,.2f}** • "
                f"fees: **-${realized_fees:,.2f}**\n"
                f"Spread: **-${realized_spread:,.2f}** • slippage: **-${realized_slippage:,.2f}** • "
                f"rounding: **${receipt.get('rounding_adjustment', 0.0):+,.2f}**"
            ),
            inline=False,
        )
    journal_entry = receipt.get("journal_entry")
    if is_buy and journal_entry:
        em.add_field(
            name=(
                f"สมุดบันทึก #{journal_entry['id']}"
                if is_thai
                else f"Trade journal #{journal_entry['id']}"
            ),
            value=(
                f"เหตุผล: **{journal_entry['reason']}**\n"
                f"แผนความเสี่ยง: **{journal_entry['risk_plan']}**"
                if is_thai
                else f"Reason: **{journal_entry['reason']}**\n"
                f"Risk plan: **{journal_entry['risk_plan']}**"
            )[:1024],
            inline=False,
        )
    elif not is_buy and receipt.get("journal_ids"):
        journal_ids = ", ".join(
            f"#{journal_id}"
            for journal_id in receipt["journal_ids"]
        )
        em.add_field(
            name="อัปเดตสมุดบันทึก" if is_thai else "Trade journal updated",
            value=(
                f"รายการที่เกี่ยวข้อง: **{journal_ids}**\n"
                f"เหตุผลขาย: **{receipt.get('sell_reason', DEFAULT_SELL_REASON)}**"
                if is_thai
                else f"Related entries: **{journal_ids}**\n"
                f"Sale reason: **{receipt.get('sell_reason', DEFAULT_SELL_REASON)}**"
            )[:1024],
            inline=False,
        )
    em.set_footer(
        text=(
            "รวม spread และค่าธรรมเนียมจำลอง • "
            "เลือกข้าม 1 วัน 1 สัปดาห์ 1 เดือน 3 เดือน หรือ 1 ปีเพื่อดูผลทันที"
            if is_thai
            else "Includes simulated spread and fees • choose a time skip from one day to one year to inspect the result"
        )
    )
    append_recovery_footer(em, language, "portfolio")
    return em


def trade_journal_embed(
    raw_entries: list[dict],
    snapshot: dict,
    username: str,
    symbol: str | None = None,
    status: str = "all",
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    entries = normalize_trade_journal(raw_entries)
    normalized_symbol = str(symbol or "").strip().upper()
    if normalized_symbol:
        entries = [
            entry
            for entry in entries
            if entry["symbol"] == normalized_symbol
        ]
    if status == "open":
        entries = [
            entry
            for entry in entries
            if entry["status"] in {"open", "partial"}
        ]
    elif status == "closed":
        entries = [
            entry
            for entry in entries
            if entry["status"] == "closed"
        ]

    open_count = sum(
        entry["status"] in {"open", "partial"}
        for entry in entries
    )
    closed_count = sum(
        entry["status"] == "closed"
        for entry in entries
    )
    is_thai = language == "thai"
    em = Embed(
        title=(f"📝 สมุดบันทึกการเทรด — {username}" if is_thai else f"📝 Decision journal — {username}"),
        description=(
            f"ทบทวนวงจร **เหตุผล → แผนความเสี่ยง → ผลลัพธ์**\nกำลังติดตาม **{open_count}** รายการ • เสร็จสิ้น **{closed_count}** รายการ"
            if is_thai
            else f"Review **reason → risk plan → outcome**. Tracking **{open_count}** entries • completed **{closed_count}** entries."
        ),
        color=discord.Color.teal(),
    )
    if not entries:
        filter_text = (
            (f" สำหรับ {normalized_symbol}" if is_thai else f" for {normalized_symbol}")
            if normalized_symbol
            else ""
        )
        em.add_field(
            name="ยังไม่มีบันทึก" if is_thai else "No journal entries",
            value=(
                f"ไม่พบบันทึก{filter_text}ในตัวกรองนี้\n"
                "เปิด `/portfolio` แล้วกด **ซื้อ** พร้อมบันทึกเหตุผลและแผนความเสี่ยง"
                if is_thai
                else f"No entries match this filter{filter_text}. Open `/portfolio`, choose **Trade**, and record a reason and risk plan."
            ),
            inline=False,
        )
        return em

    prices = {
        position["symbol"]: position["price"]
        for position in snapshot["positions"]
    }
    shown = list(reversed(entries[-8:]))
    status_labels = ({"open": "กำลังถือ", "partial": "ขายบางส่วน", "closed": "ปิดแล้ว"} if is_thai else {"open": "Open", "partial": "Partly sold", "closed": "Closed"})
    for entry in shown:
        remaining_quantity = entry["remaining_quantity"]
        current_price = prices.get(entry["symbol"], 0.0)
        unrealized_pnl = (
            remaining_quantity * current_price
            - entry["remaining_cost_basis"]
            if remaining_quantity > 0 and current_price > 0
            else 0.0
        )
        total_result = entry["realized_pnl"] + unrealized_pnl
        result_lines = (
            [f"เปิด {entry['opened_date'] or 'ไม่ทราบวันที่'} ที่ ${entry['entry_price']:,.2f} • ต้นทุน ${entry['original_cost_basis']:,.2f}", f"เหตุผล: **{entry['reason']}**", f"แผนความเสี่ยง: **{entry['risk_plan']}**"]
            if is_thai
            else [f"Opened {entry['opened_date'] or 'unknown date'} at ${entry['entry_price']:,.2f} • cost ${entry['original_cost_basis']:,.2f}", f"Reason: **{entry['reason']}**", f"Risk plan: **{entry['risk_plan']}**"]
        )
        if entry.get("reflection_lesson"):
            result_lines.append(
                f"{'สิ่งที่เรียนรู้' if is_thai else 'What I learned'}: "
                f"**{entry['reflection_lesson']}** "
                f"({entry.get('reflection_quality', 'mixed').replace('_', ' ')})"
            )
        if entry["last_exit_date"]:
            result_lines.append(
                (
                    f"ขายล่าสุด {entry['last_exit_date']} ที่ ${entry['last_exit_price']:,.2f} • เหตุผล: **{entry['last_exit_reason']}**"
                    if is_thai
                    else f"Latest sale {entry['last_exit_date']} at ${entry['last_exit_price']:,.2f} • reason: **{entry['last_exit_reason']}**"
                )
            )
        result_lines.append((f"ขายแล้ว **${entry['realized_pnl']:+,.2f}** • ยังไม่ขาย **${unrealized_pnl:+,.2f}** • รวม **${total_result:+,.2f}**" if is_thai else f"Realized **${entry['realized_pnl']:+,.2f}** • unrealized **${unrealized_pnl:+,.2f}** • total **${total_result:+,.2f}**"))
        if remaining_quantity > QUANTITY_DISPLAY_EPSILON:
            result_lines.append(
                (
                    f"คงเหลือ **{remaining_quantity:.4f} หน่วย**"
                    if is_thai
                    else f"Remaining **{remaining_quantity:.4f} units**"
                )
            )
        em.add_field(
            name=(
                f"#{entry['id']} {entry['symbol']} — "
                f"{status_labels[entry['status']]}"
            ),
            value="\n".join(result_lines)[:1024],
            inline=False,
        )

    if len(entries) > len(shown):
        em.set_footer(
            text=(
                f"แสดง 8 รายการล่าสุดจาก {len(entries)} รายการ • ราคาประเมิน ณ {snapshot['date']}"
                if is_thai
                else f"Showing the latest 8 of {len(entries)} entries • valued at {snapshot['date']}"
            )
        )
    else:
        em.set_footer(
            text=(
                f"ราคาประเมิน ณ {snapshot['date']} • ผลลัพธ์ทั้งหมดเป็นการจำลอง"
                if is_thai
                else f"Valued at {snapshot['date']} • all outcomes are simulated"
            )
        )
    return em


def trade_reflection_embed(result: dict, language: str = "english") -> Embed:
    """Show a private process review without treating profit as correctness."""
    entry = result["entry"]
    feedback = result["feedback"]
    is_thai = language == "thai"
    quality_labels = {
        "strong": "Strong process",
        "mixed": "Mixed process",
        "needs_review": "Needs review",
    }
    quality_labels_th = {
        "strong": "กระบวนการดี",
        "mixed": "กระบวนการผสม",
        "needs_review": "ควรทบทวนกระบวนการ",
    }
    followed_labels = {"yes": "Yes", "partly": "Partly", "no": "No"}
    followed_labels_th = {"yes": "ทำตาม", "partly": "บางส่วน", "no": "ไม่ได้ทำตาม"}
    quality = feedback["process_quality"]
    change = REFLECTION_CHANGE_LABELS.get(
        entry.get("reflection_changed"),
        REFLECTION_CHANGE_LABELS["evidence"],
    )["thai" if is_thai else "english"]
    lesson_number = int(feedback.get("lesson_number", 0))
    lesson_title = (
        lesson_text(
            LESSONS[lesson_number - 1],
            "title",
            "thai" if is_thai else "english",
        )
        if 1 <= lesson_number <= len(LESSONS)
        else ""
    )
    em = Embed(
        title=(
            f"🧠 สิ่งที่ฉันเรียนรู้ — #{entry['id']} {entry['symbol']}"
            if is_thai
            else f"🧠 What I learned — #{entry['id']} {entry['symbol']}"
        ),
        description=feedback["outcome_message"],
        color=discord.Color.blurple(),
    )
    em.add_field(
        name="แผนเดิม" if is_thai else "Original plan",
        value=(
            f"**Reason:** {entry['reason']}\n"
            f"**Risk plan:** {entry['risk_plan']}\n"
            f"**Exit reason:** {entry['last_exit_reason']}"
        )[:1024],
        inline=False,
    )
    followed = (
        followed_labels_th if is_thai else followed_labels
    ).get(entry.get("reflection_followed_plan"), "Partly")
    em.add_field(
        name="คำทบทวน" if is_thai else "Reflection",
        value=(
            f"**{'สิ่งที่เปลี่ยน' if is_thai else 'What changed'}:** {change}\n"
            f"**{'ทำตามแผน' if is_thai else 'Followed plan'}:** {followed}\n"
            f"**{'บทเรียน' if is_thai else 'Lesson learned'}:** {entry['reflection_lesson']}"
        )[:1024],
        inline=False,
    )
    em.add_field(
        name="คุณภาพการตัดสินใจ ≠ ผลลัพธ์" if is_thai else "Decision quality ≠ outcome",
        value=(
            f"**{(quality_labels_th if is_thai else quality_labels)[quality]}**\n"
            f"Realized P&L: **${entry['realized_pnl']:+,.2f}**"
        ),
        inline=False,
    )
    misconception = feedback.get("misconception", "")
    if misconception:
        misconception_copy = {
            "profit_proves_right": "A profit does not prove a decision was correct.",
            "loss_proves_wrong": "A loss does not prove a decision was wrong.",
            "no_risk": "No investment outcome is guaranteed or risk-free.",
            "oversized": "Oversized positions can turn one mistake into a major loss.",
            "emotion_driven": "FOMO, panic, and revenge are signals to pause—not a strategy.",
        }
        misconception_copy_th = {
            "profit_proves_right": "กำไรไม่ได้พิสูจน์ว่าการตัดสินใจถูกต้อง",
            "loss_proves_wrong": "ขาดทุนไม่ได้พิสูจน์ว่าการตัดสินใจผิด",
            "no_risk": "ไม่มีผลตอบแทนการลงทุนใดรับประกันหรือไร้ความเสี่ยง",
            "oversized": "สถานะที่ใหญ่เกินไปทำให้ความผิดพลาดครั้งเดียวเสียหายมาก",
            "emotion_driven": "FOMO ความตื่นตระหนก และการเอาคืนคือสัญญาณให้หยุด ไม่ใช่กลยุทธ์",
        }
        em.add_field(
            name="⚠️ จุดที่ควรแก้" if is_thai else "⚠️ Misconception to correct",
            value=(misconception_copy_th if is_thai else misconception_copy).get(
                misconception,
                "Review the evidence and risk plan.",
            ),
            inline=False,
        )
    if lesson_title:
        em.add_field(
            name="บทเรียนที่แนะนำ" if is_thai else "Suggested lesson",
            value=f"Lesson {lesson_number}: **{lesson_title}** — open `/learn` and choose it from the menu.",
            inline=False,
        )
    awarded_xp = int(result.get("awarded_xp", 0))
    em.add_field(
        name="Process XP",
        value=(
            f"+{awarded_xp} XP • Total {int(result.get('learning_xp', 0)):,} XP"
            if awarded_xp
            else f"Updated • XP was already awarded • Total {int(result.get('learning_xp', 0)):,} XP"
        ),
        inline=False,
    )
    em.set_footer(
        text=(
            "คำทบทวนนี้เป็นส่วนตัว • XP ให้จากการเตรียมตัวและทบทวน ไม่ใช่กำไร"
            if is_thai
            else "This reflection is private • XP rewards preparation and reflection, not profit."
        )
    )
    return em


def time_skip_result_embed(
    previous_snapshot: dict,
    snapshot: dict,
    realized_pnl: float,
    period_label: str = "1 day",
    market_days: int = 1,
    time_result: dict | None = None,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    """Explain the portfolio outcome across the selected simulated period."""
    language = normalize_language(language)
    policy = policy or personalization_policy("familiar", "standard")
    period_change = snapshot["net_worth"] - previous_snapshot["net_worth"]
    if language == "english":
        color = discord.Color.green() if period_change > 0.005 else discord.Color.red() if period_change < -0.005 else discord.Color.light_grey()
        result_label = "gain" if period_change > 0.005 else "loss" if period_change < -0.005 else "little change"
        time_result = time_result or {}
        analytics = time_result.get("analytics", {})
        em = Embed(
            title=f"⏭️ Advance {period_label} → {snapshot['date']}",
            description=(
                f"The simulated market moved from **{previous_snapshot['date']}** to **{snapshot['date']}** "
                f"({market_days} market days). Period {result_label}: **${period_change:+,.2f}**."
            ),
            color=color,
        )
        em.add_field(
            name="Portfolio result",
            value=(
                f"Net worth: **${snapshot['net_worth']:,.2f}**\nPeriod change: **${period_change:+,.2f}**\n"
                f"Unrealized P&L: **${snapshot['unrealized_pnl']:+,.2f}**\nRealized P&L: **${realized_pnl:+,.2f}**"
            ),
            inline=False,
        )
        em.add_field(
            name="Cash received",
            value=(
                f"Dividends: **${int(time_result.get('dividend_credit', 0)):,}** • "
                f"cash interest: **${int(time_result.get('interest_credit', 0)):,}**\n"
                f"Cash after income: **${snapshot['cash']:,.2f}**"
            ),
            inline=False,
        )
        split_events = time_result.get("split_events", [])
        if split_events:
            em.add_field(
                name="Stock splits",
                value="\n".join(
                    f"• **{event['symbol']} {event['ratio']:g}:1** — {event['quantity_before']:.4f} → {event['quantity_after']:.4f} units; underlying value unchanged"
                    for event in split_events
                )[:1024],
                inline=False,
            )
        if analytics and not policy.beginner:
            risk_adjusted = analytics.get("risk_adjusted_return")
            risk_text = f"{float(risk_adjusted):+.2f}" if risk_adjusted is not None else "not available"
            em.add_field(
                name="Benchmark, inflation, and path risk",
                value=(
                    f"Portfolio return: **{analytics.get('nominal_return', 0.0) * 100:+.2f}%** • benchmark: **{analytics.get('benchmark_return', 0.0) * 100:+.2f}%**\n"
                    f"Maximum drawdown: **{abs(analytics.get('max_drawdown', 0.0)) * 100:.2f}%** — largest peak-to-trough decline\n"
                    f"Annualized volatility: **{analytics.get('annualized_volatility', 0.0) * 100:.2f}%** — variation in returns, not a certain loss\n"
                    f"Risk-adjusted return: **{risk_text}** — excess return per unit of volatility\n"
                    f"Inflation-adjusted return: **{analytics.get('real_return', 0.0) * 100:+.2f}%** — estimated change in purchasing power"
                ),
                inline=False,
            )
        if policy.guided_examples:
            em.add_field(name="Guided example", value=guided_example("portfolio", language), inline=False)
        em.description = (em.description or "") + "\n\n" + personalization_note(policy, language)
        em.set_footer(text="Advancing time does not buy or sell assets • weekends are skipped automatically")
        return em
    if period_change > 0.005:
        result_label = "กำไรในช่วงที่ข้าม"
        result_icon = "📈"
        color = discord.Color.green()
    elif period_change < -0.005:
        result_label = "ขาดทุนในช่วงที่ข้าม"
        result_icon = "📉"
        color = discord.Color.red()
    else:
        result_label = "มูลค่าแทบไม่เปลี่ยน"
        result_icon = "➖"
        color = discord.Color.light_grey()

    em = Embed(
        title=f"⏭️ ข้ามเวลา {period_label} → {snapshot['date']}",
        description=(
            f"ตลาดจำลองเดินจาก **{previous_snapshot['date']}** ไปยัง "
            f"**{snapshot['date']}** ({market_days} วันตลาด)\n"
            f"{result_icon} {result_label}: **${period_change:+,.2f}**"
        ),
        color=color,
    )
    em.add_field(
        name="ผลของพอร์ตตอนนี้",
        value=(
            f"มูลค่ารวม: **${snapshot['net_worth']:,.2f}**\n"
            f"การเปลี่ยนแปลงช่วงนี้: **${period_change:+,.2f}**\n"
            f"กำไร/ขาดทุนที่ยังไม่ขาย: "
            f"**${snapshot['unrealized_pnl']:+,.2f}**\n"
            f"กำไร/ขาดทุนที่ขายแล้ว: **${realized_pnl:+,.2f}**"
        ),
        inline=False,
    )
    position_lines = []
    previous_positions = {
        position["symbol"]: position
        for position in previous_snapshot["positions"]
    }
    for position in snapshot["positions"]:
        previous_position = previous_positions.get(position["symbol"], {})
        previous_price = float(
            previous_position.get("price", position["price"])
        )
        period_pct = (
            (position["price"] - previous_price) / previous_price * 100.0
            if previous_price > 0
            else 0.0
        )
        if period_pct > 0.005:
            movement = "เพิ่มขึ้น"
            icon = "▲"
        elif period_pct < -0.005:
            movement = "ลดลง"
            icon = "▼"
        else:
            movement = "คงที่"
            icon = "•"
        position_lines.append(
            f"{icon} **{position['symbol']}** ${position['price']:,.2f} "
            f"({movement} {period_pct:+.2f}% ในช่วงนี้) • "
            f"คงค้าง ${position['unrealized_pnl']:+,.2f}"
        )
    if position_lines and not policy.beginner:
        em.add_field(
            name="การเคลื่อนไหวของสินทรัพย์",
            value=_fit_lines(
                position_lines,
                1024,
                omitted_template="… อีก {count} สถานะ (ดูรายละเอียดในภาพรวมพอร์ต)",
            ),
            inline=False,
        )
    time_result = time_result or {}
    analytics = time_result.get("analytics", {})
    dividend_credit = int(time_result.get("dividend_credit", 0))
    interest_credit = int(time_result.get("interest_credit", 0))
    split_events = time_result.get("split_events", [])
    em.add_field(
        name="💵 เงินสดที่ได้รับระหว่างข้ามเวลา",
        value=(
            f"เงินปันผลเข้าบัญชี: **${dividend_credit:,}** "
            f"จาก {len(time_result.get('dividend_events', []))} รายการ\n"
            f"ดอกเบี้ยเงินสดเข้าบัญชี: **${interest_credit:,}**\n"
            f"เงินสดหลังรับรายได้: **${snapshot['cash']:,.2f}**"
        ),
        inline=False,
    )
    if split_events and not policy.beginner:
        split_lines = [
            (
                f"• **{event['symbol']} {event['ratio']:g}:1** — "
                f"{event['quantity_before']:.4f} → {event['quantity_after']:.4f} หน่วย; "
                f"มูลค่าอ้างอิง ${event['value_before']:,.2f} → "
                f"${event['value_after']:,.2f}"
            )
            for event in split_events
        ]
        em.add_field(
            name="✂️ การแตกหุ้น",
            value=(
                "\n".join(split_lines)[:1024]
                + "\nจำนวนหน่วยและราคาต่อหน่วยเปลี่ยน แต่มูลค่าพื้นฐานไม่เปลี่ยนจากการแตกหุ้นเอง"
            )[:1024],
            inline=False,
        )
    if analytics and not policy.beginner:
        risk_adjusted = analytics.get("risk_adjusted_return")
        risk_adjusted_text = (
            f"{float(risk_adjusted):+.2f}"
            if risk_adjusted is not None
            else "ยังคำนวณไม่ได้"
        )
        em.add_field(
            name="📊 เทียบดัชนีและอธิบายความเสี่ยง",
            value=(
                f"ผลตอบแทนพอร์ต: **{analytics.get('nominal_return', 0.0) * 100:+.2f}%**\n"
                f"ดัชนีตลาดกว้างจำลอง: **{analytics.get('benchmark_return', 0.0) * 100:+.2f}%**\n"
                f"ผลต่างพอร์ตกับดัชนี: **{analytics.get('benchmark_relative_return', 0.0) * 100:+.2f}%**\n"
                f"Drawdown สูงสุด: **{abs(analytics.get('max_drawdown', 0.0)) * 100:.2f}%** — "
                "การลดลงมากสุดจากจุดสูงสุดระหว่างทาง\n"
                f"Volatility ต่อปี: **{analytics.get('annualized_volatility', 0.0) * 100:.2f}%** — "
                "ความแกว่งของผลตอบแทน ไม่ใช่โอกาสขาดทุนที่แน่นอน\n"
                f"ผลตอบแทนปรับความเสี่ยง: **{risk_adjusted_text}** — "
                "ผลตอบแทนส่วนเกินต่อความผันผวน; ใช้เปรียบเทียบกระบวนการ ไม่ใช่พยากรณ์"
            ),
            inline=False,
        )
    if analytics and int(market_days) >= 21 and not policy.beginner:
        em.add_field(
            name="🧺 ผลหลังหักเงินเฟ้อ",
            value=(
                f"ผลตอบแทนตัวเลข: **{analytics.get('nominal_return', 0.0) * 100:+.2f}%**\n"
                f"เงินเฟ้อสะสมจำลอง: **{analytics.get('inflation_rate', 0.0) * 100:.2f}%**\n"
                f"ผลตอบแทนจริง: **{analytics.get('real_return', 0.0) * 100:+.2f}%**\n"
                "ผลตอบแทนจริงประมาณการว่ากำลังซื้อเปลี่ยนเท่าใดหลังราคาสินค้าเพิ่มขึ้น"
            ),
            inline=False,
        )
    condition_counts = time_result.get("condition_counts", {})
    if condition_counts and not policy.beginner:
        condition_text = " • ".join(
            f"{MARKET_CONDITIONS[key]['thai']} {days} วัน"
            for key, days in condition_counts.items()
            if key in MARKET_CONDITIONS
        )
        scope_events = (
            len(time_result.get("market_events", [])),
            len(time_result.get("company_events", [])),
        )
        em.add_field(
            name="🌍 ภาวะและขอบเขตเหตุการณ์",
            value=(
                f"{condition_text}\n"
                f"เหตุการณ์ระดับตลาด **{scope_events[0]}** • "
                f"เหตุการณ์เฉพาะบริษัท **{scope_events[1]}**\n"
                "เหตุการณ์บริษัทอาจสวนทางกับตลาด ส่วนบริษัทในกลุ่มเกี่ยวข้องมีปัจจัยร่วมแต่ยังมีผลเฉพาะตัว"
            ),
            inline=False,
        )
    em.add_field(
        name="สิ่งที่ควรรู้",
        value=(
            "ราคาสินทรัพย์ยังเป็น **กำไร/ขาดทุนที่ยังไม่ขาย** แต่เงินปันผลและดอกเบี้ย "
            "ถูกเพิ่มเป็นเงินสดแล้ว การข้ามเวลาไม่ซื้อหรือขายสินทรัพย์ "
            "เปิด `/portfolio` แล้วกด **ขาย** เมื่อต้องการรับรู้ผลจริงในบัญชีจำลอง"
        ),
        inline=False,
    )
    if policy.guided_examples:
        em.add_field(name="ตัวอย่างนำทาง", value=guided_example("portfolio", language), inline=False)
    em.description = (em.description or "") + "\n\n" + personalization_note(policy, language)
    em.set_footer(
        text=(
            "เลือกช่วงเวลาเดิมหรือช่วงเวลาใหม่เพื่อจำลองต่อ • "
            "วันเสาร์และวันอาทิตย์จะถูกข้ามอัตโนมัติ"
        )
    )
    return em


