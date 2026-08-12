# User_Data.py
# Versioned SQLite store with legacy CSV migration

import csv
import contextvars
import functools
import json
import sqlite3
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

from .Progression import (
    DAILY_COMPLETION_BONUS_XP,
    MISSION_DEFINITIONS,
    MISSION_XP,
    achievement_catalog,
    bangkok_date_key,
    mission_snapshot,
    reset_daily_state,
)
from .Paper_Portfolio import (
    PortfolioError,
    advance_portfolio_account,
    buy_asset,
    current_market_date,
    normalize_holdings,
    normalize_market_date,
    sell_asset,
)
from .Accessibility import (
    default_preferences,
    normalize_preferences,
    validate_preference,
)
from .Trade_Journal import (
    DEFAULT_SELL_REASON,
    normalize_trade_journal,
    record_buy_journal,
    record_sell_journal,
    record_trade_reflection,
)
from .Learning_Content import normalize_learning_goal
from .Learning_Recommendations import (
    normalize_completed_lessons,
    normalize_lesson_counts,
)
from .Learning_Assessment import (
    apply_assessment_result,
    assessment_overview,
    mark_introduced,
    normalize_assessment_record,
    normalize_assessment_records,
)
from .Global_Identity import (
    apply_chosen_portfolio,
    merge_learner_accounts,
)
from .Curriculum import LESSONS

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DEFAULT_CSV_PATH = DATA_DIR / "users.csv"
CSV_PATH = DEFAULT_CSV_PATH
DB_PATH = DATA_DIR / "users.sqlite3"
DATABASE_SCHEMA_VERSION = 5
LEGACY_GUILD_ID = 0
_ACTIVE_GUILD_ID = contextvars.ContextVar(
    "invest_learning_guild_id",
    default=LEGACY_GUILD_ID,
)
_STORE_OPERATION_LOCK = threading.RLock()
_MEMBERSHIP_TOUCHES = contextvars.ContextVar(
    "invest_learning_membership_touches",
    default=None,
)


def _serialized_store_operation(function):
    """Keep each legacy read-modify-write API atomic inside the bot process."""
    @functools.wraps(function)
    def wrapped(*args, **kwargs):
        with _STORE_OPERATION_LOCK:
            return function(*args, **kwargs)
    return wrapped

HEADER = [
    "user_id",
    "username",
    "money",
    "rounds",
    "total_gain",
    "total_loss",
    "wins",
    "losses",
    "experience_level",
    "onboarding_complete",
    "tutorial_started",
    "tutorial_page_index",
    "tutorial_practice_complete",
    "tutorial_checkpoint_index",
    "lesson_progress",
    "completed_lessons",
    "learning_goal",
    "last_learning_lesson",
    "learning_xp",
    "quiz_attempts",
    "lesson_attempts",
    "lesson_mistakes",
    "last_mistake_lesson",
    "lesson_assessments",
    "capstone_assessment",
    "practice_rounds",
    "rag_questions",
    "mission_date",
    "mission_lesson",
    "mission_practice",
    "mission_question",
    "mission_bonus_claimed",
    "mission_days_completed",
    "badges",
    "portfolio_holdings",
    "portfolio_trade_count",
    "portfolio_realized_pnl",
    "portfolio_realized_price_movement",
    "portfolio_realized_cost_basis",
    "portfolio_fees_paid",
    "portfolio_spread_paid",
    "portfolio_slippage_paid",
    "portfolio_rounding_adjustment",
    "portfolio_market_date",
    "portfolio_analysis_started",
    "portfolio_activity_log",
    "portfolio_dividends_received",
    "portfolio_cash_interest_received",
    "portfolio_stock_split_count",
    "trade_journal",
    "language",
    "reading_mode",
    "visual_mode",
    "privacy_mode",
    "display_density",
    "motion_mode",
    "ranking_visibility",
]

def active_database_path() -> Path:
    """Use a matching temporary DB when tests override the legacy CSV path."""
    csv_path = Path(CSV_PATH)
    try:
        is_default = csv_path.resolve() == DEFAULT_CSV_PATH.resolve()
    except OSError:
        is_default = csv_path == DEFAULT_CSV_PATH
    return DB_PATH if is_default else csv_path.with_suffix(".sqlite3")


def active_guild_id() -> int:
    try:
        value = int(_ACTIVE_GUILD_ID.get())
    except (TypeError, ValueError):
        return LEGACY_GUILD_ID
    return value if value > 0 else LEGACY_GUILD_ID


def set_active_guild_id(guild_id: int | None):
    try:
        normalized = int(guild_id)
    except (TypeError, ValueError):
        normalized = LEGACY_GUILD_ID
    if normalized <= 0:
        normalized = LEGACY_GUILD_ID
    return _ACTIVE_GUILD_ID.set(normalized)


def reset_active_guild_id(token) -> None:
    _ACTIVE_GUILD_ID.reset(token)


@contextmanager
def guild_data_scope(guild_id: int | None):
    token = set_active_guild_id(guild_id)
    try:
        yield active_guild_id()
    finally:
        reset_active_guild_id(token)


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _connect() -> sqlite3.Connection:
    path = active_database_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    connection = sqlite3.connect(path, timeout=30.0)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    connection.execute("PRAGMA busy_timeout = 30000")
    return connection


@contextmanager
def database_connection():
    """Yield a configured connection and always release its file handle."""
    connection = _connect()
    try:
        yield connection
    finally:
        connection.close()


def _migrate_to_global_identity(connection: sqlite3.Connection) -> None:
    """Promote per-server users rows into global learners + server memberships."""
    connection.executescript(
        """
        CREATE TABLE IF NOT EXISTS global_learners (
            user_id INTEGER PRIMARY KEY,
            username TEXT NOT NULL,
            data_json TEXT NOT NULL,
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_active_at TEXT NOT NULL
        );
        CREATE INDEX IF NOT EXISTS idx_global_learners_last_active
            ON global_learners(last_active_at);
        CREATE TABLE IF NOT EXISTS server_memberships (
            guild_id INTEGER NOT NULL,
            user_id INTEGER NOT NULL,
            display_name TEXT NOT NULL DEFAULT '',
            ranking_visibility TEXT NOT NULL DEFAULT 'hidden',
            created_at TEXT NOT NULL,
            updated_at TEXT NOT NULL,
            last_active_at TEXT NOT NULL,
            PRIMARY KEY (guild_id, user_id)
        );
        CREATE INDEX IF NOT EXISTS idx_server_memberships_user
            ON server_memberships(user_id);
        CREATE TABLE IF NOT EXISTS server_settings (
            guild_id INTEGER PRIMARY KEY,
            data_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        );
        """
    )
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type = 'table'"
        )
    }
    if "users" not in tables:
        return
    existing_learners = connection.execute(
        "SELECT COUNT(*) AS count FROM global_learners"
    ).fetchone()["count"]
    if int(existing_learners) > 0:
        return

    records = connection.execute(
        """
        SELECT guild_id, user_id, username, data_json,
               created_at, updated_at, last_active_at
        FROM users
        """
    ).fetchall()
    grouped: dict[int, list[dict]] = {}
    for record in records:
        try:
            payload = json.loads(record["data_json"])
        except (TypeError, json.JSONDecodeError):
            payload = {}
        if not isinstance(payload, dict):
            payload = {}
        payload = dict(payload)
        payload["username"] = record["username"] or payload.get("username", "")
        user_id = int(record["user_id"])
        grouped.setdefault(user_id, []).append(
            {
                "guild_id": int(record["guild_id"]),
                "username": record["username"] or "",
                "payload": payload,
                "created_at": record["created_at"],
                "updated_at": record["updated_at"],
                "last_active_at": record["last_active_at"],
            }
        )

    for user_id, candidates in grouped.items():
        merged, _archived = merge_learner_accounts(
            [
                {
                    "guild_id": item["guild_id"],
                    "username": item["username"],
                    "payload": item["payload"],
                    "updated_at": item["updated_at"],
                }
                for item in candidates
            ]
        )
        username = merged.get("username") or candidates[0]["username"] or ""
        created_at = min(item["created_at"] for item in candidates)
        updated_at = max(item["updated_at"] for item in candidates)
        last_active_at = max(item["last_active_at"] for item in candidates)
        connection.execute(
            """
            INSERT INTO global_learners(
                user_id, username, data_json,
                created_at, updated_at, last_active_at
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                username,
                json.dumps(merged, ensure_ascii=False, sort_keys=True, separators=(",", ":")),
                created_at,
                updated_at,
                last_active_at,
            ),
        )
        for item in candidates:
            ranking = (
                "shown"
                if str(item["payload"].get("ranking_visibility", "hidden")).lower()
                == "shown"
                else "hidden"
            )
            connection.execute(
                """
                INSERT INTO server_memberships(
                    guild_id, user_id, display_name, ranking_visibility,
                    created_at, updated_at, last_active_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(guild_id, user_id) DO NOTHING
                """,
                (
                    int(item["guild_id"]),
                    user_id,
                    item["username"] or "",
                    ranking,
                    item["created_at"],
                    item["updated_at"],
                    item["last_active_at"],
                ),
            )

    connection.execute("ALTER TABLE users RENAME TO users_legacy_v2")


def _migrate_membership_activity(connection: sqlite3.Connection) -> None:
    """Add per-server community activity JSON used by safe learning boards."""
    columns = {
        str(row[1])
        for row in connection.execute("PRAGMA table_info(server_memberships)").fetchall()
    }
    if "activity_json" not in columns:
        connection.execute(
            """
            ALTER TABLE server_memberships
            ADD COLUMN activity_json TEXT NOT NULL DEFAULT '{}'
            """
        )


def _apply_database_migrations(connection: sqlite3.Connection) -> None:
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS schema_migrations (
            version INTEGER PRIMARY KEY,
            applied_at TEXT NOT NULL
        )
        """
    )
    applied = {
        int(row["version"])
        for row in connection.execute(
            "SELECT version FROM schema_migrations"
        ).fetchall()
    }
    migrations = {
        1: (
            """
            CREATE TABLE IF NOT EXISTS users (
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                username TEXT NOT NULL,
                data_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_active_at TEXT NOT NULL,
                PRIMARY KEY (guild_id, user_id)
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_users_last_active ON users(last_active_at)",
        ),
        2: (
            """
            CREATE TABLE IF NOT EXISTS processed_interactions (
                interaction_id TEXT PRIMARY KEY,
                guild_id INTEGER NOT NULL,
                user_id INTEGER NOT NULL,
                action TEXT NOT NULL,
                processed_at TEXT NOT NULL
            )
            """,
            """
            CREATE TABLE IF NOT EXISTS rate_limit_events (
                event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                scope_key TEXT NOT NULL,
                action TEXT NOT NULL,
                occurred_at REAL NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_rate_limit_lookup ON rate_limit_events(scope_key, action, occurred_at)",
        ),
        3: _migrate_to_global_identity,
        4: (
            """
            CREATE TABLE IF NOT EXISTS background_jobs (
                job_id TEXT PRIMARY KEY,
                job_type TEXT NOT NULL,
                payload_json TEXT NOT NULL,
                status TEXT NOT NULL,
                result_json TEXT,
                error_text TEXT,
                attempts INTEGER NOT NULL DEFAULT 0,
                max_attempts INTEGER NOT NULL DEFAULT 3,
                available_at REAL NOT NULL,
                locked_by TEXT,
                locked_at REAL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_background_jobs_claim ON background_jobs(status, available_at)",
            """
            CREATE TABLE IF NOT EXISTS alert_events (
                alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
                alert_type TEXT NOT NULL,
                severity TEXT NOT NULL,
                message TEXT NOT NULL,
                details_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                recovered_at TEXT
            )
            """,
            "CREATE INDEX IF NOT EXISTS idx_alert_events_open ON alert_events(alert_type, recovered_at)",
        ),
        5: _migrate_membership_activity,
    }
    for version in range(1, DATABASE_SCHEMA_VERSION + 1):
        if version in applied:
            continue
        try:
            connection.execute("BEGIN IMMEDIATE")
            step = migrations[version]
            if callable(step):
                step(connection)
            else:
                for statement in step:
                    connection.execute(statement)
            connection.execute(
                "INSERT INTO schema_migrations(version, applied_at) VALUES (?, ?)",
                (version, _utc_now()),
            )
            connection.commit()
        except Exception:
            connection.rollback()
            raise


def database_schema_version() -> int:
    with database_connection() as connection:
        _apply_database_migrations(connection)
        row = connection.execute(
            "SELECT COALESCE(MAX(version), 0) AS version FROM schema_migrations"
        ).fetchone()
    return int(row["version"])

def _read_legacy_csv_rows() -> dict[int, dict]:
    rows: dict[int, dict] = {}
    if CSV_PATH.exists():
        with open(CSV_PATH, "r", newline="", encoding="utf-8") as f:
            r = csv.DictReader(f)
            for row in r:
                try:
                    uid = int(row.get("user_id", "0"))
                except ValueError:
                    continue

                def _iv(key, default=0, _row=row):
                    try:
                        return int(_row.get(key, default))
                    except (TypeError, ValueError):
                        return default

                def _fv(key, default=0.0, _row=row):
                    try:
                        return float(_row.get(key, default))
                    except (TypeError, ValueError):
                        return default

                try:
                    portfolio_holdings = json.loads(
                        row.get("portfolio_holdings", "") or "{}"
                    )
                except (TypeError, ValueError, json.JSONDecodeError):
                    portfolio_holdings = {}
                preferences = normalize_preferences(row)
                try:
                    portfolio_market_date = normalize_market_date(
                        row.get("portfolio_market_date", "") or None
                    )
                except PortfolioError:
                    portfolio_market_date = current_market_date()

                rounds = _iv("rounds", 0)
                # Players created before the learning system existed should not
                # suddenly be blocked from /simulate. A previous round is enough
                # evidence that they already know the old flow.
                legacy_onboarding_default = 1 if rounds > 0 else 0

                legacy_lesson_progress = max(0, _iv("lesson_progress", 0))
                completed_lessons_value = row.get("completed_lessons")
                completed_lessons = (
                    normalize_completed_lessons(completed_lessons_value)
                    if completed_lessons_value not in (None, "")
                    else list(range(1, legacy_lesson_progress + 1))
                )

                rows[uid] = {
                    "username": row.get("username", "") or "",
                    "money": _iv("money", 0),
                    "rounds": rounds,
                    "total_gain": _iv("total_gain", 0),
                    "total_loss": _iv("total_loss", 0),
                    "wins": _iv("wins", 0),
                    "losses": _iv("losses", 0),
                    "experience_level": (
                        row.get("experience_level", "") or
                        ("returning" if rounds > 0 else "beginner")
                    ),
                    "onboarding_complete": _iv(
                        "onboarding_complete", legacy_onboarding_default
                    ),
                    "lesson_progress": len(completed_lessons),
                    "completed_lessons": completed_lessons,
                    "learning_goal": normalize_learning_goal(
                        row.get("learning_goal", "")
                    ),
                    "last_learning_lesson": _iv(
                        "last_learning_lesson",
                        0,
                    ),
                    "learning_xp": _iv("learning_xp", 0),
                    "quiz_attempts": _iv("quiz_attempts", 0),
                    "lesson_attempts": normalize_lesson_counts(
                        row.get("lesson_attempts", "")
                    ),
                    "lesson_mistakes": normalize_lesson_counts(
                        row.get("lesson_mistakes", "")
                    ),
                    "last_mistake_lesson": _iv(
                        "last_mistake_lesson",
                        0,
                    ),
                    "practice_rounds": _iv("practice_rounds", 0),
                    "rag_questions": _iv("rag_questions", 0),
                    "mission_date": row.get("mission_date", "") or "",
                    "mission_lesson": _iv("mission_lesson", 0),
                    "mission_practice": _iv("mission_practice", 0),
                    "mission_question": _iv("mission_question", 0),
                    "mission_bonus_claimed": _iv("mission_bonus_claimed", 0),
                    "mission_days_completed": _iv("mission_days_completed", 0),
                    "badges": row.get("badges", "") or "",
                    "portfolio_holdings": normalize_holdings(portfolio_holdings),
                    "portfolio_trade_count": _iv("portfolio_trade_count", 0),
                    "portfolio_realized_pnl": _fv(
                        "portfolio_realized_pnl",
                        0.0,
                    ),
                    "portfolio_realized_price_movement": _fv(
                        "portfolio_realized_price_movement",
                        _fv("portfolio_realized_pnl", 0.0),
                    ),
                    "portfolio_realized_cost_basis": _fv(
                        "portfolio_realized_cost_basis",
                        0.0,
                    ),
                    "portfolio_fees_paid": _fv("portfolio_fees_paid", 0.0),
                    "portfolio_spread_paid": _fv("portfolio_spread_paid", 0.0),
                    "portfolio_slippage_paid": _fv(
                        "portfolio_slippage_paid",
                        0.0,
                    ),
                    "portfolio_rounding_adjustment": _fv(
                        "portfolio_rounding_adjustment",
                        0.0,
                    ),
                    "portfolio_market_date": portfolio_market_date,
                    "portfolio_analysis_started": (
                        row.get("portfolio_analysis_started", "")
                        or portfolio_market_date
                    ),
                    "portfolio_activity_log": _normalize_portfolio_activity(
                        row.get("portfolio_activity_log", "")
                    ),
                    "portfolio_dividends_received": _fv(
                        "portfolio_dividends_received",
                        0.0,
                    ),
                    "portfolio_cash_interest_received": _fv(
                        "portfolio_cash_interest_received",
                        0.0,
                    ),
                    "portfolio_stock_split_count": _iv(
                        "portfolio_stock_split_count",
                        0,
                    ),
                    "trade_journal": normalize_trade_journal(
                        row.get("trade_journal", "")
                    ),
                    "ranking_visibility": (
                        "hidden"
                        if str(row.get("ranking_visibility", "")).lower() == "hidden"
                        else "shown"
                    ),
                    **preferences,
                }
    return rows


def _stored_market_date(value=None) -> str:
    try:
        return normalize_market_date(value)
    except PortfolioError:
        return current_market_date()


def _int_value(data: dict, key: str, default: int = 0) -> int:
    try:
        return int(data.get(key, default))
    except (TypeError, ValueError):
        return default


def _float_value(data: dict, key: str, default: float = 0.0) -> float:
    try:
        return float(data.get(key, default))
    except (TypeError, ValueError):
        return default


def _json_object(value, default):
    if isinstance(value, type(default)):
        return value
    if isinstance(value, str):
        try:
            decoded = json.loads(value)
        except (TypeError, ValueError, json.JSONDecodeError):
            return default
        return decoded if isinstance(decoded, type(default)) else default
    return default


PORTFOLIO_ACTIVITY_LIMIT = 1_000
PORTFOLIO_ACTIVITY_TYPES = {"buy", "sell", "dividend", "interest", "split"}
PORTFOLIO_ACTIVITY_NUMBERS = (
    "amount",
    "quantity",
    "commission",
    "spread_cost",
    "slippage_cost",
    "rounding_adjustment",
    "realized_pnl",
    "realized_price_movement",
    "sold_cost_basis",
    "sold_price_basis",
    "sold_fee_basis",
    "sold_spread_basis",
    "sold_slippage_basis",
    "cost_basis_added",
    "price_basis_added",
    "fee_basis_added",
    "spread_basis_added",
    "slippage_basis_added",
    "ratio",
)


def _normalize_portfolio_activity(value) -> list[dict]:
    raw = _json_object(value, [])
    normalized = []
    for candidate in raw[-PORTFOLIO_ACTIVITY_LIMIT:]:
        if not isinstance(candidate, dict):
            continue
        event_type = str(candidate.get("type", "")).strip().lower()
        if event_type not in PORTFOLIO_ACTIVITY_TYPES:
            continue
        event = {
            "type": event_type,
            "date": str(candidate.get("date", ""))[:10],
            "symbol": str(candidate.get("symbol", "")).strip().upper()[:20],
        }
        for key in PORTFOLIO_ACTIVITY_NUMBERS:
            if key in candidate:
                event[key] = _float_value(candidate, key, 0.0)
        normalized.append(event)
    return normalized[-PORTFOLIO_ACTIVITY_LIMIT:]


def _append_portfolio_activity(row: dict, events: list[dict]) -> None:
    activity = _normalize_portfolio_activity(row.get("portfolio_activity_log", []))
    activity.extend(_normalize_portfolio_activity(events))
    trimmed = activity[-PORTFOLIO_ACTIVITY_LIMIT:]
    row["portfolio_activity_log"] = trimmed
    if len(activity) > PORTFOLIO_ACTIVITY_LIMIT and trimmed:
        row["portfolio_analysis_started"] = trimmed[0].get(
            "date",
            row.get("portfolio_analysis_started", current_market_date()),
        )


def _credited_income_activity(
    raw_events: list[dict],
    credited_total: float,
    event_type: str,
) -> list[dict]:
    """Allocate an integer cash credit across dated source events exactly."""
    events = [event for event in raw_events if float(event.get("amount", 0.0)) > 0]
    calculated_total = sum(float(event["amount"]) for event in events)
    if not events or calculated_total <= 0:
        return []
    allocated = []
    remaining = float(credited_total)
    for index, event in enumerate(events):
        amount = (
            remaining
            if index == len(events) - 1
            else float(credited_total) * float(event["amount"]) / calculated_total
        )
        remaining -= amount
        allocated.append(
            {
                "type": event_type,
                "date": event.get("date", ""),
                "symbol": event.get("symbol", ""),
                "amount": amount,
            }
        )
    return allocated


def _normalize_database_payload(data: dict) -> dict:
    data = data if isinstance(data, dict) else {}
    rounds = _int_value(data, "rounds", 0)
    legacy_onboarding_default = 1 if rounds > 0 else 0
    preferences = normalize_preferences(data)
    if "completed_lessons" in data:
        completed_lessons = normalize_completed_lessons(
            data.get("completed_lessons")
        )
    else:
        legacy_progress = max(0, _int_value(data, "lesson_progress", 0))
        completed_lessons = list(range(1, legacy_progress + 1))
    last_learning_lesson = max(
        0,
        min(100, _int_value(data, "last_learning_lesson", 0)),
    )
    return {
        "username": str(data.get("username", "") or "")[:100],
        "money": _int_value(data, "money", 0),
        "rounds": rounds,
        "total_gain": _int_value(data, "total_gain", 0),
        "total_loss": _int_value(data, "total_loss", 0),
        "wins": _int_value(data, "wins", 0),
        "losses": _int_value(data, "losses", 0),
        "experience_level": str(
            data.get("experience_level", "")
            or ("returning" if rounds > 0 else "beginner")
        ),
        "onboarding_complete": _int_value(
            data,
            "onboarding_complete",
            legacy_onboarding_default,
        ),
        "tutorial_started": _int_value(data, "tutorial_started", 0),
        "tutorial_page_index": max(
            0,
            min(20, _int_value(data, "tutorial_page_index", 0)),
        ),
        "tutorial_practice_complete": 1
        if _int_value(data, "tutorial_practice_complete", 0)
        else 0,
        "tutorial_checkpoint_index": max(
            0,
            min(10, _int_value(data, "tutorial_checkpoint_index", 0)),
        ),
        "lesson_progress": len(completed_lessons),
        "completed_lessons": completed_lessons,
        "learning_goal": normalize_learning_goal(data.get("learning_goal", "")),
        "last_learning_lesson": last_learning_lesson,
        "learning_xp": _int_value(data, "learning_xp", 0),
        "quiz_attempts": _int_value(data, "quiz_attempts", 0),
        "lesson_attempts": normalize_lesson_counts(
            data.get("lesson_attempts", {})
        ),
        "lesson_mistakes": normalize_lesson_counts(
            data.get("lesson_mistakes", {})
        ),
        "last_mistake_lesson": _int_value(
            data,
            "last_mistake_lesson",
            0,
        ),
        "lesson_assessments": normalize_assessment_records(
            data.get("lesson_assessments", {})
        ),
        "capstone_assessment": normalize_assessment_record(
            data.get("capstone_assessment", {})
        ),
        "practice_rounds": _int_value(data, "practice_rounds", 0),
        "rag_questions": _int_value(data, "rag_questions", 0),
        "mission_date": str(data.get("mission_date", "") or ""),
        "mission_lesson": _int_value(data, "mission_lesson", 0),
        "mission_practice": _int_value(data, "mission_practice", 0),
        "mission_question": _int_value(data, "mission_question", 0),
        "mission_bonus_claimed": _int_value(
            data,
            "mission_bonus_claimed",
            0,
        ),
        "mission_days_completed": _int_value(
            data,
            "mission_days_completed",
            0,
        ),
        "badges": str(data.get("badges", "") or ""),
        "portfolio_holdings": normalize_holdings(
            _json_object(data.get("portfolio_holdings", {}), {})
        ),
        "portfolio_trade_count": _int_value(
            data,
            "portfolio_trade_count",
            0,
        ),
        "portfolio_realized_pnl": _float_value(
            data,
            "portfolio_realized_pnl",
            0.0,
        ),
        "portfolio_realized_price_movement": _float_value(
            data,
            "portfolio_realized_price_movement",
            _float_value(data, "portfolio_realized_pnl", 0.0),
        ),
        "portfolio_realized_cost_basis": _float_value(
            data,
            "portfolio_realized_cost_basis",
            0.0,
        ),
        "portfolio_fees_paid": _float_value(
            data,
            "portfolio_fees_paid",
            0.0,
        ),
        "portfolio_spread_paid": _float_value(
            data,
            "portfolio_spread_paid",
            0.0,
        ),
        "portfolio_slippage_paid": _float_value(
            data,
            "portfolio_slippage_paid",
            0.0,
        ),
        "portfolio_rounding_adjustment": _float_value(
            data,
            "portfolio_rounding_adjustment",
            0.0,
        ),
        "portfolio_market_date": _stored_market_date(
            data.get("portfolio_market_date")
        ),
        "portfolio_analysis_started": _stored_market_date(
            data.get("portfolio_analysis_started")
            or data.get("portfolio_market_date")
        ),
        "portfolio_activity_log": _normalize_portfolio_activity(
            data.get("portfolio_activity_log", [])
        ),
        "portfolio_dividends_received": _float_value(
            data,
            "portfolio_dividends_received",
            0.0,
        ),
        "portfolio_cash_interest_received": _float_value(
            data,
            "portfolio_cash_interest_received",
            0.0,
        ),
        "portfolio_stock_split_count": _int_value(
            data,
            "portfolio_stock_split_count",
            0,
        ),
        "trade_journal": normalize_trade_journal(
            data.get("trade_journal", [])
        ),
        "archived_portfolios": [
            item
            for item in (
                data.get("archived_portfolios", [])
                if isinstance(data.get("archived_portfolios", []), list)
                else []
            )
            if isinstance(item, dict)
        ][:20],
        "pending_portfolio_choice": 1
        if _int_value(data, "pending_portfolio_choice", 0)
        else 0,
        "ranking_visibility": (
            "hidden"
            if str(data.get("ranking_visibility", "")).lower() == "hidden"
            else "shown"
            if str(data.get("ranking_visibility", "")).lower() == "shown"
            else "hidden"
        ),
        **preferences,
    }


def _payload_json(data: dict) -> str:
    return json.dumps(
        _normalize_database_payload(data),
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _global_payload_json(data: dict) -> str:
    payload = _normalize_database_payload(data)
    # Ranking consent is persisted on server_memberships, not the global row.
    payload["ranking_visibility"] = "hidden"
    return json.dumps(
        payload,
        ensure_ascii=False,
        sort_keys=True,
        separators=(",", ":"),
    )


def _read_memberships_for_guild(guild_id: int) -> dict[int, dict]:
    with database_connection() as connection:
        _apply_database_migrations(connection)
        records = connection.execute(
            """
            SELECT user_id, display_name, ranking_visibility, activity_json
            FROM server_memberships
            WHERE guild_id = ?
            """,
            (int(guild_id),),
        ).fetchall()
    memberships: dict[int, dict] = {}
    for record in records:
        try:
            activity_raw = record["activity_json"]
        except (KeyError, IndexError):
            activity_raw = "{}"
        try:
            activity_payload = json.loads(activity_raw or "{}")
        except (TypeError, json.JSONDecodeError):
            activity_payload = {}
        memberships[int(record["user_id"])] = {
            "display_name": record["display_name"] or "",
            "ranking_visibility": (
                "shown"
                if str(record["ranking_visibility"]).lower() == "shown"
                else "hidden"
            ),
            "community_activity": (
                activity_payload if isinstance(activity_payload, dict) else {}
            ),
        }
    return memberships


def _upsert_membership(
    connection: sqlite3.Connection,
    guild_id: int,
    user_id: int,
    *,
    display_name: str = "",
    ranking_visibility: str | None = None,
) -> None:
    now = _utc_now()
    existing = connection.execute(
        """
        SELECT display_name, ranking_visibility
        FROM server_memberships
        WHERE guild_id = ? AND user_id = ?
        """,
        (int(guild_id), int(user_id)),
    ).fetchone()
    if existing is None:
        visibility = (
            "shown"
            if str(ranking_visibility or "").lower() == "shown"
            else "hidden"
        )
        connection.execute(
            """
            INSERT INTO server_memberships(
                guild_id, user_id, display_name, ranking_visibility,
                activity_json, created_at, updated_at, last_active_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                int(guild_id),
                int(user_id),
                str(display_name or "")[:100],
                visibility,
                "{}",
                now,
                now,
                now,
            ),
        )
        return
    visibility = (
        "shown"
        if str(
            ranking_visibility
            if ranking_visibility is not None
            else existing["ranking_visibility"]
        ).lower()
        == "shown"
        else "hidden"
    )
    name = str(display_name or "").strip() or existing["display_name"] or ""
    connection.execute(
        """
        UPDATE server_memberships
        SET display_name = ?,
            ranking_visibility = ?,
            updated_at = ?,
            last_active_at = ?
        WHERE guild_id = ? AND user_id = ?
        """,
        (name[:100], visibility, now, now, int(guild_id), int(user_id)),
    )


def _read_global_learners() -> dict[int, dict]:
    with database_connection() as connection:
        _apply_database_migrations(connection)
        records = connection.execute(
            "SELECT user_id, username, data_json FROM global_learners"
        ).fetchall()
    rows: dict[int, dict] = {}
    for record in records:
        try:
            payload = json.loads(record["data_json"])
        except (TypeError, json.JSONDecodeError):
            continue
        payload["username"] = record["username"] or payload.get("username", "")
        rows[int(record["user_id"])] = _normalize_database_payload(payload)
    return rows


def _read_rows_for_guild(guild_id: int) -> dict[int, dict]:
    """Return global learner rows overlaid with this server's membership fields."""
    rows = _read_global_learners()
    memberships = _read_memberships_for_guild(guild_id)
    scoped: dict[int, dict] = {}
    for user_id, membership in memberships.items():
        if user_id not in rows:
            continue
        row = dict(rows[user_id])
        row["ranking_visibility"] = membership["ranking_visibility"]
        row["community_activity"] = membership.get("community_activity") or {}
        if membership["display_name"]:
            row["username"] = membership["display_name"]
        scoped[user_id] = row
    return scoped


def _read_all() -> dict[int, dict]:
    rows = _read_global_learners()
    memberships = _read_memberships_for_guild(active_guild_id())
    for user_id, row in rows.items():
        membership = memberships.get(user_id)
        row["ranking_visibility"] = (
            membership["ranking_visibility"] if membership else "hidden"
        )
    return rows


def _write_global_learners(rows: dict[int, dict]) -> None:
    now = _utc_now()
    normalized_rows = {
        int(user_id): _normalize_database_payload(data)
        for user_id, data in rows.items()
        if int(user_id) > 0
    }
    touches = _MEMBERSHIP_TOUCHES.get() or set()
    guild_id = active_guild_id()
    with database_connection() as connection:
        _apply_database_migrations(connection)
        with connection:
            existing = {
                int(record["user_id"]): record["data_json"]
                for record in connection.execute(
                    "SELECT user_id, data_json FROM global_learners"
                ).fetchall()
            }
            for user_id, data in normalized_rows.items():
                payload = _global_payload_json(data)
                if existing.get(user_id) != payload:
                    connection.execute(
                        """
                        INSERT INTO global_learners(
                            user_id, username, data_json,
                            created_at, updated_at, last_active_at
                        ) VALUES (?, ?, ?, ?, ?, ?)
                        ON CONFLICT(user_id) DO UPDATE SET
                            username = excluded.username,
                            data_json = excluded.data_json,
                            updated_at = excluded.updated_at,
                            last_active_at = excluded.last_active_at
                        """,
                        (
                            user_id,
                            data.get("username", ""),
                            payload,
                            now,
                            now,
                            now,
                        ),
                    )
                if user_id in touches:
                    _upsert_membership(
                        connection,
                        guild_id,
                        user_id,
                        display_name=data.get("username", ""),
                        ranking_visibility=data.get("ranking_visibility"),
                    )
            removed_ids = set(existing) - set(normalized_rows)
            if removed_ids:
                connection.executemany(
                    "DELETE FROM global_learners WHERE user_id = ?",
                    [(user_id,) for user_id in removed_ids],
                )
                connection.executemany(
                    "DELETE FROM server_memberships WHERE user_id = ?",
                    [(user_id,) for user_id in removed_ids],
                )
    _MEMBERSHIP_TOUCHES.set(set())


def _write_rows_for_guild(guild_id: int, rows: dict[int, dict]) -> None:
    token = set_active_guild_id(guild_id)
    membership_token = _MEMBERSHIP_TOUCHES.set(set(int(user_id) for user_id in rows))
    try:
        _write_global_learners(rows)
    finally:
        _MEMBERSHIP_TOUCHES.reset(membership_token)
        reset_active_guild_id(token)


def _write_all(rows: dict[int, dict]) -> None:
    _write_global_learners(rows)


def _import_legacy_csv_once() -> int:
    legacy_rows = _read_legacy_csv_rows()
    if not legacy_rows:
        return 0
    existing = _read_global_learners()
    if existing:
        return 0
    token = _MEMBERSHIP_TOUCHES.set(set(legacy_rows))
    guild_token = set_active_guild_id(LEGACY_GUILD_ID)
    try:
        _write_global_learners(legacy_rows)
    finally:
        reset_active_guild_id(guild_token)
        _MEMBERSHIP_TOUCHES.reset(token)
    return len(legacy_rows)


@_serialized_store_operation
def load_or_create_store() -> str:
    with database_connection() as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        _apply_database_migrations(connection)
    _import_legacy_csv_once()
    return str(active_database_path())

def _ensure_row(rows: dict[int, dict], user_id: int, username: str) -> dict:
    touches = _MEMBERSHIP_TOUCHES.get()
    if touches is None:
        touches = set()
        _MEMBERSHIP_TOUCHES.set(touches)
    touches.add(int(user_id))
    if user_id not in rows:
        rows[user_id] = {
            "username": username,
            "money": 10000,
            "rounds": 0,
            "total_gain": 0,
            "total_loss": 0,
            "wins": 0,
            "losses": 0,
            "experience_level": "beginner",
            "onboarding_complete": 0,
            "tutorial_started": 0,
            "tutorial_page_index": 0,
            "tutorial_practice_complete": 0,
            "tutorial_checkpoint_index": 0,
            "lesson_progress": 0,
            "completed_lessons": [],
            "learning_goal": "",
            "last_learning_lesson": 0,
            "learning_xp": 0,
            "quiz_attempts": 0,
            "lesson_attempts": {},
            "lesson_mistakes": {},
            "last_mistake_lesson": 0,
            "lesson_assessments": {},
            "capstone_assessment": {},
            "practice_rounds": 0,
            "rag_questions": 0,
            "mission_date": "",
            "mission_lesson": 0,
            "mission_practice": 0,
            "mission_question": 0,
            "mission_bonus_claimed": 0,
            "mission_days_completed": 0,
            "badges": "",
            "portfolio_holdings": {},
            "portfolio_trade_count": 0,
            "portfolio_realized_pnl": 0.0,
            "portfolio_realized_price_movement": 0.0,
            "portfolio_realized_cost_basis": 0.0,
            "portfolio_fees_paid": 0.0,
            "portfolio_spread_paid": 0.0,
            "portfolio_slippage_paid": 0.0,
            "portfolio_rounding_adjustment": 0.0,
            "portfolio_market_date": current_market_date(),
            "portfolio_analysis_started": current_market_date(),
            "portfolio_activity_log": [],
            "portfolio_dividends_received": 0.0,
            "portfolio_cash_interest_received": 0.0,
            "portfolio_stock_split_count": 0,
            "trade_journal": [],
            "archived_portfolios": [],
            "pending_portfolio_choice": 0,
            "ranking_visibility": "hidden",
            **default_preferences(),
        }
        if username:
            rows[user_id]["username"] = username
    else:
        if username and rows[user_id].get("username") != username:
            rows[user_id]["username"] = username
    return rows[user_id]

@_serialized_store_operation
def get_user_money(user_id: int, username: str, _store_path: str) -> int:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    _write_all(rows)
    return int(row.get("money", 0))

@_serialized_store_operation
def set_user_money(user_id: int, _store_path: str, money: int):
    rows = _read_all()
    row = _ensure_row(rows, user_id, row_username := rows.get(user_id, {}).get("username", ""))
    # if user doesn't exist yet, row_username will be "", but that's ok
    row["money"] = int(money)
    rows[user_id] = row
    _write_all(rows)

@_serialized_store_operation
def update_stats(user_id: int, username: str, pnl: int, _store_path: str):
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["rounds"] = int(row.get("rounds", 0)) + 1
    if pnl > 0:
        row["total_gain"] = int(row.get("total_gain", 0)) + pnl
        row["wins"] = int(row.get("wins", 0)) + 1
    elif pnl < 0:
        row["total_loss"] = int(row.get("total_loss", 0)) + abs(pnl)
        row["losses"] = int(row.get("losses", 0)) + 1
    newly_unlocked = _refresh_badges(row)
    rows[user_id] = row
    _write_all(rows)
    return newly_unlocked


@_serialized_store_operation
def apply_simulation_result(
    user_id: int,
    username: str,
    _store_path: str,
    pnl: int,
    *,
    required_cash: int = 0,
    process_xp: int = 0,
) -> dict:
    """Atomically apply one simulation result to the current learner state."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    if not bool(int(row.get("onboarding_complete", 0))):
        raise ValueError("tutorial completion is required")
    before = int(row.get("money", 0))
    required = max(0, int(required_cash))
    if required > before:
        raise ValueError("the prepared position exceeds current simulated cash")

    applied_pnl = int(pnl)
    awarded_process_xp = max(0, int(process_xp))
    row["money"] = before + applied_pnl
    row["rounds"] = int(row.get("rounds", 0)) + 1
    if applied_pnl > 0:
        row["total_gain"] = int(row.get("total_gain", 0)) + applied_pnl
        row["wins"] = int(row.get("wins", 0)) + 1
    elif applied_pnl < 0:
        row["total_loss"] = int(row.get("total_loss", 0)) + abs(applied_pnl)
        row["losses"] = int(row.get("losses", 0)) + 1
    if awarded_process_xp:
        row["learning_xp"] = int(row.get("learning_xp", 0)) + awarded_process_xp
    newly_unlocked = _refresh_badges(row)
    rows[user_id] = row
    _write_all(rows)
    record_community_activity(user_id, "simulation")
    return {
        "before": before,
        "money": int(row["money"]),
        "pnl": applied_pnl,
        "process_xp": awarded_process_xp,
        "learning_xp": int(row.get("learning_xp", 0)),
        "new_badges": newly_unlocked,
    }

@_serialized_store_operation
def get_user_stats(user_id: int, username: str, _store_path: str) -> dict:
    # Ensure user exists
    _ = get_user_money(user_id, username, _store_path)
    rows = _read_all()
    row = rows.get(user_id)
    if not row:
        return {
            "username": username,
            "money": 10000,
            "rounds": 0,
            "total_gain": 0,
            "total_loss": 0,
            "wins": 0,
            "losses": 0,
            "experience_level": "beginner",
            "onboarding_complete": 0,
            "tutorial_started": 0,
            "tutorial_page_index": 0,
            "tutorial_practice_complete": 0,
            "tutorial_checkpoint_index": 0,
            "lesson_progress": 0,
            "completed_lessons": [],
            "learning_goal": "",
            "last_learning_lesson": 0,
            "learning_xp": 0,
            "quiz_attempts": 0,
            "lesson_attempts": {},
            "lesson_mistakes": {},
            "last_mistake_lesson": 0,
            "lesson_assessments": {},
            "capstone_assessment": {},
            "practice_rounds": 0,
            "rag_questions": 0,
            "mission_date": "",
            "mission_lesson": 0,
            "mission_practice": 0,
            "mission_question": 0,
            "mission_bonus_claimed": 0,
            "mission_days_completed": 0,
            "badges": "",
            "portfolio_holdings": {},
            "portfolio_trade_count": 0,
            "portfolio_realized_pnl": 0.0,
            "portfolio_realized_price_movement": 0.0,
            "portfolio_realized_cost_basis": 0.0,
            "portfolio_fees_paid": 0.0,
            "portfolio_spread_paid": 0.0,
            "portfolio_slippage_paid": 0.0,
            "portfolio_rounding_adjustment": 0.0,
            "portfolio_market_date": current_market_date(),
            "portfolio_analysis_started": current_market_date(),
            "portfolio_activity_log": [],
            "portfolio_dividends_received": 0.0,
            "portfolio_cash_interest_received": 0.0,
            "portfolio_stock_split_count": 0,
            "trade_journal": [],
            "ranking_visibility": "hidden",
            **default_preferences(),
        }
    return row

@_serialized_store_operation
def get_all_users(_store_path: str) -> dict[int, dict]:
    """Return learners who have membership in the active server."""
    return _read_rows_for_guild(active_guild_id())


@_serialized_store_operation
def get_portfolio_migration_state(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    _write_all(rows)
    archives = list(row.get("archived_portfolios") or [])
    return {
        "pending_portfolio_choice": bool(int(row.get("pending_portfolio_choice", 0))),
        "archived_portfolios": archives,
        "archived_count": len(archives),
    }


@_serialized_store_operation
def choose_archived_portfolio(
    user_id: int,
    username: str,
    _store_path: str,
    archive_index: int,
) -> dict:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    updated = apply_chosen_portfolio(row, int(archive_index))
    rows[user_id] = _normalize_database_payload(updated)
    _write_all(rows)
    return {
        "pending_portfolio_choice": int(rows[user_id].get("pending_portfolio_choice", 0)),
        "archived_count": len(rows[user_id].get("archived_portfolios") or []),
        "money": int(rows[user_id].get("money", 0)),
    }


def default_server_settings() -> dict:
    return {
        "join_acknowledgement": "compact",
        "public_leaderboard": False,
    }


@_serialized_store_operation
def get_server_settings(guild_id: int | None = None) -> dict:
    target = int(guild_id) if guild_id is not None else active_guild_id()
    with database_connection() as connection:
        _apply_database_migrations(connection)
        row = connection.execute(
            "SELECT data_json FROM server_settings WHERE guild_id = ?",
            (target,),
        ).fetchone()
    settings = default_server_settings()
    if row is not None:
        try:
            payload = json.loads(row["data_json"])
        except (TypeError, json.JSONDecodeError):
            payload = {}
        if isinstance(payload, dict):
            if payload.get("join_acknowledgement") in {"compact", "silent", "full"}:
                settings["join_acknowledgement"] = payload["join_acknowledgement"]
            if "public_leaderboard" in payload:
                settings["public_leaderboard"] = bool(payload["public_leaderboard"])
    return settings


@_serialized_store_operation
def set_server_settings(guild_id: int, updates: dict) -> dict:
    current = get_server_settings(guild_id)
    if "join_acknowledgement" in updates:
        value = str(updates["join_acknowledgement"]).lower()
        if value not in {"compact", "silent", "full"}:
            raise ValueError("join acknowledgement must be compact, silent, or full")
        current["join_acknowledgement"] = value
    if "public_leaderboard" in updates:
        current["public_leaderboard"] = bool(updates["public_leaderboard"])
    with database_connection() as connection:
        _apply_database_migrations(connection)
        with connection:
            connection.execute(
                """
                INSERT INTO server_settings(guild_id, data_json, updated_at)
                VALUES (?, ?, ?)
                ON CONFLICT(guild_id) DO UPDATE SET
                    data_json = excluded.data_json,
                    updated_at = excluded.updated_at
                """,
                (
                    int(guild_id),
                    json.dumps(current, ensure_ascii=False, sort_keys=True),
                    _utc_now(),
                ),
            )
    return current


@_serialized_store_operation
def record_community_activity(
    user_id: int,
    event: str,
    *,
    lesson_number: int | None = None,
    reflection_quality: str | None = None,
    guild_id: int | None = None,
) -> dict:
    """Record server-local board activity without touching global progress."""
    from .Learning_Leaderboard import apply_community_activity_event

    target_guild = int(guild_id) if guild_id is not None else active_guild_id()
    if target_guild == LEGACY_GUILD_ID:
        return {}
    with database_connection() as connection:
        _apply_database_migrations(connection)
        row = connection.execute(
            """
            SELECT activity_json FROM server_memberships
            WHERE guild_id = ? AND user_id = ?
            """,
            (target_guild, int(user_id)),
        ).fetchone()
        if row is None:
            with connection:
                _upsert_membership(connection, target_guild, int(user_id))
            current = {}
        else:
            try:
                current = json.loads(row["activity_json"] or "{}")
            except (TypeError, json.JSONDecodeError):
                current = {}
        updated = apply_community_activity_event(
            current if isinstance(current, dict) else {},
            event,
            lesson_number=lesson_number,
            reflection_quality=reflection_quality,
        )
        with connection:
            connection.execute(
                """
                UPDATE server_memberships
                SET activity_json = ?, updated_at = ?, last_active_at = ?
                WHERE guild_id = ? AND user_id = ?
                """,
                (
                    json.dumps(updated, ensure_ascii=False, sort_keys=True),
                    _utc_now(),
                    _utc_now(),
                    target_guild,
                    int(user_id),
                ),
            )
    return updated


@_serialized_store_operation
def remove_server_membership(guild_id: int, user_id: int) -> dict:
    with database_connection() as connection:
        _apply_database_migrations(connection)
        with connection:
            deleted = connection.execute(
                """
                DELETE FROM server_memberships
                WHERE guild_id = ? AND user_id = ?
                """,
                (int(guild_id), int(user_id)),
            ).rowcount
            interaction_rows = connection.execute(
                """
                DELETE FROM processed_interactions
                WHERE guild_id = ? AND user_id = ?
                """,
                (int(guild_id), int(user_id)),
            ).rowcount
    return {
        "membership_removed": bool(deleted),
        "interaction_receipts_deleted": int(interaction_rows),
    }


@_serialized_store_operation
def get_user_preferences(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict[str, str]:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    preferences = normalize_preferences(row)
    preferences["ranking_visibility"] = (
        "shown"
        if str(row.get("ranking_visibility", "hidden")).lower() == "shown"
        else "hidden"
    )
    row.update(preferences)
    rows[user_id] = row
    _write_all(rows)
    return preferences


@_serialized_store_operation
def set_user_preference(
    user_id: int,
    username: str,
    _store_path: str,
    key: str,
    value: str,
) -> dict[str, str]:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row[key] = validate_preference(key, value)
    preferences = normalize_preferences(row)
    preferences["ranking_visibility"] = (
        "shown"
        if str(row.get("ranking_visibility", "hidden")).lower() == "shown"
        else "hidden"
    )
    row.update(preferences)
    rows[user_id] = row
    _write_all(rows)
    return preferences


@_serialized_store_operation
def reset_user_preferences(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict[str, str]:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    preferences = default_preferences()
    preferences["ranking_visibility"] = "hidden"
    row.update(preferences)
    rows[user_id] = row
    _write_all(rows)
    return preferences


@_serialized_store_operation
def set_ranking_visibility(
    user_id: int,
    username: str,
    _store_path: str,
    visibility: str,
) -> dict[str, str]:
    normalized = str(visibility).strip().lower()
    if normalized not in {"shown", "hidden"}:
        raise ValueError("ranking visibility must be shown or hidden")
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["ranking_visibility"] = normalized
    rows[user_id] = row
    _write_all(rows)
    return {
        **normalize_preferences(row),
        "ranking_visibility": normalized,
    }


@_serialized_store_operation
def adjust_user_money(
    user_id: int,
    username: str,
    _store_path: str,
    delta: int,
    *,
    minimum: int = 0,
    maximum: int = 1_000_000_000,
) -> dict:
    """Adjust simulated cash with explicit safety bounds."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    before = int(row.get("money", 0))
    requested = before + int(delta)
    after = max(int(minimum), min(int(maximum), requested))
    row["money"] = after
    rows[user_id] = row
    _write_all(rows)
    return {
        "before": before,
        "after": after,
        "applied_delta": after - before,
        "clamped": after != requested,
    }


@_serialized_store_operation
def set_student_learning_state(
    user_id: int,
    username: str,
    _store_path: str,
    *,
    lesson_progress: int,
    learning_xp: int,
    onboarding_complete: bool,
    lesson_goal: int,
) -> dict:
    """Set the administrator-editable learning milestones for one student."""
    goal = max(1, int(lesson_goal))
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    normalized_progress = max(0, min(goal, int(lesson_progress)))
    row["completed_lessons"] = list(range(1, normalized_progress + 1))
    row["lesson_progress"] = normalized_progress
    row["lesson_assessments"] = {}
    row["capstone_assessment"] = {}
    if int(row.get("last_learning_lesson", 0)) in row["completed_lessons"]:
        row["last_learning_lesson"] = 0
    row["learning_xp"] = max(0, min(10_000_000, int(learning_xp)))
    row["onboarding_complete"] = int(bool(onboarding_complete))
    row["experience_level"] = (
        row.get("experience_level", "beginner")
        if onboarding_complete
        else "beginner"
    )
    row["badges"] = ""
    _refresh_badges(row, goal)
    rows[user_id] = row
    _write_all(rows)
    return {
        "lesson_progress": int(row["lesson_progress"]),
        "learning_xp": int(row["learning_xp"]),
        "onboarding_complete": bool(row["onboarding_complete"]),
    }


@_serialized_store_operation
def reset_student_learning(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict:
    """Reset learning activity while preserving money and portfolio data."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row.update(
        {
            "experience_level": "beginner",
            "onboarding_complete": 0,
            "tutorial_started": 0,
            "tutorial_page_index": 0,
            "tutorial_practice_complete": 0,
            "tutorial_checkpoint_index": 0,
            "lesson_progress": 0,
            "completed_lessons": [],
            "learning_goal": "",
            "last_learning_lesson": 0,
            "learning_xp": 0,
            "quiz_attempts": 0,
            "lesson_attempts": {},
            "lesson_mistakes": {},
            "last_mistake_lesson": 0,
            "lesson_assessments": {},
            "capstone_assessment": {},
            "practice_rounds": 0,
            "rag_questions": 0,
            "mission_date": "",
            "mission_lesson": 0,
            "mission_practice": 0,
            "mission_question": 0,
            "mission_bonus_claimed": 0,
            "mission_days_completed": 0,
            "badges": "",
        }
    )
    rows[user_id] = row
    _write_all(rows)
    return get_user_stats(user_id, username, _store_path)


@_serialized_store_operation
def reset_student_portfolio(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict:
    """Clear holdings and journal while preserving the current cash balance."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row.update(
        {
            "portfolio_holdings": {},
            "portfolio_trade_count": 0,
            "portfolio_realized_pnl": 0.0,
            "portfolio_realized_price_movement": 0.0,
            "portfolio_realized_cost_basis": 0.0,
            "portfolio_fees_paid": 0.0,
            "portfolio_spread_paid": 0.0,
            "portfolio_slippage_paid": 0.0,
            "portfolio_rounding_adjustment": 0.0,
            "portfolio_market_date": current_market_date(),
            "portfolio_analysis_started": current_market_date(),
            "portfolio_activity_log": [],
            "portfolio_dividends_received": 0.0,
            "portfolio_cash_interest_received": 0.0,
            "portfolio_stock_split_count": 0,
            "trade_journal": [],
        }
    )
    rows[user_id] = row
    _write_all(rows)
    return get_portfolio_state(user_id, username, _store_path)


@_serialized_store_operation
def reset_student_simulation(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict:
    """Reset five-day simulation statistics while preserving cash."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row.update(
        {
            "rounds": 0,
            "total_gain": 0,
            "total_loss": 0,
            "wins": 0,
            "losses": 0,
        }
    )
    row["badges"] = ""
    _refresh_badges(row)
    rows[user_id] = row
    _write_all(rows)
    return get_user_stats(user_id, username, _store_path)


@_serialized_store_operation
def reset_student_all(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict:
    """Return a student to the same state as a brand-new account."""
    rows = _read_all()
    rows.pop(int(user_id), None)
    row = _ensure_row(rows, int(user_id), username)
    rows[int(user_id)] = row
    _write_all(rows)
    return dict(row)


@_serialized_store_operation
def get_portfolio_state(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    rows[user_id] = row
    _write_all(rows)
    return {
        "cash": int(row.get("money", 0)),
        "holdings": normalize_holdings(row.get("portfolio_holdings", {})),
        "trade_count": int(row.get("portfolio_trade_count", 0)),
        "realized_pnl": float(row.get("portfolio_realized_pnl", 0.0)),
        "realized_price_movement": float(
            row.get(
                "portfolio_realized_price_movement",
                row.get("portfolio_realized_pnl", 0.0),
            )
        ),
        "realized_cost_basis": float(
            row.get("portfolio_realized_cost_basis", 0.0)
        ),
        "fees_paid": float(row.get("portfolio_fees_paid", 0.0)),
        "spread_paid": float(row.get("portfolio_spread_paid", 0.0)),
        "slippage_paid": float(row.get("portfolio_slippage_paid", 0.0)),
        "rounding_adjustment": float(
            row.get("portfolio_rounding_adjustment", 0.0)
        ),
        "market_date": _stored_market_date(
            row.get("portfolio_market_date")
        ),
        "dividends_received": float(
            row.get("portfolio_dividends_received", 0.0)
        ),
        "cash_interest_received": float(
            row.get("portfolio_cash_interest_received", 0.0)
        ),
        "stock_split_count": int(
            row.get("portfolio_stock_split_count", 0)
        ),
        "analysis_started": _stored_market_date(
            row.get("portfolio_analysis_started")
            or row.get("portfolio_market_date")
        ),
        "activity_log": _normalize_portfolio_activity(
            row.get("portfolio_activity_log", [])
        ),
        "trade_journal": normalize_trade_journal(
            row.get("trade_journal", [])
        ),
    }


@_serialized_store_operation
def save_portfolio_trade(
    user_id: int,
    username: str,
    _store_path: str,
    new_cash: int,
    holdings: dict,
    realized_pnl: float = 0.0,
    market_date: str | None = None,
    trade_journal: list[dict] | None = None,
) -> dict:
    """Persist cash and holdings together in one serialized SQLite update."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["money"] = int(new_cash)
    row["portfolio_holdings"] = normalize_holdings(holdings)
    row["portfolio_trade_count"] = int(
        row.get("portfolio_trade_count", 0)
    ) + 1
    previous_realized_pnl = float(row.get("portfolio_realized_pnl", 0.0))
    previous_realized_price = float(
        row.get("portfolio_realized_price_movement", previous_realized_pnl)
    )
    row["portfolio_realized_pnl"] = previous_realized_pnl + float(realized_pnl)
    row["portfolio_realized_price_movement"] = float(
        previous_realized_price + float(realized_pnl)
    )
    row["portfolio_market_date"] = _stored_market_date(
        market_date or row.get("portfolio_market_date")
    )
    if trade_journal is not None:
        row["trade_journal"] = normalize_trade_journal(trade_journal)
    rows[user_id] = row
    _write_all(rows)
    return {
        "cash": int(row["money"]),
        "holdings": normalize_holdings(row["portfolio_holdings"]),
        "trade_count": int(row["portfolio_trade_count"]),
        "realized_pnl": float(row["portfolio_realized_pnl"]),
        "market_date": row["portfolio_market_date"],
        "trade_journal": normalize_trade_journal(
            row.get("trade_journal", [])
        ),
    }


@_serialized_store_operation
def execute_portfolio_buy(
    user_id: int,
    username: str,
    _store_path: str,
    symbol: str,
    amount: float,
    reason: str,
    risk_plan: str,
) -> dict:
    """Calculate, journal, and save a buy without exposing a race window."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    market_date = _stored_market_date(row.get("portfolio_market_date"))
    holdings, new_cash, receipt = buy_asset(
        normalize_holdings(row.get("portfolio_holdings", {})),
        int(row.get("money", 0)),
        symbol,
        amount,
        market_date,
    )
    journal, journal_entry = record_buy_journal(
        normalize_trade_journal(row.get("trade_journal", [])),
        receipt,
        reason,
        risk_plan,
    )
    row["money"] = int(new_cash)
    row["portfolio_holdings"] = normalize_holdings(holdings)
    row["portfolio_trade_count"] = int(
        row.get("portfolio_trade_count", 0)
    ) + 1
    row["portfolio_market_date"] = market_date
    row["portfolio_fees_paid"] = float(
        row.get("portfolio_fees_paid", 0.0)
    ) + float(receipt.get("commission", 0.0))
    row["portfolio_spread_paid"] = float(
        row.get("portfolio_spread_paid", 0.0)
    ) + float(receipt.get("spread_cost", 0.0))
    row["portfolio_slippage_paid"] = float(
        row.get("portfolio_slippage_paid", 0.0)
    ) + float(receipt.get("slippage_cost", 0.0))
    _append_portfolio_activity(
        row,
        [
            {
                "type": "buy",
                "date": market_date,
                "symbol": receipt["symbol"],
                "amount": receipt.get("total_cash_amount", 0.0),
                "quantity": receipt.get("quantity", 0.0),
                "commission": receipt.get("commission", 0.0),
                "spread_cost": receipt.get("spread_cost", 0.0),
                "slippage_cost": receipt.get("slippage_cost", 0.0),
                "cost_basis_added": receipt.get("cost_basis_added", 0.0),
                "price_basis_added": receipt.get("price_basis_added", 0.0),
                "fee_basis_added": receipt.get("fee_basis_added", 0.0),
                "spread_basis_added": receipt.get("spread_basis_added", 0.0),
                "slippage_basis_added": receipt.get("slippage_basis_added", 0.0),
            }
        ],
    )
    row["trade_journal"] = journal
    rows[user_id] = row
    _write_all(rows)
    from .Trade_Journal import DEFAULT_RISK_PLAN, LEGACY_RISK_PLAN

    plan_text = str(risk_plan or "").strip()
    if plan_text and plan_text not in {DEFAULT_RISK_PLAN, LEGACY_RISK_PLAN}:
        record_community_activity(user_id, "risk_plan")
    receipt["journal_entry"] = journal_entry
    return receipt


@_serialized_store_operation
def execute_portfolio_sell(
    user_id: int,
    username: str,
    _store_path: str,
    symbol: str,
    amount: float,
    reason: str,
) -> dict:
    """Calculate, journal, and save a sell without exposing a race window."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    market_date = _stored_market_date(row.get("portfolio_market_date"))
    holdings, new_cash, receipt = sell_asset(
        normalize_holdings(row.get("portfolio_holdings", {})),
        int(row.get("money", 0)),
        symbol,
        amount,
        market_date,
    )
    journal, journal_ids = record_sell_journal(
        normalize_trade_journal(row.get("trade_journal", [])),
        receipt,
        reason,
    )
    row["money"] = int(new_cash)
    row["portfolio_holdings"] = normalize_holdings(holdings)
    row["portfolio_trade_count"] = int(
        row.get("portfolio_trade_count", 0)
    ) + 1
    previous_realized_pnl = float(row.get("portfolio_realized_pnl", 0.0))
    previous_realized_price = float(
        row.get("portfolio_realized_price_movement", previous_realized_pnl)
    )
    row["portfolio_realized_pnl"] = (
        previous_realized_pnl + float(receipt["realized_pnl"])
    )
    row["portfolio_realized_price_movement"] = (
        previous_realized_price
        + float(receipt.get("realized_price_movement", 0.0))
    )
    row["portfolio_realized_cost_basis"] = float(
        row.get("portfolio_realized_cost_basis", 0.0)
    ) + float(receipt.get("sold_cost_basis", 0.0))
    row["portfolio_fees_paid"] = float(
        row.get("portfolio_fees_paid", 0.0)
    ) + float(receipt.get("commission", 0.0))
    row["portfolio_spread_paid"] = float(
        row.get("portfolio_spread_paid", 0.0)
    ) + float(receipt.get("spread_cost", 0.0))
    row["portfolio_slippage_paid"] = float(
        row.get("portfolio_slippage_paid", 0.0)
    ) + float(receipt.get("slippage_cost", 0.0))
    row["portfolio_rounding_adjustment"] = float(
        row.get("portfolio_rounding_adjustment", 0.0)
    ) + float(receipt.get("rounding_adjustment", 0.0))
    row["portfolio_market_date"] = market_date
    _append_portfolio_activity(
        row,
        [
            {
                "type": "sell",
                "date": market_date,
                "symbol": receipt["symbol"],
                "amount": receipt.get("net_cash_change", 0.0),
                "quantity": receipt.get("quantity", 0.0),
                "commission": receipt.get("commission", 0.0),
                "spread_cost": receipt.get("spread_cost", 0.0),
                "slippage_cost": receipt.get("slippage_cost", 0.0),
                "rounding_adjustment": receipt.get("rounding_adjustment", 0.0),
                "realized_pnl": receipt.get("realized_pnl", 0.0),
                "realized_price_movement": receipt.get("realized_price_movement", 0.0),
                "sold_cost_basis": receipt.get("sold_cost_basis", 0.0),
                "sold_price_basis": receipt.get("sold_price_basis", 0.0),
                "sold_fee_basis": receipt.get("sold_fee_basis", 0.0),
                "sold_spread_basis": receipt.get("sold_spread_basis", 0.0),
                "sold_slippage_basis": receipt.get("sold_slippage_basis", 0.0),
            }
        ],
    )
    row["trade_journal"] = journal
    rows[user_id] = row
    _write_all(rows)
    receipt["journal_ids"] = journal_ids
    receipt["sell_reason"] = reason or DEFAULT_SELL_REASON
    return receipt


@_serialized_store_operation
def save_trade_reflection(
    user_id: int,
    username: str,
    _store_path: str,
    journal_id: int,
    changed: str,
    followed_plan: str,
    learned: str,
    language: str = "english",
) -> dict:
    """Atomically save one private reflection and its one-time process XP."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    reflected_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    journal, entry, awarded_xp, feedback = record_trade_reflection(
        row.get("trade_journal", []),
        journal_id,
        changed,
        followed_plan,
        learned,
        reflected_at,
        language,
    )
    row["trade_journal"] = journal
    row["learning_xp"] = int(row.get("learning_xp", 0)) + awarded_xp
    new_badges = _refresh_badges(row)
    rows[user_id] = row
    _write_all(rows)
    quality = str(entry.get("reflection_quality") or "mixed")
    record_community_activity(
        user_id,
        "reflection",
        reflection_quality=quality,
    )
    return {
        "entry": entry,
        "feedback": feedback,
        "awarded_xp": awarded_xp,
        "learning_xp": int(row["learning_xp"]),
        "new_badges": new_badges,
    }


@_serialized_store_operation
def advance_portfolio_time(
    user_id: int,
    username: str,
    _store_path: str,
    market_days: int = 1,
) -> dict:
    """Advance time and atomically post income and corporate actions."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    previous_date = _stored_market_date(row.get("portfolio_market_date"))
    result = advance_portfolio_account(
        normalize_holdings(row.get("portfolio_holdings", {})),
        int(row.get("money", 0)),
        previous_date,
        market_days,
    )
    row["money"] = int(result["cash"])
    row["portfolio_holdings"] = normalize_holdings(result["holdings"])
    row["portfolio_market_date"] = result["market_date"]
    row["portfolio_dividends_received"] = float(
        row.get("portfolio_dividends_received", 0.0)
    ) + float(result["dividend_credit"])
    row["portfolio_cash_interest_received"] = float(
        row.get("portfolio_cash_interest_received", 0.0)
    ) + float(result["interest_credit"])
    row["portfolio_stock_split_count"] = int(
        row.get("portfolio_stock_split_count", 0)
    ) + len(result["split_events"])
    activity_events = []
    activity_events.extend(
        _credited_income_activity(
            result.get("dividend_events", []),
            result.get("dividend_credit", 0.0),
            "dividend",
        )
    )
    activity_events.extend(
        _credited_income_activity(
            result.get("interest_events", []),
            result.get("interest_credit", 0.0),
            "interest",
        )
    )
    activity_events.extend(
        {
            "type": "split",
            "date": event.get("date", ""),
            "symbol": event.get("symbol", ""),
            "ratio": event.get("ratio", 1.0),
        }
        for event in result.get("split_events", [])
    )
    activity_events.sort(
        key=lambda event: (
            str(event.get("date", "")),
            {"dividend": 0, "split": 1, "interest": 2}.get(
                str(event.get("type", "")),
                3,
            ),
        )
    )
    _append_portfolio_activity(row, activity_events)
    rows[user_id] = row
    _write_all(rows)
    return result


@_serialized_store_operation
def set_experience_level(
    user_id: int,
    username: str,
    _store_path: str,
    level: str,
):
    allowed = {"beginner", "familiar", "experienced", "returning"}
    normalized = level if level in allowed else "beginner"
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["experience_level"] = normalized
    rows[user_id] = row
    _write_all(rows)


@_serialized_store_operation
def save_tutorial_progress(
    user_id: int,
    username: str,
    _store_path: str,
    *,
    page_index: int,
    practice_complete: bool,
    checkpoint_index: int,
    started: bool = True,
) -> dict:
    """Persist tutorial stage progress after every meaningful step."""
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["tutorial_started"] = 1 if started else 0
    row["tutorial_page_index"] = max(0, min(20, int(page_index)))
    row["tutorial_practice_complete"] = 1 if practice_complete else 0
    row["tutorial_checkpoint_index"] = max(0, min(10, int(checkpoint_index)))
    rows[user_id] = row
    _write_all(rows)
    return {
        "tutorial_started": bool(int(row["tutorial_started"])),
        "tutorial_page_index": int(row["tutorial_page_index"]),
        "tutorial_practice_complete": bool(int(row["tutorial_practice_complete"])),
        "tutorial_checkpoint_index": int(row["tutorial_checkpoint_index"]),
    }


@_serialized_store_operation
def complete_onboarding(user_id: int, username: str, _store_path: str):
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["onboarding_complete"] = 1
    row["tutorial_started"] = 0
    row["tutorial_page_index"] = 0
    row["tutorial_practice_complete"] = 0
    row["tutorial_checkpoint_index"] = 0
    newly_unlocked = _refresh_badges(row)
    rows[user_id] = row
    _write_all(rows)
    return newly_unlocked


@_serialized_store_operation
def get_learning_progress(
    user_id: int,
    username: str,
    _store_path: str,
) -> dict:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    rows[user_id] = row
    _write_all(rows)
    completed_lessons = normalize_completed_lessons(
        row.get("completed_lessons", [])
    )
    lesson_assessments = normalize_assessment_records(
        row.get("lesson_assessments", {})
    )
    today = bangkok_date_key()
    assessment = assessment_overview(
        lesson_assessments,
        completed_lessons,
        len(LESSONS),
        today,
    )
    return {
        "experience_level": row.get("experience_level", "beginner"),
        "language": row.get("language", "english"),
        "reading_mode": row.get("reading_mode", "simple"),
        "onboarding_complete": bool(int(row.get("onboarding_complete", 0))),
        "tutorial_started": bool(int(row.get("tutorial_started", 0))),
        "tutorial_page_index": int(row.get("tutorial_page_index", 0)),
        "tutorial_practice_complete": bool(
            int(row.get("tutorial_practice_complete", 0))
        ),
        "tutorial_checkpoint_index": int(row.get("tutorial_checkpoint_index", 0)),
        "lesson_progress": int(row.get("lesson_progress", 0)),
        "completed_lessons": completed_lessons,
        "learning_goal": normalize_learning_goal(row.get("learning_goal", "")),
        "last_learning_lesson": int(row.get("last_learning_lesson", 0)),
        "learning_xp": int(row.get("learning_xp", 0)),
        "quiz_attempts": int(row.get("quiz_attempts", 0)),
        "lesson_attempts": normalize_lesson_counts(
            row.get("lesson_attempts", {})
        ),
        "lesson_mistakes": normalize_lesson_counts(
            row.get("lesson_mistakes", {})
        ),
        "last_mistake_lesson": int(
            row.get("last_mistake_lesson", 0)
        ),
        "lesson_assessments": lesson_assessments,
        "capstone_assessment": normalize_assessment_record(
            row.get("capstone_assessment", {})
        ),
        "assessment_states": assessment["states"],
        "assessment_counts": assessment["counts"],
        "topics_to_review": assessment["topics_to_review"],
        "practice_rounds": int(row.get("practice_rounds", 0)),
        "rag_questions": int(row.get("rag_questions", 0)),
        "mission_days_completed": int(row.get("mission_days_completed", 0)),
        "badges": row.get("badges", ""),
    }


@_serialized_store_operation
def record_quiz_attempt(
    user_id: int,
    username: str,
    _store_path: str,
    lesson_number: int | None = None,
    correct: bool | None = None,
) -> dict:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["quiz_attempts"] = int(row.get("quiz_attempts", 0)) + 1
    lesson_attempts = normalize_lesson_counts(
        row.get("lesson_attempts", {})
    )
    lesson_mistakes = normalize_lesson_counts(
        row.get("lesson_mistakes", {})
    )
    try:
        normalized_lesson = int(lesson_number)
    except (TypeError, ValueError):
        normalized_lesson = 0
    if normalized_lesson > 0:
        key = str(normalized_lesson)
        lesson_attempts[key] = lesson_attempts.get(key, 0) + 1
        if correct is False:
            lesson_mistakes[key] = lesson_mistakes.get(key, 0) + 1
            row["last_mistake_lesson"] = normalized_lesson
        elif (
            correct is True
            and int(row.get("last_mistake_lesson", 0))
            == normalized_lesson
        ):
            row["last_mistake_lesson"] = 0
    row["lesson_attempts"] = lesson_attempts
    row["lesson_mistakes"] = lesson_mistakes
    rows[user_id] = row
    _write_all(rows)
    return {
        "quiz_attempts": int(row["quiz_attempts"]),
        "lesson_number": normalized_lesson,
        "lesson_attempts": lesson_attempts.get(
            str(normalized_lesson),
            0,
        ),
        "lesson_mistakes": lesson_mistakes.get(
            str(normalized_lesson),
            0,
        ),
        "correct": correct,
        "last_mistake_lesson": int(
            row.get("last_mistake_lesson", 0)
        ),
    }


@_serialized_store_operation
def complete_lesson(
    user_id: int,
    username: str,
    _store_path: str,
    lesson_number: int,
    xp_reward: int = 0,
) -> bool:
    """
    Legacy low-level completion helper for migrations and administrator tooling.

    Interactive learning must use record_lesson_assessment so completion is based
    on a full practice and reflection. This helper awards no XP by default.
    """
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    lesson_number = int(lesson_number)
    if not 1 <= lesson_number <= 100:
        return False

    completed_lessons = set(
        normalize_completed_lessons(row.get("completed_lessons", []))
    )
    was_new = lesson_number not in completed_lessons
    if was_new:
        completed_lessons.add(lesson_number)
        row["learning_xp"] = (
            int(row.get("learning_xp", 0)) + max(0, int(xp_reward))
        )
    row["completed_lessons"] = sorted(completed_lessons)
    row["lesson_progress"] = len(completed_lessons)
    if int(row.get("last_learning_lesson", 0)) == lesson_number:
        row["last_learning_lesson"] = 0
    rows[user_id] = row
    _write_all(rows)
    return was_new


@_serialized_store_operation
def record_lesson_open(
    user_id: int,
    username: str,
    _store_path: str,
    lesson_number: int,
) -> int:
    """Save only the lesson the learner explicitly chose to open."""
    normalized = max(1, min(100, int(lesson_number)))
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["last_learning_lesson"] = normalized
    row["lesson_assessments"] = mark_introduced(
        row.get("lesson_assessments", {}),
        normalized,
        bangkok_date_key(),
    )
    rows[user_id] = row
    _write_all(rows)
    return normalized


@_serialized_store_operation
def record_lesson_assessment(
    user_id: int,
    username: str,
    _store_path: str,
    lesson_number: int,
    answers: list[dict],
    reflection: str,
) -> dict:
    """Persist one completed lesson practice without penalizing later reviews."""
    if not 3 <= len(answers) <= 5:
        raise ValueError("A lesson assessment requires three to five answers")
    if len(str(reflection or "").strip()) < 15:
        raise ValueError("A lesson assessment requires a meaningful reflection")
    lesson_number = int(lesson_number)
    if not 1 <= lesson_number <= len(LESSONS):
        raise ValueError("Invalid lesson number")
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    records = normalize_assessment_records(row.get("lesson_assessments", {}))
    key = str(lesson_number)
    completed_lessons = set(
        normalize_completed_lessons(row.get("completed_lessons", []))
    )
    starting_record = records.get(key, {})
    if lesson_number in completed_lessons and not starting_record:
        starting_record = {
            "introduced_at": "",
            "practiced_at": "",
            "sessions": 1,
        }
    record, result = apply_assessment_result(
        starting_record,
        answers,
        reflection,
        bangkok_date_key(),
        require_depth=bool(LESSONS[lesson_number - 1].get("tier") == "core"),
    )
    records[key] = record
    first_completion = lesson_number not in completed_lessons
    completed_lessons.add(lesson_number)
    row["lesson_assessments"] = records
    row["completed_lessons"] = sorted(completed_lessons)
    row["lesson_progress"] = len(completed_lessons)
    row["learning_xp"] = int(row.get("learning_xp", 0)) + int(result["xp_awarded"])
    if int(row.get("last_learning_lesson", 0)) == lesson_number:
        row["last_learning_lesson"] = 0
    rows[user_id] = row
    _write_all(rows)
    if first_completion or result.get("demonstrated") or result.get("practiced"):
        quality = "strong" if result.get("demonstrated") else "mixed"
        record_community_activity(
            user_id,
            "lesson",
            lesson_number=lesson_number,
        )
        record_community_activity(
            user_id,
            "reflection",
            reflection_quality=quality,
        )
    return {
        **result,
        "lesson_number": lesson_number,
        "first_completion": first_completion,
        "learning_xp": int(row["learning_xp"]),
        "state": (
            "needs_review"
            if result["needs_review"]
            else "demonstrated"
            if result["demonstrated"]
            else "practiced"
        ),
    }


@_serialized_store_operation
def record_capstone_assessment(
    user_id: int,
    username: str,
    _store_path: str,
    answers: list[dict],
    reflection: str,
) -> dict:
    """Persist a private capstone attempt; retries never remove XP or evidence."""
    if not 5 <= len(answers) <= 7:
        raise ValueError("The capstone requires five to seven answers")
    if len(str(reflection or "").strip()) < 15:
        raise ValueError("The capstone requires a meaningful reflection")
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    prior = normalize_assessment_record(row.get("capstone_assessment", {}))
    record, result = apply_assessment_result(
        prior,
        answers,
        reflection,
        bangkok_date_key(),
        mode="capstone",
        require_depth=True,
    )
    first_bonus = int(result.get("first_demonstrated_bonus_xp", 100) or 100)
    capstone_bonus = (
        first_bonus
        if result["demonstrated"] and not prior["demonstrated_at"]
        else 0
    )
    # process_bonus is already included in xp_awarded when first earned.
    row["capstone_assessment"] = record
    row["learning_xp"] = (
        int(row.get("learning_xp", 0))
        + int(result["xp_awarded"])
        + capstone_bonus
    )
    rows[user_id] = row
    _write_all(rows)
    return {
        **result,
        "capstone_bonus": capstone_bonus,
        "learning_xp": int(row["learning_xp"]),
        "state": (
            "needs_review"
            if result["needs_review"]
            else "demonstrated"
            if result["demonstrated"]
            else "practiced"
        ),
    }


@_serialized_store_operation
def set_learning_goal(
    user_id: int,
    username: str,
    _store_path: str,
    learning_goal: str | None,
) -> str:
    """Set or remove an optional purpose without changing lesson access."""
    normalized = normalize_learning_goal(learning_goal)
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["learning_goal"] = normalized
    rows[user_id] = row
    _write_all(rows)
    return normalized


def _stored_badges(row: dict) -> set[str]:
    return {
        (
            "simulation_regular"
            if badge.strip() == "safe_practice"
            else badge.strip()
        )
        for badge in str(row.get("badges", "")).split("|")
        if badge.strip()
    }


def _refresh_badges(row: dict, lesson_goal: int | None = None) -> list[dict]:
    stored = _stored_badges(row)
    unlocked = [
        badge
        for badge in achievement_catalog(
            row,
            lesson_goal,
            str(row.get("language", "english")),
        )
        if badge["unlocked"]
    ]
    unlocked_ids = {badge["id"] for badge in unlocked}
    newly_unlocked = [
        badge
        for badge in unlocked
        if badge["id"] not in stored
    ]
    row["badges"] = "|".join(sorted(stored | unlocked_ids))
    return newly_unlocked


@_serialized_store_operation
def record_learning_activity(
    user_id: int,
    username: str,
    _store_path: str,
    activity: str,
    lesson_goal: int | None = None,
    date_key: str | None = None,
) -> dict:
    """
    Record one educational action.

    Each daily task awards XP once. Completing all tasks awards one additional
    daily bonus and increments the completed-day counter.
    """
    mission = next(
        (
            item
            for item in MISSION_DEFINITIONS
            if item["activity"] == activity
        ),
        None,
    )
    if mission is None:
        raise ValueError(f"Unknown learning activity: {activity}")

    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    reset_daily_state(row, date_key or bangkok_date_key())

    if activity == "question":
        row["rag_questions"] = int(row.get("rag_questions", 0)) + 1

    earned_xp = 0
    activity_completed = not bool(int(row.get(mission["field"], 0)))
    if activity_completed:
        row[mission["field"]] = 1
        earned_xp += MISSION_XP

    language = str(row.get("language", "english"))
    snapshot = mission_snapshot(row, language)
    daily_bonus_awarded = False
    if snapshot["all_completed"] and not snapshot["bonus_claimed"]:
        row["mission_bonus_claimed"] = 1
        row["mission_days_completed"] = int(
            row.get("mission_days_completed", 0)
        ) + 1
        earned_xp += DAILY_COMPLETION_BONUS_XP
        daily_bonus_awarded = True

    row["learning_xp"] = int(row.get("learning_xp", 0)) + earned_xp
    new_badges = _refresh_badges(row, lesson_goal)
    rows[user_id] = row
    _write_all(rows)
    if daily_bonus_awarded or activity_completed:
        record_community_activity(user_id, "participation")

    return {
        **mission_snapshot(row, language),
        "activity_completed": activity_completed,
        "earned_xp": earned_xp,
        "daily_bonus_awarded": daily_bonus_awarded,
        "new_badges": new_badges,
        "learning_xp": int(row.get("learning_xp", 0)),
    }


@_serialized_store_operation
def get_daily_missions(
    user_id: int,
    username: str,
    _store_path: str,
    date_key: str | None = None,
) -> dict:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    reset_daily_state(row, date_key or bangkok_date_key())
    rows[user_id] = row
    _write_all(rows)
    return {
        **mission_snapshot(row, str(row.get("language", "english"))),
        "learning_xp": int(row.get("learning_xp", 0)),
    }


@_serialized_store_operation
def get_achievement_progress(
    user_id: int,
    username: str,
    _store_path: str,
    lesson_goal: int | None = None,
) -> dict:
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    newly_unlocked = _refresh_badges(row, lesson_goal)
    rows[user_id] = row
    _write_all(rows)
    language = str(row.get("language", "english"))
    achievements = achievement_catalog(row, lesson_goal, language)
    return {
        "achievements": achievements,
        "unlocked": sum(item["unlocked"] for item in achievements),
        "total": len(achievements),
        "new_badges": newly_unlocked,
        "language": language,
    }
