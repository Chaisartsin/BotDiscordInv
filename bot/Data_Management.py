"""Backup, restore, export, deletion, and retention for the SQLite store."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta, timezone
from pathlib import Path

from .Admin_Audit import (
    ADMIN_AUDIT_RETENTION_DAYS,
    purge_old_admin_audit,
)
from .Beta_Feedback import (
    beta_feedback_for_user,
    delete_beta_feedback_for_user,
    purge_old_beta_feedback,
)
from .Error_Reporting import (
    delete_interaction_errors_for_user,
    interaction_errors_for_user,
    purge_old_interaction_errors,
)
from .RAG_Quality import (
    QUALITY_RETENTION_DAYS,
    delete_rag_feedback_for_user,
    purge_old_rag_quality_events,
    rag_feedback_for_user,
)
from .User_Data import (
    DATABASE_SCHEMA_VERSION,
    LEGACY_GUILD_ID,
    _apply_database_migrations,
    active_database_path,
    database_connection,
    remove_server_membership,
)


USER_RETENTION_DAYS = 365
FEEDBACK_RETENTION_DAYS = 180
ERROR_RETENTION_DAYS = 30
BACKUP_RETENTION_DAYS = 30
GRAPH_RETENTION_DAYS = 2
NEWS_CACHE_RETENTION_DAYS = 7


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def backup_directory() -> Path:
    return active_database_path().parent / "backups"


def verify_database(path: str | Path) -> dict:
    path = Path(path)
    if not path.exists() or path.stat().st_size <= 0:
        return {"valid": False, "reason": "database file is missing or empty"}
    connection = None
    try:
        connection = sqlite3.connect(path, timeout=10.0)
        connection.row_factory = sqlite3.Row
        integrity = connection.execute("PRAGMA integrity_check").fetchone()[0]
        version_row = connection.execute(
            "SELECT COALESCE(MAX(version), 0) FROM schema_migrations"
        ).fetchone()
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type = 'table'"
            )
        }
        if "global_learners" in tables:
            user_count = connection.execute(
                "SELECT COUNT(*) FROM global_learners"
            ).fetchone()[0]
        elif "users" in tables:
            user_count = connection.execute("SELECT COUNT(*) FROM users").fetchone()[0]
        else:
            user_count = 0
    except (sqlite3.Error, OSError) as exc:
        return {"valid": False, "reason": str(exc)[:300]}
    finally:
        try:
            if connection is not None:
                connection.close()
        except Exception:
            pass
    version = int(version_row[0])
    return {
        "valid": integrity == "ok" and version == DATABASE_SCHEMA_VERSION,
        "reason": "ok" if integrity == "ok" else str(integrity),
        "schema_version": version,
        "user_count": int(user_count),
    }


def create_database_backup(
    destination_dir: str | Path | None = None,
    *,
    now: datetime | None = None,
) -> dict:
    current = now or _utc_now()
    destination = Path(destination_dir) if destination_dir else backup_directory()
    destination.mkdir(parents=True, exist_ok=True)
    filename = f"users-{current.strftime('%Y%m%dT%H%M%S%fZ')}.sqlite3"
    backup_path = destination / filename
    with database_connection() as source:
        _apply_database_migrations(source)
        target = sqlite3.connect(backup_path, timeout=30.0)
        try:
            source.backup(target)
        finally:
            target.close()
    verification = verify_database(backup_path)
    if not verification["valid"]:
        backup_path.unlink(missing_ok=True)
        raise RuntimeError(f"Backup verification failed: {verification['reason']}")
    return {"path": str(backup_path), **verification}


def latest_database_backup(
    destination_dir: str | Path | None = None,
) -> Path | None:
    directory = Path(destination_dir) if destination_dir else backup_directory()
    files = sorted(directory.glob("users-*.sqlite3")) if directory.exists() else []
    return files[-1] if files else None


def backup_database_if_due(
    *,
    max_age_hours: int = 24,
    destination_dir: str | Path | None = None,
    now: datetime | None = None,
) -> dict:
    current = now or _utc_now()
    latest = latest_database_backup(destination_dir)
    if latest is not None:
        modified = datetime.fromtimestamp(latest.stat().st_mtime, timezone.utc)
        if current - modified < timedelta(hours=max(1, int(max_age_hours))):
            return {"created": False, "path": str(latest)}
    return {"created": True, **create_database_backup(destination_dir, now=current)}


def restore_database_backup(path: str | Path) -> dict:
    """Restore a verified backup through SQLite's transaction-safe backup API."""
    source_path = Path(path)
    verification = verify_database(source_path)
    if not verification["valid"]:
        raise ValueError(f"Invalid backup: {verification['reason']}")
    source = sqlite3.connect(source_path, timeout=30.0)
    try:
        with database_connection() as target:
            source.backup(target)
    finally:
        source.close()
    restored = verify_database(active_database_path())
    if not restored["valid"]:
        raise RuntimeError(f"Restored database failed verification: {restored['reason']}")
    return restored


def export_personal_data(guild_id: int, user_id: int) -> dict:
    """Export the global learner account plus optional server-membership context."""
    with database_connection() as connection:
        _apply_database_migrations(connection)
        learner = connection.execute(
            """
            SELECT username, data_json, created_at, updated_at, last_active_at
            FROM global_learners WHERE user_id = ?
            """,
            (int(user_id),),
        ).fetchone()
        memberships = connection.execute(
            """
            SELECT guild_id, display_name, ranking_visibility, activity_json,
                   created_at, updated_at, last_active_at
            FROM server_memberships WHERE user_id = ?
            ORDER BY guild_id
            """,
            (int(user_id),),
        ).fetchall()
    account = None
    if learner is not None:
        account = {
            "username": learner["username"],
            "created_at": learner["created_at"],
            "updated_at": learner["updated_at"],
            "last_active_at": learner["last_active_at"],
            "state": json.loads(learner["data_json"]),
        }
    membership_rows = []
    for row in memberships:
        try:
            activity = json.loads(row["activity_json"] or "{}")
        except (TypeError, json.JSONDecodeError, KeyError):
            activity = {}
        membership_rows.append(
            {
                "guild_id": int(row["guild_id"]),
                "display_name": row["display_name"],
                "ranking_visibility": row["ranking_visibility"],
                "community_activity": activity if isinstance(activity, dict) else {},
                "created_at": row["created_at"],
                "updated_at": row["updated_at"],
                "last_active_at": row["last_active_at"],
            }
        )
    return {
        "exported_at": _utc_now().isoformat(),
        "bot_data_scope": {
            "user_id": int(user_id),
            "requested_guild_id": int(guild_id),
            "scope": "global_learner",
        },
        "account": account,
        "server_memberships": membership_rows,
        "archived_portfolios": (
            (account or {}).get("state", {}).get("archived_portfolios", [])
            if account
            else []
        ),
        "beta_feedback": beta_feedback_for_user(user_id),
        "rag_answer_feedback": rag_feedback_for_user(user_id),
        "interaction_errors": interaction_errors_for_user(user_id),
        "note": (
            "Learning progress is global. Server memberships only store "
            "ranking visibility and participation. Administrator audit records "
            "are retained separately for integrity and abuse prevention."
        ),
    }


def export_personal_data_bytes(guild_id: int, user_id: int) -> bytes:
    return json.dumps(
        export_personal_data(guild_id, user_id),
        ensure_ascii=False,
        indent=2,
    ).encode("utf-8")


def delete_personal_data(guild_id: int, user_id: int) -> dict:
    """Delete the global learner account and all server memberships."""
    with database_connection() as connection:
        _apply_database_migrations(connection)
        with connection:
            deleted = connection.execute(
                "DELETE FROM global_learners WHERE user_id = ?",
                (int(user_id),),
            ).rowcount
            membership_rows = connection.execute(
                "DELETE FROM server_memberships WHERE user_id = ?",
                (int(user_id),),
            ).rowcount
            interaction_rows = connection.execute(
                "DELETE FROM processed_interactions WHERE user_id = ?",
                (int(user_id),),
            ).rowcount
            rate_rows = connection.execute(
                "DELETE FROM rate_limit_events WHERE scope_key LIKE ?",
                (f"user:%:{int(user_id)}",),
            ).rowcount
    return {
        "account_deleted": bool(deleted),
        "memberships_deleted": int(membership_rows),
        "interaction_receipts_deleted": int(interaction_rows),
        "rate_events_deleted": int(rate_rows),
        "feedback_deleted": delete_beta_feedback_for_user(user_id),
        "rag_answer_feedback_deleted": delete_rag_feedback_for_user(user_id),
        "error_events_deleted": delete_interaction_errors_for_user(user_id),
        "requested_guild_id": int(guild_id),
    }


def leave_server_membership(guild_id: int, user_id: int) -> dict:
    """Remove only this server's membership; keep global learning progress."""
    return remove_server_membership(guild_id, user_id)


def purge_expired_data(
    *,
    now: datetime | None = None,
    user_retention_days: int = USER_RETENTION_DAYS,
) -> dict:
    current = now or _utc_now()
    cutoff = (current - timedelta(days=max(1, int(user_retention_days)))).isoformat()
    with database_connection() as connection:
        _apply_database_migrations(connection)
        with connection:
            stale_memberships = connection.execute(
                """
                SELECT guild_id, user_id FROM server_memberships
                WHERE guild_id != ? AND last_active_at < ?
                """,
                (LEGACY_GUILD_ID, cutoff),
            ).fetchall()
            for row in stale_memberships:
                connection.execute(
                    """
                    DELETE FROM server_memberships
                    WHERE guild_id = ? AND user_id = ?
                    """,
                    (row["guild_id"], row["user_id"]),
                )
                connection.execute(
                    """
                    DELETE FROM processed_interactions
                    WHERE guild_id = ? AND user_id = ?
                    """,
                    (row["guild_id"], row["user_id"]),
                )
            stale_learners = connection.execute(
                """
                SELECT user_id FROM global_learners
                WHERE last_active_at < ?
                  AND user_id NOT IN (SELECT user_id FROM server_memberships)
                """,
                (cutoff,),
            ).fetchall()
            for row in stale_learners:
                connection.execute(
                    "DELETE FROM global_learners WHERE user_id = ?",
                    (row["user_id"],),
                )
                connection.execute(
                    "DELETE FROM processed_interactions WHERE user_id = ?",
                    (row["user_id"],),
                )
    return {
        "memberships_deleted": len(stale_memberships),
        "users_deleted": len(stale_learners),
        "feedback_deleted": purge_old_beta_feedback(
            FEEDBACK_RETENTION_DAYS,
            now=current,
        ),
        "errors_deleted": purge_old_interaction_errors(
            ERROR_RETENTION_DAYS,
            now=current,
        ),
        "admin_audit_deleted": purge_old_admin_audit(
            ADMIN_AUDIT_RETENTION_DAYS,
            now=current,
        ),
        "rag_quality_events_deleted": purge_old_rag_quality_events(
            QUALITY_RETENTION_DAYS,
            now=current,
        ),
        "generated_files_deleted": purge_generated_files(now=current),
        "backups_deleted": purge_old_backups(now=current),
    }


def purge_generated_files(*, now: datetime | None = None) -> int:
    """Remove expired simulation graphs and dated news cache files."""
    current = now or _utc_now()
    data_directory = active_database_path().parent
    rules = (
        (
            data_directory / "graphs",
            ("*.csv", "*.png"),
            GRAPH_RETENTION_DAYS,
        ),
        (
            data_directory / "news",
            ("*.json",),
            NEWS_CACHE_RETENTION_DAYS,
        ),
    )
    removed = 0
    for directory, patterns, retention_days in rules:
        if not directory.exists():
            continue
        cutoff = current - timedelta(days=retention_days)
        paths = {
            path
            for pattern in patterns
            for path in directory.glob(pattern)
            if path.is_file()
        }
        for path in paths:
            modified = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
            if modified < cutoff:
                path.unlink(missing_ok=True)
                removed += 1
    return removed


def purge_old_backups(
    *,
    now: datetime | None = None,
    retention_days: int = BACKUP_RETENTION_DAYS,
) -> int:
    current = now or _utc_now()
    directory = backup_directory()
    if not directory.exists():
        return 0
    cutoff = current - timedelta(days=max(1, int(retention_days)))
    removed = 0
    for path in directory.glob("users-*.sqlite3"):
        modified = datetime.fromtimestamp(path.stat().st_mtime, timezone.utc)
        if modified < cutoff:
            path.unlink(missing_ok=True)
            removed += 1
    return removed
