"""Priority 28 — Autonomous Learning Home: resume, support, and self-directed journey."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bot import User_Data
from bot.Curriculum import LESSONS
from bot.Invest_Logic import Scenario
from bot.learning.recovery import private_progress_explanation
from bot.Localization import tr
from bot.Portfolio_Interactions import PortfolioInteractionService
from bot.Simulation_Interactions import SimulationInteractionService


class TutorialResumeTests(unittest.TestCase):
    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary_directory.name) / "users.csv"
        self.store = User_Data.load_or_create_store()
        self.user_id = 28001
        self.username = "resume-learner"

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        self.temporary_directory.cleanup()

    def test_tutorial_progress_persists_across_reloads(self):
        with User_Data.guild_data_scope(2800):
            User_Data.set_experience_level(
                self.user_id,
                self.username,
                self.store,
                "beginner",
            )
            saved = User_Data.save_tutorial_progress(
                self.user_id,
                self.username,
                self.store,
                page_index=5,
                practice_complete=True,
                checkpoint_index=1,
                started=True,
            )
            progress = User_Data.get_learning_progress(
                self.user_id,
                self.username,
                self.store,
            )
        self.assertTrue(saved["tutorial_started"])
        self.assertEqual(progress["tutorial_page_index"], 5)
        self.assertTrue(progress["tutorial_practice_complete"])
        self.assertEqual(progress["tutorial_checkpoint_index"], 1)
        self.assertFalse(progress["onboarding_complete"])

    def test_complete_onboarding_clears_resume_markers(self):
        with User_Data.guild_data_scope(2800):
            User_Data.save_tutorial_progress(
                self.user_id,
                self.username,
                self.store,
                page_index=7,
                practice_complete=True,
                checkpoint_index=3,
            )
            User_Data.complete_onboarding(
                self.user_id,
                self.username,
                self.store,
            )
            progress = User_Data.get_learning_progress(
                self.user_id,
                self.username,
                self.store,
            )
        self.assertTrue(progress["onboarding_complete"])
        self.assertFalse(progress["tutorial_started"])
        self.assertEqual(progress["tutorial_page_index"], 0)


class LearningHomeCopyTests(unittest.TestCase):
    def test_private_progress_and_expired_recovery_copy_are_bilingual(self):
        for language in ("english", "thai"):
            with self.subTest(language=language):
                explanation = private_progress_explanation(language)
                expired = tr("controls_expired", language, command="learn")
                self.assertGreater(len(explanation), 40)
                self.assertIn("/learn", expired)


class AutonomousLearnerJourneyTests(unittest.TestCase):
    """Completion standard: onboarding + lesson + research + simulation + portfolio."""

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        User_Data.CSV_PATH = Path(self.temporary_directory.name) / "users.csv"
        self.store = User_Data.load_or_create_store()
        self.user_id = 28028
        self.username = "autonomous-learner"
        self.guild_id = 28028

    def tearDown(self):
        User_Data.CSV_PATH = self.original_csv_path
        self.temporary_directory.cleanup()

    def test_self_directed_path_without_admin_or_teacher(self):
        with User_Data.guild_data_scope(self.guild_id):
            User_Data.set_user_preference(
                self.user_id,
                self.username,
                self.store,
                "language",
                "english",
            )
            User_Data.set_experience_level(
                self.user_id,
                self.username,
                self.store,
                "beginner",
            )
            User_Data.save_tutorial_progress(
                self.user_id,
                self.username,
                self.store,
                page_index=3,
                practice_complete=False,
                checkpoint_index=0,
            )
            mid = User_Data.get_learning_progress(
                self.user_id,
                self.username,
                self.store,
            )
            self.assertTrue(mid["tutorial_started"])
            self.assertEqual(mid["tutorial_page_index"], 3)

            User_Data.complete_onboarding(
                self.user_id,
                self.username,
                self.store,
            )
            User_Data.set_learning_goal(
                self.user_id,
                self.username,
                self.store,
                "first_portfolio",
            )
            User_Data.record_lesson_open(
                self.user_id,
                self.username,
                self.store,
                1,
            )
            answers = []
            for index in range(3):
                User_Data.record_quiz_attempt(
                    self.user_id,
                    self.username,
                    self.store,
                    lesson_number=1,
                    correct=True,
                )
                answers.append(
                    {
                        "question_id": f"auto-{index}",
                        "correct": True,
                        "applied": True,
                        "confidence": "medium",
                    }
                )
            assessment = User_Data.record_lesson_assessment(
                self.user_id,
                self.username,
                self.store,
                1,
                answers,
                "I compared evidence, fees, and what I still do not know.",
            )
            User_Data.record_learning_activity(
                self.user_id,
                self.username,
                self.store,
                "question",
            )

            portfolio = PortfolioInteractionService(self.store)
            purchase = portfolio.buy(
                self.user_id,
                self.username,
                "SIMTECH",
                500,
                "Practice a small autonomous purchase",
                "Keep risk limited while learning",
            )

            scenario = Scenario(
                name="Autonomous practice",
                sector="Technology",
                difficulty=2,
                stars="★★☆☆☆",
                tone="mixed",
                summary="A fictional company for self-directed practice.",
                correct_action="Hold",
                market_condition="recovery",
                scenario_seed=20260812,
            )
            simulation = SimulationInteractionService(self.store)
            completion = simulation.complete_choice(
                user_id=self.user_id,
                username=self.username,
                choice="Hold",
                scenario=scenario,
                money=User_Data.get_user_money(
                    self.user_id,
                    self.username,
                    self.store,
                ),
                requested_amount=400,
                lesson_goal=len(LESSONS),
            )
            progress = User_Data.get_learning_progress(
                self.user_id,
                self.username,
                self.store,
            )
            prefs = User_Data.get_user_preferences(
                self.user_id,
                self.username,
                self.store,
            )

        self.assertTrue(progress["onboarding_complete"])
        self.assertIn(1, progress["completed_lessons"])
        self.assertEqual(assessment["state"], "demonstrated")
        self.assertGreaterEqual(progress["rag_questions"], 1)
        self.assertEqual(purchase["symbol"], "SIMTECH")
        self.assertEqual(completion["meta"]["simulation_seed"], 20260812)
        self.assertEqual(prefs["ranking_visibility"], "hidden")
        self.assertIn("private", private_progress_explanation("english").lower())


if __name__ == "__main__":
    unittest.main()
