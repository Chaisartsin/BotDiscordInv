"""Owner-run regression definitions for Priority 12 stability contracts."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from bot.Commands import enforce_onboarding_gate
from bot.Config import load_startup_config
from bot.Invest_Logic import generate_scenario
from bot.Log_Storage import rotate_file_if_needed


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

    async def test_learning_and_trading_commands_remain_enrollment_gated(self):
        for command in ("learn", "portfolio", "simulate"):
            with self.subTest(command=command):
                allowed, messages = await self._check(command)
                self.assertFalse(allowed)
                self.assertEqual(len(messages), 1)
                self.assertIn("/start", messages[0]["content"])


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
