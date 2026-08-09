"""Integration journeys spanning preferences, learning, portfolio, and simulation.

These tests intentionally use a temporary real SQLite store while keeping Discord
and external AI calls outside the test boundary.
"""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bot import User_Data
from bot.Curriculum import LESSONS
from bot.Invest_Logic import Scenario
from bot.Localization import TRANSLATOR, catalog_gaps
from bot.Portfolio_Interactions import PortfolioInteractionService
from bot.Simulation_Interactions import SimulationInteractionService


class CompleteLearnerJourneyTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary_directory.name) / "users.csv"
        self.store_path = User_Data.load_or_create_store()
        self.user_id = 41001
        self.username = "journey-learner"
        self.guild_id = 73001

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        self.temporary_directory.cleanup()

    def test_thai_learner_can_finish_a_complete_self_directed_journey(self):
        with User_Data.guild_data_scope(self.guild_id):
            preferences = User_Data.set_user_preference(
                self.user_id,
                self.username,
                self.store_path,
                "language",
                "thai",
            )
            User_Data.set_experience_level(
                self.user_id,
                self.username,
                self.store_path,
                "beginner",
            )
            User_Data.complete_onboarding(
                self.user_id,
                self.username,
                self.store_path,
            )
            selected_goal = User_Data.set_learning_goal(
                self.user_id,
                self.username,
                self.store_path,
                "first_portfolio",
            )
            User_Data.record_lesson_open(
                self.user_id,
                self.username,
                self.store_path,
                1,
            )
            quiz = None
            assessment_answers = []
            for index in range(3):
                quiz = User_Data.record_quiz_attempt(
                    self.user_id,
                    self.username,
                    self.store_path,
                    lesson_number=1,
                    correct=True,
                )
                assessment_answers.append(
                    {
                        "question_id": f"journey-{index}",
                        "correct": True,
                        "applied": index == 0,
                        "confidence": "medium",
                    }
                )
            assessment = User_Data.record_lesson_assessment(
                self.user_id,
                self.username,
                self.store_path,
                1,
                assessment_answers,
                "The applied scenario changed how I connect the goal to risk.",
            )
            first_completion = assessment["first_completion"]
            User_Data.record_learning_activity(
                self.user_id,
                self.username,
                self.store_path,
                "lesson",
            )

            portfolio = PortfolioInteractionService(self.store_path)
            purchase = portfolio.buy(
                self.user_id,
                self.username,
                "SIMVALUE",
                1_000,
                "Practice building a diversified portfolio",
                "Keep this position below 15% of simulated value",
            )
            position_snapshot = portfolio.snapshot(self.user_id, self.username)
            sale = portfolio.sell(
                self.user_id,
                self.username,
                "SIMVALUE",
                None,
                "Close the practice position and review the result",
            )

            scenario = Scenario(
                name="Shared classroom exercise",
                sector="Technology",
                difficulty=2,
                stars="★★☆☆☆",
                tone="mixed",
                summary="A fictional company faces mixed market and company events.",
                correct_action="Hold",
                market_condition="recovery",
                scenario_seed=20260808,
            )
            simulation = SimulationInteractionService(self.store_path)
            completion = simulation.complete_choice(
                user_id=self.user_id,
                username=self.username,
                choice="Hold",
                scenario=scenario,
                money=User_Data.get_user_money(
                    self.user_id,
                    self.username,
                    self.store_path,
                ),
                requested_amount=500,
                lesson_goal=len(LESSONS),
            )
            progress = User_Data.get_learning_progress(
                self.user_id,
                self.username,
                self.store_path,
            )
            state = portfolio.state(self.user_id, self.username)

        self.assertEqual(preferences["language"], "thai")
        self.assertEqual(selected_goal, "first_portfolio")
        self.assertTrue(first_completion)
        self.assertTrue(quiz["correct"])
        self.assertEqual(assessment["state"], "demonstrated")
        self.assertIn(1, progress["completed_lessons"])
        self.assertEqual(progress["learning_goal"], "first_portfolio")
        self.assertEqual(purchase["symbol"], "SIMVALUE")
        self.assertGreater(position_snapshot["market_value"], 0)
        self.assertEqual(sale["symbol"], "SIMVALUE")
        self.assertEqual(state["holdings"], {})
        self.assertEqual(completion["meta"]["simulation_seed"], 20260808)

    def test_language_catalog_and_goal_removal_survive_a_restart_boundary(self):
        with User_Data.guild_data_scope(self.guild_id):
            User_Data.set_learning_goal(
                self.user_id,
                self.username,
                self.store_path,
                "risk_management",
            )
            removed = User_Data.set_learning_goal(
                self.user_id,
                self.username,
                self.store_path,
                None,
            )
            reopened_store = User_Data.load_or_create_store()
            progress = User_Data.get_learning_progress(
                self.user_id,
                self.username,
                reopened_store,
            )

        self.assertEqual(removed, "")
        self.assertEqual(progress["learning_goal"], "")
        self.assertEqual(catalog_gaps(), [])
        self.assertTrue(TRANSLATOR.has("health_title", "english"))
        self.assertTrue(TRANSLATOR.has("health_title", "thai"))


if __name__ == "__main__":
    unittest.main()
