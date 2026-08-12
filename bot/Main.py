import os, asyncio, random, re
from datetime import datetime, timezone
from io import BytesIO
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt

import discord
from discord.ext import commands
from discord import Interaction, File, Embed, app_commands
from discord.errors import Forbidden, NotFound, HTTPException
from openai import OpenAI
from . import Admin_Audit

# --- local modules ---
from .User_Data import (
    load_or_create_store,
    get_user_money,
    set_user_money,
    get_user_stats,
    get_all_users,
    set_experience_level,
    complete_onboarding,
    get_learning_progress,
    record_quiz_attempt,
    record_learning_activity,
    get_daily_missions,
    get_achievement_progress,
    get_portfolio_state,
    save_portfolio_trade,
    get_user_preferences,
    set_user_preference,
    set_ranking_visibility,
    reset_user_preferences,
    adjust_user_money,
    set_student_learning_state,
    reset_student_learning,
    reset_student_portfolio,
    reset_student_simulation,
    reset_student_all,
    set_active_guild_id,
    save_trade_reflection,
    record_lesson_open,
    set_learning_goal,
    record_lesson_assessment,
    record_capstone_assessment,
    get_server_settings,
    set_server_settings,
    choose_archived_portfolio,
)
from .Invest_Logic import (
    generate_news,
    Scenario,
    generate_tip_and_reason,
)
from .Model_Util import resolve_model
from .Config import load_startup_config
from .Commands import (
    LearningCommandTree,
    configure_command_runtime,
    enforce_onboarding_gate,
    inspect_command_tree,
)
from .Permissions import PermissionService
from .Portfolio_Interactions import PortfolioInteractionService
from .Simulation_Interactions import SimulationInteractionService
from .Administrative_Controls import collect_admin_health, admin_health_embed
from .Error_Handling import InteractionErrorReporter, StructuredEventLogger
from .Views_Modals import (
    AdminOwnedView,
    ErrorHandledModal,
    ErrorHandledView,
    FileAdminOwnedView,
    OwnedView,
    configure_view_runtime,
)
from .RAG_Chat import answer_investing_question
from .RAG_Store import (
    get_knowledge_governance_status,
    rebuild_index,
    validate_citation_links,
)
from .RAG_Quality import (
    category_label,
    open_incorrect_answer_reviews,
    open_unanswered_submissions,
    recent_rag_quality_events,
    record_rag_answer_feedback,
    record_rag_query_event,
    record_unanswered_question_submission,
    summarize_rag_quality,
)
from .Daily_News import (
    refresh_daily_news_real,
    load_today_news,
    seconds_until_next_refresh,
    generate_daily_news,
)
from .Learning_Content import (
    LESSONS,
    GLOSSARY,
    GLOSSARY_ENGLISH,
    CURRICULUM_GROUPS,
    TUTORIAL_PAGES,
    TUTORIAL_PAGES_EN,
    TUTORIAL_CHECKPOINTS,
    LEARNING_GOALS,
    goal_related_lessons,
    learning_goal_label,
    curriculum_group_text,
    lesson_numbers_for_group,
    lesson_terms,
    lesson_text,
)
from .Command_Center import (
    CATEGORIES,
    CATEGORY_BY_ID,
    COMMAND_BY_NAME,
    commands_for_category,
    find_command,
    search_commands,
    validate_command_coverage,
)
from .Paper_Portfolio import (
    ASSETS,
    PortfolioError,
    benchmark_quote,
    buy_asset,
    market_snapshot,
    portfolio_monthly_statement,
    portfolio_snapshot,
    sell_asset,
)
from .Market_Realism import MARKET_CONDITIONS
from .Market_Content import asset_content
from .Accessibility import (
    CORE_PREFERENCE_KEYS,
    DISPLAY_PREFERENCE_KEYS,
    PREFERENCE_DEFINITIONS,
    preference_definition,
    preference_option,
)
from .Privacy_Communication import (
    deletion_consequences_text,
    export_preview_summary,
    privacy_summary_embed_fields,
    public_ranking_confirm_text,
    public_response_confirm_text,
    rag_external_ai_disclosure,
)
from .Accessibility_Journey import (
    chart_extended_alternative,
    chart_short_alternative,
    daily_path_table,
    direction_status,
    limit_embed_fields,
    page_indicator,
    prefers_compact,
    prefers_reduced_motion,
    simplify_explanation as make_simpler_explanation,
    status_word,
    CHART_COLORS,
)
from .Localization import normalize_language, tr
from .Discord_Localization import DiscordCatalogTranslator
from .Personalization import (
    PersonalizationPolicy,
    assessment_prompt_prefix,
    compact_text,
    experience_label,
    formula_explanation,
    guided_example,
    personalization_note,
    personalization_policy,
    reading_label,
)
from .Simulation_Learning import (
    analysis_access_notice,
    beginner_view_title,
    detail_view_title,
    fictional_data_label,
    luck_vs_process_reminder,
    movement_timeline,
    plain_cost_explanations,
    pre_decision_checklist,
    reasoning_comparison,
    scenario_vs_portfolio_text,
)
from .Trade_Journal import (
    DEFAULT_BUY_REASON,
    DEFAULT_RISK_PLAN,
    DEFAULT_SELL_REASON,
    REFLECTION_CHANGE_LABELS,
    normalize_trade_journal,
    process_outcome_message,
    record_buy_journal,
    record_sell_journal,
)
from .Portfolio_Risk import analyze_portfolio_risk
from .Learning_Dashboard import (
    build_learning_dashboard,
    student_learning_metrics,
)
from .Learning_Leaderboard import (
    LEADERBOARD_CATEGORIES,
    build_learning_leaderboard,
)
from .Learning_Assessment import (
    CAPSTONE_QUESTIONS,
    learning_state,
    normalize_assessment_record,
)
from .Progression import bangkok_date_key
from .Beta_Feedback import (
    FeedbackError,
    record_beta_feedback,
    recent_beta_feedback,
    summarize_beta_feedback,
)
from .Interaction_Safety import (
    claim_interaction_async,
    consume_rate_limit_async,
)
from .Async_Offload import run_blocking
from .Scale_Config import load_scale_config
from .Alerts import recover_stale_jobs, recent_unrecovered_alerts
from .Object_Storage import resolve_chart_path
from .Data_Management import (
    backup_database_if_due,
    delete_personal_data,
    export_personal_data,
    export_personal_data_bytes,
    purge_expired_data,
)
from .Admin_Audit import (
    record_admin_audit_entry,
    recent_admin_audit_entries,
)

# ------------------- env -------------------
PROJECT_ROOT = Path(__file__).resolve().parents[1]
STARTUP_CONFIG, STARTUP_VALIDATION = load_startup_config(PROJECT_ROOT)
TOKEN = STARTUP_CONFIG.bot_token
TYPHOON_KEY = STARTUP_CONFIG.typhoon_key
TYPHOON_MODEL_ENV = STARTUP_CONFIG.typhoon_model
NEWS_REFRESH_HHMM = STARTUP_CONFIG.news_refresh_hhmm
NEWS_HH, NEWS_MM = STARTUP_CONFIG.news_hour, STARTUP_CONFIG.news_minute

AI = None
MODEL_ID = TYPHOON_MODEL_ENV
store_path = load_or_create_store()

DATA_DIR = PROJECT_ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
ADMIN_AUDIT_PATH = Admin_Audit.ADMIN_AUDIT_PATH
GUILD_ROLE_CONFIG_PATH = DATA_DIR / "guild_roles.json"
BOT_ADMIN_FILE = PROJECT_ROOT / "config" / "BOT_ADMINS.txt"

# ------------------- bot identity -------------------
BOT_NAME = "Invest Learning Bot"
BOT_VERSION = "0.49.0-beta"
BOT_RELEASE_NAME = "Feature Freeze — Privacy, Restructure, Analytics"
QUANTITY_DISPLAY_EPSILON = 1e-8
BOT_ADMIN_ROLE_NAME = "Invest Bot Admin"
STUDENT_ROLE_NAME = "Invest Student"

PERMISSIONS = PermissionService(
    role_config_path=GUILD_ROLE_CONFIG_PATH,
    administrator_file=BOT_ADMIN_FILE,
    administrator_role_name=BOT_ADMIN_ROLE_NAME,
    student_role_name=STUDENT_ROLE_NAME,
)
PORTFOLIO_INTERACTIONS = PortfolioInteractionService(store_path)
SIMULATION_INTERACTIONS = SimulationInteractionService(store_path)
STRUCTURED_LOGGER = StructuredEventLogger(DATA_DIR / "application_events.jsonl")

CATEGORY_ENGLISH_COPY = {
    "getting_started": (
        "Getting Started & Help",
        "Meet the bot, adjust settings, and begin as a new learner.",
    ),
    "learning": (
        "Learning & Progress",
        "Lessons, missions, investing terms, and learning achievements.",
    ),
    "simulation": (
        "Simulation & Market",
        "Practice decisions with fictional companies and simulated money.",
    ),
    "knowledge": (
        "Research & Knowledge",
        "Grounded questions, Fictional News Lab practice headlines, and approved learning sources.",
    ),
    "community": (
        "Profile & Community",
        "Personal statistics, progress, and server comparisons.",
    ),
    "administration": (
        "Administration",
        "File-authorized tools for students, roles, data, and the RAG system.",
    ),
}

COMMAND_ENGLISH_COPY = {
    "help": ("Open the Command Center", "Browse commands by category, open detailed guides, or send private closed-beta feedback."),
    "about": ("Learn what the bot is", "Read the bot's mission, educational features, safety notice, and version."),
    "settings": ("Adjust language and accessibility", "Choose English or Thai, reading detail, charts or text, reply privacy, and public-ranking visibility."),
    "start": ("Join as an Invest Student", "Receive the Student role and complete the five-step beginner tutorial."),
    "learn": ("Open lessons and progress", "Choose any lesson, optionally mark a learning purpose, resume an unfinished lesson, or open ℹ️ Info for a private guide."),
    "portfolio": ("Manage a simulated portfolio", "Trade fractional units, review risk, fast-forward time, or open ℹ️ Info for P&L details."),
    "simulate": ("Run a five-day scenario", "Practice Buy, Stay in Cash, or Need More Information and use ℹ️ Info to understand exposure and outcomes."),
    "research": ("Open the Research Center", "Ask versioned, reviewed questions, inspect source status, privately rate answers, or open clearly separated Fictional News Lab practice headlines."),
    "dashboard": ("Administer students and data", "File-authorized admins can manage student data, inspect RAG weak areas and unanswered categories, validate citations, and review safety guidance."),
    "profile": ("View learning progress", "Review lessons, reflections, risk planning, diversification, participation, and the learning-first leaderboard. Simulated net worth is an optional entertainment view."),
}
COMMAND_ENGLISH_COPY["portfolio"] = (
    "Manage and reflect on a simulated portfolio",
    "Trade fractional units, reconcile P&L sources, inspect allocation and stress tests, open an optional monthly statement, and privately reflect.",
)
COMMAND_ENGLISH_COPY["simulate"] = (
    "Run a five-day decision scenario",
    "Practice Buy, Stay in Cash, or Need More Information with market, sector, and company events; an optional seed gives every learner the same exercise.",
)


# --- Extracted Discord UI packages ---
from .embeds import settings as embeds_settings
from .embeds import command_center as embeds_command_center
from .embeds import learning as embeds_learning
from .embeds import portfolio as embeds_portfolio
from .embeds import research as embeds_research
from .embeds import administration as embeds_administration
from .embeds import profile as embeds_profile
from .views import settings as views_settings
from .views import command_center as views_command_center
from .views import research as views_research
from .views import profile as views_profile
from .portfolio import ui as portfolio_ui
from .administration import ui as administration_ui
from .learning import ui as learning_ui
from .simulation import ui as simulation_ui
from . import ui_runtime

# ------------------- discord -------------------
# Least-privilege intents: guild metadata only. Learning progress is global and
# does not require the privileged members intent for enrollment or leaderboards.
intents = discord.Intents.none()
intents.guilds = True


bot = commands.Bot(
    command_prefix="=",
    intents=intents,
    help_command=None,
    tree_cls=LearningCommandTree,
)

# ------------------- helpers -------------------
async def safe_followup(interaction: Interaction, **kwargs):
    private_response = bool(kwargs.get("ephemeral", False))
    view = kwargs.get("view")
    # discord.py 2.7 distinguishes an omitted view from ``view=None`` when
    # creating a response. Passing None makes the library call
    # ``None.is_finished()``. Keep explicit None only for edit operations.
    if view is None:
        kwargs.pop("view", None)
    try:
        if interaction.response.is_done():
            kwargs.setdefault("wait", True)
            message = await interaction.followup.send(**kwargs)
        else:
            await interaction.response.send_message(**kwargs)
            message = (
                await interaction.original_response()
                if view is not None
                else None
            )
        if view is not None and message is not None:
            view.message = message
        return message
    except NotFound:
        if private_response:
            return None
        kwargs.pop("ephemeral", None)
        kwargs.pop("wait", None)
        message = await interaction.channel.send(**kwargs)
        if view is not None:
            view.message = message
        return message
    except HTTPException:
        return None


def interaction_language(interaction: Interaction) -> str:
    """Resolve interface language without allowing preference failures to break UI."""
    try:
        preferences = get_user_preferences(
            interaction.user.id,
            interaction.user.name,
            store_path,
        )
        return normalize_language(preferences.get("language"))
    except Exception:
        return "english"


def stored_user_language(user_id: int, username: str) -> str:
    """Resolve a saved language for views created outside an interaction callback."""
    try:
        return normalize_language(
            get_user_preferences(user_id, username, store_path).get("language")
        )
    except Exception:
        return "english"


def personalized_preferences(user_id: int, username: str) -> dict:
    """Return saved display preferences together with the independent experience mode."""
    preferences = get_user_preferences(user_id, username, store_path)
    progress = get_learning_progress(user_id, username, store_path)
    return {
        **preferences,
        "experience_level": progress.get("experience_level", "beginner"),
    }


def user_personalization(user_id: int, username: str) -> PersonalizationPolicy:
    preferences = personalized_preferences(user_id, username)
    return personalization_policy(
        preferences.get("experience_level"),
        preferences.get("reading_mode"),
    )


def append_recovery_footer(
    embed: Embed,
    language: str,
    command: str,
) -> Embed:
    """Add a compact, screen-reader-friendly expired-control recovery action."""
    recovery = tr(
        "controls_recovery_footer",
        language,
        command=command.lstrip("/"),
    )
    current = getattr(getattr(embed, "footer", None), "text", None)
    embed.set_footer(text=f"{current} • {recovery}" if current else recovery)
    return embed


async def claim_discord_interaction(interaction: Interaction) -> bool:
    """Ignore a duplicate Discord delivery before any callback can mutate data."""
    interaction_id = getattr(interaction, "id", None)
    if interaction_id is None:
        return True
    data = getattr(interaction, "data", None) or {}
    action = "interaction"
    if isinstance(data, dict):
        action = str(data.get("name") or data.get("custom_id") or action)
    accepted = await claim_interaction_async(
        interaction_id,
        guild_id=getattr(interaction.guild, "id", None),
        user_id=getattr(interaction.user, "id", None),
        action=action,
    )
    if accepted:
        return True
    await safe_followup(
        interaction,
        content=tr("action_already_received", interaction_language(interaction)),
        ephemeral=True,
    )
    return False


async def consume_user_rate_limit(
    interaction: Interaction,
    action: str,
    *,
    limit: int,
    window_seconds: int,
) -> bool:
    guild_id = int(getattr(interaction.guild, "id", 0) or 0)
    user_id = int(getattr(interaction.user, "id", 0) or 0)
    result = await consume_rate_limit_async(
        f"user:{guild_id}:{user_id}",
        action,
        limit=limit,
        window_seconds=window_seconds,
    )
    if result["allowed"]:
        return True
    try:
        language = get_user_preferences(
            user_id,
            interaction.user.name,
            store_path,
        )["language"]
    except Exception:
        language = "english"
    await safe_followup(
        interaction,
        content=(
            f"ใช้งานส่วนนี้ถี่เกินไป โปรดลองอีกครั้งใน {result['retry_after']} วินาที"
            if language == "thai"
            else f"This feature is being used too quickly. Try again in {result['retry_after']} seconds."
        ),
        ephemeral=True,
    )
    return False


ERROR_REPORTER = InteractionErrorReporter(
    bot_version=BOT_VERSION,
    language_for=interaction_language,
    send_private=safe_followup,
    structured_logger=STRUCTURED_LOGGER,
)


async def send_interaction_error_id(
    interaction: Interaction,
    error: Exception,
    component: object | None = None,
) -> str:
    return await ERROR_REPORTER.report(interaction, error, component)


on_app_command_error = ERROR_REPORTER.install(bot.tree)


load_guild_role_config = PERMISSIONS.load_role_config
save_guild_role_config = PERMISSIONS.save_role_config
configured_role_id = PERMISSIONS.configured_role_id
management_role = PERMISSIONS.management_role
is_discord_administrator = PERMISSIONS.is_discord_administrator
load_bot_admin_ids = PERMISSIONS.load_administrator_ids
is_bot_admin = PERMISSIONS.is_bot_administrator
is_student_member = PERMISSIONS.is_student
has_bot_command_access = PERMISSIONS.has_command_access
managed_student = PERMISSIONS.managed_student

configure_view_runtime(
    activate_guild=set_active_guild_id,
    claim_interaction=claim_discord_interaction,
    report_error=send_interaction_error_id,
    send_private=safe_followup,
    interaction_language=interaction_language,
    is_administrator=is_bot_admin,
)


async def ensure_management_roles(
    guild: discord.Guild,
) -> tuple[discord.Role, discord.Role]:
    bot_member = guild.me
    if (
        bot_member is None
        or not bot_member.guild_permissions.manage_roles
    ):
        raise PermissionError(
            "บอตต้องมีสิทธิ์ Manage Roles ก่อนสร้างหรือกำหนดบทบาท"
        )

    admin_role = management_role(guild, BOT_ADMIN_ROLE_NAME)
    if admin_role is None:
        admin_role = discord.utils.get(guild.roles, name=BOT_ADMIN_ROLE_NAME)
        if admin_role is None:
            admin_role = await guild.create_role(
                name=BOT_ADMIN_ROLE_NAME,
                color=discord.Color.dark_red(),
                hoist=True,
                mentionable=False,
                reason="Invest Learning Bot administrator role",
            )

    student_role = management_role(guild, STUDENT_ROLE_NAME)
    if student_role is None:
        student_role = discord.utils.get(guild.roles, name=STUDENT_ROLE_NAME)
        if student_role is None:
            student_role = await guild.create_role(
                name=STUDENT_ROLE_NAME,
                color=discord.Color.blue(),
                hoist=False,
                mentionable=False,
                reason="Invest Learning Bot student role",
            )

    config = load_guild_role_config()
    config[str(guild.id)] = {
        "admin_role_id": admin_role.id,
        "student_role_id": student_role.id,
    }
    save_guild_role_config(config)
    return admin_role, student_role


async def assign_student_role(member: discord.Member) -> tuple[discord.Role, bool]:
    """Create/adopt the Student role and assign it during /start."""
    _, student_role = await ensure_management_roles(member.guild)
    if student_role in member.roles:
        return student_role, False
    await member.add_roles(
        student_role,
        reason="Self-enrolled through /start",
    )
    return student_role, True


async def onboarding_command_gate(interaction: Interaction) -> bool:
    return await enforce_onboarding_gate(
        interaction,
        has_access=has_bot_command_access,
        send_private=safe_followup,
        student_role_name=STUDENT_ROLE_NAME,
        language=interaction_language(interaction),
    )


configure_command_runtime(
    activate_guild=set_active_guild_id,
    claim_interaction=claim_discord_interaction,
    onboarding_gate=onboarding_command_gate,
)


async def sync_bot_admin_display_role(
    guild: discord.Guild,
    admin_role: discord.Role | None = None,
) -> dict[str, int]:
    """Mirror file-authorized admins into the display-only Discord role."""
    if admin_role is None:
        admin_role, _ = await ensure_management_roles(guild)
    allowed_ids = load_bot_admin_ids()
    added = 0
    removed = 0
    for member in guild.members:
        if member.bot:
            continue
        should_have_role = member.id in allowed_ids
        has_role = admin_role in member.roles
        if should_have_role and not has_role:
            await member.add_roles(
                admin_role,
                reason="Synchronized from BOT_ADMINS.txt",
            )
            added += 1
        elif has_role and not should_have_role:
            await member.remove_roles(
                admin_role,
                reason="Removed from BOT_ADMINS.txt allowlist",
            )
            removed += 1
    return {"added": added, "removed": removed}


def record_admin_audit(
    interaction: Interaction,
    student_id: int | None,
    student_name: str | None,
    action: str,
    details: dict | None = None,
) -> None:
    entry = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "guild_id": getattr(interaction.guild, "id", None),
        "admin_id": interaction.user.id,
        "admin_name": str(interaction.user),
        "student_id": student_id,
        "student_name": student_name,
        "action": action,
        "details": details or {},
    }
    Admin_Audit.ADMIN_AUDIT_PATH = Path(ADMIN_AUDIT_PATH)
    record_admin_audit_entry(entry)


def recent_admin_audit(
    limit: int = 10,
    guild_id: int | None = None,
) -> list[dict]:
    Admin_Audit.ADMIN_AUDIT_PATH = Path(ADMIN_AUDIT_PATH)
    return recent_admin_audit_entries(limit, guild_id=guild_id)


def _file_from_path(path: str) -> File | None:
    try:
        resolved = resolve_chart_path(path)
        with open(resolved, "rb") as f:
            buf = BytesIO(f.read())
        buf.seek(0)
        return File(buf, filename=os.path.basename(resolved))
    except Exception:
        return None


def _analysis_fee(difficulty: int, bankroll: int) -> int:
    """Information access is free; kept for compatibility with older call sites."""
    del difficulty, bankroll
    return 0


def _clip_text(value: object, limit: int) -> str:
    """Bound generated copy without splitting a final word when possible."""
    if int(limit) <= 0:
        return ""
    text = str(value or "").strip()
    if len(text) <= limit:
        return text
    shortened = text[: max(1, limit - 1)].rsplit(" ", 1)[0].rstrip()
    return (shortened or text[: max(1, limit - 1)]).rstrip() + "…"


def _fit_embed_total(embed: Embed, *, total_limit: int = 5900) -> Embed:
    """Trim the description so the embed stays inside Discord's 6,000-char total.

    Field, title, and footer text is kept intact; only the free-form description
    is shortened, because it is the least structured part of the screen.
    """
    footer_text = str(getattr(embed.footer, "text", "") or "")
    fixed = len(str(embed.title or "")) + len(footer_text)
    fixed += sum(
        len(str(field.name or "")) + len(str(field.value or ""))
        for field in embed.fields
    )
    room = max(120, total_limit - fixed)
    description = str(embed.description or "")
    if len(description) > room:
        embed.description = _clip_text(description, room)
    return embed


def _fit_lines(
    lines: list[str],
    limit: int,
    *,
    omitted_template: str = "… {count} more",
) -> str:
    """Fit complete list rows inside a Discord text limit with an omission count."""
    return _fit_lines_with_count(
        lines,
        limit,
        omitted_template=omitted_template,
    )[0]


def _fit_lines_with_count(
    lines: list[str],
    limit: int,
    *,
    omitted_template: str = "… {count} more",
) -> tuple[str, int]:
    """Return bounded rows and the number of complete source rows displayed."""
    clean_lines = [str(line).strip() for line in lines if str(line).strip()]
    if not clean_lines:
        return "—", 0
    full_text = "\n".join(clean_lines)
    if len(full_text) <= limit:
        return full_text, len(clean_lines)

    visible: list[str] = []
    for index, line in enumerate(clean_lines):
        remaining = len(clean_lines) - index - 1
        suffix = omitted_template.format(count=remaining) if remaining else ""
        candidate = "\n".join([*visible, line, suffix] if suffix else [*visible, line])
        if len(candidate) > limit:
            omitted = len(clean_lines) - len(visible)
            suffix = omitted_template.format(count=omitted)
            candidate = "\n".join([*visible, suffix])
            fitted = candidate if len(candidate) <= limit else _clip_text(candidate, limit)
            return fitted, len(visible)
        visible.append(line)

    return "\n".join(visible), len(visible)


EXPERIENCE_LABELS = {
    "beginner": "มือใหม่",
    "familiar": "เคยลองมาบ้าง",
    "experienced": "มีประสบการณ์",
    "returning": "ผู้เล่นเดิม",
}


async def send_guild_introduction(guild: discord.Guild) -> bool:
    """Send a compact install acknowledgement, or stay silent per server settings."""
    from .User_Data import get_server_settings

    settings = get_server_settings(guild.id)
    mode = settings.get("join_acknowledgement", "compact")
    if mode == "silent":
        return False
    if mode == "full":
        description = (
            f"**{guild.name}** can use Invest Learning Bot with zero setup.\n"
            "Learners run `/start` on their own. Progress stays private and follows "
            "them across servers. Optional: `/server-settings`."
        )
    else:
        description = (
            f"Installed in **{guild.name}**. Learners can `/start` immediately — "
            "no Student role or admin setup required. Optional: `/server-settings`."
        )
    embed = Embed(
        title="Invest Learning Bot",
        description=description,
        color=discord.Color.blurple(),
    )
    embed.set_footer(text="Simulated money only • Not financial advice")
    candidate_channels = []
    if guild.system_channel is not None:
        candidate_channels.append(guild.system_channel)
    candidate_channels.extend(
        channel
        for channel in guild.text_channels
        if channel not in candidate_channels
    )

    member = guild.me
    for channel in candidate_channels:
        if member is not None:
            permissions = channel.permissions_for(member)
            if not permissions.send_messages or not permissions.embed_links:
                continue
        try:
            await channel.send(embed=embed)
            return True
        except HTTPException:
            continue
    return False


def generate_outcome_graph(
    csv_path: str,
    pct_move: float,
    company: str,
    sector: str,
    fallback_png_path: str,
    daily_returns: list[float] | None = None,
) -> str:
    """
    Create a fast-forward graph using the actual simulated daily market path.

    If an older caller does not provide daily returns, build a short fallback
    path that reaches pct_move over five business days.
    - On any failure, falls back to the original PNG.
    """
    try:
        df = pd.read_csv(csv_path)
        if "Date" in df.columns:
            df["Date"] = pd.to_datetime(df["Date"])
        else:
            df["Date"] = pd.date_range("2020-01-01", periods=len(df), freq="B")
        df = df.sort_values("Date")

        tail_n = min(80, len(df))
        base = df.tail(tail_n).copy()

        last_date = base["Date"].iloc[-1]
        last_price = float(base["Close"].iloc[-1])

        path_returns = list(daily_returns or [])
        if not path_returns:
            magnitude = min(0.12, max(-0.12, pct_move))
            path_returns = [
                (1.0 + magnitude) ** (1.0 / 5.0) - 1.0
                for _ in range(5)
            ]

        horizon = len(path_returns)
        future_dates = pd.bdate_range(
            start=last_date + pd.offsets.BDay(1),
            periods=horizon,
        )
        future_prices = []
        simulated_price = last_price
        for day_return in path_returns:
            simulated_price *= 1.0 + float(day_return)
            future_prices.append(simulated_price)

        future_df = pd.DataFrame({"Date": future_dates, "Close": future_prices})

        plt.figure(figsize=(10, 5))
        plt.plot(
            base["Date"],
            base["Close"],
            label="Historical (solid)",
            linewidth=1.8,
            color=CHART_COLORS["historical"],
        )
        plt.plot(
            [last_date, *future_df["Date"].tolist()],
            [last_price, *future_df["Close"].tolist()],
            linestyle="--",
            linewidth=2.0,
            marker="o",
            markersize=4,
            color=CHART_COLORS["simulated"],
            label=f"Simulated {horizon}-day path (dashed)",
        )
        plt.axvline(last_date, color=CHART_COLORS["watermark"], linestyle=":", alpha=0.7)
        plt.title(f"{company} — {sector} (Simulated Market Path · FICTIONAL DATA)")
        plt.xlabel("Date")
        plt.ylabel("Price")
        plt.legend()
        plt.grid(alpha=0.35, linestyle="-")
        ax = plt.gca()
        ax.text(
            0.98,
            0.02,
            "FICTIONAL DATA",
            transform=ax.transAxes,
            fontsize=8,
            color=CHART_COLORS["watermark"],
            alpha=0.9,
            ha="right",
            va="bottom",
            fontweight="bold",
        )
        plt.tight_layout()

        out_path = csv_path.replace(".csv", "_outcome.png")
        plt.savefig(out_path)
        plt.close()
        return out_path
    except Exception:
        # fallback to original graph if anything goes wrong
        try:
            plt.close()
        except Exception:
            pass
        return fallback_png_path

# ------------------- background news refresh -------------------
async def news_refresher_loop():
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            await run_blocking(refresh_daily_news_real, AI, MODEL_ID, DATA_DIR)
        except Exception as exc:
            STRUCTURED_LOGGER.exception("news_refresh_failed", exc)
        delay = seconds_until_next_refresh(NEWS_HH, NEWS_MM)
        await asyncio.sleep(max(60, delay))


async def storage_maintenance_loop():
    """Create verified daily backups and enforce documented retention."""
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            await run_blocking(backup_database_if_due, max_age_hours=24)
            await run_blocking(purge_expired_data)
            try:
                from .RAG_Store import monitor_source_freshness

                await run_blocking(monitor_source_freshness, True)
            except Exception as exc:
                STRUCTURED_LOGGER.exception("rag_freshness_monitor_failed", exc)
            try:
                from .Diagnostic_Traces import DiagnosticTraceStore

                store = DiagnosticTraceStore(DATA_DIR / "diagnostic_traces.jsonl")
                await run_blocking(store.purge_expired)
            except Exception as exc:
                STRUCTURED_LOGGER.exception("diagnostic_purge_failed", exc)
        except Exception as exc:
            STRUCTURED_LOGGER.exception("storage_maintenance_failed", exc)
        await asyncio.sleep(3600)


async def scale_recovery_loop():
    """Re-queue crashed worker jobs; log unrecovered alerts without blocking learners."""
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            recovered = await run_blocking(recover_stale_jobs, older_than_seconds=300.0)
            if recovered:
                STRUCTURED_LOGGER.log(
                    "warning",
                    "stale_jobs_requeued",
                    recovered=recovered,
                    instance_id=load_scale_config().instance_id,
                )
            open_alerts = await run_blocking(recent_unrecovered_alerts, 5)
            if open_alerts:
                STRUCTURED_LOGGER.log(
                    "warning",
                    "unrecovered_alerts_present",
                    count=len(open_alerts),
                    alert_types=[item.get("alert_type") for item in open_alerts],
                )
        except Exception as exc:
            STRUCTURED_LOGGER.exception("scale_recovery_failed", exc)
        await asyncio.sleep(60)

# ------------------- views -------------------


@bot.event
async def on_ready():
    if not getattr(bot, "_catalog_translator_installed", False):
        await bot.tree.set_translator(DiscordCatalogTranslator())
        bot._catalog_translator_installed = True
    if not getattr(bot, "_command_tree_synced", False):
        await bot.tree.sync()
        bot._command_tree_synced = True
    command_health = inspect_command_tree(bot.tree, validate_command_coverage)
    if not command_health.healthy:
        STRUCTURED_LOGGER.log(
            "warning",
            "command_coverage_incomplete",
            undocumented=command_health.undocumented,
            unavailable=command_health.unavailable,
        )
    if not getattr(bot, "_news_loop_started", False):
        bot._news_loop_started = True
        bot.loop.create_task(news_refresher_loop())
        await bot.change_presence(status=discord.Status.invisible)
    if not getattr(bot, "_storage_loop_started", False):
        bot._storage_loop_started = True
        bot.loop.create_task(storage_maintenance_loop())
    if not getattr(bot, "_scale_recovery_started", False):
        bot._scale_recovery_started = True
        bot.loop.create_task(scale_recovery_loop())
    scale = load_scale_config()
    STRUCTURED_LOGGER.log(
        "info",
        "bot_ready",
        bot_version=BOT_VERSION,
        registered_commands=len(command_health.registered),
        guild_count=len(bot.guilds),
        instance_id=scale.instance_id,
        infra_backend=("postgresql" if scale.uses_postgres_infra else "sqlite"),
        object_storage=scale.object_storage_backend,
    )
    print(f"------- {BOT_NAME} v{BOT_VERSION} Started -------")


@bot.event
async def on_guild_join(guild: discord.Guild):
    await send_guild_introduction(guild)

# ------------------- commands -------------------
async def help_command_autocomplete(
    interaction: Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    include_admin = is_bot_admin(interaction.user)
    language = interaction_language(interaction)
    return [
        app_commands.Choice(
            name=(
                f"/{command.name} — {_command_copy(command, language)[0]}"
            )[:100],
            value=command.name,
        )
        for command in search_commands(current, limit=25)
        if include_admin or not command.admin_only
    ]


@bot.tree.command(
    name="help",
    description=app_commands.locale_str(
        "Open the Command Center to browse every bot command",
        key="command_help_description",
    ),
)
@app_commands.describe(
    command=app_commands.locale_str(
        "A command name or old alias, such as portfolio, research, or invest",
        key="option_help_command",
    )
)
@app_commands.autocomplete(command=help_command_autocomplete)
async def command_center(
    interaction: Interaction,
    command: str | None = None,
):
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    private = prefers_private(preferences)
    language = preferences["language"]
    include_admin = is_bot_admin(interaction.user)
    view = CommandCenterView(
        interaction.user.id,
        interaction.user.name,
        include_admin,
        language,
    )
    if not command:
        embed = command_center_overview_embed(include_admin, language)
    else:
        entry = find_command(command)
        if entry is None or (entry.admin_only and not include_admin):
            embed = command_center_overview_embed(include_admin, language)
            suggestions = [
                item
                for item in search_commands(command, limit=5)
                if include_admin or not item.admin_only
            ]
            suggestion_text = (
                ", ".join(f"`/{item.name}`" for item in suggestions)
                if suggestions
                else (
                    "ไม่พบคำสั่งใกล้เคียง"
                    if language == "thai"
                    else "No similar command found"
                )
            )
            embed.add_field(
                name=(
                    f"ไม่พบคำสั่ง “{command[:60]}”"
                    if language == "thai"
                    else f"Command “{command[:60]}” was not found"
                ),
                value=(
                    f"คำสั่งที่อาจต้องการ: {suggestion_text}"
                    if language == "thai"
                    else f"You may want: {suggestion_text}"
                ),
                inline=False,
            )
        else:
            embed = command_detail_embed(
                entry.name,
                include_admin,
                language,
            )
    await safe_followup(
        interaction,
        embed=embed,
        view=view,
        ephemeral=private,
    )


@bot.tree.command(
    name="about",
    description=app_commands.locale_str(
        "View the bot overview, purpose, features, and version",
        key="command_about_description",
    ),
)
async def about_bot(interaction: Interaction):
    guild_name = interaction.guild.name if interaction.guild else None
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    await safe_followup(
        interaction,
        embed=bot_introduction_embed(guild_name, preferences["language"]),
        ephemeral=prefers_private(preferences),
    )


@bot.tree.command(
    name="settings",
    description=app_commands.locale_str(
        "Choose language, chart display, reading style, and privacy",
        key="command_settings_description",
    ),
)
async def accessibility_settings(interaction: Interaction):
    from .commands.settings import build_settings_payload

    payload = build_settings_payload(
        user_id=interaction.user.id,
        username=interaction.user.name,
        personalized_preferences=personalized_preferences,
        settings_embed=accessibility_settings_embed,
        settings_view=AccessibilitySettingsView,
    )
    await safe_followup(
        interaction,
        embed=payload["embed"],
        view=payload["view"],
        ephemeral=True,
    )


@bot.tree.command(
    name="server-settings",
    description=app_commands.locale_str(
        "Optional server defaults for join messages and leaderboards",
        key="command_server_settings_description",
    ),
)
@app_commands.describe(
    join_acknowledgement=app_commands.locale_str(
        "compact (default), silent, or full",
        key="option_server_join_acknowledgement",
    ),
    public_leaderboard=app_commands.locale_str(
        "Enable the opt-in learning board in this server (off by default)",
        key="option_server_public_leaderboard",
    ),
)
@app_commands.choices(
    join_acknowledgement=[
        app_commands.Choice(name="compact", value="compact"),
        app_commands.Choice(name="silent", value="silent"),
        app_commands.Choice(name="full", value="full"),
    ]
)
async def server_settings_command(
    interaction: Interaction,
    join_acknowledgement: app_commands.Choice[str] | None = None,
    public_leaderboard: bool | None = None,
):
    language = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )["language"]
    guild = interaction.guild
    if guild is None:
        await safe_followup(
            interaction,
            content=tr("server_only", language),
            ephemeral=True,
        )
        return
    member = interaction.user
    can_manage = bool(
        getattr(getattr(member, "guild_permissions", None), "manage_guild", False)
        or is_bot_admin(member)
    )
    if not can_manage:
        await safe_followup(
            interaction,
            content=tr("server_settings_permission", language),
            ephemeral=True,
        )
        return
    updates = {}
    if join_acknowledgement is not None:
        updates["join_acknowledgement"] = join_acknowledgement.value
    if public_leaderboard is not None:
        updates["public_leaderboard"] = public_leaderboard
    settings = (
        set_server_settings(guild.id, updates)
        if updates
        else get_server_settings(guild.id)
    )
    em = Embed(
        title=tr("server_settings_title", language),
        description=tr("server_settings_description", language),
        color=discord.Color.blurple(),
    )
    em.add_field(
        name=tr("server_settings_join_name", language),
        value=str(settings.get("join_acknowledgement", "compact")),
        inline=True,
    )
    em.add_field(
        name=tr("server_settings_leaderboard_name", language),
        value=(
            tr("status_complete", language)
            if settings.get("public_leaderboard", False)
            else tr("status_incomplete", language)
        ),
        inline=True,
    )
    em.set_footer(text=tr("server_settings_footer", language))
    await safe_followup(interaction, embed=em, ephemeral=True)


@bot.tree.command(
    name="start",
    description=app_commands.locale_str(
        "Join as a learner and begin the new-user tutorial",
        key="command_start_description",
    ),
)
async def start_learning(interaction: Interaction):
    user_id = interaction.user.id
    username = interaction.user.name
    preferences = get_user_preferences(user_id, username, store_path)
    private = prefers_private(preferences)
    language = preferences["language"]
    if interaction.guild is None or not isinstance(
        interaction.user,
        discord.Member,
    ):
        await safe_followup(
            interaction,
            content=tr("start_server_required", language),
            ephemeral=True,
        )
        return
    await interaction.response.defer(ephemeral=private, thinking=True)
    progress = get_learning_progress(user_id, username, store_path)
    money = get_user_money(user_id, username, store_path)
    role_status = tr("start_ready_status", language)

    status = tr(
        "start_replay_status" if progress["onboarding_complete"] else "start_new_status",
        language,
    )
    em = Embed(
        title=f"👋 {tr('start_title', language)}",
        description=tr(
            "start_description",
            language,
            role_status=role_status,
            status=status,
            money=money,
        ),
        color=discord.Color.blurple(),
    )
    em.add_field(
        name=tr("start_access_name", language),
        value=tr(
            "start_access_value",
            language,
            tutorial_status=tr(
                "status_complete" if progress["onboarding_complete"] else "status_incomplete",
                language,
            ),
        ),
        inline=False,
    )
    em.add_field(
        name=tr("start_experience_name", language),
        value=tr("start_experience_value", language),
        inline=False,
    )
    if not progress["onboarding_complete"]:
        for name, value in privacy_summary_embed_fields(language):
            em.add_field(name=name, value=value, inline=False)
        if progress.get("tutorial_started"):
            start_view = TutorialView(
                user_id,
                username,
                progress.get("experience_level", "beginner"),
                language,
                preferences.get("reading_mode", "simple"),
            )
            em.title = f"▶️ {tr('start_title', language)}"
            em.description = tr(
                "start_resume_description",
                language,
                page=int(progress.get("tutorial_page_index", 0)) + 1,
            )
            await safe_followup(
                interaction,
                embed=start_view._current_embed(),
                view=start_view,
                ephemeral=private,
            )
            return
        start_view = PrivacyOnboardingContinueView(user_id, username, language)
    else:
        start_view = ExperienceLevelView(user_id, username, language)
    em.set_footer(
        text=tr("simulation_disclaimer_footer", language)
    )
    await safe_followup(
        interaction,
        embed=em,
        view=start_view,
        ephemeral=private,
    )


@bot.tree.command(
    name="learn",
    description=app_commands.locale_str(
        "Open lessons and learning progress",
        key="command_learn_description",
    ),
)
async def learn(interaction: Interaction):
    user_id = interaction.user.id
    username = interaction.user.name
    preferences = get_user_preferences(user_id, username, store_path)
    private = prefers_private(preferences)
    progress = get_learning_progress(user_id, username, store_path)

    if not progress["onboarding_complete"]:
        if progress.get("tutorial_started"):
            tutorial = TutorialView(
                user_id,
                username,
                progress.get("experience_level", "beginner"),
                preferences["language"],
                preferences.get("reading_mode", "simple"),
            )
            await safe_followup(
                interaction,
                embed=tutorial._current_embed(),
                view=tutorial,
                ephemeral=private,
            )
            return
        em = Embed(
            title=f"🎓 {tr('learn_tutorial_title', preferences['language'])}",
            description=tr("learn_tutorial_description", preferences['language']),
            color=discord.Color.orange(),
        )
        await safe_followup(
            interaction,
            embed=em,
            view=ExperienceLevelView(
                user_id,
                username,
                preferences["language"],
            ),
            ephemeral=private,
        )
        return

    await safe_followup(
        interaction,
        embed=learning_path_embed(progress),
        view=LearningHomeView(user_id, username, progress),
        ephemeral=private,
    )


async def missions(interaction: Interaction):
    user_id = interaction.user.id
    username = interaction.user.name
    progress = get_learning_progress(user_id, username, store_path)
    if not progress["onboarding_complete"]:
        await safe_followup(
            interaction,
            content=tr("missions_tutorial_required", interaction_language(interaction)),
            ephemeral=True,
        )
        return

    snapshot = get_daily_missions(user_id, username, store_path)
    await safe_followup(
        interaction,
        embed=daily_missions_embed(snapshot),
        ephemeral=interaction_prefers_private(interaction),
    )


async def achievements(interaction: Interaction):
    progress = get_achievement_progress(
        interaction.user.id,
        interaction.user.name,
        store_path,
        lesson_goal=len(LESSONS),
    )
    await safe_followup(
        interaction,
        embed=achievements_embed(progress, interaction.user.name),
        ephemeral=interaction_prefers_private(interaction),
    )


async def lesson(interaction: Interaction, number: int | None = None):
    user_id = interaction.user.id
    username = interaction.user.name
    progress = get_learning_progress(user_id, username, store_path)

    if not progress["onboarding_complete"]:
        await safe_followup(
            interaction,
            content=tr("lessons_tutorial_required", interaction_language(interaction)),
            ephemeral=True,
        )
        return

    last_lesson = int(progress.get("last_learning_lesson", 0) or 0)
    lesson_number = number if number is not None else (last_lesson or 1)
    if lesson_number < 1 or lesson_number > len(LESSONS):
        await safe_followup(
            interaction,
            content=tr(
                "lesson_number_invalid",
                interaction_language(interaction),
                count=len(LESSONS),
            ),
            ephemeral=True,
        )
        return
    record_lesson_open(user_id, username, store_path, lesson_number)
    progress = get_learning_progress(user_id, username, store_path)

    await safe_followup(
        interaction,
        embed=lesson_embed(lesson_number, progress),
        view=LessonQuizView(user_id, username, lesson_number),
        ephemeral=interaction_prefers_private(interaction),
    )


async def glossary(interaction: Interaction, term: str | None = None):
    language = interaction_language(interaction)
    is_thai = language == "thai"
    glossary_entries = GLOSSARY if is_thai else GLOSSARY_ENGLISH
    query = (term or "").strip().lower()
    matches = [
        (name, definition)
        for name, definition in glossary_entries.items()
        if not query
        or query in name.lower()
        or query in definition.lower()
    ]

    if not matches:
        await safe_followup(
            interaction,
            content=tr("glossary_not_found", language, term=term),
            ephemeral=True,
        )
        return

    em = glossary_results_embed(matches, language)
    await safe_followup(
        interaction,
        embed=em,
        ephemeral=interaction_prefers_private(interaction),
    )


def glossary_results_embed(
    matches: list[tuple[str, str]],
    language: str = "english",
) -> Embed:
    """Render glossary matches without exceeding Discord's description limit."""
    language = normalize_language(language)
    rows = [f"**{name}**\n{definition}" for name, definition in matches]
    description, shown_count = _fit_lines_with_count(
        rows,
        4096,
        omitted_template=(
            "… อีก {count} คำ โปรดค้นหาให้เฉพาะเจาะจงขึ้น"
            if language == "thai"
            else "… {count} more terms; use a narrower search"
        ),
    )
    em = Embed(
        title=f"📚 {tr('glossary_title', language)}",
        description=description,
        color=discord.Color.dark_blue(),
    )
    footer_key = (
        "glossary_complete_footer"
        if shown_count == len(rows)
        else "glossary_partial_footer"
    )
    em.set_footer(text=tr(footer_key, language, shown=shown_count, total=len(rows)))
    return em


async def asset_symbol_autocomplete(
    interaction: Interaction,
    current: str,
) -> list[app_commands.Choice[str]]:
    language = interaction_language(interaction)
    query = (current or "").strip().lower()
    matches = [
        (asset, asset_content(asset, language))
        for asset in ASSETS
        if not query
        or query in asset.symbol.lower()
        or any(
            query in str(value).lower()
            for value in asset_content(asset, language).values()
        )
    ]
    return [
        app_commands.Choice(
            name=f"{asset.symbol} — {content['name']}"[:100],
            value=asset.symbol,
        )
        for asset, content in matches[:25]
    ]


async def paper_market(interaction: Interaction):
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    state = get_portfolio_state(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    await safe_followup(
        interaction,
        embed=market_overview_embed(
            market_snapshot(state["market_date"]),
            language=preferences["language"],
        ),
        view=PortfolioMarketView(
            interaction.user.id,
            interaction.user.name,
        ),
        ephemeral=prefers_private(preferences),
    )


@bot.tree.command(
    name="portfolio",
    description=app_commands.locale_str(
        "Open your persistent simulated portfolio",
        key="command_portfolio_description",
    ),
)
@app_commands.describe(
    user=app_commands.locale_str(
        "User whose portfolio to view; leave blank for yourself",
        key="option_portfolio_user",
    )
)
async def paper_portfolio(
    interaction: Interaction,
    user: discord.User | None = None,
):
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    progress = get_learning_progress(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    if not progress["onboarding_complete"]:
        await safe_followup(
            interaction,
            content=tr("portfolio_tutorial_required", preferences["language"]),
            ephemeral=True,
        )
        return
    target = user or interaction.user
    viewer_policy = user_personalization(
        interaction.user.id,
        interaction.user.name,
    )
    state = get_portfolio_state(target.id, target.name, store_path)
    snapshot = portfolio_snapshot(
        state["holdings"],
        state["cash"],
        state["market_date"],
        state,
    )
    portfolio_view = None
    if target.id == interaction.user.id:
        portfolio_view = PortfolioHubView(
            interaction.user.id,
            interaction.user.name,
        )
        embed = portfolio_hub_embed(
            snapshot,
            target.name,
            state["trade_count"],
            state["realized_pnl"],
            preferences["language"],
            viewer_policy,
        )
    else:
        embed = portfolio_overview_embed(
            snapshot,
            target.name,
            state["trade_count"],
            state["realized_pnl"],
            preferences["language"],
            viewer_policy,
        )
    await safe_followup(
        interaction,
        embed=embed,
        view=portfolio_view,
        ephemeral=prefers_private(preferences),
    )


async def portfolio_risk_check(interaction: Interaction):
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    state = get_portfolio_state(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    snapshot = portfolio_snapshot(
        state["holdings"],
        state["cash"],
        state["market_date"],
        state,
    )
    analysis = analyze_portfolio_risk(snapshot)
    risk_view = None
    if snapshot["positions"]:
        risk_view = PortfolioReviewView(
            interaction.user.id,
            interaction.user.name,
        )
    await safe_followup(
        interaction,
        embed=portfolio_risk_embed(
            analysis,
            interaction.user.name,
            state["market_date"],
            preferences["language"],
            user_personalization(
                interaction.user.id,
                interaction.user.name,
            ),
        ),
        view=risk_view,
        ephemeral=prefers_private(preferences),
    )


async def trade_journal(
    interaction: Interaction,
    symbol: str | None = None,
    status: app_commands.Choice[str] | None = None,
):
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    state = get_portfolio_state(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    snapshot = portfolio_snapshot(
        state["holdings"],
        state["cash"],
        state["market_date"],
        state,
    )
    await safe_followup(
        interaction,
        embed=trade_journal_embed(
            state["trade_journal"],
            snapshot,
            interaction.user.name,
            symbol,
            status.value if status else "all",
            preferences["language"],
        ),
        ephemeral=prefers_private(preferences),
    )


async def paper_buy(
    interaction: Interaction,
    symbol: str,
    amount: int,
    reason: str | None = None,
    risk_plan: str | None = None,
):
    language = interaction_language(interaction)
    progress = get_learning_progress(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    if not progress["onboarding_complete"]:
        await safe_followup(
            interaction,
            content=(
                "กรุณาจบบทแนะนำด้วย `/start` ก่อนสร้างพอร์ตจำลอง"
                if language == "thai"
                else "Complete the `/start` tutorial before creating a simulated portfolio."
            ),
            ephemeral=True,
        )
        return

    try:
        receipt = PORTFOLIO_INTERACTIONS.buy(
            interaction.user.id,
            interaction.user.name,
            symbol,
            amount,
            reason,
            risk_plan,
        )
    except PortfolioError as exc:
        await safe_followup(
            interaction,
            content=(
                f"ซื้อไม่สำเร็จ: {exc} โปรดตรวจสัญลักษณ์และจำนวนเงิน แล้วลอง `/portfolio` อีกครั้ง"
                if language == "thai"
                else f"The purchase could not be completed: {exc}. Check the symbol and amount, then try `/portfolio` again."
            ),
            ephemeral=True,
        )
        return
    await safe_followup(
        interaction,
        embed=trade_receipt_embed(receipt, language),
        view=PortfolioPostTradeView(
            interaction.user.id,
            interaction.user.name,
            language=language,
        ),
        ephemeral=interaction_prefers_private(interaction),
    )


async def paper_sell(
    interaction: Interaction,
    symbol: str,
    amount: int | None = None,
    reason: str | None = None,
):
    language = interaction_language(interaction)
    progress = get_learning_progress(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    if not progress["onboarding_complete"]:
        await safe_followup(
            interaction,
            content=(
                "กรุณาจบบทแนะนำด้วย `/start` ก่อนซื้อขายในพอร์ตจำลอง"
                if language == "thai"
                else "Complete the `/start` tutorial before trading in the simulated portfolio."
            ),
            ephemeral=True,
        )
        return

    normalized_symbol = str(symbol or "").strip().upper()
    portfolio_state = PORTFOLIO_INTERACTIONS.state(
        interaction.user.id,
        interaction.user.name,
    )
    held_position = portfolio_state.get("holdings", {}).get(normalized_symbol)
    if not held_position or float(held_position.get("quantity", 0.0)) <= 0:
        await safe_followup(
            interaction,
            content=(
                f"คุณขาย **{normalized_symbol or 'สินทรัพย์นี้'}** ไม่ได้ เพราะยังไม่ได้ถืออยู่ในพอร์ตจำลอง การขายเปิดให้เฉพาะสินทรัพย์ที่ถืออยู่เท่านั้น"
                if language == "thai"
                else f"You cannot sell **{normalized_symbol or 'this asset'}** because it is not currently owned in your simulated portfolio. Selling is available only for an existing holding."
            ),
            ephemeral=True,
        )
        return

    try:
        receipt = PORTFOLIO_INTERACTIONS.sell(
            interaction.user.id,
            interaction.user.name,
            normalized_symbol,
            amount,
            reason,
        )
    except PortfolioError as exc:
        await safe_followup(
            interaction,
            content=(
                f"ขายไม่สำเร็จ: {exc} โปรดตรวจสัญลักษณ์และจำนวน แล้วลอง `/portfolio` อีกครั้ง"
                if language == "thai"
                else f"The sale could not be completed: {exc}. Check the symbol and amount, then try `/portfolio` again."
            ),
            ephemeral=True,
        )
        return
    await safe_followup(
        interaction,
        embed=trade_receipt_embed(receipt, language),
        view=PortfolioPostTradeView(
            interaction.user.id,
            interaction.user.name,
            receipt.get("journal_ids", []),
            language,
        ),
        ephemeral=interaction_prefers_private(interaction),
    )


async def invest(
    interaction: Interaction,
    amount: int,
    scenario_seed: int | str | None = None,
):
    if int(amount) <= 0:
        await safe_followup(
            interaction,
            content=tr("error_amount_positive", interaction_language(interaction)),
            ephemeral=True,
        )
        return
    if not await consume_user_rate_limit(
        interaction,
        "ai_simulation",
        limit=3,
        window_seconds=60,
    ):
        return
    user_id = interaction.user.id
    username = interaction.user.name
    preferences = get_user_preferences(user_id, username, store_path)
    private = prefers_private(preferences)
    is_thai = preferences["language"] == "thai"
    text_only = (
        preferences["visual_mode"] == "text_only"
        or prefers_reduced_motion(preferences)
    )
    money = get_user_money(user_id, username, store_path)
    if money <= 0:
        await safe_followup(
            interaction,
            content=tr("error_simulation_no_cash", preferences["language"]),
            ephemeral=True,
        )
        return
    
    stats = get_user_stats(user_id, username, store_path)
    progress = get_learning_progress(user_id, username, store_path)
    policy = personalization_policy(
        progress.get("experience_level"),
        preferences.get("reading_mode"),
    )
    if not progress["onboarding_complete"]:
        em = Embed(
            title=(
                "🎓 เรียนวิธีใช้งานก่อนเริ่มลงทุน"
                if is_thai
                else "🎓 Complete the tutorial before simulating"
            ),
            description=(
                (
                    "ก่อนเข้าสถานการณ์เต็มรูปแบบ โปรดจบบทแนะนำสั้น ๆ เพื่อเรียนรู้ "
                    "การซื้อ การพักเงินสด การขอข้อมูลเพิ่ม และการควบคุมความเสี่ยง"
                )
                if is_thai
                else (
                    "Finish the tutorial to learn Buy, staying in cash, requesting evidence, "
                    "and controlling risk before entering a full scenario."
                )
            ),
            color=discord.Color.orange(),
        )
        await safe_followup(
            interaction,
            embed=em,
            view=ExperienceLevelView(
                user_id,
                username,
                preferences["language"],
            ),
            ephemeral=private,
        )
        return

    rounds = int(stats.get("rounds", 0))

    prepared = await run_blocking(
        SIMULATION_INTERACTIONS.prepare,
        ai_client=AI,
        model_id=MODEL_ID,
        money=money,
        rounds=rounds,
        requested_amount=amount,
        language=preferences["language"],
        scenario_seed=scenario_seed,
        experience_level=policy.experience_level,
    )
    graph = prepared.graph
    business = graph["business"]
    png_path = graph["png_path"]
    csv_path = graph["csv_path"]
    trend = prepared.trend
    scenario = prepared.scenario
    cap = prepared.position_limit
    invest_amount = prepared.requested_amount
    file_obj = None if text_only else _file_from_path(png_path)

    clamped_note = None
    if prepared.clamped:
        clamped_note = (
            f"หมายเหตุ: จำกัดการลงทุนสูงสุดไว้ที่ ${invest_amount:,}"
            if is_thai
            else f"Note: the maximum position for this scenario is ${invest_amount:,}."
        )

    portfolio_state = get_portfolio_state(user_id, username, store_path)
    holdings_count = len(portfolio_state.get("holdings") or {})

    view = InvestView(
        AI,
        MODEL_ID,
        user_id,
        username,
        money,
        scenario,
        store_path,
        invest_amount,
        trend,
        clamped_note,
        graph_png_path=png_path,
        graph_csv_path=csv_path,
        text_only=text_only,
        private=private,
        language=preferences["language"],
        experience_level=policy.experience_level,
        reading_mode=policy.reading_mode,
        position_limit=cap,
        business=business,
        holdings_count=holdings_count,
    )
    # The chart image and its "Chart in text" alternative are managed together
    # inside build_open_embed, so the attachment name must match the real file.
    view.image_attachment_name = file_obj.filename if file_obj else None
    em = view.build_open_embed()

    if file_obj:
        await safe_followup(
            interaction,
            embed=em,
            view=view,
            file=file_obj,
            ephemeral=private,
        )
    else:
        await safe_followup(
            interaction,
            embed=em,
            view=view,
            ephemeral=private,
        )

async def dailynews(interaction: Interaction):
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    private = prefers_private(preferences)
    items = load_today_news(DATA_DIR)
    if not items:
        try:
            items = await run_blocking(
                refresh_daily_news_real,
                AI,
                MODEL_ID,
                DATA_DIR,
            )
        except Exception:
            items = []
    if not items:
        await safe_followup(
            interaction,
            content=(
                "ยังสร้างสถานการณ์ข่าวสมมติไม่ได้ โปรดลองใหม่ภายหลัง"
                if preferences["language"] == "thai"
                else "Fictional practice headlines could not be generated. Please try again later."
            ),
            ephemeral=private,
        )
        return
    lines = [
        f"• **{it['headline']}** — {it['blurb']}  \n"
        f"`AI-generated fiction • no external source • {it['published'][:10]}`"
        for it in items
    ]
    separation_notice = (
        "⚠️ **ทุกหัวข้อด้านล่างเป็นเรื่องสมมติ ไม่มีแหล่งข่าวภายนอก และแยกจากคำตอบการศึกษาที่มีแหล่งอ้างอิง**\n\n"
        if preferences["language"] == "thai"
        else "⚠️ **Every item below is fictional, has no external news source, and is separate from sourced educational answers.**\n\n"
    )
    news_body = _fit_lines(
        lines[:10],
        max(1, 4096 - len(separation_notice)),
        omitted_template=(
            "… อีก {count} หัวข้อสมมติ"
            if preferences["language"] == "thai"
            else "… {count} more fictional items"
        ),
    )
    embed = Embed(
        title=(
            "🧪 ห้องปฏิบัติการข่าวสมมติ — ไม่ใช่ข่าวสด"
            if preferences["language"] == "thai"
            else "🧪 Fictional News Lab — not live news"
        ),
        description=separation_notice + news_body,
        color=discord.Color.dark_gold(),
    )
    embed.set_footer(
        text=(
            f"ห้องปฏิบัติการข่าวสมมติ • รอบ {NEWS_HH:02d}:{NEWS_MM:02d} น. • ไม่ใช้เป็นแหล่งอ้างอิง RAG"
            if preferences["language"] == "thai"
            else f"Fictional News Lab • {NEWS_HH:02d}:{NEWS_MM:02d} cycle • never a RAG citation"
        )
    )
    await safe_followup(interaction, embed=embed, ephemeral=private)


@bot.tree.command(
    name="simulate",
    description=app_commands.locale_str(
        "Start a five-day investment scenario with simulated money",
        key="command_simulate_description",
    ),
)
async def simulation_center(interaction: Interaction):
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    progress = get_learning_progress(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    if not progress["onboarding_complete"]:
        await safe_followup(
            interaction,
            content=(
                "กรุณาจบบทแนะนำด้วย `/start` ก่อนเริ่มสถานการณ์จำลอง 5 วัน"
                if preferences["language"] == "thai"
                else "Complete the `/start` tutorial before beginning a five-day simulation."
            ),
            ephemeral=True,
        )
        return
    await interaction.response.send_modal(
        InvestAmountModal(preferences["language"])
    )


@bot.tree.command(
    name="research",
    description=app_commands.locale_str(
        "Ask sourced questions, rate answers, and open Fictional News Lab",
        key="command_research_description",
    ),
)
async def research_center(interaction: Interaction):
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    await safe_followup(
        interaction,
        embed=research_hub_embed(preferences["language"]),
        view=ResearchHubView(interaction.user.id, preferences["language"]),
        ephemeral=prefers_private(preferences),
    )


@bot.tree.command(
    name="dashboard",
    description=app_commands.locale_str(
        "Administer learners, roles, data, and the knowledge system",
        key="command_dashboard_description",
    ),
)
@app_commands.guild_only()
@app_commands.default_permissions(administrator=True)
@app_commands.describe(
    student=app_commands.locale_str(
        "Learner report to open; leave blank for the overview",
        key="option_dashboard_student",
    )
)
async def learning_dashboard(
    interaction: Interaction,
    student: discord.Member | None = None,
):
    dashboard_preferences = personalized_preferences(
        interaction.user.id,
        interaction.user.name,
    )
    language = dashboard_preferences["language"]
    dashboard_policy = personalization_policy(
        dashboard_preferences.get("experience_level"),
        dashboard_preferences.get("reading_mode"),
    )
    is_thai = language == "thai"
    guild = interaction.guild
    if guild is None:
        await safe_followup(
            interaction,
            content=tr("server_only", language),
            ephemeral=True,
        )
        return
    if not is_bot_admin(interaction.user):
        await safe_followup(
            interaction,
            content=tr("file_admin_required", language),
            ephemeral=True,
        )
        return

    users = get_all_users(store_path)
    admin_role = management_role(guild, BOT_ADMIN_ROLE_NAME)
    admin_role_configured = (
        configured_role_id(guild, BOT_ADMIN_ROLE_NAME) is not None
    )
    student_role = management_role(guild, STUDENT_ROLE_NAME)
    student_role_configured = (
        configured_role_id(guild, STUDENT_ROLE_NAME) is not None
    )
    # Without the privileged members intent, learner reports use membership rows.
    server_rows = {
        user_id: {
            **row,
            "username": row.get("username") or str(user_id),
        }
        for user_id, row in users.items()
    }
    lesson_titles = [
        lesson["title"] if is_thai else lesson.get("short_title", lesson["title"])
        for lesson in LESSONS
    ]

    if student is not None:
        if student.bot:
            await safe_followup(
                interaction,
                content=(
                    "บอตไม่มีข้อมูลเส้นทางการเรียนสำหรับตรวจสอบ"
                    if is_thai
                    else "Bot accounts do not have a learning path to review."
                ),
                ephemeral=True,
            )
            return
        row = server_rows.get(student.id)
        if row is None:
            em = Embed(
                title=tr(
                    "student_report_title",
                    language,
                    name=student.display_name[:80],
                ),
                description=(
                    "สมาชิกคนนี้ยังไม่มีข้อมูลในระบบการเรียนของบอต "
                    "แนะนำให้เริ่มด้วย `/start`"
                    if is_thai
                    else "This member has no learning data yet. They can begin with `/start`."
                ),
                color=discord.Color.orange(),
            )
            append_recovery_footer(em, language, "dashboard")
        else:
            metrics = student_learning_metrics(
                student.id,
                row,
                lesson_titles,
                language=language,
            )
            em = learning_student_dashboard_embed(
                metrics,
                student.display_name,
                language,
                dashboard_policy.experience_level,
                dashboard_policy.reading_mode,
            )
        await safe_followup(
            interaction,
            embed=em,
            view=StudentDataControlView(
                interaction.user.id,
                student.id,
                student.name,
                language,
            ),
            ephemeral=True,
        )
        return

    snapshot = build_learning_dashboard(
        server_rows,
        server_rows.keys(),
        lesson_titles,
        language=language,
    )
    overview_embed = learning_dashboard_overview_embed(
        snapshot,
        guild.name,
        language,
        dashboard_policy.experience_level,
        dashboard_policy.reading_mode,
    )
    if is_thai:
        admin_role_status = (
            "ป้าย Bot Admin: **พร้อม**"
            if admin_role is not None
            else "Bot Admin: **ไม่พบบทบาทที่ตั้งค่าไว้**"
            if admin_role_configured
            else "Bot Admin: **ยังไม่ได้ตั้งค่า**"
        )
        learner_status = f"ผู้เรียนในเซิร์ฟเวอร์: **{len(server_rows)} คน**"
    else:
        admin_role_status = (
            "Bot Admin display role: **ready**"
            if admin_role is not None
            else "Bot Admin: **configured role was not found**"
            if admin_role_configured
            else "Bot Admin: **not configured**"
        )
        learner_status = f"Server learners: **{len(server_rows)} members**"
    missing_role_warning = (
        (
            "\nคำเตือน: บทบาท Bot Admin ที่ตั้งค่าไว้ถูกลบ"
            if is_thai
            else "\nWarning: the configured Bot Admin role was deleted."
        )
        if admin_role_configured and admin_role is None
        else ""
    )
    overview_embed.add_field(
        name="ระบบเซิร์ฟเวอร์" if is_thai else "Server system",
        value=(
            f"{admin_role_status} • {learner_status}"
            f"{missing_role_warning}\n"
            + (
                "บทบาท Student ไม่ได้ใช้สำหรับเข้าถึงคำสั่งแล้ว"
                if is_thai
                else "Student roles are optional and no longer gate command access."
            )
        ),
        inline=False,
    )
    await safe_followup(
        interaction,
        embed=overview_embed,
        view=AdminDashboardView(interaction.user.id, language),
        ephemeral=True,
    )

async def rebuildkb(interaction: Interaction):
    if not await consume_user_rate_limit(
        interaction,
        "admin_rag_rebuild",
        limit=2,
        window_seconds=3600,
    ):
        return
    await interaction.response.defer(ephemeral=True, thinking=True)
    try:
        files, rows = await run_blocking(rebuild_index)
        content = (
            f"สร้างดัชนีสำเร็จ: ชุดข้อมูล {files} ไฟล์ • ความรู้ที่มีเวอร์ชันและผ่านการทบทวน {rows} เรื่อง\n"
            "ใช้ Dashboard → RAG quality → ตรวจลิงก์อ้างอิง เพื่อยืนยันสถานะ URL แยกต่างหาก"
        )
    except Exception as exc:
        content = f"สร้างดัชนีไม่สำเร็จ: {str(exc)[:800]}"
    await safe_followup(interaction, content=content, ephemeral=True)

async def askinvest(interaction: Interaction, question: str):
    if not await consume_user_rate_limit(
        interaction,
        "rag_question",
        limit=6,
        window_seconds=60,
    ):
        return
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    private = prefers_private(preferences)
    is_thai = preferences["language"] == "thai"
    progress = get_learning_progress(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    rag_policy = personalization_policy(
        progress.get("experience_level", "beginner"),
        preferences.get("reading_mode", "simple"),
    )
    await interaction.response.defer(thinking=True, ephemeral=private)
    result = await run_blocking(
        answer_investing_question,
        AI,
        MODEL_ID,
        question,
        6,
        preferences["reading_mode"],
        preferences["language"],
        rag_policy.experience_level,
    )
    answer = result["answer"]
    refs = result["refs"]
    answer_category = result.get("category", "other")
    answer_event = None
    try:
        citation_report = result.get("citation_report") or {}
        answer_event = record_rag_query_event(
            guild_id=getattr(interaction.guild, "id", None),
            language=preferences["language"],
            question=question,
            hits=refs,
            answered=bool(result.get("answered")),
            failure_reason=result.get("failure_reason", ""),
            category=answer_category,
            latency_ms=int(result.get("latency_ms", 0) or 0),
            prompt_tokens=int(result.get("prompt_tokens", 0) or 0),
            completion_tokens=int(result.get("completion_tokens", 0) or 0),
            estimated_cost_usd=float(result.get("estimated_cost_usd", 0.0) or 0.0),
            citation_valid=(
                bool(citation_report.get("all_citations_supplied"))
                if citation_report
                else None
            ),
            reliability_reasons=result.get("reliability_reasons") or [],
        )
    except Exception:
        pass
    label = result.get(
        "refs_label",
        "อ้างอิง" if is_thai else "Sources",
    )
    generation_status = result.get("generation_status", "")
    em = Embed(
        title=(
            "💬 ครูการลงทุน (ฐานความรู้ที่ผ่านการทบทวน)"
            if is_thai
            else "💬 Investment Learning Tutor (reviewed knowledge base)"
        ),
        # Reserve room under Discord's 6,000-character aggregate embed limit
        # for citations, service status, category, personalization, and feedback.
        description=_clip_text(answer, 3000),
        color=(
            discord.Color.orange()
            if generation_status in {"service_unavailable", "timeout", "insufficient_evidence"}
            else discord.Color.blurple()
        ),
    )
    if generation_status in {"service_unavailable", "timeout"}:
        em.add_field(
            name="สถานะบริการ" if is_thai else "Service status",
            value=(
                (
                    "พบแหล่งความรู้แล้ว แต่บริการสร้างคำอธิบายหมดเวลา คำสั่งอื่นและข้อมูลที่บันทึกไว้ยังใช้งานได้ตามปกติ"
                    if generation_status == "timeout"
                    else "พบแหล่งความรู้แล้ว แต่บริการสร้างคำอธิบายไม่พร้อมใช้งานในขณะนี้ คำสั่งอื่นและข้อมูลที่บันทึกไว้ยังใช้งานได้ตามปกติ"
                )
                if is_thai
                else (
                    "Relevant knowledge was found, but the explanation service timed out. Other commands and saved data remain available."
                    if generation_status == "timeout"
                    else "Relevant knowledge was found, but the explanation service is temporarily unavailable. Other commands and saved data remain available."
                )
            ),
            inline=False,
        )
    if generation_status == "insufficient_evidence":
        em.add_field(
            name="ความน่าเชื่อถือของคำตอบ" if is_thai else "Answer reliability",
            value=(
                "ระบบเลือกยอมรับความไม่แน่นอนแทนคำตอบที่หลักฐานอ่อนหรืออ้างอิงไม่ครบ "
                f"({', '.join(result.get('reliability_reasons') or ['insufficient_evidence'])})"
                if is_thai
                else "The bot preferred admitting uncertainty over a weakly supported answer "
                f"({', '.join(result.get('reliability_reasons') or ['insufficient_evidence'])})."
            ),
            inline=False,
        )
    if refs:
        ref_lines = []
        for ref in refs[:10]:
            source = ref["source"]
            if ref.get("source_url"):
                source = f"[{source}]({ref['source_url']})"
            link_status = ref.get("link_status", "not_checked")
            link_labels = (
                {
                    "valid": "ตรวจลิงก์แล้ว",
                    "restricted": "ลิงก์มีข้อจำกัดการเข้าถึง",
                    "unavailable": "⚠️ ยังยืนยันลิงก์ไม่ได้ชั่วคราว",
                    "not_checked": "ยังไม่ได้ตรวจลิงก์",
                }
                if is_thai
                else {
                    "valid": "link validated",
                    "restricted": "link access restricted",
                    "unavailable": "⚠️ link temporarily unverified",
                    "not_checked": "link not checked",
                }
            )
            link_note = f" • {link_labels.get(link_status, link_status)}"
            ref_lines.append(
                f"[{ref['rank']}] {ref['title']} — {source}\n"
                f"v{ref.get('version', '1.0')} • reviewed {ref.get('reviewed_on', '—')}"
                f"{link_note}"
            )
        em.add_field(
            name=label, value="\n".join(ref_lines)[:1024], inline=False
        )
        try:
            mission_update = record_learning_activity(
                interaction.user.id,
                interaction.user.name,
                store_path,
                "question",
                lesson_goal=len(LESSONS),
            )
            reward_text = mission_reward_text(
                mission_update,
                "thai" if is_thai else "english",
            )
            if reward_text:
                em.add_field(
                    name=(
                        "🎯 ความก้าวหน้าการเรียน"
                        if is_thai
                        else "🎯 Learning progress"
                    ),
                    value=reward_text[:1024],
                    inline=False,
                )
        except Exception:
            pass
    em.add_field(
        name="หมวดคำถาม" if is_thai else "Question category",
        value=category_label(answer_category, preferences["language"]),
        inline=False,
    )
    em.add_field(
        name="มุมมองคำตอบ" if is_thai else "Answer view",
        value=personalization_note(rag_policy, preferences["language"]),
        inline=False,
    )
    if answer_event is not None:
        em.add_field(
            name="ให้คะแนนคำตอบแบบส่วนตัว" if is_thai else "Private answer feedback",
            value=(
                (
                    "ถ้าต้องการ ระบบรับส่งคำถามแบบทำความสะอาดเพื่อช่วยเติมคลังความรู้ "
                    "อีเมล เบอร์โทร URL และแท็กผู้ใช้จะถูกลบก่อนบันทึก"
                    if not result.get("answered")
                    else "เลือก **มีประโยชน์**, **ไม่ชัดเจน** หรือ **ไม่ถูกต้อง** ด้านล่าง "
                    "ระบบไม่เก็บข้อความคำถามหรือคำตอบในบันทึกคุณภาพ "
                    "ยกเว้นหมายเหตุสั้น ๆ ที่คุณส่งเมื่อรายงานว่าไม่ถูกต้อง"
                )
                if is_thai
                else (
                    "Optionally submit a sanitized unanswered question to help improve the knowledge base. "
                    "Emails, phone numbers, URLs, and user mentions are removed before storage."
                    if not result.get("answered")
                    else "Choose **Helpful**, **Unclear**, or **Incorrect** below. Quality telemetry stores neither the question nor answer text, "
                    "except an optional short note when you report Incorrect."
                )
            ),
            inline=False,
        )
    await safe_followup(
        interaction,
        embed=em,
        view=(
            RAGAnswerFeedbackView(
                interaction.user.id,
                answer_event["answer_id"],
                answer_category,
                preferences["language"],
                question=question,
                answered=bool(result.get("answered")),
                failure_reason=str(result.get("failure_reason", "")),
            )
            if answer_event is not None
            else None
        ),
        ephemeral=private,
    )

@bot.tree.command(
    name="profile",
    description=app_commands.locale_str(
        "View learning and simulated-investing statistics",
        key="command_profile_description",
    ),
)
@app_commands.describe(
    user=app_commands.locale_str(
        "User whose profile to view; leave blank for yourself",
        key="option_profile_user",
    )
)
async def profile(interaction: Interaction, user: discord.User | None = None):
    target = user or interaction.user
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    _ = get_user_money(target.id, target.name, store_path)
    stats = get_user_stats(target.id, target.name, store_path)
    learning_evidence = get_learning_progress(
        target.id,
        target.name,
        store_path,
    )
    evidence_counts = learning_evidence.get("assessment_counts", {})

    money = int(stats.get("money", 0))
    rounds = int(stats.get("rounds", 0))
    gain = int(stats.get("total_gain", 0))
    loss = int(stats.get("total_loss", 0))
    wins = int(stats.get("wins", 0))
    losses = int(stats.get("losses", 0))
    lesson_progress = int(stats.get("lesson_progress", 0))
    learning_xp = int(stats.get("learning_xp", 0))
    experience_level = stats.get("experience_level", "beginner")
    rag_questions = int(stats.get("rag_questions", 0))
    mission_days = int(stats.get("mission_days_completed", 0))
    paper_snapshot = portfolio_snapshot(
        stats.get("portfolio_holdings", {}),
        money,
        stats.get("portfolio_market_date"),
        stats,
    )
    portfolio_trades = int(stats.get("portfolio_trade_count", 0))
    journal_entries = normalize_trade_journal(
        stats.get("trade_journal", [])
    )
    active_journal_entries = sum(
        entry["status"] in {"open", "partial"}
        for entry in journal_entries
    )
    badge_progress = get_achievement_progress(
        target.id,
        target.name,
        store_path,
        lesson_goal=len(LESSONS),
    )
    total_trades = wins + losses
    net = gain - loss
    winrate = (wins / total_trades * 100.0) if total_trades > 0 else 0.0
    language = normalize_language(preferences.get("language"))
    is_thai = language == "thai"
    profile_policy = personalization_policy(
        get_learning_progress(
            interaction.user.id,
            interaction.user.name,
            store_path,
        ).get("experience_level", "beginner"),
        preferences.get("reading_mode"),
    )
    experience_label = (
        EXPERIENCE_LABELS.get(experience_level, "มือใหม่")
        if is_thai
        else {
            "beginner": "Beginner",
            "familiar": "Some experience",
            "experienced": "Experienced",
            "returning": "Returning learner",
        }.get(experience_level, "Beginner")
    )
    if is_thai:
        desc_lines = [
            f"เงินสดจำลอง: **${money:,}**",
            f"มูลค่าพอร์ตรวม: **${paper_snapshot['net_worth']:,.2f}** | สินทรัพย์ **{paper_snapshot['position_count']} รายการ** | ธุรกรรม **{portfolio_trades}**",
            f"สมุดบันทึก: **{len(journal_entries)} รายการ** | กำลังติดตาม **{active_journal_entries}**",
            f"รอบจำลองทั้งหมด: **{rounds}** | ชนะ **{wins}** | แพ้ **{losses}**",
            f"กำไรรวมจากดีลบวก: **${gain:,}** | ขาดทุนรวมจากดีลลบ: **${loss:,}**",
            f"ผลลัพธ์สุทธิ (กำไรลบขาดทุน): **${net:,}** | อัตราชนะ **{winrate:.1f}%**",
            f"เส้นทางการเรียน: **{lesson_progress}/{len(LESSONS)} บท** | **{learning_xp} XP**",
            f"หลักฐานการเรียน: เริ่มเรียน **{int(evidence_counts.get('introduced', 0))}** | ฝึกแล้ว **{int(evidence_counts.get('practiced', 0))}** | แสดงความเข้าใจ **{int(evidence_counts.get('demonstrated', 0))}** | ควรทบทวน **{int(evidence_counts.get('needs_review', 0))}**",
            f"ระดับประสบการณ์: **{experience_label}**",
            f"สถานการณ์จำลอง 5 วัน: **{rounds}** | คำถามจากคลังความรู้: **{rag_questions}**",
            f"ทำภารกิจครบ: **{mission_days} วัน** | เหรียญ: **{badge_progress['unlocked']}/{badge_progress['total']}**",
        ]
    else:
        desc_lines = [
            f"Simulated cash: **${money:,}**",
            f"Total portfolio value: **${paper_snapshot['net_worth']:,.2f}** | assets **{paper_snapshot['position_count']}** | trades **{portfolio_trades}**",
            f"Trade journal: **{len(journal_entries)} entries** | still tracking **{active_journal_entries}**",
            f"Completed simulation rounds: **{rounds}** | wins **{wins}** | losses **{losses}**",
            f"Total from positive trades: **${gain:,}** | total from negative trades: **${loss:,}**",
            f"Net result (gains minus losses): **${net:,}** | win rate **{winrate:.1f}%**",
            f"Learning path: **{lesson_progress}/{len(LESSONS)} lessons** | **{learning_xp} XP**",
            f"Learning evidence: Introduced **{int(evidence_counts.get('introduced', 0))}** | Practiced **{int(evidence_counts.get('practiced', 0))}** | Demonstrated **{int(evidence_counts.get('demonstrated', 0))}** | Needs review **{int(evidence_counts.get('needs_review', 0))}**",
            f"Experience level: **{experience_label}**",
            f"Five-day simulations: **{rounds}** | sourced knowledge questions: **{rag_questions}**",
            f"Mission days completed: **{mission_days}** | badges: **{badge_progress['unlocked']}/{badge_progress['total']}**",
        ]

    if profile_policy.beginner:
        desc_lines = [
            desc_lines[0],
            desc_lines[6],
            desc_lines[7],
        ]
    elif profile_policy.familiar:
        desc_lines = desc_lines[:8]

    em = Embed(
        title=tr("profile_title", language, name=target.name),
        description="\n".join(desc_lines)
        + "\n\n"
        + personalization_note(profile_policy, language),
        color=discord.Color.gold(),
    )
    em.add_field(
        name="อธิบายอัตราชนะ" if is_thai else "Win-rate explanation",
        value=formula_explanation("win_rate", profile_policy, language),
        inline=False,
    )
    if profile_policy.guided_examples:
        em.add_field(
            name="อ่านโปรไฟล์อย่างไร" if is_thai else "How to read this profile",
            value=guided_example("profile", language),
            inline=False,
        )
    append_recovery_footer(em, language, "profile")
    await safe_followup(
        interaction,
        embed=em,
        view=(
            ProfileHubView(
                interaction.user.id,
                interaction.user.name,
                language,
            )
            if target.id == interaction.user.id
            else None
        ),
        ephemeral=prefers_private(preferences),
    )

async def leaderboard(interaction: Interaction, category: str = "learning"):
    board, language, private = leaderboard_state(interaction, category)

    await safe_followup(
        interaction,
        embed=learning_leaderboard_embed(
            board,
            language,
            user_personalization(
                interaction.user.id,
                interaction.user.name,
            ),
        ),
        view=LeaderboardView(
            interaction.user.id,
            interaction.user.name,
            category,
            language,
        ),
        ephemeral=private,
    )

# ------------------- run -------------------

# Compatibility re-exports for tests and remaining Main handlers.
accessibility_settings_embed = embeds_settings.accessibility_settings_embed
COMPLEX_COMMAND_GUIDES = embeds_command_center.COMPLEX_COMMAND_GUIDES
complex_command_info_embed = embeds_command_center.complex_command_info_embed
command_center_overview_embed = embeds_command_center.command_center_overview_embed
command_category_embed = embeds_command_center.command_category_embed
command_detail_embed = embeds_command_center.command_detail_embed
bot_introduction_embed = embeds_command_center.bot_introduction_embed
_category_copy = embeds_command_center._category_copy
_command_copy = embeds_command_center._command_copy
prefers_private = embeds_command_center.prefers_private
interaction_prefers_private = embeds_command_center.interaction_prefers_private
# Keep command-center copy tables available to the extracted embed helpers.
embeds_command_center.CATEGORY_ENGLISH_COPY = CATEGORY_ENGLISH_COPY
embeds_command_center.COMMAND_ENGLISH_COPY = COMMAND_ENGLISH_COPY
tutorial_embed = embeds_learning.tutorial_embed
assessment_state_label = embeds_learning.assessment_state_label
localized_assessment_questions = embeds_learning.localized_assessment_questions
lesson_embed = embeds_learning.lesson_embed
learning_path_embed = embeds_learning.learning_path_embed
mission_reward_text = embeds_learning.mission_reward_text
daily_missions_embed = embeds_learning.daily_missions_embed
achievements_embed = embeds_learning.achievements_embed
learning_dashboard_overview_embed = embeds_learning.learning_dashboard_overview_embed
learning_student_dashboard_embed = embeds_learning.learning_student_dashboard_embed
research_hub_embed = embeds_research.research_hub_embed
research_topics_embed = embeds_research.research_topics_embed
portfolio_hub_embed = embeds_portfolio.portfolio_hub_embed
portfolio_section_embed = embeds_portfolio.portfolio_section_embed
market_overview_embed = embeds_portfolio.market_overview_embed
portfolio_overview_embed = embeds_portfolio.portfolio_overview_embed
portfolio_attribution_embed = embeds_portfolio.portfolio_attribution_embed
monthly_portfolio_statement_embed = embeds_portfolio.monthly_portfolio_statement_embed
portfolio_risk_embed = embeds_portfolio.portfolio_risk_embed
trade_receipt_embed = embeds_portfolio.trade_receipt_embed
trade_journal_embed = embeds_portfolio.trade_journal_embed
trade_reflection_embed = embeds_portfolio.trade_reflection_embed
time_skip_result_embed = embeds_portfolio.time_skip_result_embed
role_management_embed = embeds_administration.role_management_embed
student_admin_embed = embeds_administration.student_admin_embed
admin_audit_embed = embeds_administration.admin_audit_embed
beta_feedback_report_embed = embeds_administration.beta_feedback_report_embed
rag_quality_report_embed = embeds_administration.rag_quality_report_embed
leaderboard_state = embeds_profile.leaderboard_state
learning_leaderboard_embed = embeds_profile.learning_leaderboard_embed

PublicParticipationConfirmView = views_settings.PublicParticipationConfirmView
PrivacyOnboardingContinueView = views_settings.PrivacyOnboardingContinueView
ExportPreviewConfirmView = views_settings.ExportPreviewConfirmView
AccessibilityPreferenceSelect = views_settings.AccessibilityPreferenceSelect
DeletePersonalDataConfirmView = views_settings.DeletePersonalDataConfirmView
AccessibilitySettingsView = views_settings.AccessibilitySettingsView
AccessibilityDisplaySettingsView = views_settings.AccessibilityDisplaySettingsView
ExperienceSettingsView = views_settings.ExperienceSettingsView
ComplexCommandInfoButton = views_command_center.ComplexCommandInfoButton
CommandCategorySelect = views_command_center.CommandCategorySelect
BetaFeedbackModal = views_command_center.BetaFeedbackModal
CommandCenterView = views_command_center.CommandCenterView
FirstSimulationSurveyModal = simulation_ui.FirstSimulationSurveyModal
FirstSimulationSurveyView = simulation_ui.FirstSimulationSurveyView
SimulationResultSupportView = simulation_ui.SimulationResultSupportView
GlossarySearchModal = views_research.GlossarySearchModal
AskInvestModal = views_research.AskInvestModal
InvestAmountModal = views_research.InvestAmountModal
ResearchHubView = views_research.ResearchHubView
RAGIncorrectReviewModal = views_research.RAGIncorrectReviewModal
RAGUnansweredSubmitModal = views_research.RAGUnansweredSubmitModal
RAGAnswerFeedbackView = views_research.RAGAnswerFeedbackView
PortfolioTradeConfirmView = portfolio_ui.PortfolioTradeConfirmView
BuyTradeModal = portfolio_ui.BuyTradeModal
SellTradeModal = portfolio_ui.SellTradeModal
TradeReflectionModal = portfolio_ui.TradeReflectionModal
PortfolioTimeSkipView = portfolio_ui.PortfolioTimeSkipView
PortfolioHubView = portfolio_ui.PortfolioHubView
PortfolioMarketView = portfolio_ui.PortfolioMarketView
PortfolioTradeActionSelect = portfolio_ui.PortfolioTradeActionSelect
PortfolioTradeView = portfolio_ui.PortfolioTradeView
PortfolioReflectionSelect = portfolio_ui.PortfolioReflectionSelect
PortfolioJournalView = portfolio_ui.PortfolioJournalView
PortfolioReviewView = portfolio_ui.PortfolioReviewView
PortfolioPostTradeView = portfolio_ui.PortfolioPostTradeView
ProfileHubView = views_profile.ProfileHubView
LeaderboardCategorySelect = views_profile.LeaderboardCategorySelect
LeaderboardView = views_profile.LeaderboardView
RoleMemberSelect = administration_ui.RoleMemberSelect
RoleManagementView = administration_ui.RoleManagementView
StudentMemberSelect = administration_ui.StudentMemberSelect
StudentSelectionView = administration_ui.StudentSelectionView
MoneyAdjustmentModal = administration_ui.MoneyAdjustmentModal
SetLearningStateModal = administration_ui.SetLearningStateModal
StudentResetConfirmView = administration_ui.StudentResetConfirmView
StudentDataControlView = administration_ui.StudentDataControlView
RebuildKnowledgeConfirmView = administration_ui.RebuildKnowledgeConfirmView
RAGQualityReportView = administration_ui.RAGQualityReportView
AdminHealthView = administration_ui.AdminHealthView
AdminDashboardView = administration_ui.AdminDashboardView
ExperienceLevelView = learning_ui.ExperienceLevelView
TutorialPracticeButton = learning_ui.TutorialPracticeButton
TutorialCheckpointButton = learning_ui.TutorialCheckpointButton
TutorialView = learning_ui.TutorialView
AssessmentSession = learning_ui.AssessmentSession
AssessmentConfidenceView = learning_ui.AssessmentConfidenceView
AssessmentQuestionView = learning_ui.AssessmentQuestionView
AssessmentFeedbackView = learning_ui.AssessmentFeedbackView
AssessmentReflectionModal = learning_ui.AssessmentReflectionModal
LessonQuizView = learning_ui.LessonQuizView
CapstoneStartView = learning_ui.CapstoneStartView
CurriculumGroupSelect = learning_ui.CurriculumGroupSelect
LessonSelect = learning_ui.LessonSelect
LearningGoalSelect = learning_ui.LearningGoalSelect
LearningHomeView = learning_ui.LearningHomeView
SimulationChoiceConfirmView = simulation_ui.SimulationChoiceConfirmView
SimulationReasonModal = simulation_ui.SimulationReasonModal
InvestView = simulation_ui.InvestView
PaidAnalysisConfirmView = simulation_ui.PaidAnalysisConfirmView
NewsAnalysisView = simulation_ui.NewsAnalysisView


def configure_extracted_ui() -> None:
    """Bind runtime values and cross-links into extracted UI packages."""
    from . import ui_common

    modules = (
        embeds_settings,
        embeds_command_center,
        embeds_learning,
        embeds_portfolio,
        embeds_research,
        embeds_administration,
        embeds_profile,
        views_settings,
        views_command_center,
        views_research,
        views_profile,
        portfolio_ui,
        administration_ui,
        learning_ui,
        simulation_ui,
    )

    # Restore domain helpers that extraction stubs may have nulled out.
    for module in modules:
        for name in getattr(ui_common, "__all__", []):
            if hasattr(module, name) and hasattr(ui_common, name):
                setattr(module, name, getattr(ui_common, name))

    shared = {
        "store_path": store_path,
        "safe_followup": safe_followup,
        "interaction_language": interaction_language,
        "stored_user_language": stored_user_language,
        "personalized_preferences": personalized_preferences,
        "user_personalization": user_personalization,
        "prefers_private": prefers_private,
        "append_recovery_footer": append_recovery_footer,
        "PORTFOLIO_INTERACTIONS": PORTFOLIO_INTERACTIONS,
        "SIMULATION_INTERACTIONS": SIMULATION_INTERACTIONS,
        "BOT_VERSION": BOT_VERSION,
        "BOT_NAME": BOT_NAME,
        "BOT_RELEASE_NAME": BOT_RELEASE_NAME,
        "BOT_ADMIN_ROLE_NAME": BOT_ADMIN_ROLE_NAME,
        "STUDENT_ROLE_NAME": STUDENT_ROLE_NAME,
        "AI": AI,
        "MODEL_ID": MODEL_ID,
        "DATA_DIR": DATA_DIR,
        "LESSONS": LESSONS,
        "CURRICULUM_GROUPS": CURRICULUM_GROUPS,
        "CAPSTONE_QUESTIONS": CAPSTONE_QUESTIONS,
        "MARKET_CONDITIONS": MARKET_CONDITIONS,
        "ASSETS": ASSETS,
        "TUTORIAL_PAGES": TUTORIAL_PAGES,
        "TUTORIAL_PAGES_EN": TUTORIAL_PAGES_EN,
        "GLOSSARY": GLOSSARY,
        "GLOSSARY_ENGLISH": GLOSSARY_ENGLISH,
        "STRUCTURED_LOGGER": STRUCTURED_LOGGER,
        "PERMISSIONS": PERMISSIONS,
        "CATEGORY_ENGLISH_COPY": CATEGORY_ENGLISH_COPY,
        "COMMAND_ENGLISH_COPY": COMMAND_ENGLISH_COPY,
        "make_simpler_explanation": make_simpler_explanation,
        "chart_short_alternative": chart_short_alternative,
        "chart_extended_alternative": chart_extended_alternative,
        "daily_path_table": daily_path_table,
        "prefers_compact": prefers_compact,
        "prefers_reduced_motion": prefers_reduced_motion,
        "limit_embed_fields": limit_embed_fields,
        "status_word": status_word,
        "page_indicator": page_indicator,
        "direction_status": direction_status,
        "CHART_COLORS": CHART_COLORS,
        "fictional_data_label": fictional_data_label,
        "beginner_view_title": beginner_view_title,
        "detail_view_title": detail_view_title,
        "pre_decision_checklist": pre_decision_checklist,
        "scenario_vs_portfolio_text": scenario_vs_portfolio_text,
        "movement_timeline": movement_timeline,
        "plain_cost_explanations": plain_cost_explanations,
        "reasoning_comparison": reasoning_comparison,
        "luck_vs_process_reminder": luck_vs_process_reminder,
        "analysis_access_notice": analysis_access_notice,
        "guided_example": guided_example,
        "formula_explanation": formula_explanation,
        "process_outcome_message": process_outcome_message,
        "generate_outcome_graph": generate_outcome_graph,
        "_file_from_path": _file_from_path,
        "_fit_embed_total": _fit_embed_total,
        "_fit_lines": _fit_lines,
        "_fit_lines_with_count": _fit_lines_with_count,
        "_clip_text": _clip_text,
        "record_admin_audit": record_admin_audit,
        "is_bot_admin": is_bot_admin,
        "management_role": management_role,
        "admin_health_embed": admin_health_embed,
        "rag_external_ai_disclosure": rag_external_ai_disclosure,
        "validate_citation_links": validate_citation_links,
        "paper_buy": paper_buy,
        "paper_sell": paper_sell,
        "glossary": glossary,
        "profile": profile,
        "learning_dashboard": learning_dashboard,
        "learn": learn,
        "leaderboard": leaderboard,
        "askinvest": askinvest,
        "dailynews": dailynews,
        "invest": invest,
        "rebuildkb": rebuildkb,
        "consume_user_rate_limit": consume_user_rate_limit,
        "load_bot_admin_ids": load_bot_admin_ids,
        "EXPERIENCE_LABELS": EXPERIENCE_LABELS,
        "validate_command_coverage": validate_command_coverage,
        # Embeds / helpers that live in extracted packages (re-exported above).
        "accessibility_settings_embed": accessibility_settings_embed,
        "tutorial_embed": tutorial_embed,
        "lesson_embed": lesson_embed,
        "learning_path_embed": learning_path_embed,
        "assessment_state_label": assessment_state_label,
        "localized_assessment_questions": localized_assessment_questions,
        "mission_reward_text": mission_reward_text,
        "daily_missions_embed": daily_missions_embed,
        "achievements_embed": achievements_embed,
        "portfolio_hub_embed": portfolio_hub_embed,
        "portfolio_section_embed": portfolio_section_embed,
        "market_overview_embed": market_overview_embed,
        "time_skip_result_embed": time_skip_result_embed,
        "portfolio_attribution_embed": portfolio_attribution_embed,
        "portfolio_risk_embed": portfolio_risk_embed,
        "monthly_portfolio_statement_embed": monthly_portfolio_statement_embed,
        "trade_journal_embed": trade_journal_embed,
        "trade_reflection_embed": trade_reflection_embed,
        "trade_receipt_embed": trade_receipt_embed,
        "complex_command_info_embed": complex_command_info_embed,
        "command_center_overview_embed": command_center_overview_embed,
        "command_category_embed": command_category_embed,
        "bot_introduction_embed": bot_introduction_embed,
        "research_hub_embed": research_hub_embed,
        "rag_quality_report_embed": rag_quality_report_embed,
        "role_management_embed": role_management_embed,
        "student_admin_embed": student_admin_embed,
        "beta_feedback_report_embed": beta_feedback_report_embed,
        # View classes re-exported above.
        "AccessibilitySettingsView": AccessibilitySettingsView,
        "ExperienceLevelView": ExperienceLevelView,
        "TutorialView": TutorialView,
        "LearningHomeView": LearningHomeView,
        "ComplexCommandInfoButton": ComplexCommandInfoButton,
        "GlossarySearchModal": GlossarySearchModal,
        "AskInvestModal": AskInvestModal,
        "PortfolioHubView": PortfolioHubView,
        "PortfolioTradeConfirmView": PortfolioTradeConfirmView,
        "BuyTradeModal": BuyTradeModal,
        "SellTradeModal": SellTradeModal,
        "TradeReflectionModal": TradeReflectionModal,
        "InvestView": InvestView,
        "PaidAnalysisConfirmView": PaidAnalysisConfirmView,
        "SimulationChoiceConfirmView": SimulationChoiceConfirmView,
        "SimulationReasonModal": SimulationReasonModal,
        "FirstSimulationSurveyModal": FirstSimulationSurveyModal,
        "NewsAnalysisView": NewsAnalysisView,
        # Cross-package helpers that live in extracted UI modules.
        "show_portfolio_home": portfolio_ui.show_portfolio_home,
        "administrator_health_snapshot": administration_ui.administrator_health_snapshot,
        "leave_assessment": learning_ui.leave_assessment,
        "assessment_confidence_embed": learning_ui.assessment_confidence_embed,
        "assessment_question_embed": learning_ui.assessment_question_embed,
        "assessment_feedback_embed": learning_ui.assessment_feedback_embed,
        "capstone_intro_embed": learning_ui.capstone_intro_embed,
        "topics_to_review_embed": learning_ui.topics_to_review_embed,
    }
    for module in modules:
        for key, value in shared.items():
            if hasattr(module, key):
                setattr(module, key, value)

    # Keep ui_common command stubs in sync for any late star-imports.
    import bot.ui_common as ui_common_module

    for key in (
        "learn",
        "leaderboard",
        "askinvest",
        "dailynews",
        "invest",
        "rebuildkb",
        "glossary",
        "profile",
        "paper_buy",
        "paper_sell",
        "learning_dashboard",
        "consume_user_rate_limit",
        "load_bot_admin_ids",
    ):
        setattr(ui_common_module, key, shared[key])

    # Late command/handler hooks for modules that reference peer classes.
    views_settings.ExperienceLevelView = ExperienceLevelView
    views_command_center.AccessibilitySettingsView = AccessibilitySettingsView
    views_command_center.accessibility_settings_embed = accessibility_settings_embed
    views_command_center.BetaFeedbackModal = BetaFeedbackModal
    learning_ui.LearningHomeView = LearningHomeView
    learning_ui.ComplexCommandInfoButton = ComplexCommandInfoButton
    learning_ui.GlossarySearchModal = GlossarySearchModal
    portfolio_ui.ComplexCommandInfoButton = ComplexCommandInfoButton
    portfolio_ui.PortfolioHubView = PortfolioHubView
    portfolio_ui.BuyTradeModal = BuyTradeModal
    portfolio_ui.SellTradeModal = SellTradeModal
    portfolio_ui.TradeReflectionModal = TradeReflectionModal
    portfolio_ui.PortfolioTradeConfirmView = PortfolioTradeConfirmView
    simulation_ui.InvestView = InvestView
    simulation_ui.PaidAnalysisConfirmView = PaidAnalysisConfirmView
    simulation_ui.FirstSimulationSurveyModal = FirstSimulationSurveyModal
    from .learning import recovery as learning_recovery

    learning_recovery.configure_learning_recovery(
        store_path=store_path,
        get_learning_progress=get_learning_progress,
        get_user_preferences=get_user_preferences,
        set_user_preference=set_user_preference,
        learning_path_embed=learning_path_embed,
        LearningHomeView=LearningHomeView,
        TutorialView=TutorialView,
        GlossarySearchModal=GlossarySearchModal,
        complex_command_info_embed=complex_command_info_embed,
        topics_to_review_embed=learning_ui.topics_to_review_embed,
        safe_followup=safe_followup,
        interaction_language=interaction_language,
    )
    ui_runtime.configure_ui_runtime(
        store_path=store_path,
        safe_followup=safe_followup,
        interaction_language=interaction_language,
        stored_user_language=stored_user_language,
        personalized_preferences=personalized_preferences,
        user_personalization=user_personalization,
        prefers_private=prefers_private,
        append_recovery_footer=append_recovery_footer,
        portfolio_interactions=PORTFOLIO_INTERACTIONS,
        simulation_interactions=SIMULATION_INTERACTIONS,
        bot_version=BOT_VERSION,
        bot_name=BOT_NAME,
        bot_release_name=BOT_RELEASE_NAME,
        student_role_name=STUDENT_ROLE_NAME,
    )



configure_extracted_ui()

def run_bot() -> None:
    configure_extracted_ui()
    global AI, MODEL_ID
    try:
        STARTUP_VALIDATION.require_valid()
    except Exception as exc:
        try:
            STRUCTURED_LOGGER.exception(
                "startup_configuration_invalid",
                exc,
                errors=STARTUP_VALIDATION.errors,
                warnings=STARTUP_VALIDATION.warnings,
            )
        except Exception:
            pass
        raise SystemExit(str(exc)) from None
    ai_status = "disabled"
    if AI is None and TYPHOON_KEY:
        try:
            AI = OpenAI(
                api_key=TYPHOON_KEY,
                base_url="https://api.opentyphoon.ai/v1",
            )
            MODEL_ID = resolve_model(AI, TYPHOON_MODEL_ENV)
            ai_status = "available"
        except Exception as exc:
            AI = None
            MODEL_ID = TYPHOON_MODEL_ENV
            STRUCTURED_LOGGER.exception("ai_startup_degraded", exc)
            ai_status = "degraded"
    STRUCTURED_LOGGER.log(
        "info",
        "startup_configuration_valid",
        bot_version=BOT_VERSION,
        model_id=MODEL_ID,
        ai_status=ai_status,
        news_refresh=NEWS_REFRESH_HHMM,
        warnings=STARTUP_VALIDATION.warnings,
    )
    bot.run(TOKEN)


if __name__ == "__main__":
    run_bot()
