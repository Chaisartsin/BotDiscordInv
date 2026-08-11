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
    recent_rag_quality_events,
    record_rag_answer_feedback,
    record_rag_query_event,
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
    PREFERENCE_DEFINITIONS,
    preference_definition,
    preference_option,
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
    claim_interaction,
    consume_rate_limit,
)
from .Data_Management import (
    backup_database_if_due,
    delete_personal_data,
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
BOT_VERSION = "0.39.2-beta"
BOT_RELEASE_NAME = "Runtime UI Reliability Sweep"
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
        "Grounded questions, fictional AI practice news, and approved learning sources.",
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
    "research": ("Open the Research Center", "Ask versioned, reviewed questions, inspect source status, privately rate answers, or open clearly separated fictional AI practice news."),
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

# ------------------- discord -------------------
intents = discord.Intents.all()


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
    accepted = claim_interaction(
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
    result = consume_rate_limit(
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
        with open(path, "rb") as f:
            buf = BytesIO(f.read())
        buf.seek(0)
        return File(buf, filename=os.path.basename(path))
    except Exception:
        return None


def _analysis_fee(difficulty: int, bankroll: int) -> int:
    difficulty = max(1, min(5, int(difficulty)))
    rate_table = {1: 0.005, 2: 0.01, 3: 0.015, 4: 0.02, 5: 0.025}
    available_cash = max(0, int(bankroll))
    if available_cash == 0:
        return 0
    return min(
        available_cash,
        max(1, int(available_cash * rate_table[difficulty])),
    )


def _clip_text(value: object, limit: int) -> str:
    """Bound generated copy without splitting a final word when possible."""
    if int(limit) <= 0:
        return ""
    text = str(value or "").strip()
    if len(text) <= limit:
        return text
    shortened = text[: max(1, limit - 1)].rsplit(" ", 1)[0].rstrip()
    return (shortened or text[: max(1, limit - 1)]).rstrip() + "…"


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
) -> list[dict]:
    """Choose questions and independently randomize their answer order."""
    rng = random.SystemRandom()
    policy = personalization_policy(experience_level, "standard")
    source = list(question_bank)
    rng.shuffle(source)
    source.sort(
        key=lambda item: (
            not bool(item.get("applied"))
            if policy.experienced
            else bool(item.get("applied"))
            if policy.beginner
            else False
        )
    )
    selected = source[: min(max(3, int(count)), 5, len(source))]
    localized = []
    locale = "thai" if language == "thai" else "english"
    for raw_question in selected:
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
        localized.append(
            {
                "id": raw_question["id"],
                "applied": bool(raw_question.get("applied")),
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
            f"แต่ละครั้งใช้ **{policy.lesson_question_count} จาก 4 คำถาม** รวมสถานการณ์ประยุกต์ คุณจะให้คะแนนความมั่นใจก่อนตอบและอธิบายสิ่งที่เปลี่ยนความคิดหลังจบ"
            if is_thai
            else f"Private state: **{assessment_state_label(state, language)}**\n"
            f"Each attempt uses **{policy.lesson_question_count} of 4 questions**, including applied scenarios. You rate confidence before each answer and reflect on what changed your mind afterward."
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

    group_lines = []
    for group_id in CURRICULUM_GROUPS:
        lesson_numbers = lesson_numbers_for_group(group_id)
        finished = sum(number in completed_lessons for number in lesson_numbers)
        marker = "Selected" if group_id == selected_group else "Available"
        if is_thai:
            marker = "กำลังดู" if group_id == selected_group else "เลือกได้"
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
    em.set_footer(
        text=(
            "หมวดไม่ใช่ลำดับ ไม่ปลดล็อก และไม่บังคับเส้นทาง"
            if is_thai
            else "Groups are not sequences, unlocks, or required paths"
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


def research_hub_embed(language: str = "english") -> Embed:
    language = normalize_language(language)
    em = Embed(
        title=tr("research_title", language),
        description=tr("research_description", language),
        color=discord.Color.dark_blue(),
    )
    em.add_field(
        name=tr("research_ask_name", language),
        value=tr("research_ask_value", language),
        inline=False,
    )
    em.add_field(
        name=tr("research_explore_name", language),
        value=tr("research_explore_value", language),
        inline=False,
    )
    em.set_footer(text=tr("education_not_advice_footer", language))
    append_recovery_footer(em, language, "research")
    return em


def research_topics_embed(language: str = "english") -> Embed:
    language = normalize_language(language)
    em = Embed(
        title=f"🇹🇭 {tr('thai_topics_title', language)}",
        description=tr("thai_topics_description", language),
        color=discord.Color.dark_teal(),
    )
    em.add_field(
        name=tr("thai_topics_market_name", language),
        value=tr("thai_topics_market_value", language),
        inline=False,
    )
    em.add_field(
        name=tr("thai_topics_protection_name", language),
        value=tr("thai_topics_protection_value", language),
        inline=False,
    )
    return em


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


def accessibility_settings_embed(preferences: dict) -> Embed:
    language = preferences.get("language", "english")
    is_thai = language == "thai"
    policy = personalization_policy(
        preferences.get("experience_level"),
        preferences.get("reading_mode"),
    )
    em = Embed(
        title="♿ User Experience & Accessibility",
        description=(
            (
                "ปรับภาษา วิธีอ่าน การแสดงกราฟ และความเป็นส่วนตัวให้เหมาะกับคุณ "
                "การตั้งค่าจะถูกบันทึกและใช้กับคำสั่งครั้งถัดไป"
            )
            if is_thai
            else (
                "Choose your language, reading style, chart display, privacy, and "
                "public-ranking visibility. "
                "Your choices are saved and used by future commands."
            )
        ),
        color=discord.Color.teal(),
    )
    em.add_field(
        name="🧭 ระดับประสบการณ์" if is_thai else "🧭 Experience mode",
        value=(
            f"**{experience_label(policy.experience_level, language)}**\n"
            + personalization_note(policy, language)
        ),
        inline=False,
    )
    for key in PREFERENCE_DEFINITIONS:
        definition = preference_definition(key, language)
        value = preferences[key]
        option = preference_option(key, value, language)
        em.add_field(
            name=f"{definition['emoji']} {definition['title']}",
            value=f"**{option['label']}**\n{option['description']}",
            inline=False,
        )
    em.add_field(
        name="รองรับเสมอ" if is_thai else "Always supported",
        value=(
            (
                "• กราฟมีคำอธิบายตัวเลขและแนวโน้มเป็นข้อความ\n"
                "• สถานะบวก/ลบมีข้อความและเครื่องหมาย ไม่ใช้สีอย่างเดียว\n"
                "• เริ่มทุกฟีเจอร์ได้จาก 10 slash commands แล้วเลือกปุ่มที่มีชื่อชัดเจน\n"
                "• ปุ่มและเมนูมีชื่อการกระทำที่ชัดเจน"
            )
            if is_thai
            else (
                "• Charts include written numbers and trend explanations\n"
                "• Gains and losses use text and signs, not color alone\n"
                "• Ten main slash commands lead to clearly named controls\n"
                "• Buttons and menus use explicit action names"
            )
        ),
        inline=False,
    )
    ranking_hidden = preferences.get("ranking_visibility", "shown") == "hidden"
    em.add_field(
        name=(
            "🏆 การแสดงในอันดับสาธารณะ"
            if is_thai
            else "🏆 Public ranking visibility"
        ),
        value=(
            (
                "**ซ่อนอยู่** — ชื่อของคุณไม่ปรากฏในอันดับการเรียนหรืออันดับมูลค่าจำลอง"
                if ranking_hidden
                else "**แสดงอยู่** — คุณสามารถซ่อนได้ทุกเมื่อโดยใช้ปุ่มด้านล่าง"
            )
            if is_thai
            else (
                "**Hidden** — your name is excluded from learning and simulated-value rankings."
                if ranking_hidden
                else "**Shown** — you can hide yourself at any time with the button below."
            )
        ),
        inline=False,
    )
    em.set_footer(
        text=(
            "เมนูนี้เป็นส่วนตัว • ใช้ /settings เพื่อกลับมาเปลี่ยนได้ทุกเมื่อ"
            if is_thai
            else "This menu is private • Use /settings to change it at any time"
        )
    )
    return em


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
                    "creates a new exercise. Optional paid analysis deducts only the displayed simulated fee.",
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
                    "และผลลัพธ์ทำซ้ำได้ หรือเว้นว่างเพื่อสร้างแบบฝึกใหม่ การวิเคราะห์หักเฉพาะค่าจำลองที่แสดง",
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
            f"{direction} **{quote['symbol']} — {content.get('name', quote['name'])}**\n"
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


async def send_guild_introduction(guild: discord.Guild) -> bool:
    """Send the welcome embed to the first suitable server text channel."""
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
            await channel.send(
                embed=bot_introduction_embed(guild.name),
            )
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
        plt.plot(base["Date"], base["Close"], label="Historical", linewidth=1.5)
        plt.plot(
            [last_date, *future_df["Date"].tolist()],
            [last_price, *future_df["Close"].tolist()],
            linestyle="--",
            linewidth=2.0,
            marker="o",
            markersize=4,
            label=f"Simulated {horizon}-day path",
        )
        plt.axvline(last_date, color="gray", linestyle=":", alpha=0.7)
        plt.title(f"{company} — {sector} (Simulated Market Path)")
        plt.xlabel("Date")
        plt.ylabel("Price")
        plt.legend()
        plt.grid(alpha=0.3)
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
            refresh_daily_news_real(AI, MODEL_ID, DATA_DIR)
        except Exception as exc:
            STRUCTURED_LOGGER.exception("news_refresh_failed", exc)
        delay = seconds_until_next_refresh(NEWS_HH, NEWS_MM)
        await asyncio.sleep(max(60, delay))


async def storage_maintenance_loop():
    """Create verified daily backups and enforce documented retention."""
    await bot.wait_until_ready()
    while not bot.is_closed():
        try:
            await asyncio.to_thread(backup_database_if_due, max_age_hours=24)
            await asyncio.to_thread(purge_expired_data)
        except Exception as exc:
            STRUCTURED_LOGGER.exception("storage_maintenance_failed", exc)
        await asyncio.sleep(3600)

# ------------------- views -------------------


class ComplexCommandInfoButton(discord.ui.Button):
    """Reusable private help button for a complex command's main screen."""

    def __init__(
        self,
        command_name: str,
        owner_id: int,
        *,
        row: int | None = None,
        language: str = "english",
    ):
        self.command_name = command_name
        self.owner_id = int(owner_id)
        super().__init__(
            label="ข้อมูล" if normalize_language(language) == "thai" else "Info",
            emoji="ℹ️",
            style=discord.ButtonStyle.secondary,
            custom_id=f"command-info-{command_name}",
            row=row,
        )

    async def callback(self, interaction: Interaction):
        if interaction.user.id != self.owner_id:
            await safe_followup(
                interaction,
                content=tr(
                    "view_owned_by_another",
                    interaction_language(interaction),
                ),
                ephemeral=True,
            )
            return
        preferences = get_user_preferences(
            interaction.user.id,
            interaction.user.name,
            store_path,
        )
        await safe_followup(
            interaction,
            embed=complex_command_info_embed(
                self.command_name,
                preferences["language"],
            ),
            ephemeral=True,
        )


class CommandCategorySelect(discord.ui.Select):
    def __init__(self, include_admin: bool, language: str = "english"):
        self.include_admin = include_admin
        self.language = "thai" if language == "thai" else "english"
        options = [
            discord.SelectOption(
                label=_category_copy(category, self.language)[0],
                value=category.id,
                emoji=category.emoji,
                description=_category_copy(category, self.language)[1][:100],
            )
            for category in CATEGORIES
            if include_admin
            or any(
                not command.admin_only
                for command in commands_for_category(category.id)
            )
        ]
        super().__init__(
            placeholder=(
                "เลือกหมวดคำสั่งเพื่อดูรายละเอียด"
                if self.language == "thai"
                else "Choose a command category"
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="command-center-category",
        )

    async def callback(self, interaction: Interaction):
        await interaction.response.edit_message(
            embed=command_category_embed(
                self.values[0],
                self.include_admin,
                self.language,
            ),
            view=self.view,
        )


class BetaFeedbackModal(ErrorHandledModal):
    """Collect one private, identity-linked closed-beta report."""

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
                "ส่งผลตอบรับช่วง Closed Beta"
                if is_thai
                else "Send Closed Beta Feedback"
            )
        )
        self.area_input = discord.ui.TextInput(
            label="คำสั่งหรือส่วนที่พบ" if is_thai else "Command or area",
            placeholder=(
                "เช่น /portfolio, บทเรียน, ภาษา"
                if is_thai
                else "For example: /portfolio, lessons, language"
            ),
            required=True,
            max_length=80,
        )
        self.details_input = discord.ui.TextInput(
            label=(
                "รายละเอียด (บันทึกบัญชีและเซิร์ฟเวอร์)"
                if is_thai
                else "Feedback (account/server recorded)"
            ),
            placeholder=(
                "บอกสิ่งที่สับสน ข้อผิดพลาด หรือสิ่งที่ควรปรับปรุง"
                if is_thai
                else "Describe confusion, a problem, or an improvement"
            ),
            style=discord.TextStyle.paragraph,
            required=True,
            min_length=15,
            max_length=1000,
        )
        self.rating_input = discord.ui.TextInput(
            label=(
                "ความง่าย 1–5 (ไม่บังคับ)"
                if is_thai
                else "Ease rating 1–5 (optional)"
            ),
            placeholder="1 = very difficult, 5 = very easy",
            required=False,
            max_length=1,
        )
        for item in (
            self.area_input,
            self.details_input,
            self.rating_input,
        ):
            self.add_item(item)

    async def on_submit(self, interaction: Interaction):
        is_thai = self.language == "thai"
        if interaction.user.id != self.user_id:
            await interaction.response.send_message(
                (
                    "แบบฟอร์มนี้เป็นของผู้ใช้อื่น"
                    if is_thai
                    else "This feedback form belongs to another user."
                ),
                ephemeral=True,
            )
            return
        try:
            entry = record_beta_feedback(
                user_id=interaction.user.id,
                username=str(interaction.user),
                guild_id=getattr(interaction.guild, "id", None),
                guild_name=getattr(interaction.guild, "name", None),
                language=self.language,
                area=str(self.area_input.value),
                details=str(self.details_input.value),
                ease_rating=str(self.rating_input.value),
                bot_version=BOT_VERSION,
            )
        except FeedbackError as exc:
            await interaction.response.send_message(
                (
                    "ส่งไม่ได้ โปรดกรอกหัวข้อและรายละเอียด และใช้คะแนนจำนวนเต็ม 1–5 เท่านั้น"
                    if is_thai
                    else f"Feedback was not saved: {exc}"
                ),
                ephemeral=True,
            )
            return
        except OSError:
            await interaction.response.send_message(
                (
                    "บันทึกผลตอบรับไม่ได้ในขณะนี้ โปรดลองอีกครั้งภายหลัง"
                    if is_thai
                    else "Feedback could not be saved right now. Please try again later."
                ),
                ephemeral=True,
            )
            return
        await interaction.response.send_message(
            (
                f"ขอบคุณ บันทึกผลตอบรับแบบส่วนตัวแล้ว • รหัส `{entry['feedback_id']}`\n"
                "File Admin ของบอตสามารถดูบัญชี เซิร์ฟเวอร์ และข้อความนี้เพื่อใช้ติดตามช่วง beta"
                if is_thai
                else (
                    f"Thank you. Your private feedback was saved • ID `{entry['feedback_id']}`\n"
                    "Bot File Admins can see the account, server, and message for beta follow-up."
                )
            ),
            ephemeral=True,
        )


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


class CommandCenterView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        include_admin: bool = False,
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=600,
            language=language,
            recovery_command="help",
        )
        self.username = username
        self.include_admin = include_admin
        self.language = language
        if self.language == "english":
            self.home.label = "Home"
            self.about_bot.label = "About"
            self.open_settings.label = "Settings"
            self.open_feedback.label = "Feedback"
        self.add_item(CommandCategorySelect(include_admin, self.language))

    @discord.ui.button(
        label="หน้าหลัก",
        emoji="🏠",
        style=discord.ButtonStyle.primary,
        custom_id="command-center-home",
    )
    async def home(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(
            embed=command_center_overview_embed(
                self.include_admin,
                self.language,
            ),
            view=self,
        )

    @discord.ui.button(
        label="เกี่ยวกับบอต",
        emoji="ℹ️",
        style=discord.ButtonStyle.secondary,
        custom_id="command-center-about",
    )
    async def about_bot(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        guild_name = interaction.guild.name if interaction.guild else None
        preferences = personalized_preferences(self.user_id, self.username)
        await interaction.response.edit_message(
            embed=bot_introduction_embed(
                guild_name,
                preferences["language"],
            ),
            view=self,
        )

    @discord.ui.button(
        label="การตั้งค่า",
        emoji="⚙️",
        style=discord.ButtonStyle.secondary,
        custom_id="command-center-settings",
    )
    async def open_settings(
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
        label="ผลตอบรับ",
        emoji="🧪",
        style=discord.ButtonStyle.secondary,
        custom_id="command-center-feedback",
    )
    async def open_feedback(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_modal(
            BetaFeedbackModal(
                self.user_id,
                self.username,
                self.language,
            )
        )


class AccessibilityPreferenceSelect(discord.ui.Select):
    def __init__(
        self,
        user_id: int,
        username: str,
        preference_key: str,
        preferences: dict,
    ):
        self.user_id = user_id
        self.username = username
        self.preference_key = preference_key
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
        preferences = set_user_preference(
            self.user_id,
            self.username,
            store_path,
            self.preference_key,
            self.values[0],
        )
        preferences["experience_level"] = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        ).get("experience_level", "beginner")
        await interaction.response.edit_message(
            embed=accessibility_settings_embed(preferences),
            view=AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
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
        role_removed = False
        student_role = management_role(interaction.guild, STUDENT_ROLE_NAME)
        if student_role is not None and student_role in getattr(interaction.user, "roles", ()):
            try:
                await interaction.user.remove_roles(
                    student_role,
                    reason="User confirmed deletion of Invest Learning Bot data",
                )
                role_removed = True
            except (Forbidden, HTTPException):
                role_removed = False
        message = (
            "ลบข้อมูลบัญชี การเรียน พอร์ต ผลตอบรับ คะแนนคำตอบ RAG และบันทึกข้อผิดพลาดในเซิร์ฟเวอร์นี้แล้ว ใช้ `/start` หากต้องการเริ่มใหม่"
            if self.language == "thai"
            else (
                "Your account, learning, portfolio, feedback, private RAG answer ratings, and error data for this server were deleted. "
                "Use `/start` if you want to begin again."
            )
        )
        if not result["account_deleted"]:
            message += " ไม่พบบัญชีที่บันทึกไว้" if self.language == "thai" else " No saved account was found."
        if student_role is not None and not role_removed:
            message += (
                " บอตไม่สามารถนำบทบาท Student ออกได้ โปรดติดต่อผู้ดูแล"
                if self.language == "thai"
                else " The bot could not remove the Student role; ask an administrator if needed."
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
        for preference_key in PREFERENCE_DEFINITIONS:
            self.add_item(
                AccessibilityPreferenceSelect(
                    user_id,
                    username,
                    preference_key,
                    preferences,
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
        ranking_hidden = preferences.get("ranking_visibility", "shown") == "hidden"
        self.toggle_rankings.label = (
            ("แสดงในอันดับ" if ranking_hidden else "ซ่อนจากอันดับ")
            if language == "thai"
            else ("Show in rankings" if ranking_hidden else "Hide from rankings")
        )
        self.toggle_rankings.emoji = "👁️" if ranking_hidden else "🙈"

    @discord.ui.button(
        label="Change experience",
        emoji="🧭",
        style=discord.ButtonStyle.primary,
        custom_id="personalization-experience-change",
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
        label="ซ่อนจากอันดับ",
        emoji="🙈",
        style=discord.ButtonStyle.secondary,
        custom_id="ranking-visibility-toggle",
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
        visibility = (
            "shown"
            if current.get("ranking_visibility") == "hidden"
            else "hidden"
        )
        preferences = set_ranking_visibility(
            self.user_id,
            self.username,
            store_path,
            visibility,
        )
        preferences["experience_level"] = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        ).get("experience_level", "beginner")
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
    )
    async def export_data(self, interaction: Interaction, button: discord.ui.Button):
        guild_id = getattr(interaction.guild, "id", None)
        if guild_id is None:
            await interaction.response.send_message(
                tr("server_only", self.language),
                ephemeral=True,
            )
            return
        export_file = File(
            BytesIO(export_personal_data_bytes(guild_id, self.user_id)),
            filename=f"invest-learning-data-{guild_id}-{self.user_id}.json",
        )
        await safe_followup(
            interaction,
            content=(
                "ไฟล์ส่วนตัวนี้มีข้อมูลบอตของคุณในเซิร์ฟเวอร์ปัจจุบัน"
                if self.language == "thai"
                else "This private file contains your bot data for the current server."
            ),
            file=export_file,
            ephemeral=True,
        )

    @discord.ui.button(
        label="ลบข้อมูลของฉัน",
        emoji="🗑️",
        style=discord.ButtonStyle.danger,
        custom_id="personal-data-delete",
    )
    async def delete_data(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.send_message(
            content=(
                "ยืนยันลบข้อมูลบัญชี การเรียน เงินจำลอง พอร์ต ผลตอบรับ คะแนนคำตอบ RAG และบันทึกข้อผิดพลาดของคุณในเซิร์ฟเวอร์นี้หรือไม่? "
                "บันทึก audit ของผู้ดูแลจะยังถูกเก็บเพื่อความปลอดภัย"
                if self.language == "thai"
                else (
                    "Delete your account, learning, simulated money, portfolio, feedback, private RAG answer ratings, and error data "
                    "for this server? Administrator audit records remain for safety."
                )
            ),
            view=DeletePersonalDataConfirmView(
                self.user_id,
                self.username,
                self.language,
            ),
            ephemeral=True,
        )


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
        self.question = discord.ui.TextInput(
            label=tr("modal_question_label", self.language),
            placeholder=tr("modal_question_placeholder", self.language),
            required=True,
            min_length=3,
            max_length=500,
            style=discord.TextStyle.paragraph,
        )
        self.add_item(self.question)

    async def on_submit(self, interaction: Interaction):
        await askinvest(interaction, str(self.question.value))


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


class RAGAnswerFeedbackView(OwnedView):
    """Collect one private quality mark without storing question or answer text."""

    def __init__(
        self,
        user_id: int,
        answer_id: str,
        category: str,
        language: str,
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
        self.helpful.label = tr("rag_helpful_button", self.language)
        self.unclear.label = tr("rag_unclear_button", self.language)
        self.incorrect.label = tr("rag_incorrect_button", self.language)

    async def _record(self, interaction: Interaction, rating: str) -> None:
        record_rag_answer_feedback(
            answer_id=self.answer_id,
            user_id=self.user_id,
            guild_id=getattr(interaction.guild, "id", None),
            language=self.language,
            category=self.category,
            rating=rating,
        )
        for item in self.children:
            item.disabled = True
        await interaction.response.edit_message(view=self)
        await interaction.followup.send(
            tr("rag_feedback_saved", self.language), ephemeral=True
        )

    @discord.ui.button(
        label="Helpful",
        emoji="👍",
        style=discord.ButtonStyle.success,
        custom_id="rag-answer-helpful",
    )
    async def helpful(self, interaction: Interaction, button: discord.ui.Button):
        await self._record(interaction, "helpful")

    @discord.ui.button(
        label="Unclear",
        emoji="❓",
        style=discord.ButtonStyle.secondary,
        custom_id="rag-answer-unclear",
    )
    async def unclear(self, interaction: Interaction, button: discord.ui.Button):
        await self._record(interaction, "unclear")

    @discord.ui.button(
        label="Incorrect",
        emoji="⚠️",
        style=discord.ButtonStyle.danger,
        custom_id="rag-answer-incorrect",
    )
    async def incorrect(self, interaction: Interaction, button: discord.ui.Button):
        await self._record(interaction, "incorrect")


class ProfileHubView(OwnedView):
    def __init__(self, user_id: int, username: str, language: str = "english"):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="profile",
        )
        self.username = username
        self.my_profile.label = tr("profile_my", language)
        self.show_leaderboard.label = tr("profile_leaderboard", language)
        self.learning_path.label = tr("profile_learning", language)

    @discord.ui.button(
        label="โปรไฟล์ของฉัน",
        emoji="👤",
        style=discord.ButtonStyle.primary,
        custom_id="profile-home",
    )
    async def my_profile(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await profile.callback(interaction)

    @discord.ui.button(
        label="อันดับการเรียน",
        emoji="🏆",
        style=discord.ButtonStyle.success,
        custom_id="profile-leaderboard",
    )
    async def show_leaderboard(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await leaderboard(interaction)

    @discord.ui.button(
        label="เส้นทางการเรียน",
        emoji="🎓",
        style=discord.ButtonStyle.secondary,
        custom_id="profile-learning",
    )
    async def learning_path(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await learn.callback(interaction)


class LeaderboardCategorySelect(discord.ui.Select):
    def __init__(self, user_id: int, username: str, category: str, language: str):
        self.user_id = int(user_id)
        self.username = username
        self.language = "thai" if language == "thai" else "english"
        options = []
        for key, definition in LEADERBOARD_CATEGORIES.items():
            label = definition["thai"] if self.language == "thai" else definition["label"]
            description = (
                "อันดับมูลค่าจำลองแยกต่างหาก ไม่ส่งผลต่ออันดับการเรียน"
                if key == "net_worth" and self.language == "thai"
                else "Separate entertainment-only simulated-value ranking"
                if key == "net_worth"
                else "เลือกดูอันดับการเรียนหมวดนี้"
                if self.language == "thai"
                else "View this learning ranking category"
            )
            options.append(
                discord.SelectOption(
                    label=label[:100],
                    value=key,
                    emoji=definition["emoji"],
                    description=description[:100],
                    default=key == category,
                )
            )
        super().__init__(
            placeholder=(
                "เลือกหมวดอันดับ"
                if self.language == "thai"
                else "Choose a ranking category"
            ),
            min_values=1,
            max_values=1,
            options=options,
            custom_id="learning-leaderboard-category",
            row=0,
        )

    async def callback(self, interaction: Interaction):
        board, language, private = leaderboard_state(
            interaction,
            self.values[0],
        )
        await interaction.response.edit_message(
            embed=learning_leaderboard_embed(
                board,
                language,
                user_personalization(self.user_id, self.username),
            ),
            view=LeaderboardView(
                self.user_id,
                self.username,
                board["category"],
                language,
            ),
        )


class LeaderboardView(OwnedView):
    def __init__(
        self,
        user_id: int,
        username: str,
        category: str = "learning",
        language: str = "english",
    ):
        language = normalize_language(language)
        super().__init__(
            user_id,
            timeout=840,
            language=language,
            recovery_command="profile",
        )
        self.username = username
        self.language = language
        self.add_item(
            LeaderboardCategorySelect(
                user_id,
                username,
                category,
                self.language,
            )
        )
        self.back.label = (
            "กลับโปรไฟล์" if self.language == "thai" else "Back to profile"
        )

    @discord.ui.button(
        label="Back to profile",
        emoji="↩️",
        style=discord.ButtonStyle.secondary,
        custom_id="learning-leaderboard-back",
        row=1,
    )
    async def back(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await profile.callback(interaction)


def role_management_embed(
    guild: discord.Guild,
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    is_thai = language == "thai"
    admin_role = management_role(guild, BOT_ADMIN_ROLE_NAME)
    student_role = management_role(guild, STUDENT_ROLE_NAME)
    file_admins_in_guild = sum(
        guild.get_member(user_id) is not None
        for user_id in load_bot_admin_ids()
    )
    em = Embed(
        title=(
            "บทบาทของ Invest Learning Bot"
            if is_thai
            else "Invest Learning Bot roles"
        ),
        description=(
            "สิทธิ์ dashboard มาจากไฟล์ `BOT_ADMINS.txt` เท่านั้น "
            f"พบผู้ดูแลจากไฟล์ในเซิร์ฟเวอร์นี้ **{file_admins_in_guild} คน**"
            if is_thai
            else "Dashboard access comes only from `BOT_ADMINS.txt`. "
            f"This server contains **{file_admins_in_guild}** file-authorized administrators."
        ),
        color=discord.Color.dark_teal(),
    )
    em.add_field(
        name=BOT_ADMIN_ROLE_NAME,
        value=(
            (
                f"ป้ายแสดงผลสร้างแล้ว • ซิงก์ **{len(admin_role.members)} คน**"
                if admin_role
                else "ยังไม่ได้สร้าง"
            )
            if is_thai
            else (
                f"Display role created • **{len(admin_role.members)} members** synchronized"
                if admin_role
                else "Not created"
            )
        ),
        inline=False,
    )
    em.add_field(
        name=STUDENT_ROLE_NAME,
        value=(
            (
                f"สร้างแล้ว • สมาชิก **{len(student_role.members)}** คน"
                if student_role
                else "ยังไม่ได้สร้าง"
            )
            if is_thai
            else (
                f"Created • **{len(student_role.members)} members**"
                if student_role
                else "Not created"
            )
        ),
        inline=False,
    )
    em.add_field(
        name="ขอบเขตสิทธิ์" if is_thai else "Permission boundaries",
        value=(
            "• File Admin: เปิด dashboard และจัดการข้อมูลนักเรียน\n"
            "• Invest Bot Admin: ป้าย Discord ที่ซิงก์จากไฟล์ ไม่มีสิทธิ์ด้วยตัวเอง\n"
            "• Student: ถูกนับและแสดงใน dashboard เมื่อมีบทบาท Student\n"
            "• เพิ่ม/ลบผู้ดูแลจริงโดยแก้ `BOT_ADMINS.txt` หนึ่ง Discord ID ต่อบรรทัด"
            if is_thai
            else "• File Admin: opens the dashboard and manages learner data\n"
            "• Invest Bot Admin: a synchronized Discord label; it grants no access by itself\n"
            "• Student: included in the dashboard while holding the Student role\n"
            "• Add or remove real administrators in `BOT_ADMINS.txt`, one Discord ID per line"
        ),
        inline=False,
    )
    em.set_footer(
        text=(
            "บอตต้องมี Manage Roles และบทบาทของบอตต้องอยู่สูงกว่าบทบาทที่สร้าง"
            if is_thai
            else "The bot needs Manage Roles, and its own role must be above the roles it manages"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    return em


def student_admin_embed(
    student: discord.Member,
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    is_thai = language == "thai"
    stats = get_user_stats(student.id, student.name, store_path)
    snapshot = portfolio_snapshot(
        stats.get("portfolio_holdings", {}),
        int(stats.get("money", 0)),
        stats.get("portfolio_market_date"),
        stats,
    )
    em = Embed(
        title=(
            f"จัดการข้อมูลผู้เรียน — {student.display_name[:70]}"
            if is_thai
            else f"Manage learner data — {student.display_name[:70]}"
        ),
        description=(
            f"ID: `{student.id}` • การเปลี่ยนแปลงทุกครั้งถูกบันทึกใน audit log\n"
            "ปุ่มรีเซ็ตต้องยืนยันอีกครั้งก่อนดำเนินการ"
            if is_thai
            else f"ID: `{student.id}` • every change is recorded in the audit log.\n"
            "Reset actions require a separate confirmation."
        ),
        color=discord.Color.orange(),
    )
    em.add_field(
        name="บัญชีจำลอง" if is_thai else "Simulated account",
        value=(
            f"เงินสด **${int(stats.get('money', 0)):,}**\n"
            f"สถานการณ์ 5 วัน **{int(stats.get('rounds', 0))} รอบ**\n"
            f"ชนะ/แพ้ **{int(stats.get('wins', 0))}/{int(stats.get('losses', 0))}**"
            if is_thai
            else f"Cash **${int(stats.get('money', 0)):,}**\n"
            f"Five-day scenarios **{int(stats.get('rounds', 0))}**\n"
            f"Wins/losses **{int(stats.get('wins', 0))}/{int(stats.get('losses', 0))}**"
        ),
        inline=False,
    )
    em.add_field(
        name="การเรียน" if is_thai else "Learning",
        value=(
            f"บทแนะนำ **{'จบแล้ว' if int(stats.get('onboarding_complete', 0)) else 'ยังไม่จบ'}**\n"
            f"บทเรียน **{int(stats.get('lesson_progress', 0))}/{len(LESSONS)}**\n"
            f"Learning XP **{int(stats.get('learning_xp', 0))}**"
            if is_thai
            else f"Tutorial **{'completed' if int(stats.get('onboarding_complete', 0)) else 'not completed'}**\n"
            f"Lessons **{int(stats.get('lesson_progress', 0))}/{len(LESSONS)}**\n"
            f"Learning XP **{int(stats.get('learning_xp', 0))}**"
        ),
        inline=False,
    )
    em.add_field(
        name="พอร์ตจำลอง" if is_thai else "Simulated portfolio",
        value=(
            f"มูลค่ารวม **${snapshot['net_worth']:,.2f}**\n"
            f"สินทรัพย์ **{snapshot['position_count']} รายการ**\n"
            f"ธุรกรรม **{int(stats.get('portfolio_trade_count', 0))}**"
            if is_thai
            else f"Total value **${snapshot['net_worth']:,.2f}**\n"
            f"Assets **{snapshot['position_count']}**\n"
            f"Trades **{int(stats.get('portfolio_trade_count', 0))}**"
        ),
        inline=False,
    )
    append_recovery_footer(em, language, "dashboard")
    return em


def admin_audit_embed(
    entries: list[dict],
    language: str = "english",
) -> Embed:
    language = normalize_language(language)
    is_thai = language == "thai"
    em = Embed(
        title=(
            "การเปลี่ยนแปลงล่าสุดของผู้ดูแล"
            if is_thai
            else "Recent administrator changes"
        ),
        color=discord.Color.dark_gold(),
    )
    if not entries:
        em.description = (
            "ยังไม่มีการเปลี่ยนแปลงข้อมูลโดยผู้ดูแล"
            if is_thai
            else "No administrator data changes have been recorded."
        )
        append_recovery_footer(em, language, "dashboard")
        return em
    lines = []
    for entry in reversed(entries):
        timestamp = str(entry.get("timestamp", ""))[:19].replace("T", " ")
        student = entry.get("student_name") or ("ระบบ" if is_thai else "System")
        details = entry.get("details") or {}
        detail_text = ", ".join(
            f"{key}={value}" for key, value in list(details.items())[:4]
        )
        lines.append(
            f"• `{timestamp}` **{entry.get('admin_name', 'Admin')}** → "
            f"**{student}**: `{entry.get('action', 'unknown')}`"
            + (f" ({detail_text})" if detail_text else "")
        )
    em.description = "\n".join(lines)[:4000]
    em.set_footer(
        text=(
            "เวลา UTC • แสดงสูงสุด 10 รายการล่าสุด"
            if is_thai
            else "Times are UTC • showing up to 10 recent entries"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    return em


def _feedback_excerpt(value: object, limit: int) -> str:
    text = discord.utils.escape_mentions(str(value or "").strip())
    # Avoid discord.py 2.7's Python 3.13-deprecated positional ``re.sub`` call
    # while keeping administrator feedback from injecting Markdown formatting.
    text = re.sub(r"([\\`*_{}\[\]()<>#+\-.!|~])", r"\\\1", text)
    return text[:limit] or "—"


def beta_feedback_report_embed(
    entries: list[dict],
    language: str = "english",
) -> Embed:
    """Render a private, server-filtered closed-beta report."""
    language = normalize_language(language)
    is_thai = language == "thai"
    summary = summarize_beta_feedback(entries)
    average = summary["average_ease"]
    average_text = f"{average:.1f}/5" if average is not None else "—"
    top_areas = ", ".join(
        f"{_feedback_excerpt(area, 35)} ({count})"
        for area, count in summary["top_areas"]
    ) or "—"
    em = Embed(
        title=(
            "🧪 รายงานผลตอบรับช่วง Closed Beta"
            if is_thai
            else "🧪 Closed Beta Feedback Report"
        ),
        description=(
            (
                f"รายการในเซิร์ฟเวอร์นี้ **{summary['total']}** • "
                f"คะแนนความง่ายเฉลี่ย **{average_text}** จาก {summary['rated']} คะแนน\n"
                f"หัวข้อที่พบบ่อย: {top_areas}"
            )
            if is_thai
            else (
                f"Entries for this server **{summary['total']}** • "
                f"average ease **{average_text}** from {summary['rated']} ratings\n"
                f"Common areas: {top_areas}"
            )
        ),
        color=discord.Color.teal(),
    )
    if not entries:
        em.add_field(
            name="สถานะ" if is_thai else "Status",
            value=(
                "ยังไม่มีผลตอบรับจากเซิร์ฟเวอร์นี้"
                if is_thai
                else "No feedback has been submitted from this server yet."
            ),
            inline=False,
        )
    for entry in entries[:8]:
        rating = entry.get("ease_rating")
        rating_text = f"{rating}/5" if rating in {1, 2, 3, 4, 5} else "—"
        timestamp = str(entry.get("timestamp", ""))[:16].replace("T", " ")
        report_id = _feedback_excerpt(entry.get("feedback_id"), 16)
        area = _feedback_excerpt(entry.get("area"), 80)
        author = _feedback_excerpt(entry.get("username"), 80)
        # Eight entries share Discord's 6,000-character aggregate embed limit.
        details = _feedback_excerpt(entry.get("details"), 450)
        em.add_field(
            name=f"#{report_id} • {area} • {rating_text}",
            value=f"{details}\n{author} • {timestamp} UTC"[:1024],
            inline=False,
        )
    em.set_footer(
        text=(
            "ส่วนตัว • เฉพาะ File Admin • แสดงสูงสุด 8 รายการล่าสุดจาก 200 รายการ"
            if is_thai
            else "Private • File Admin only • newest 8 shown from up to 200 entries"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    return em


def rag_quality_report_embed(
    summary: dict,
    governance: dict,
    language: str = "english",
) -> Embed:
    """Render private retrieval quality without exposing stored question text."""
    language = normalize_language(language)
    is_thai = language == "thai"
    total = int(summary.get("queries", 0))
    answered = int(summary.get("answered", 0))
    unanswered = int(summary.get("unanswered", 0))
    answer_rate = answered / total * 100.0 if total else 0.0
    em = Embed(
        title="🧠 รายงานคุณภาพ RAG" if is_thai else "🧠 RAG Quality Report",
        description=(
            f"คำถาม **{total}** • ตอบจากหลักฐานสำเร็จ **{answered}** ({answer_rate:.1f}%) • ตอบไม่ได้ **{unanswered}**"
            if is_thai
            else f"Questions **{total}** • grounded answers **{answered}** ({answer_rate:.1f}%) • unanswered **{unanswered}**"
        ),
        color=discord.Color.dark_blue(),
    )
    language_lines = []
    for key in ("english", "thai"):
        row = summary.get("languages", {}).get(key, {})
        label = "English" if key == "english" else "ไทย"
        language_lines.append(
            (
                f"**{label}:** ทดลองค้น {int(row.get('attempts', 0))} ครั้ง • "
                f"อัตราตอบได้ {float(row.get('answer_rate', 0.0)) * 100:.1f}% • "
                f"คะแนนผลลัพธ์แรกเฉลี่ย {float(row.get('average_top_score', 0.0)):.3f}"
                if is_thai
                else f"**{label}:** {int(row.get('attempts', 0))} attempts • "
                f"answer rate {float(row.get('answer_rate', 0.0)) * 100:.1f}% • "
                f"average top score {float(row.get('average_top_score', 0.0)):.3f}"
            )
        )
    em.add_field(
        name="แยกตามภาษา" if is_thai else "Language retrieval",
        value="\n".join(language_lines),
        inline=False,
    )

    weak_lines = []
    for row in summary.get("weak_categories", [])[:5]:
        label = category_label(row["category"], language)
        weak_lines.append(
            (
                f"• **{label}** — ตอบไม่ได้ {row['unanswered']}/{row['attempts']} • "
                f"คะแนน {row['average_top_score']:.3f} • "
                f"ไม่ชัดเจน {row['unclear']} / ไม่ถูกต้อง {row['incorrect']}"
                if is_thai
                else f"• **{label}** — {row['unanswered']}/{row['attempts']} unanswered • "
                f"score {row['average_top_score']:.3f} • "
                f"unclear {row['unclear']} / incorrect {row['incorrect']}"
            )
        )
    em.add_field(
        name="พื้นที่ค้นคืนอ่อน" if is_thai else "Weak retrieval areas",
        value=("\n".join(weak_lines) or ("ยังไม่มีข้อมูล" if is_thai else "No retrieval data yet."))[:1024],
        inline=False,
    )

    unanswered_lines = []
    for row in summary.get("unanswered_topics", [])[:6]:
        reasons = ", ".join(
            f"{reason} {count}"
            for reason, count in sorted(row.get("failure_reasons", {}).items())
        ) or ("ไม่ทราบ" if is_thai else "unknown")
        last_seen = str(row.get("last_unanswered", ""))[:10] or "—"
        unanswered_lines.append(
            f"• **{category_label(row['category'], language)}:** {row['unanswered']} • {reasons} • {last_seen}"
        )
    em.add_field(
        name="หมวดคำถามที่ตอบไม่ได้" if is_thai else "Unanswered question categories",
        value=("\n".join(unanswered_lines) or ("ยังไม่มีคำถามที่ตอบไม่ได้" if is_thai else "No unanswered questions recorded."))[:1024],
        inline=False,
    )

    feedback = summary.get("feedback", {})
    em.add_field(
        name="คะแนนคำตอบแบบส่วนตัว" if is_thai else "Private answer ratings",
        value=(
            f"มีประโยชน์ **{int(feedback.get('helpful', 0))}** • "
            f"ไม่ชัดเจน **{int(feedback.get('unclear', 0))}** • "
            f"ไม่ถูกต้อง **{int(feedback.get('incorrect', 0))}**"
            if is_thai
            else f"Helpful **{int(feedback.get('helpful', 0))}** • "
            f"Unclear **{int(feedback.get('unclear', 0))}** • "
            f"Incorrect **{int(feedback.get('incorrect', 0))}**"
        ),
        inline=False,
    )

    reviews = governance.get("review_counts", {})
    links = governance.get("link_counts", {})
    versions = ", ".join(governance.get("versions", [])) or "—"
    em.add_field(
        name="การกำกับคลังความรู้" if is_thai else "Knowledge governance",
        value=(
            f"รายการ **{int(governance.get('entries', 0))}** • เวอร์ชัน **{versions}**\n"
            f"ทบทวน: ปัจจุบัน {int(reviews.get('current', 0))} • ล้าสมัย {int(reviews.get('outdated', 0))} • ไม่ถูกต้อง {int(reviews.get('invalid', 0))}\n"
            f"ลิงก์: ใช้ได้ {int(links.get('valid', 0))} • จำกัด {int(links.get('restricted', 0))} • เสีย {int(links.get('broken', 0))} • ตรวจไม่ได้ {int(links.get('unavailable', 0))} • ยังไม่ตรวจ {int(links.get('not_checked', 0))}\n"
            f"รายการที่ถูกแจ้งเตือน **{int(governance.get('outdated_entries', 0))}** • ตรวจลิงก์ล่าสุด {str(governance.get('last_link_check', ''))[:10] or '—'}"
            if is_thai
            else f"Entries **{int(governance.get('entries', 0))}** • versions **{versions}**\n"
            f"Review: current {int(reviews.get('current', 0))} • outdated {int(reviews.get('outdated', 0))} • invalid {int(reviews.get('invalid', 0))}\n"
            f"Links: valid {int(links.get('valid', 0))} • restricted {int(links.get('restricted', 0))} • broken {int(links.get('broken', 0))} • unavailable {int(links.get('unavailable', 0))} • not checked {int(links.get('not_checked', 0))}\n"
            f"Flagged entries **{int(governance.get('outdated_entries', 0))}** • last link check {str(governance.get('last_link_check', ''))[:10] or '—'}"
        )[:1024],
        inline=False,
    )
    em.set_footer(
        text=(
            "ส่วนตัว • เฉพาะ File Admin • เก็บผลค้นคืนแบบไม่บันทึกข้อความคำถามหรือคำตอบ"
            if is_thai
            else "Private • File Admin only • retrieval telemetry stores no question or answer text"
        )
    )
    append_recovery_footer(em, language, "dashboard")
    return em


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
    )
    async def refresh(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(embed=self._embed(interaction), view=self)

    @discord.ui.button(
        label="Validate citation links",
        emoji="🔗",
        style=discord.ButtonStyle.primary,
        custom_id="rag-quality-validate-links",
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
        result = await asyncio.to_thread(validate_citation_links)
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
        snapshot = await asyncio.to_thread(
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
        snapshot = await asyncio.to_thread(
            administrator_health_snapshot,
            interaction.guild,
        )
        health_view = AdminHealthView(self.user_id, self.language)
        message = await interaction.edit_original_response(
            embed=admin_health_embed(snapshot, self.language),
            view=health_view,
        )
        health_view.message = message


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
            ComplexCommandInfoButton("portfolio", user_id, row=1)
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

    async def _choose(self, interaction: Interaction, level: str):
        set_experience_level(
            self.user_id,
            self.username,
            store_path,
            level,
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
        self.practice_complete = bool(existing_progress.get("onboarding_complete"))
        self.practice_feedback = ""
        self.checkpoint_index = 0
        self.checkpoint_passed = bool(existing_progress.get("onboarding_complete"))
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
        self.page_index = 0
        self._sync_buttons()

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
            "คำถามประยุกต์ 5 ข้อเชื่อมเป้าหมาย พอร์ต บริษัท กลโกง และกระบวนการตัดสินใจ คุณให้คะแนนความมั่นใจก่อนทุกข้อและสะท้อนสิ่งที่เปลี่ยนความคิดตอนจบ\n\n"
            f"สถานะส่วนตัว: **{assessment_state_label(state, language)}** • เปิดทำได้ทุกเมื่อและทบทวนได้ไม่จำกัด"
            if is_thai
            else "Five applied questions connect goals, portfolios, companies, scams, and decision process. You rate confidence before every answer and reflect on what changed your mind at the end.\n\n"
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
            ComplexCommandInfoButton("learn", user_id, row=4)
        )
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
        if not 1 <= last_lesson <= len(LESSONS):
            self.continue_lesson_button.disabled = True
        self.continue_lesson_button.label = tr("button_continue_lesson", self.language)
        self.show_path.label = tr("button_view_curriculum", self.language)
        self.daily_missions.label = tr("button_daily_missions", self.language)
        self.achievements.label = tr("button_achievements", self.language)
        self.glossary_search.label = tr("button_glossary", self.language)
        self.capstone.label = tr("button_capstone", self.language)
        self.topics_to_review.label = tr("button_topics_review", self.language)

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
        row=4,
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
        row=4,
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

    @discord.ui.button(
        label="คำศัพท์",
        emoji="📚",
        style=discord.ButtonStyle.secondary,
        custom_id="learning-glossary",
        row=4,
    )
    async def glossary_search(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        await interaction.response.send_modal(GlossarySearchModal(self.language))

    @discord.ui.button(
        label="Topics to review",
        style=discord.ButtonStyle.secondary,
        custom_id="learning-topics-review",
        row=4,
    )
    async def topics_to_review(
        self,
        interaction: Interaction,
        button: discord.ui.Button,
    ):
        progress = get_learning_progress(
            self.user_id,
            self.username,
            store_path,
        )
        await interaction.response.send_message(
            embed=topics_to_review_embed(progress),
            ephemeral=True,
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
        if self.language == "thai":
            self.buy.label = "ซื้อ"
            self.stay_in_cash.label = "พักเงินสด"
            self.need_more_information.label = "ขอข้อมูลเพิ่ม"
        self.add_item(
            ComplexCommandInfoButton("simulate", user_id, row=1)
        )

        self.round_finished = False
        self.news_shown = False
        self.analysis_done = False
        self._cached_news = None  # {items, brief}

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
            "⚠️ **เนื้อหาสมมติที่ AI สร้าง — ไม่ใช่ข่าวจริง ไม่มีแหล่งข่าวภายนอก และห้ามใช้เป็นข้อมูลซื้อขาย**\n\n"
            if self.language == "thai"
            else "⚠️ **AI-GENERATED FICTION — not real news, not externally sourced, and not trading information.**\n\n"
        )
        if news.get("generation_status") == "service_unavailable":
            separation_notice += (
                "**โหมดสำรอง:** บริการ AI ไม่พร้อมใช้งาน จึงแสดงข่าวฝึกพื้นฐานที่สร้างในระบบแทน\n\n"
                if self.language == "thai"
                else "**Fallback mode:** AI is unavailable, so locally generated basic practice news is shown instead.\n\n"
            )
        cost = _analysis_fee(self.scenario.difficulty, self.money)
        pct_map = {1: 0.5, 2: 1.0, 3: 1.5, 4: 2.0, 5: 2.5}
        pct = pct_map.get(int(self.scenario.difficulty), 1.0)

        disclaimer = (
            f"\n\nคำเตือน: หากกด **วิเคราะห์ข่าว (มีค่าจำลอง)** ระบบจะหักเงินจำลอง **{pct:.1f}%** (~${cost:,}) เพื่อเปิดคำอธิบายเชิงลึก"
            if self.language == "thai"
            else f"\n\nWarning: **Analyze news (simulated fee)** deducts **{pct:.1f}%** of simulated cash (about ${cost:,}) to open a deeper educational explanation."
        )
        empty_news = "ไม่มีข่าวสมมติ" if self.language == "thai" else "No fictional news is available."
        room_for_news = max(
            0,
            4096 - len(separation_notice) - len(disclaimer) - 4,
        )
        news_body = _clip_text("\n".join(lines) or empty_news, room_for_news)
        description = separation_notice + news_body + disclaimer

        embed = Embed(
            title=(
                "🧪 ข่าวสถานการณ์บริษัทจำลองที่ AI สร้าง"
                if self.language == "thai"
                else "🧪 AI-generated fictional company scenario news"
            ),
            description=description,
            color=discord.Color.dark_teal(),
        )
        embed.set_footer(
            text=(
                "เนื้อหาฝึกจำลอง • ไม่เชื่อมกับคลังความรู้ที่มีแหล่งอ้างอิง"
                if self.language == "thai"
                else "Fictional practice material • separate from the sourced knowledge base"
            )
        )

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
                content="This session belongs to another user.",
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
                            generate_news(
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
                        extra = generate_news(
                            self.ai,
                            self.scenario,
                            model_id=self.model_id,
                            language=self.language,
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

        day_path = " | ".join(
            f"D{day} {day_return * 100:+.2f}%"
            for day, day_return in enumerate(daily_returns, start=1)
        ) or ("ไม่มีข้อมูลเส้นทางรายวัน" if self.language == "thai" else "No daily path data")
        event_text = "\n".join(
            f"• {label}" for label in event_labels
        ) or ("• ไม่มีเหตุการณ์เฉพาะ" if self.language == "thai" else "• No specific event")

        desc = [
            (
                f"**แนวทางจากข้อมูลก่อนเห็นผล:** {self.scenario.correct_action}\nผลลัพธ์ของรอบจำลองคำนวณจากเส้นทางตลาดและต้นทุน โดยไม่มีโบนัสแอบแฝงจากตัวเลือกนี้"
                if self.language == "thai"
                else f"**Evidence-based action before seeing the outcome:** {self.scenario.correct_action}\nThe simulated result comes from the market path and costs; the choice receives no hidden bonus."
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
            name="สถานะ" if self.language == "thai" else "Position",
            value=position_label,
            inline=True,
        )
        embed.add_field(
            name="ขนาดสถานะ" if self.language == "thai" else "Position size",
            value=f"${size:,}",
            inline=True,
        )
        if not self.policy.beginner:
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
            name="ยอดเงินใหม่" if self.language == "thai" else "New simulated cash",
            value=f"${new_money:,}",
            inline=True,
        )
        decision_matches_evidence = (
            str(choice).strip().lower()
            == str(self.scenario.correct_action).strip().lower()
        )
        simulation_quality = (
            "strong" if decision_matches_evidence else "needs_review"
        )
        process_note = process_outcome_message(
            simulation_quality,
            pnl,
            self.language,
        )
        embed.add_field(
            name=(
                "กระบวนการตัดสินใจ ≠ P&L"
                if self.language == "thai"
                else "Decision process ≠ P&L"
            ),
            value=(
                f"**{'สอดคล้องกับข้อมูล' if decision_matches_evidence else 'ควรทบทวนข้อมูล'}**\n{process_note}"
                if self.language == "thai"
                else f"**{'Evidence-aligned' if decision_matches_evidence else 'Review the evidence'}**\n{process_note}"
            ),
            inline=False,
        )
        embed.set_footer(
            text=(
                "บริษัท เหตุการณ์ ราคา และต้นทุนทั้งหมดเป็นการจำลองเพื่อการศึกษา "
                "• การขายทำได้ในพอร์ตเมื่อถือสินทรัพย์นั้นอยู่เท่านั้น"
                if self.language == "thai"
                else "Companies, events, prices, and costs are educational simulations • Selling is available in the portfolio only for assets already owned"
            )
        )

        # Plot the exact market path used by the P&L calculation.
        outcome_path = generate_outcome_graph(
            self.graph_csv_path,
            market_return,
            self.scenario.name,
            self.scenario.sector,
            fallback_png_path=self.graph_png_path,
            daily_returns=daily_returns,
        )
        outcome_file = (
            None
            if self.text_only
            else _file_from_path(outcome_path)
        )
        survey_view = (
            FirstSimulationSurveyView(
                self.user_id,
                self.username,
                self.language,
            )
            if is_first_simulation
            else None
        )
        if outcome_file:
            embed.set_image(url=f"attachment://{outcome_file.filename}")
            await safe_followup(
                interaction,
                embed=embed,
                ephemeral=self.private,
                file=outcome_file,
                view=survey_view,
            )
        else:
            await safe_followup(
                interaction,
                embed=embed,
                ephemeral=self.private,
                view=survey_view,
            )

    async def run_paid_analysis(self, interaction: Interaction):
        if interaction.user.id != self.user_id:
            await safe_followup(
                interaction,
                content="This session belongs to another user.",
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
        cost = _analysis_fee(self.scenario.difficulty, current_money)
        adjustment = adjust_user_money(
            self.user_id,
            self.username,
            self.store_path,
            -cost,
        )
        cost = -int(adjustment["applied_delta"])
        self.money = adjustment["after"]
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
            -cost,
            cost,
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
            f"💸 ค่าบริการวิเคราะห์จำลอง: **-${cost:,}** | เงินจำลองคงเหลือ: **${self.money:,}**\n"
            "เพื่อการศึกษาเท่านั้น ไม่ใช่คำแนะนำการลงทุนจริง"
            if self.language == "thai"
            else f"💸 Simulated analysis fee: **-${cost:,}** | remaining simulated cash: **${self.money:,}**\n"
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
        await safe_followup(
            interaction,
            embed=em,
            ephemeral=self.private,
        )

    @discord.ui.button(label="Buy", style=discord.ButtonStyle.primary)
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

    @discord.ui.button(
        label="Need More Information",
        style=discord.ButtonStyle.success,
        custom_id="read_news",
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

    @discord.ui.button(label="Stay in Cash", style=discord.ButtonStyle.secondary)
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


class PaidAnalysisConfirmView(OwnedView):
    def __init__(self, parent):
        super().__init__(
            parent.user_id,
            timeout=120,
            language=parent.language,
            recovery_command="simulate",
        )
        self.parent = parent
        self.confirm.label = "ยืนยันค่าจำลอง" if self.language == "thai" else "Confirm simulated fee"
        self.cancel.label = "ยกเลิก" if self.language == "thai" else "Cancel"

    @discord.ui.button(label="Confirm simulated fee", style=discord.ButtonStyle.danger)
    async def confirm(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.defer(ephemeral=self.parent.private, thinking=False)
        await self.parent.run_paid_analysis(interaction)

    @discord.ui.button(label="Cancel", style=discord.ButtonStyle.secondary)
    async def cancel(self, interaction: Interaction, button: discord.ui.Button):
        await interaction.response.edit_message(content="Cancelled." if self.language == "english" else "ยกเลิกแล้ว", view=None)


class NewsAnalysisView(ErrorHandledView):
    def __init__(self, parent: InvestView):
        super().__init__(
            timeout=120,
            language=parent.language,
            recovery_command="simulate",
        )
        self.parent = parent
        self.analyze.label = (
            "วิเคราะห์ข่าว (มีค่าจำลอง)"
            if parent.language == "thai"
            else "Analyze news (simulated fee)"
        )

    @discord.ui.button(
        label="Analyze news",
        style=discord.ButtonStyle.danger,
    )
    async def analyze(self, interaction: Interaction, button: discord.ui.Button):
        if self.parent.policy.requires_complex_confirmation:
            cost = _analysis_fee(
                self.parent.scenario.difficulty,
                self.parent.money,
            )
            await interaction.response.send_message(
                content=(
                    f"ยืนยันหักค่าบริการจำลอง **${cost:,}** เพื่อเปิดคำอธิบายเพิ่มหรือไม่? การยกเลิกไม่กระทบแบบฝึก"
                    if self.parent.language == "thai"
                    else f"Confirm the **${cost:,} simulated fee** to open more explanation? Cancelling does not affect the exercise."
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
    STRUCTURED_LOGGER.log(
        "info",
        "bot_ready",
        bot_version=BOT_VERSION,
        registered_commands=len(command_health.registered),
        guild_count=len(bot.guilds),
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
    preferences = personalized_preferences(
        interaction.user.id,
        interaction.user.name,
    )
    await safe_followup(
        interaction,
        embed=accessibility_settings_embed(preferences),
        view=AccessibilitySettingsView(
            interaction.user.id,
            interaction.user.name,
            preferences,
        ),
        ephemeral=True,
    )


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
    try:
        student_role, role_was_added = await assign_student_role(
            interaction.user
        )
    except PermissionError as exc:
        await safe_followup(
            interaction,
            content=tr("start_role_permission_detail", language, error=exc),
            ephemeral=True,
        )
        return
    except (Forbidden, HTTPException):
        await safe_followup(
            interaction,
            content=tr("start_role_permission", language),
            ephemeral=True,
        )
        return
    if role_was_added:
        record_admin_audit(
            interaction,
            user_id,
            interaction.user.display_name,
            "student_self_enroll",
            {"role": student_role.name},
        )
    role_status = "✅ " + tr(
        "start_role_assigned" if role_was_added else "start_role_existing",
        language,
        role=student_role.name,
    )
    progress = get_learning_progress(user_id, username, store_path)
    money = get_user_money(user_id, username, store_path)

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
    em.set_footer(
        text=tr("simulation_disclaimer_footer", language)
    )
    await safe_followup(
        interaction,
        embed=em,
        view=ExperienceLevelView(user_id, username, language),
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
        em = Embed(
            title=f"🎓 {tr('learn_tutorial_title', preferences['language'])}",
            description=tr("learn_tutorial_description", preferences["language"]),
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
    text_only = preferences["visual_mode"] == "text_only"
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

    prepared = SIMULATION_INTERACTIONS.prepare(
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

    em = Embed(
        title=f"📈 {scenario.name} — {scenario.sector}",
        description=compact_text(scenario.summary, policy, 1800),
        color=discord.Color.blue(),
    )
    if scenario.generation_status == "service_unavailable":
        em.add_field(
            name=(
                "โหมดสำรองชั่วคราว"
                if is_thai
                else "Temporary fallback mode"
            ),
            value=(
                "บริการสร้างเนื้อหาด้วย AI ไม่พร้อมใช้งานในขณะนี้ ระบบจึงใช้สถานการณ์จำลองพื้นฐานแทน ฟีเจอร์อื่นและข้อมูลที่บันทึกไว้ไม่ได้รับผลกระทบ"
                if is_thai
                else "AI generation is unavailable right now, so this exercise uses a basic local scenario. Other features and saved progress are unaffected."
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
        value=business,
        inline=False,
    )
    if not policy.beginner:
        em.add_field(name="ยอดเงิน" if is_thai else "Cash", value=f"${money:,}", inline=True)
        em.add_field(name="เพดานลงทุน" if is_thai else "Position limit", value=f"${cap:,}", inline=True)
    em.add_field(name="ขนาดสถานะ" if is_thai else "Position size", value=f"${invest_amount:,}", inline=True)
    em.add_field(
        name="ขนาดสถานะ ≠ ผลขาดทุน" if is_thai else "Position size ≠ possible loss",
        value=(
            "ขนาดสถานะคือมูลค่าที่เปิดรับ ไม่ใช่จำนวนที่ต้องขาดทุนแน่นอน ผลขาดทุนขึ้นกับเส้นทางราคา ต้นทุน และแผนความเสี่ยง"
            if is_thai
            else "Position size is the amount exposed, not a guaranteed loss amount. Possible loss depends on the price path, costs, and risk plan."
        ),
        inline=False,
    )
    if not policy.beginner:
        em.add_field(
            name="กรอบเวลาจำลอง" if is_thai else "Simulation period",
            value="5 วันตลาด" if is_thai else "5 market days",
            inline=True,
        )
    if scenario.scenario_seed is not None:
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
    em.add_field(
        name=("ตัวอย่างนำทาง" if is_thai else "Guided example")
        if policy.guided_examples
        else ("คำอธิบายกราฟแบบข้อความ" if is_thai else "Chart in text"),
        value=guided_example("simulation", preferences["language"])
        if policy.guided_examples
        else (
            f"แนวโน้มข้อมูลราคาก่อนเริ่มสถานการณ์: **{trend}**\nหลังจบรอบ บอตจะแสดงผลตอบแทนของแต่ละวันเป็นข้อความ D1–D5"
            if is_thai
            else f"Price-data trend before the scenario: **{trend}**\nAfter the round, daily returns will be shown as D1-D5."
        ),
        inline=False,
    )
    em.add_field(
        name="มุมมอง" if is_thai else "Personalized view",
        value=personalization_note(policy, preferences["language"]),
        inline=False,
    )
    em.set_footer(
        text=(
            (
                "บริษัท กราฟ ข่าว และราคาเป็นข้อมูลจำลองเพื่อการศึกษา "
                "• ผลตลาดมีความไม่แน่นอน"
            )
            if is_thai
            else (
                "Companies, charts, news, and prices are educational simulations "
                "• Market outcomes are uncertain"
            )
        )
    )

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
    )

    if file_obj:
        em.set_image(url=f"attachment://{file_obj.filename}")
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
            items = refresh_daily_news_real(AI, MODEL_ID, DATA_DIR)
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
            "🧪 ข่าวฝึกสมมติที่ AI สร้าง — ไม่ใช่ข่าวสด"
            if preferences["language"] == "thai"
            else "🧪 AI-generated practice headlines — not live news"
        ),
        description=separation_notice + news_body,
        color=discord.Color.dark_gold(),
    )
    embed.set_footer(
        text=(
            f"สร้างรอบเวลา {NEWS_HH:02d}:{NEWS_MM:02d} น. • เนื้อหาสมมติไม่ใช้เป็นแหล่งอ้างอิง RAG"
            if preferences["language"] == "thai"
            else f"Generated on the {NEWS_HH:02d}:{NEWS_MM:02d} cycle • fictional material is never a RAG citation"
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
        "Ask sourced questions, rate answers, and open fictional practice news",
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
    all_members = {
        member.id: member
        for member in guild.members
        if not member.bot
    }
    admin_role = management_role(guild, BOT_ADMIN_ROLE_NAME)
    admin_role_configured = (
        configured_role_id(guild, BOT_ADMIN_ROLE_NAME) is not None
    )
    student_role = management_role(guild, STUDENT_ROLE_NAME)
    student_role_configured = (
        configured_role_id(guild, STUDENT_ROLE_NAME) is not None
    )
    members = {
        member_id: member
        for member_id, member in all_members.items()
        if (
            not student_role_configured
            or (student_role is not None and is_student_member(member))
        )
    }
    server_rows = {
        user_id: {
            **row,
            "username": members[user_id].display_name,
        }
        for user_id, row in users.items()
        if user_id in members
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
        if student_role_configured and (
            student_role is None or not is_student_member(student)
        ):
            await safe_followup(
                interaction,
                content=(
                    f"สมาชิกคนนี้ยังไม่มีบทบาท **{STUDENT_ROLE_NAME}** "
                    "เพิ่มบทบาทจากปุ่มจัดการบทบาทก่อน"
                    if is_thai
                    else f"This member does not have the **{STUDENT_ROLE_NAME}** role. Use **Manage roles** before opening a learner report."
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
        members,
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
            f"ป้าย Bot Admin: **{len(admin_role.members)} คน**"
            if admin_role is not None
            else "Bot Admin: **ไม่พบบทบาทที่ตั้งค่าไว้**"
            if admin_role_configured
            else "Bot Admin: **ยังไม่ได้ตั้งค่า**"
        )
        student_role_status = (
            f"Student: **{len(student_role.members)} คน**"
            if student_role is not None
            else "Student: **ไม่พบบทบาทที่ตั้งค่าไว้**"
            if student_role_configured
            else "Student: **ยังไม่ได้ตั้งค่า**"
        )
    else:
        admin_role_status = (
            f"Bot Admin display role: **{len(admin_role.members)} members**"
            if admin_role is not None
            else "Bot Admin: **configured role was not found**"
            if admin_role_configured
            else "Bot Admin: **not configured**"
        )
        student_role_status = (
            f"Student role: **{len(student_role.members)} members**"
            if student_role is not None
            else "Student: **configured role was not found**"
            if student_role_configured
            else "Student: **not configured**"
        )
    missing_role_warning = (
        (
            "\nคำเตือน: บทบาทที่ตั้งค่าไว้ถูกลบ กรุณาให้ File Admin ใช้ปุ่มจัดการบทบาทเพื่อสร้างใหม่"
            if is_thai
            else "\nWarning: a configured role was deleted. A File Admin can recreate it with **Manage roles**."
        )
        if (
            (admin_role_configured and admin_role is None)
            or (student_role_configured and student_role is None)
        )
        else ""
    )
    overview_embed.add_field(
        name="ระบบบทบาท" if is_thai else "Role system",
        value=(
            f"{admin_role_status} • {student_role_status}"
            f"{missing_role_warning}"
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
        files, rows = await asyncio.to_thread(rebuild_index)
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
    result = await asyncio.to_thread(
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
        answer_event = record_rag_query_event(
            guild_id=getattr(interaction.guild, "id", None),
            language=preferences["language"],
            question=question,
            hits=refs,
            answered=bool(result.get("answered")),
            failure_reason=result.get("failure_reason", ""),
            category=answer_category,
        )
    except Exception:
        pass
    label = result.get(
        "refs_label",
        "อ้างอิง" if is_thai else "Sources",
    )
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
            if result.get("generation_status") == "service_unavailable"
            else discord.Color.blurple()
        ),
    )
    if result.get("generation_status") == "service_unavailable":
        em.add_field(
            name="สถานะบริการ" if is_thai else "Service status",
            value=(
                "พบแหล่งความรู้แล้ว แต่บริการสร้างคำอธิบายไม่พร้อมใช้งานในขณะนี้ คำสั่งอื่นและข้อมูลที่บันทึกไว้ยังใช้งานได้ตามปกติ"
                if is_thai
                else "Relevant knowledge was found, but the explanation service is temporarily unavailable. Other commands and saved data remain available."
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
                "เลือก **มีประโยชน์**, **ไม่ชัดเจน** หรือ **ไม่ถูกต้อง** ด้านล่าง ระบบไม่เก็บข้อความคำถามหรือคำตอบในบันทึกคุณภาพ"
                if is_thai
                else "Choose **Helpful**, **Unclear**, or **Incorrect** below. Quality telemetry stores neither the question nor answer text."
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

def leaderboard_state(
    interaction: Interaction,
    category: str = "learning",
) -> tuple[dict, str, bool]:
    """Build a server-scoped board while retaining the caller's private result."""
    preferences = get_user_preferences(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    private = prefers_private(preferences)
    _ = get_user_money(
        interaction.user.id,
        interaction.user.name,
        store_path,
    )
    all_users = get_all_users(store_path)
    member_ids = None
    if interaction.guild is not None:
        member_ids = {
            member.id
            for member in interaction.guild.members
            if not member.bot
        }
    board = build_learning_leaderboard(
        all_users,
        len(LESSONS),
        category,
        interaction.user.id,
        member_ids,
    )
    return board, preferences["language"], private


def _leaderboard_metric_text(entry: dict, category: str, is_thai: bool) -> str:
    if category == "lessons":
        return (
            f"**{entry['lessons_completed']}/{entry['lesson_count']} บท** "
            f"({entry['lesson_score']:.1f}%)"
            if is_thai
            else f"**{entry['lessons_completed']}/{entry['lesson_count']} lessons** "
            f"({entry['lesson_score']:.1f}%)"
        )
    if category == "reflection":
        return (
            f"**{entry['reflection_score']:.1f}/100** • "
            f"ทบทวนคุณภาพสูง {entry['strong_reflections']}/{entry['reflection_count']}"
            if is_thai
            else f"**{entry['reflection_score']:.1f}/100** • "
            f"{entry['strong_reflections']}/{entry['reflection_count']} strong reflections"
        )
    if category == "risk_planning":
        return (
            f"**{entry['risk_planning_score']:.1f}/100** • "
            f"มีแผน {entry['prepared_risk_plans']}/{entry['planned_entries']} รายการ"
            if is_thai
            else f"**{entry['risk_planning_score']:.1f}/100** • "
            f"{entry['prepared_risk_plans']}/{entry['planned_entries']} positions planned"
        )
    if category == "diversification":
        if not entry.get("risk_has_positions"):
            return (
                "**ยังประเมินไม่ได้** • ยังไม่มีสินทรัพย์"
                if is_thai
                else "**Not assessed yet** • no holdings"
            )
        detail = (
            f"สัดส่วนใหญ่สุด {entry['largest_position_pct']:.1f}% • "
            f"กลุ่มพฤติกรรมสูงสุด {entry['similar_group_pct']:.1f}%"
            if is_thai
            else f"largest position {entry['largest_position_pct']:.1f}% • "
            f"largest behaviour group {entry['similar_group_pct']:.1f}%"
        )
        return f"**{entry['diversification_score']:.1f}/100** • {detail}"
    if category == "participation":
        return (
            f"**{entry['participation_score']:.1f}/100** • "
            f"ทำภารกิจ {entry['mission_days_completed']} วัน"
            if is_thai
            else f"**{entry['participation_score']:.1f}/100** • "
            f"{entry['mission_days_completed']} mission days completed"
        )
    if category == "net_worth":
        return (
            f"**${entry['net_worth']:,.2f}** • เพื่อความบันเทิงเท่านั้น"
            if is_thai
            else f"**${entry['net_worth']:,.2f}** • entertainment only"
        )
    return (
        f"**{entry['learning_score']:.1f}/100** • "
        f"บทเรียน {entry['lessons_completed']}/{entry['lesson_count']}"
        if is_thai
        else f"**{entry['learning_score']:.1f}/100** • "
        f"lessons {entry['lessons_completed']}/{entry['lesson_count']}"
    )


def _leaderboard_public_metric_text(
    entry: dict,
    category: str,
    is_thai: bool,
) -> str:
    """Expose only the minimum score needed for a public ranking row."""
    if category == "lessons":
        return (
            f"**{entry['lessons_completed']}/{entry['lesson_count']} บท**"
            if is_thai
            else f"**{entry['lessons_completed']}/{entry['lesson_count']} lessons**"
        )
    if category == "net_worth":
        return (
            f"**${entry['net_worth']:,.2f}** • เพื่อความบันเทิงเท่านั้น"
            if is_thai
            else f"**${entry['net_worth']:,.2f}** • entertainment only"
        )
    field = LEADERBOARD_CATEGORIES[category]["field"]
    return f"**{entry[field]:.1f}/100**"


def learning_leaderboard_embed(
    board: dict,
    language: str = "english",
    policy: PersonalizationPolicy | None = None,
) -> Embed:
    policy = policy or personalization_policy("familiar", "standard")
    is_thai = language == "thai"
    category = board["category"]
    definition = board["definition"]
    category_label = definition["thai"] if is_thai else definition["label"]
    entertainment = bool(definition.get("entertainment"))
    title = (
        f"🎮 อันดับมูลค่าจำลอง — เพื่อความบันเทิงเท่านั้น"
        if entertainment and is_thai
        else "🎮 Simulated net worth — entertainment only"
        if entertainment
        else f"{definition['emoji']} อันดับ{category_label}"
        if is_thai
        else f"{definition['emoji']} {category_label} leaderboard"
    )
    if entertainment:
        description = (
            "มุมมองเสริมนี้ไม่มีผลต่ออันดับการเรียน XP เหรียญ หรือความก้าวหน้า "
            "กำไรชั่วคราวไม่ใช่หลักฐานว่าตัดสินใจได้ดี"
            if is_thai
            else "This optional view does not affect learning rank, XP, badges, or "
            "progress. A temporary gain is not evidence of a sound decision."
        )
        color = discord.Color.orange()
    else:
        description = (
            "อันดับหลักวัดความก้าวหน้าทางการเรียนและคุณภาพกระบวนการตัดสินใจ "
            "ไม่ใช้กำไร ผลตอบแทน อัตราชนะ หรือมูลค่าพอร์ต"
            if is_thai
            else "The primary ranking measures learning progress and decision process. "
            "Profit, returns, win rate, and net worth are never scoring inputs."
        )
        color = discord.Color.blurple()

    entries = board["entries"][:10]
    if entries:
        lines = []
        for entry in entries:
            crown = "👑 " if entry["rank"] == 1 else ""
            lines.append(
                f"{crown}**#{entry['rank']} {entry['username']}** — "
                f"{_leaderboard_public_metric_text(entry, category, is_thai)}"
            )
        ranking_text = "\n".join(lines)
    else:
        ranking_text = (
            "ยังไม่มีผู้เรียนที่เลือกแสดงในอันดับนี้"
            if is_thai
            else "No learners are currently visible in this ranking."
        )

    em = Embed(title=title, description=description, color=color)
    em.add_field(
        name=(f"10 อันดับแรก — {category_label}" if is_thai else f"Top 10 — {category_label}"),
        value=ranking_text[:1024],
        inline=False,
    )

    caller = board.get("caller")
    if caller is None:
        caller_text = "ยังไม่มีข้อมูลของคุณ" if is_thai else "You do not have ranking data yet."
    elif caller["ranking_visibility"] == "hidden":
        metric = _leaderboard_metric_text(caller, category, is_thai)
        caller_text = (
            f"**ซ่อนจากสาธารณะ** • ผลส่วนตัวของคุณ: {metric}"
            if is_thai
            else f"**Hidden from public rankings** • Your private result: {metric}"
        )
    else:
        metric = _leaderboard_metric_text(caller, category, is_thai)
        caller_text = (
            f"**อันดับ {board['caller_rank']}/{board['visible_count']}** • {metric}"
            if is_thai
            else f"**Rank {board['caller_rank']}/{board['visible_count']}** • {metric}"
        )
    em.add_field(
        name="สถานะของคุณ" if is_thai else "Your status",
        value=caller_text[:1024],
        inline=False,
    )

    if category == "learning":
        em.add_field(
            name="วิธีคิดคะแนนการเรียน" if is_thai else "How the learning score works",
            value=formula_explanation("learning_score", policy, language),
            inline=False,
        )
    elif not entertainment:
        score_explanations = {
            "lessons": (
                "นับบทเรียนที่จบจากทุกบทที่เลือกเอง"
                if is_thai
                else "Counts completed lessons from the lessons each learner chose."
            ),
            "reflection": (
                "ให้คะแนนการทบทวนกระบวนการสูงสุด 3 ครั้ง ตามความครบถ้วนของหลักฐาน แผน และบทเรียนที่ได้"
                if is_thai
                else "Scores up to three process reflections for the quality of evidence, plan review, and lessons learned."
            ),
            "risk_planning": (
                "นับสถานะที่มีแผนความเสี่ยงเฉพาะเจาะจง สูงสุด 3 แผนเพื่อได้คะแนนเต็ม"
                if is_thai
                else "Counts positions with a specific risk plan; three prepared plans earn full credit."
            ),
            "diversification": (
                "ประเมินการกระจายตามจำนวนสถานะ ประเภทสินทรัพย์ กลุ่มธุรกิจ การกระจุกตัว และพฤติกรรมร่วม"
                if is_thai
                else "Assesses positions, asset types, sectors, concentration, and shared behaviour factors."
            ),
            "participation": (
                "นับวันที่ทำภารกิจและความหลากหลายของกิจกรรมการเรียน ไม่มีการหักคะแนนเมื่อขาดช่วง"
                if is_thai
                else "Counts completed mission days and learning-activity breadth; missing a streak never removes points."
            ),
        }
        em.add_field(
            name="วิธีคิดคะแนน" if is_thai else "How this score works",
            value=score_explanations[category][:1024],
            inline=False,
        )
    if not entertainment:
        em.add_field(
            name="หลักความปลอดภัย" if is_thai else "Safety rule",
            value=(
                "การถือกระจุกตัวหรือสินทรัพย์ที่เคลื่อนไหวคล้ายกันลดได้เฉพาะคะแนนการกระจาย "
                "กำไรชั่วคราวไม่สามารถชดเชยหรือเพิ่มอันดับการเรียน • อันดับสาธารณะ"
                "แสดงเฉพาะคะแนน ไม่แสดงรายการถือครอง ข้อความแผน หรือข้อความทบทวน"
                if is_thai
                else "Concentration and similarly behaving holdings can only lower the "
                "diversification score. Temporary gains cannot offset this or raise a learning rank. "
                "Public rows show scores, never holdings or written plans and reflections."
            ),
            inline=False,
        )
    em.set_footer(
        text=(
            f"แสดง {board['visible_count']} คน • ซ่อน {board['hidden_count']} คน • "
            "เปลี่ยนการแสดงผลได้ทุกเมื่อใน /settings"
            if is_thai
            else f"{board['visible_count']} visible • {board['hidden_count']} hidden • "
            "Change your visibility any time in /settings"
        )
    )
    append_recovery_footer(em, language, "profile")
    return em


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
def run_bot() -> None:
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
