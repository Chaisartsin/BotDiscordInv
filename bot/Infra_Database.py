"""Shared infrastructure database for rate limits, jobs, and alerts.

When DATABASE_URL points at PostgreSQL, bot replicas share coordination state.
Otherwise the active learner SQLite file is used (zero-config single process).
"""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from datetime import datetime, timezone
from typing import Any, Iterator

from .Scale_Config import load_scale_config
from .User_Data import _apply_database_migrations, active_database_path, database_connection


INFRA_SCHEMA_VERSION = 1


def _utc_now() -> str:
    return datetime.now(timezone.utc).isoformat()


def _is_postgres_url(url: str) -> bool:
    return url.lower().startswith(("postgres://", "postgresql://"))


class InfraIntegrityError(Exception):
    """Unique-constraint style conflict for shared infra writes."""


def _postgres_connect(url: str):
    try:
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:  # pragma: no cover - optional dependency
        raise RuntimeError(
            "DATABASE_URL is set to PostgreSQL but psycopg is not installed. "
            "Install with: pip install psycopg psycopg-binary"
        ) from exc
    connection = psycopg.connect(url, row_factory=dict_row)
    return connection


def _ensure_postgres_infra(connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS infra_schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )
        cursor.execute("SELECT version FROM infra_schema_migrations")
        applied = {int(row["version"]) for row in cursor.fetchall()}
        if 1 not in applied:
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS processed_interactions (
                    interaction_id TEXT PRIMARY KEY,
                    guild_id BIGINT NOT NULL,
                    user_id BIGINT NOT NULL,
                    action TEXT NOT NULL,
                    processed_at TEXT NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS rate_limit_events (
                    event_id BIGSERIAL PRIMARY KEY,
                    scope_key TEXT NOT NULL,
                    action TEXT NOT NULL,
                    occurred_at DOUBLE PRECISION NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_rate_limit_lookup
                ON rate_limit_events(scope_key, action, occurred_at)
                """
            )
            cursor.execute(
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
                    available_at DOUBLE PRECISION NOT NULL,
                    locked_by TEXT,
                    locked_at DOUBLE PRECISION,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL
                )
                """
            )
            cursor.execute(
                """
                CREATE INDEX IF NOT EXISTS idx_background_jobs_claim
                ON background_jobs(status, available_at)
                """
            )
            cursor.execute(
                """
                CREATE TABLE IF NOT EXISTS alert_events (
                    alert_id BIGSERIAL PRIMARY KEY,
                    alert_type TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    message TEXT NOT NULL,
                    details_json TEXT NOT NULL DEFAULT '{}',
                    created_at TEXT NOT NULL,
                    recovered_at TEXT
                )
                """
            )
            cursor.execute(
                """
                INSERT INTO infra_schema_migrations(version, applied_at)
                VALUES (%s, %s)
                """,
                (1, _utc_now()),
            )
    connection.commit()


class _PostgresInfraConnection:
    """Thin adapter so callers can use ? placeholders like SQLite."""

    IntegrityError = InfraIntegrityError

    def __init__(self, raw) -> None:
        self._raw = raw
        try:
            from psycopg import errors as pg_errors

            self._unique = pg_errors.UniqueViolation
        except Exception:  # pragma: no cover
            self._unique = Exception

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()):
        converted = sql.replace("?", "%s")
        cursor = self._raw.cursor()
        try:
            cursor.execute(converted, tuple(params))
        except self._unique as exc:
            raise InfraIntegrityError(str(exc)) from exc
        return cursor

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._raw.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None:
            self.rollback()
        else:
            self.commit()


class _SqliteInfraConnection:
    IntegrityError = sqlite3.IntegrityError

    def __init__(self, raw: sqlite3.Connection) -> None:
        self._raw = raw

    def execute(self, sql: str, params: tuple[Any, ...] | list[Any] = ()):
        return self._raw.execute(sql, params)

    def commit(self) -> None:
        self._raw.commit()

    def rollback(self) -> None:
        self._raw.rollback()

    def close(self) -> None:
        self._raw.close()

    def __enter__(self):
        self._raw.execute("BEGIN IMMEDIATE")
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        if exc_type is not None:
            self._raw.rollback()
        else:
            self._raw.commit()


@contextmanager
def infra_connection() -> Iterator[Any]:
    """Yield a shared infra connection (Postgres when DATABASE_URL is set)."""
    config = load_scale_config()
    if config.uses_postgres_infra:
        raw = _postgres_connect(config.database_url)
        try:
            _ensure_postgres_infra(raw)
            yield _PostgresInfraConnection(raw)
        finally:
            raw.close()
        return

    with database_connection() as connection:
        _apply_database_migrations(connection)
        yield _SqliteInfraConnection(connection)


def infra_backend_name() -> str:
    config = load_scale_config()
    if config.uses_postgres_infra:
        return "postgresql"
    return f"sqlite:{active_database_path().name}"
