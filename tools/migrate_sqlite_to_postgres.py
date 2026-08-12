#!/usr/bin/env python3
"""Copy learner SQLite tables into PostgreSQL for multi-server production.

Usage:
  set DATABASE_URL=postgresql://user:pass@host:5432/investbot
  py -3.13 tools/migrate_sqlite_to_postgres.py

Shared coordination tables (rate limits, jobs, alerts) are created automatically
when the bot or worker starts with DATABASE_URL. This tool copies learner state.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bot.User_Data import active_database_path, load_or_create_store  # noqa: E402


LEARNER_TABLES = (
    "schema_migrations",
    "global_learners",
    "server_memberships",
    "server_settings",
    "users_legacy_v2",
)


def _postgres_connect(url: str):
    import psycopg
    from psycopg.rows import dict_row

    return psycopg.connect(url, row_factory=dict_row)


def _ensure_learner_tables(connection) -> None:
    with connection.cursor() as cursor:
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS schema_migrations (
                version INTEGER PRIMARY KEY,
                applied_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS global_learners (
                user_id BIGINT PRIMARY KEY,
                username TEXT NOT NULL,
                data_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_active_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS server_memberships (
                guild_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL,
                display_name TEXT NOT NULL DEFAULT '',
                ranking_visibility TEXT NOT NULL DEFAULT 'hidden',
                activity_json TEXT NOT NULL DEFAULT '{}',
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_active_at TEXT NOT NULL,
                PRIMARY KEY (guild_id, user_id)
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS server_settings (
                guild_id BIGINT PRIMARY KEY,
                data_json TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users_legacy_v2 (
                guild_id BIGINT NOT NULL,
                user_id BIGINT NOT NULL,
                username TEXT NOT NULL,
                data_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL,
                last_active_at TEXT NOT NULL,
                PRIMARY KEY (guild_id, user_id)
            )
            """
        )
    connection.commit()


def migrate(sqlite_path: Path, database_url: str) -> dict:
    import sqlite3

    load_or_create_store()
    source = sqlite3.connect(sqlite_path)
    source.row_factory = sqlite3.Row
    dest = _postgres_connect(database_url)
    _ensure_learner_tables(dest)
    copied: dict[str, int] = {}
    try:
        with dest.cursor() as cursor:
            for table in LEARNER_TABLES:
                exists = source.execute(
                    "SELECT name FROM sqlite_master WHERE type='table' AND name=?",
                    (table,),
                ).fetchone()
                if exists is None:
                    copied[table] = 0
                    continue
                rows = source.execute(f"SELECT * FROM {table}").fetchall()
                if not rows:
                    copied[table] = 0
                    continue
                columns = rows[0].keys()
                placeholders = ", ".join(["%s"] * len(columns))
                col_list = ", ".join(columns)
                cursor.execute(f"DELETE FROM {table}")
                for row in rows:
                    cursor.execute(
                        f"INSERT INTO {table} ({col_list}) VALUES ({placeholders})",
                        tuple(row[col] for col in columns),
                    )
                copied[table] = len(rows)
        dest.commit()
    finally:
        source.close()
        dest.close()
    return {"sqlite_path": str(sqlite_path), "copied": copied}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--sqlite",
        default="",
        help="Path to source users.sqlite3 (default: active store)",
    )
    parser.add_argument(
        "--database-url",
        default="",
        help="PostgreSQL URL (default: DATABASE_URL env)",
    )
    args = parser.parse_args()
    import os

    url = (args.database_url or os.environ.get("DATABASE_URL") or "").strip()
    if not url.lower().startswith(("postgres://", "postgresql://")):
        print("DATABASE_URL / --database-url must be a postgresql:// URL", file=sys.stderr)
        return 2
    sqlite_path = Path(args.sqlite) if args.sqlite else active_database_path()
    result = migrate(sqlite_path, url)
    print(result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
