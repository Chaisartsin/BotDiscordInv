"""Construct every concrete Discord UI surface with safe local fixtures."""

from __future__ import annotations

import asyncio
import inspect
import tempfile
import unittest
from pathlib import Path

import discord

from bot import Main, User_Data
from bot.Accessibility import default_preferences
from bot.Accessibility_Audit import audit_view


class _CaptureResponse:
    def __init__(self):
        self.kwargs = None

    async def edit_message(self, **kwargs):
        self.kwargs = kwargs


class _CaptureInteraction:
    def __init__(self):
        self.response = _CaptureResponse()


class AllUIConstructorTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.original_csv_path = User_Data.CSV_PATH
        self.original_store_path = Main.store_path
        self.original_portfolio_service = Main.PORTFOLIO_INTERACTIONS
        self.original_simulation_service = Main.SIMULATION_INTERACTIONS
        self.guild_token = User_Data.set_active_guild_id(0)

        User_Data.CSV_PATH = Path(self.temporary.name) / "users.csv"
        self.store_path = User_Data.load_or_create_store()
        Main.store_path = self.store_path
        Main.PORTFOLIO_INTERACTIONS = type(self.original_portfolio_service)(
            self.store_path
        )
        Main.SIMULATION_INTERACTIONS = type(self.original_simulation_service)(
            self.store_path
        )
        self.user_id = 77101
        self.username = "ui-constructor"
        User_Data.complete_onboarding(
            self.user_id,
            self.username,
            self.store_path,
        )

    def tearDown(self):
        Main.SIMULATION_INTERACTIONS = self.original_simulation_service
        Main.PORTFOLIO_INTERACTIONS = self.original_portfolio_service
        Main.store_path = self.original_store_path
        User_Data.CSV_PATH = self.original_csv_path
        User_Data.reset_active_guild_id(self.guild_token)
        self.temporary.cleanup()

    def _progress(self, language: str) -> dict:
        User_Data.set_user_preference(
            self.user_id,
            self.username,
            self.store_path,
            "language",
            language,
        )
        return User_Data.get_learning_progress(
            self.user_id,
            self.username,
            self.store_path,
        )

    def _objects(self, language: str) -> list[object]:
        progress = self._progress(language)
        preferences = {
            **default_preferences(),
            "language": language,
            "experience_level": "beginner",
        }
        selected_group = next(iter(Main.CURRICULUM_GROUPS))
        questions = Main.localized_assessment_questions(
            Main.LESSONS[0]["question_bank"],
            language,
            3,
            "beginner",
        )
        session = Main.AssessmentSession(
            user_id=self.user_id,
            username=self.username,
            language=language,
            questions=questions,
            title="Constructor exercise",
            lesson_number=1,
            selected_group=selected_group,
        )
        closed_journal = [{
            "id": 1,
            "entry_type": "sale",
            "symbol": "SIMVALUE",
            "original_quantity": 1,
            "original_cost_basis": 100,
            "remaining_quantity": 0,
            "remaining_cost_basis": 0,
            "realized_pnl": 5,
        }]
        scenario = Main.Scenario(
            name="Constructor Company",
            sector="Technology",
            difficulty=2,
            stars="★★☆☆☆",
            tone="mixed",
            summary="Mixed fictional evidence.",
            correct_action="Hold",
            scenario_seed=77101,
        )
        invest_view = Main.InvestView(
            None,
            "offline",
            self.user_id,
            self.username,
            10_000,
            scenario,
            self.store_path,
            1_000,
            "flat",
            None,
            str(Path(self.temporary.name) / "graph.png"),
            str(Path(self.temporary.name) / "graph.csv"),
            text_only=True,
            language=language,
        )
        tutorial = Main.TutorialView(
            self.user_id,
            self.username,
            "beginner",
            language,
            "simple",
        )

        return [
            Main.ComplexCommandInfoButton("help", self.user_id),
            Main.CommandCategorySelect(False, language),
            Main.BetaFeedbackModal(self.user_id, self.username, language),
            Main.FirstSimulationSurveyModal(self.user_id, self.username, language),
            Main.FirstSimulationSurveyView(self.user_id, self.username, language),
            Main.SimulationResultSupportView(
                self.user_id,
                self.username,
                language,
                "Result explanation for accessibility constructors.",
                include_first_survey=False,
            ),
            Main.PublicParticipationConfirmView(
                self.user_id,
                self.username,
                kind="privacy_public",
            ),
            Main.PrivacyOnboardingContinueView(
                self.user_id,
                self.username,
                language,
            ),
            Main.ExportPreviewConfirmView(
                self.user_id,
                self.username,
                language,
                99,
            ),
            Main.CommandCenterView(self.user_id, self.username, False, language),
            Main.AccessibilityPreferenceSelect(
                self.user_id,
                self.username,
                "language",
                preferences,
            ),
            Main.DeletePersonalDataConfirmView(
                self.user_id,
                self.username,
                language,
            ),
            Main.AccessibilitySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
            Main.AccessibilityDisplaySettingsView(
                self.user_id,
                self.username,
                preferences,
            ),
            Main.ExperienceSettingsView(self.user_id, self.username, language),
            Main.GlossarySearchModal(language),
            Main.AskInvestModal(language),
            Main.PortfolioTradeConfirmView(
                self.user_id,
                self.username,
                language,
                "buy",
                "SIMVALUE",
                100,
                "Practice",
                "Keep the position small",
            ),
            Main.BuyTradeModal(language),
            Main.SellTradeModal(language),
            Main.TradeReflectionModal(self.user_id, self.username, 1, language),
            Main.InvestAmountModal(language),
            Main.ResearchHubView(self.user_id, language),
            Main.RAGAnswerFeedbackView(
                self.user_id,
                "answer-1",
                "foundations",
                language,
            ),
            Main.RAGIncorrectReviewModal(
                Main.RAGAnswerFeedbackView(
                    self.user_id,
                    "answer-2",
                    "foundations",
                    language,
                )
            ),
            Main.RAGUnansweredSubmitModal(
                self.user_id,
                language,
                "foundations",
                "What is an ETF?",
                "no_retrieval",
            ),
            Main.RAGAnswerFeedbackView(
                self.user_id,
                "answer-3",
                "other",
                language,
                question="What is an ETF?",
                answered=False,
                failure_reason="no_retrieval",
            ),
            Main.ProfileHubView(self.user_id, self.username, language),
            Main.LeaderboardCategorySelect(
                self.user_id,
                self.username,
                "learning",
                language,
            ),
            Main.LeaderboardView(
                self.user_id,
                self.username,
                "learning",
                language,
            ),
            Main.RoleMemberSelect("student", "add", 0, language),
            Main.RoleManagementView(self.user_id, language),
            Main.StudentMemberSelect(language),
            Main.StudentSelectionView(self.user_id, language),
            Main.MoneyAdjustmentModal(
                self.user_id,
                self.username,
                1,
                language,
            ),
            Main.SetLearningStateModal(self.user_id, self.username, language),
            Main.StudentResetConfirmView(
                self.user_id,
                self.user_id,
                self.username,
                "portfolio",
                language,
            ),
            Main.StudentDataControlView(
                self.user_id,
                self.user_id,
                self.username,
                language,
            ),
            Main.RebuildKnowledgeConfirmView(self.user_id, language),
            Main.RAGQualityReportView(self.user_id, language),
            Main.AdminHealthView(self.user_id, language),
            Main.AdminDashboardView(self.user_id, language),
            Main.PortfolioTimeSkipView(self.user_id, self.username),
            Main.PortfolioHubView(self.user_id, self.username),
            Main.PortfolioMarketView(self.user_id, self.username),
            Main.PortfolioTradeActionSelect(False, language),
            Main.PortfolioTradeView(self.user_id, self.username),
            Main.PortfolioReflectionSelect(
                self.user_id,
                self.username,
                closed_journal,
                language,
            ),
            Main.PortfolioJournalView(
                self.user_id,
                self.username,
                closed_journal,
                language,
            ),
            Main.PortfolioReviewView(self.user_id, self.username),
            Main.PortfolioPostTradeView(
                self.user_id,
                self.username,
                [1],
                language,
            ),
            Main.ExperienceLevelView(self.user_id, self.username, language),
            Main.TutorialPracticeButton(
                "stay_in_cash",
                "Stay in cash",
                discord.ButtonStyle.secondary,
            ),
            Main.TutorialCheckpointButton(0),
            tutorial,
            Main.AssessmentConfidenceView(session),
            Main.AssessmentQuestionView(session),
            Main.AssessmentFeedbackView(session),
            Main.AssessmentReflectionModal(session),
            Main.LessonQuizView(self.user_id, self.username, 1),
            Main.CapstoneStartView(self.user_id, self.username, progress),
            Main.CurriculumGroupSelect(
                self.user_id,
                self.username,
                progress,
                selected_group,
            ),
            Main.LessonSelect(
                self.user_id,
                self.username,
                progress,
                selected_group,
            ),
            Main.LearningGoalSelect(
                self.user_id,
                self.username,
                progress,
                selected_group,
            ),
            Main.LearningHomeView(
                self.user_id,
                self.username,
                progress,
                selected_group,
            ),
            invest_view,
            Main.SimulationReasonModal(invest_view),
            Main.SimulationChoiceConfirmView(invest_view),
            Main.PaidAnalysisConfirmView(invest_view),
            Main.NewsAnalysisView(invest_view),
        ]

    def test_every_concrete_ui_constructor_and_payload(self):
        expected = {
            name
            for name, value in vars(Main).items()
            if inspect.isclass(value)
            and (
                value.__module__ == Main.__name__
                or value.__module__.startswith("bot.views.")
                or value.__module__.startswith("bot.embeds.")
                or value.__module__.startswith("bot.learning.")
                or value.__module__.startswith("bot.portfolio.")
                or value.__module__.startswith("bot.simulation.")
                or value.__module__.startswith("bot.administration.")
                or value.__module__.startswith("bot.research.")
            )
            and (
                issubclass(value, discord.ui.View)
                or issubclass(value, discord.ui.Modal)
                or issubclass(value, discord.ui.Item)
            )
        }
        for language in ("english", "thai"):
            objects = self._objects(language)
            constructed = {item.__class__.__name__ for item in objects}
            self.assertEqual(expected - constructed, set())
            for item in objects:
                with self.subTest(language=language, component=item.__class__.__name__):
                    if isinstance(item, discord.ui.View):
                        errors = [
                            finding
                            for finding in audit_view(item, mobile_targets=False)
                            if finding.startswith("ERROR")
                        ]
                        self.assertEqual(errors, [])
                        rows = item.to_components()
                        self.assertLessEqual(len(rows), 5)
                        custom_ids = [
                            child.custom_id
                            for child in item.children
                            if getattr(child, "custom_id", None)
                        ]
                        self.assertEqual(len(custom_ids), len(set(custom_ids)))
                    elif isinstance(item, discord.ui.Modal):
                        self.assertLessEqual(len(str(item.title)), 45)
                        self.assertLessEqual(len(item.children), 5)
                        for child in item.children:
                            payload = child.to_component_dict()
                            label = str(payload.get("label", ""))
                            placeholder = str(payload.get("placeholder", "") or "")
                            self.assertTrue(label.strip())
                            self.assertLessEqual(len(label), 45)
                            self.assertLessEqual(
                                len(placeholder),
                                100,
                            )
                    else:
                        payload = item.to_component_dict()
                        self.assertIsInstance(payload, dict)

    def test_every_tutorial_page_builds_its_contextual_controls(self):
        for language in ("english", "thai"):
            tutorial = Main.TutorialView(
                self.user_id,
                self.username,
                "beginner",
                language,
                "simple",
            )
            for page in range(9):
                tutorial.page_index = page
                tutorial._sync_buttons()
                with self.subTest(language=language, page=page):
                    errors = [
                        finding
                        for finding in audit_view(tutorial, mobile_targets=False)
                        if finding.startswith("ERROR")
                    ]
                    self.assertEqual(errors, [])
                    self.assertLessEqual(len(tutorial.to_components()), 5)

    def test_portfolio_review_navigation_constructs_the_review_view(self):
        self._progress("english")
        hub = Main.PortfolioHubView(self.user_id, self.username)
        review_button = next(
            item
            for item in hub.children
            if item.custom_id == "portfolio-hub-review"
        )
        interaction = _CaptureInteraction()
        asyncio.run(review_button.callback(interaction))
        self.assertIsInstance(
            interaction.response.kwargs["view"],
            Main.PortfolioReviewView,
        )


if __name__ == "__main__":
    unittest.main()
