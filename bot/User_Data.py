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
from .Curriculum import LESSONS

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DEFAULT_CSV_PATH = DATA_DIR / "users.csv"
CSV_PATH = DEFAULT_CSV_PATH
DB_PATH = DATA_DIR / "users.sqlite3"
DATABASE_SCHEMA_VERSION = 2
LEGACY_GUILD_ID = 0
_ACTIVE_GUILD_ID = contextvars.ContextVar(
    "invest_learning_guild_id",
    default=LEGACY_GUILD_ID,
)
_STORE_OPERATION_LOCK = threading.RLock()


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
    }
    for version in range(1, DATABASE_SCHEMA_VERSION + 1):
        if version in applied:
            continue
        try:
            connection.execute("BEGIN IMMEDIATE")
            for statement in migrations[version]:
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
        "ranking_visibility": (
            "hidden"
            if str(data.get("ranking_visibility", "")).lower() == "hidden"
            else "shown"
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


def _read_rows_for_guild(guild_id: int) -> dict[int, dict]:
    with database_connection() as connection:
        _apply_database_migrations(connection)
        records = connection.execute(
            "SELECT user_id, username, data_json FROM users WHERE guild_id = ?",
            (int(guild_id),),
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


def _read_all() -> dict[int, dict]:
    return _read_rows_for_guild(active_guild_id())


def _write_rows_for_guild(guild_id: int, rows: dict[int, dict]) -> None:
    now = _utc_now()
    normalized_rows = {
        int(user_id): _normalize_database_payload(data)
        for user_id, data in rows.items()
        if int(user_id) > 0
    }
    with database_connection() as connection:
        _apply_database_migrations(connection)
        with connection:
            existing = {
                int(record["user_id"]): record["data_json"]
                for record in connection.execute(
                    "SELECT user_id, data_json FROM users WHERE guild_id = ?",
                    (int(guild_id),),
                ).fetchall()
            }
            for user_id, data in normalized_rows.items():
                payload = _payload_json(data)
                if existing.get(user_id) == payload:
                    continue
                connection.execute(
                    """
                    INSERT INTO users(
                        guild_id, user_id, username, data_json,
                        created_at, updated_at, last_active_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(guild_id, user_id) DO UPDATE SET
                        username = excluded.username,
                        data_json = excluded.data_json,
                        updated_at = excluded.updated_at,
                        last_active_at = excluded.last_active_at
                    """,
                    (
                        int(guild_id),
                        user_id,
                        data.get("username", ""),
                        payload,
                        now,
                        now,
                        now,
                    ),
                )
            removed_ids = set(existing) - set(normalized_rows)
            if removed_ids:
                connection.executemany(
                    "DELETE FROM users WHERE guild_id = ? AND user_id = ?",
                    [(int(guild_id), user_id) for user_id in removed_ids],
                )


def _write_all(rows: dict[int, dict]) -> None:
    _write_rows_for_guild(active_guild_id(), rows)


def _import_legacy_csv_once() -> int:
    legacy_rows = _read_legacy_csv_rows()
    if not legacy_rows:
        return 0
    existing = _read_rows_for_guild(LEGACY_GUILD_ID)
    if existing:
        return 0
    _write_rows_for_guild(LEGACY_GUILD_ID, legacy_rows)
    return len(legacy_rows)


@_serialized_store_operation
def load_or_create_store() -> str:
    with database_connection() as connection:
        connection.execute("PRAGMA journal_mode = WAL")
        _apply_database_migrations(connection)
    _import_legacy_csv_once()
    return str(active_database_path())

def _ensure_row(rows: dict[int, dict], user_id: int, username: str) -> dict:
    if user_id not in rows:
        legacy_row = None
        if active_guild_id() != LEGACY_GUILD_ID:
            legacy_row = _read_rows_for_guild(LEGACY_GUILD_ID).get(int(user_id))
        rows[user_id] = _normalize_database_payload(legacy_row) if legacy_row else {
            "username": username,
            "money": 10000,
            "rounds": 0,
            "total_gain": 0,
            "total_loss": 0,
            "wins": 0,
            "losses": 0,
            "experience_level": "beginner",
            "onboarding_complete": 0,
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
    row["money"] = before + applied_pnl
    row["rounds"] = int(row.get("rounds", 0)) + 1
    if applied_pnl > 0:
        row["total_gain"] = int(row.get("total_gain", 0)) + applied_pnl
        row["wins"] = int(row.get("wins", 0)) + 1
    elif applied_pnl < 0:
        row["total_loss"] = int(row.get("total_loss", 0)) + abs(applied_pnl)
        row["losses"] = int(row.get("losses", 0)) + 1
    newly_unlocked = _refresh_badges(row)
    rows[user_id] = row
    _write_all(rows)
    return {
        "before": before,
        "money": int(row["money"]),
        "pnl": applied_pnl,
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
    return _read_all()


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
def complete_onboarding(user_id: int, username: str, _store_path: str):
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    row["onboarding_complete"] = 1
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
    if len(answers) != 5:
        raise ValueError("The capstone requires five answers")
    if len(str(reflection or "").strip()) < 15:
        raise ValueError("The capstone requires a meaningful reflection")
    rows = _read_all()
    row = _ensure_row(rows, user_id, username)
    record, result = apply_assessment_result(
        row.get("capstone_assessment", {}),
        answers,
        reflection,
        bangkok_date_key(),
    )
    capstone_bonus = 100 if result["demonstrated"] and not normalize_assessment_record(
        row.get("capstone_assessment", {})
    )["demonstrated_at"] else 0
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
