"""Owner-run regression definitions for Priority 12 stability contracts."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from bot.Commands import enforce_onboarding_gate
from bot.Config import load_startup_config
from bot.Invest_Logic import Scenario, generate_scenario, simulate_outcome
from bot.Learning_Content import (
    TUTORIAL_CHECKPOINTS,
    TUTORIAL_PAGES,
    TUTORIAL_PAGES_EN,
)
from bot.Log_Storage import rotate_file_if_needed
from bot.Paper_Portfolio import PortfolioError, sell_asset


class OnboardingGateTests(unittest.IsolatedAsyncioTestCase):
    async def _check(self, command: str) -> tuple[bool, list[dict]]:
        messages: list[dict] = []

        async def send_private(_interaction, **kwargs):
            messages.append(kwargs)

        interaction = SimpleNamespace(
            type=SimpleNamespace(name="application_command"),
            data={"name": command},
            guild=object(),
            user=object(),
        )
        allowed = await enforce_onboarding_gate(
            interaction,
            has_access=lambda _user: False,
            send_private=send_private,
            student_role_name="Invest Student",
            language="english",
        )
        return allowed, messages

    async def test_public_commands_open_before_enrollment(self):
        for command in ("start", "help", "about", "settings"):
            with self.subTest(command=command):
                allowed, messages = await self._check(command)
                self.assertTrue(allowed)
                self.assertEqual(messages, [])

    async def test_learning_and_trading_commands_are_no_longer_role_gated(self):
        for command in ("learn", "portfolio", "simulate"):
            with self.subTest(command=command):
                allowed, messages = await self._check(command)
                self.assertTrue(allowed)
                self.assertEqual(messages, [])


class DegradedModeTests(unittest.TestCase):
    def test_missing_ai_key_is_a_warning_not_a_startup_error(self):
        with tempfile.TemporaryDirectory() as temporary:
            _config, validation = load_startup_config(
                temporary,
                {
                    "Bot_Token": "discord-token-present",
                    "Typhoon_Key": "",
                    "Typhoon_Model": "test-model",
                    "NEWS_REFRESH_HHMM": "08:00",
                },
            )
        self.assertTrue(validation.ok)
        self.assertTrue(any("Typhoon_Key" in item for item in validation.warnings))

    def test_unseeded_simulation_has_a_local_ai_failure_fallback(self):
        scenario = generate_scenario(
            None,
            "Example Company",
            "Technology",
            10_000,
            model_id="unavailable",
            business="Fictional software",
            language="english",
        )
        self.assertEqual(scenario.generation_status, "service_unavailable")
        self.assertTrue(scenario.summary)


class BeginnerTutorialTests(unittest.TestCase):
    def test_both_languages_have_nine_tutorial_stages(self):
        self.assertEqual(len(TUTORIAL_PAGES_EN), 9)
        self.assertEqual(len(TUTORIAL_PAGES), 9)

    def test_checkpoint_has_three_retryable_questions_per_language(self):
        for language in ("english", "thai"):
            questions = TUTORIAL_CHECKPOINTS[language]
            self.assertEqual(len(questions), 3)
            for question in questions:
                self.assertEqual(len(question["options"]), 3)
                self.assertIn(question["correct"], (0, 1, 2))
                self.assertTrue(question["explanation"])

    def test_generated_beginner_scenarios_never_require_short_selling(self):
        for seed in range(20):
            scenario = generate_scenario(
                None,
                "Example Company",
                "Technology",
                10_000,
                model_id="unavailable",
                language="english",
                scenario_seed=seed,
            )
            self.assertTrue(scenario.defensible_actions)
            self.assertGreaterEqual(len(scenario.defensible_actions), 2)
            self.assertEqual(scenario.correct_action, "")

    def test_short_selling_is_rejected_by_the_beginner_engine(self):
        scenario = Scenario(
            name="Example Company",
            sector="Technology",
            difficulty=1,
            stars="★☆☆☆☆",
            tone="mixed",
            summary="A fictional scenario.",
            correct_action="Hold",
            scenario_seed=13,
        )
        with self.assertRaises(ValueError):
            simulate_outcome(
                "Sell",
                scenario,
                10_000,
                requested_amount=1_000,
            )

    def test_portfolio_sale_requires_an_owned_position(self):
        with self.assertRaises(PortfolioError):
            sell_asset({}, 10_000, "SIMVALUE", 100)


class LogStorageTests(unittest.TestCase):
    def test_rotation_bounds_active_log_and_backup_count(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / "events.jsonl"
            path.write_text("x" * 20, encoding="utf-8")
            rotated = rotate_file_if_needed(
                path,
                incoming_bytes=5,
                max_bytes=20,
                backup_count=2,
            )
            self.assertTrue(rotated)
            self.assertFalse(path.exists())
            self.assertTrue(path.with_name("events.jsonl.1").exists())
            self.assertFalse(path.with_name("events.jsonl.3").exists())


if __name__ == "__main__":
    unittest.main()
