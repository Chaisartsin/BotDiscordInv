"""Database migration integration tests for fresh, upgraded, and repeated starts."""

from __future__ import annotations

import sqlite3
import tempfile
import unittest
from pathlib import Path

from bot import User_Data
from bot.Data_Management import verify_database


class DatabaseMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary_directory.name) / "users.csv"
        self.database_path = User_Data.active_database_path()

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        self.temporary_directory.cleanup()

    def test_fresh_database_reaches_current_schema(self):
        User_Data.load_or_create_store()
        verification = verify_database(self.database_path)

        self.assertTrue(verification["valid"])
        self.assertEqual(
            verification["schema_version"],
            User_Data.DATABASE_SCHEMA_VERSION,
        )

    def test_version_one_database_upgrades_without_losing_users(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            connection.executescript(
                """
                CREATE TABLE schema_migrations (
                    version INTEGER PRIMARY KEY,
                    applied_at TEXT NOT NULL
                );
                INSERT INTO schema_migrations(version, applied_at)
                VALUES (1, '2026-01-01T00:00:00+00:00');
                CREATE TABLE users (
                    guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    username TEXT NOT NULL,
                    data_json TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    updated_at TEXT NOT NULL,
                    last_active_at TEXT NOT NULL,
                    PRIMARY KEY (guild_id, user_id)
                );
                INSERT INTO users(
                    guild_id, user_id, username, data_json,
                    created_at, updated_at, last_active_at
                ) VALUES (
                    77, 88, 'migration-learner', '{}',
                    '2026-01-01T00:00:00+00:00',
                    '2026-01-01T00:00:00+00:00',
                    '2026-01-01T00:00:00+00:00'
                );
                """
            )
            User_Data._apply_database_migrations(connection)
            version = connection.execute(
                "SELECT MAX(version) FROM schema_migrations"
            ).fetchone()[0]
            learner_count = connection.execute(
                "SELECT COUNT(*) FROM global_learners"
            ).fetchone()[0]
            membership_count = connection.execute(
                "SELECT COUNT(*) FROM server_memberships"
            ).fetchone()[0]
            tables = {
                row[0]
                for row in connection.execute(
                    "SELECT name FROM sqlite_master WHERE type = 'table'"
                )
            }
        finally:
            connection.close()

        self.assertEqual(version, User_Data.DATABASE_SCHEMA_VERSION)
        self.assertEqual(learner_count, 1)
        self.assertEqual(membership_count, 1)
        self.assertIn("processed_interactions", tables)
        self.assertIn("rate_limit_events", tables)
        self.assertIn("global_learners", tables)
        self.assertIn("server_memberships", tables)
        self.assertIn("users_legacy_v2", tables)

    def test_migrations_are_idempotent(self):
        connection = sqlite3.connect(self.database_path)
        connection.row_factory = sqlite3.Row
        try:
            User_Data._apply_database_migrations(connection)
            User_Data._apply_database_migrations(connection)
            versions = connection.execute(
                "SELECT version, COUNT(*) AS count FROM schema_migrations GROUP BY version"
            ).fetchall()
        finally:
            connection.close()

        self.assertEqual(
            [row["version"] for row in versions],
            list(range(1, User_Data.DATABASE_SCHEMA_VERSION + 1)),
        )
        self.assertTrue(all(row["count"] == 1 for row in versions))


if __name__ == "__main__":
    unittest.main()
