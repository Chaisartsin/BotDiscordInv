"""Priority 26/27: zero-config install helpers and global learner identity."""

from __future__ import annotations

import json
import sqlite3
import tempfile
import unittest
from pathlib import Path

from bot import User_Data
from bot.Data_Management import (
    delete_personal_data,
    export_personal_data,
    leave_server_membership,
    verify_database,
)
from bot.Global_Identity import merge_learner_accounts, recalculate_learning_xp
from bot.Permissions import PermissionService


class GlobalIdentityMergeTests(unittest.TestCase):
    def test_merge_unions_lessons_and_recalculates_xp(self):
        merged, archives = merge_learner_accounts(
            [
                {
                    "guild_id": 1,
                    "updated_at": "2026-01-01T00:00:00+00:00",
                    "payload": {
                        "username": "learner",
                        "completed_lessons": [1, 2],
                        "onboarding_complete": 0,
                        "learning_xp": 500,
                        "lesson_assessments": {
                            "1": {
                                "sessions": 1,
                                "application_correct": 1,
                                "meaningful_reflections": 1,
                                "demonstrated_at": "2026-01-01",
                            }
                        },
                        "portfolio_trade_count": 1,
                        "money": 9000,
                        "portfolio_holdings": {"SIMBOND": {"quantity": 2, "cost_basis": 20}},
                        "language": "english",
                    },
                },
                {
                    "guild_id": 2,
                    "updated_at": "2026-02-01T00:00:00+00:00",
                    "payload": {
                        "username": "learner",
                        "completed_lessons": [2, 3],
                        "onboarding_complete": 1,
                        "learning_xp": 500,
                        "lesson_assessments": {
                            "2": {
                                "sessions": 1,
                                "practiced_at": "2026-02-01",
                            }
                        },
                        "portfolio_trade_count": 3,
                        "money": 12000,
                        "portfolio_holdings": {"SIMTECH": {"quantity": 1, "cost_basis": 10}},
                        "language": "thai",
                        "reading_mode": "simple",
                    },
                },
            ]
        )
        self.assertEqual(merged["completed_lessons"], [1, 2, 3])
        self.assertEqual(merged["onboarding_complete"], 1)
        self.assertEqual(merged["language"], "thai")
        self.assertEqual(merged["learning_xp"], recalculate_learning_xp(merged))
        self.assertLess(merged["learning_xp"], 1000)
        self.assertEqual(merged["money"], 12000)
        self.assertEqual(len(archives), 1)
        self.assertEqual(archives[0]["source_guild_id"], 1)
        self.assertEqual(merged["pending_portfolio_choice"], 1)


class GlobalIdentityMigrationTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary_directory.name) / "users.csv"
        self.database_path = User_Data.active_database_path()

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        self.temporary_directory.cleanup()

    def test_multi_server_rows_merge_into_one_global_learner(self):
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
                VALUES (1, '2026-01-01T00:00:00+00:00'),
                       (2, '2026-01-01T00:00:00+00:00');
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
                CREATE TABLE processed_interactions (
                    interaction_id TEXT PRIMARY KEY,
                    guild_id INTEGER NOT NULL,
                    user_id INTEGER NOT NULL,
                    action TEXT NOT NULL,
                    processed_at TEXT NOT NULL
                );
                CREATE TABLE rate_limit_events (
                    event_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    scope_key TEXT NOT NULL,
                    action TEXT NOT NULL,
                    occurred_at REAL NOT NULL
                );
                """
            )
            for guild_id, lessons, onboarding, ranking, updated in (
                (101, [1], 1, "hidden", "2026-01-10T00:00:00+00:00"),
                (202, [1, 2], 0, "shown", "2026-02-10T00:00:00+00:00"),
            ):
                payload = {
                    "username": "traveler",
                    "completed_lessons": lessons,
                    "onboarding_complete": onboarding,
                    "ranking_visibility": ranking,
                    "money": 10000 + guild_id,
                    "portfolio_trade_count": guild_id % 10,
                }
                connection.execute(
                    """
                    INSERT INTO users(
                        guild_id, user_id, username, data_json,
                        created_at, updated_at, last_active_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        guild_id,
                        55,
                        "traveler",
                        json.dumps(payload),
                        "2026-01-01T00:00:00+00:00",
                        updated,
                        updated,
                    ),
                )
            connection.commit()
            User_Data._apply_database_migrations(connection)
            learners = connection.execute(
                "SELECT COUNT(*) FROM global_learners"
            ).fetchone()[0]
            memberships = connection.execute(
                "SELECT guild_id, ranking_visibility FROM server_memberships WHERE user_id = 55 ORDER BY guild_id"
            ).fetchall()
            version = connection.execute(
                "SELECT MAX(version) FROM schema_migrations"
            ).fetchone()[0]
        finally:
            connection.close()

        self.assertEqual(version, User_Data.DATABASE_SCHEMA_VERSION)
        self.assertEqual(learners, 1)
        self.assertEqual(len(memberships), 2)
        self.assertEqual(memberships[0]["ranking_visibility"], "hidden")
        self.assertEqual(memberships[1]["ranking_visibility"], "shown")

        store = User_Data.load_or_create_store()
        with User_Data.guild_data_scope(101):
            progress_a = User_Data.get_learning_progress(55, "traveler", store)
        with User_Data.guild_data_scope(202):
            progress_b = User_Data.get_learning_progress(55, "traveler", store)
            prefs_b = User_Data.get_user_preferences(55, "traveler", store)
        self.assertEqual(progress_a["completed_lessons"], progress_b["completed_lessons"])
        self.assertTrue(progress_a["onboarding_complete"])
        self.assertTrue(progress_b["onboarding_complete"])
        self.assertEqual(prefs_b["ranking_visibility"], "shown")

        export = export_personal_data(202, 55)
        self.assertEqual(export["bot_data_scope"]["scope"], "global_learner")
        self.assertEqual(len(export["server_memberships"]), 2)

        leave = leave_server_membership(101, 55)
        self.assertTrue(leave["membership_removed"])
        with User_Data.guild_data_scope(202):
            still = User_Data.get_learning_progress(55, "traveler", store)
        self.assertTrue(still["onboarding_complete"])

        deleted = delete_personal_data(202, 55)
        self.assertTrue(deleted["account_deleted"])
        verification = verify_database(self.database_path)
        self.assertTrue(verification["valid"])
        self.assertEqual(verification["schema_version"], 5)


class ZeroConfigPermissionTests(unittest.TestCase):
    def test_command_access_does_not_require_student_role(self):
        service = PermissionService(
            role_config_path=Path("missing-roles.json"),
            administrator_file=Path("missing-admins.txt"),
            administrator_role_name="Invest Bot Admin",
            student_role_name="Invest Student",
        )
        member = type("Member", (), {"id": 1, "roles": (), "guild": None})()
        self.assertTrue(service.has_command_access(member))


if __name__ == "__main__":
    unittest.main()
