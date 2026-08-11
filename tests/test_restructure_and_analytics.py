"""Priority 22/23 command path and analytics coverage."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bot.AI_Resilience import CircuitBreaker, RetryPolicy, call_with_retry
from bot.Diagnostic_Traces import redact_mapping, redact_text
from bot.Learning_Analytics import (
    analytics_event_counts,
    build_learning_analytics,
    record_analytics_event,
)
from bot.commands.settings import build_settings_payload
from bot import Main, User_Data
from bot.Main import LESSONS


class RestructuringFoundationTests(unittest.TestCase):
    def test_settings_command_helper_builds_embed_and_view(self):
        temporary = tempfile.TemporaryDirectory()
        original_csv = User_Data.CSV_PATH
        original_store = Main.store_path
        try:
            User_Data.CSV_PATH = Path(temporary.name) / "users.csv"
            store = User_Data.load_or_create_store()
            Main.store_path = store
            token = User_Data.set_active_guild_id(0)
            User_Data.complete_onboarding(501, "settings-user", store)
            payload = build_settings_payload(
                user_id=501,
                username="settings-user",
                personalized_preferences=Main.personalized_preferences,
                settings_embed=Main.accessibility_settings_embed,
                settings_view=Main.AccessibilitySettingsView,
            )
            self.assertIn("embed", payload)
            self.assertIn("view", payload)
            self.assertTrue(payload["ephemeral"])
            User_Data.reset_active_guild_id(token)
        finally:
            Main.store_path = original_store
            User_Data.CSV_PATH = original_csv
            temporary.cleanup()

    def test_circuit_breaker_opens_after_threshold(self):
        breaker = CircuitBreaker(failure_threshold=2, recovery_seconds=30)

        def boom():
            raise TimeoutError("slow")

        with self.assertRaises(TimeoutError):
            call_with_retry(
                boom,
                breaker=breaker,
                retry=RetryPolicy(attempts=1),
                retry_on=(TimeoutError,),
            )
        with self.assertRaises(TimeoutError):
            call_with_retry(
                boom,
                breaker=breaker,
                retry=RetryPolicy(attempts=1),
                retry_on=(TimeoutError,),
            )
        with self.assertRaises(RuntimeError):
            call_with_retry(
                boom,
                breaker=breaker,
                retry=RetryPolicy(attempts=1),
                retry_on=(TimeoutError,),
            )

    def test_diagnostic_redaction(self):
        self.assertIn("[REDACTED]", redact_text("Authorization: Bearer abc.def"))
        payload = redact_mapping({"api_key": "secret", "ok": "value"})
        self.assertEqual(payload["api_key"], "[REDACTED]")
        self.assertEqual(payload["ok"], "value")


class LearningAnalyticsTests(unittest.TestCase):
    def test_aggregates_exclude_identity_and_wealth(self):
        rows = [
            {
                "onboarding_complete": 1,
                "language": "english",
                "reading_mode": "simple",
                "visual_mode": "text_only",
                "display_density": "compact",
                "motion_mode": "reduced",
                "completed_lessons": "1,2",
                "lesson_mistakes": {"1": 3},
                "practice_rounds": 2,
                "trade_journal": [
                    {"risk_plan": "Keep position under 10%"},
                ],
                "lesson_assessments": {
                    "1": {
                        "meaningful_reflections": 1,
                        "delayed_review_passed": True,
                        "attempts": 3,
                        "confidence": {"high": 2, "low": 1},
                        "confidence_correct": {"high": 2, "low": 0},
                    }
                },
            },
            {
                "onboarding_complete": 0,
                "language": "thai",
                "reading_mode": "standard",
                "visual_mode": "visual",
                "display_density": "standard",
                "motion_mode": "motion",
                "completed_lessons": "",
                "lesson_mistakes": {},
                "practice_rounds": 0,
                "trade_journal": [],
                "lesson_assessments": {},
            },
        ]
        record_analytics_event("help:simulate")
        record_analytics_event("expired_controls")
        report = build_learning_analytics(
            rows,
            lesson_count=len(LESSONS) if LESSONS else 45,
            event_counts=analytics_event_counts(),
        )
        payload = report.as_dict()
        serialized = str(payload)
        self.assertNotIn("Keep position under 10%", serialized)
        self.assertIn("tutorial_completion_rate", payload)
        self.assertGreaterEqual(payload["expired_control_events"], 1)
        self.assertIn("help:simulate", payload["help_requests_by_screen"])


if __name__ == "__main__":
    unittest.main()
