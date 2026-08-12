"""Disposable database backup and restore coverage (Priority 34)."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bot import User_Data
from bot.Data_Management import (
    create_database_backup,
    restore_database_backup,
    verify_database,
)


class DataRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary_directory.name) / "users.csv"
        self.store = User_Data.load_or_create_store()
        self.backup_dir = Path(self.temporary_directory.name) / "backups"

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        self.temporary_directory.cleanup()

    def test_backup_mutate_restore_returns_prior_learner_state(self):
        with User_Data.guild_data_scope(501):
            User_Data.get_user_money(42, "recovery-learner", self.store)
            User_Data.set_experience_level(
                42,
                "recovery-learner",
                self.store,
                "familiar",
            )
            before = User_Data.get_learning_progress(42, "recovery-learner", self.store)

        backup = create_database_backup(self.backup_dir)
        self.assertTrue(backup["valid"])
        self.assertEqual(backup["schema_version"], User_Data.DATABASE_SCHEMA_VERSION)

        with User_Data.guild_data_scope(501):
            User_Data.set_experience_level(
                42,
                "recovery-learner",
                self.store,
                "experienced",
            )
            mutated = User_Data.get_learning_progress(42, "recovery-learner", self.store)
        self.assertEqual(mutated["experience_level"], "experienced")
        self.assertNotEqual(mutated["experience_level"], before["experience_level"])

        restored = restore_database_backup(backup["path"])
        self.assertTrue(restored["valid"])
        self.assertEqual(restored["schema_version"], User_Data.DATABASE_SCHEMA_VERSION)
        verification = verify_database(User_Data.active_database_path())
        self.assertTrue(verification["valid"])

        with User_Data.guild_data_scope(501):
            after = User_Data.get_learning_progress(42, "recovery-learner", self.store)
        self.assertEqual(after["experience_level"], before["experience_level"])


if __name__ == "__main__":
    unittest.main()
