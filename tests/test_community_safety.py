"""Priority 33 safe community learning-board tests."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock

from bot import User_Data
from bot.Learning_Leaderboard import (
    LEADERBOARD_CATEGORIES,
    MIN_BOARD_PARTICIPANTS,
    apply_community_activity_event,
    build_learning_leaderboard,
    community_ranking_metrics,
)
from bot.embeds import profile as profile_embeds
from bot.User_Data import (
    default_server_settings,
    get_server_settings,
    record_community_activity,
    set_server_settings,
)


class CommunitySafetyTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary_directory.name) / "users.csv"
        User_Data.load_or_create_store()

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        self.temporary_directory.cleanup()

    def test_public_leaderboard_defaults_off(self):
        self.assertFalse(default_server_settings()["public_leaderboard"])
        self.assertFalse(get_server_settings(42)["public_leaderboard"])

    def test_schema_includes_membership_activity(self):
        self.assertEqual(User_Data.DATABASE_SCHEMA_VERSION, 5)
        self.assertEqual(User_Data.database_schema_version(), 5)

    def test_net_worth_and_diversification_are_not_public_categories(self):
        self.assertNotIn("net_worth", LEADERBOARD_CATEGORIES)
        self.assertNotIn("diversification", LEADERBOARD_CATEGORIES)

    def test_scores_ignore_balances_and_holdings(self):
        rich = {
            "username": "rich",
            "ranking_visibility": "shown",
            "money": 999999,
            "portfolio_holdings": {"SIMAI": {"quantity": 500}},
            "community_activity": {
                "unique_lessons": [1, 2],
                "reflections": [{"quality": "strong", "day": "2026-01-01"}],
                "risk_plans": 1,
                "risk_plan_days": ["2026-01-01"],
                "activity_days": ["2026-01-01"],
                "simulation_sessions": 1,
            },
        }
        poor = {
            "username": "poor",
            "ranking_visibility": "shown",
            "money": 1,
            "portfolio_holdings": {},
            "community_activity": rich["community_activity"],
        }
        rich_score = community_ranking_metrics(1, rich, 10)["learning_score"]
        poor_score = community_ranking_metrics(2, poor, 10)["learning_score"]
        self.assertEqual(rich_score, poor_score)

    def test_spam_reflections_do_not_stack_same_day(self):
        activity = {}
        activity = apply_community_activity_event(
            activity,
            "reflection",
            reflection_quality="strong",
            day_key="2026-02-01",
        )
        again = apply_community_activity_event(
            activity,
            "reflection",
            reflection_quality="strong",
            day_key="2026-02-01",
        )
        self.assertEqual(len(again["reflections"]), 1)

    def test_minimum_participants_hides_board_rows(self):
        users = {
            index: {
                "username": f"learner-{index}",
                "ranking_visibility": "shown",
                "community_activity": {
                    "unique_lessons": [1],
                    "reflections": [],
                    "risk_plans": 0,
                    "risk_plan_days": [],
                    "activity_days": ["2026-01-01"],
                    "simulation_sessions": 0,
                },
            }
            for index in range(1, MIN_BOARD_PARTICIPANTS)
        }
        board = build_learning_leaderboard(
            users,
            10,
            "learning",
            caller_id=1,
            board_enabled=True,
        )
        self.assertFalse(board["board_available"])
        self.assertEqual(board["entries"], [])
        self.assertEqual(board["opted_in_count"], MIN_BOARD_PARTICIPANTS - 1)

    def test_disabled_server_board_never_lists_entries(self):
        users = {
            index: {
                "username": f"learner-{index}",
                "ranking_visibility": "shown",
                "community_activity": {
                    "unique_lessons": [1, 2, 3],
                    "reflections": [{"quality": "strong", "day": f"2026-01-0{index}"}],
                    "risk_plans": 1,
                    "risk_plan_days": [f"2026-01-0{index}"],
                    "activity_days": [f"2026-01-0{index}"],
                    "simulation_sessions": 1,
                },
            }
            for index in range(1, 5)
        }
        board = build_learning_leaderboard(
            users,
            10,
            "learning",
            caller_id=1,
            board_enabled=False,
        )
        self.assertFalse(board["board_enabled"])
        self.assertFalse(board["board_available"])
        self.assertEqual(board["entries"], [])

    def test_joining_guild_keeps_ranking_hidden_and_empty_activity(self):
        with User_Data.guild_data_scope(9001):
            User_Data.get_user_money(77, "joiner", User_Data.active_database_path())
            users = User_Data.get_all_users(User_Data.active_database_path())
        self.assertEqual(users[77]["ranking_visibility"], "hidden")
        self.assertEqual(users[77].get("community_activity") or {}, {})

    def test_server_local_activity_does_not_cross_guilds(self):
        with User_Data.guild_data_scope(11):
            User_Data.get_user_money(5, "traveler", User_Data.active_database_path())
            record_community_activity(5, "lesson", lesson_number=3)
        with User_Data.guild_data_scope(22):
            User_Data.get_user_money(5, "traveler", User_Data.active_database_path())
            users_b = User_Data.get_all_users(User_Data.active_database_path())
        self.assertEqual(users_b[5].get("community_activity") or {}, {})
        with User_Data.guild_data_scope(11):
            users_a = User_Data.get_all_users(User_Data.active_database_path())
        self.assertIn(3, users_a[5]["community_activity"]["unique_lessons"])

    def test_leaderboard_state_enforces_server_opt_in(self):
        set_server_settings(55, {"public_leaderboard": False})
        with User_Data.guild_data_scope(55):
            for user_id in (1, 2, 3, 4):
                User_Data.get_user_money(
                    user_id,
                    f"u{user_id}",
                    User_Data.active_database_path(),
                )
                User_Data.set_ranking_visibility(
                    user_id,
                    f"u{user_id}",
                    User_Data.active_database_path(),
                    "shown",
                )
                record_community_activity(user_id, "lesson", lesson_number=1)

        interaction = MagicMock()
        interaction.user.id = 1
        interaction.user.name = "u1"
        interaction.guild = MagicMock()
        interaction.guild.id = 55
        profile_embeds.store_path = str(User_Data.active_database_path())
        board, _language, private = profile_embeds.leaderboard_state(
            interaction,
            "learning",
        )
        self.assertTrue(private)
        self.assertFalse(board["board_enabled"])
        self.assertEqual(board["entries"], [])


if __name__ == "__main__":
    unittest.main()
