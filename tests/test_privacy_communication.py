"""Priority 21 privacy communication coverage."""

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from bot.Privacy_Communication import (
    deletion_consequences_text,
    export_preview_summary,
    privacy_summary_embed_fields,
    public_ranking_confirm_text,
    public_response_confirm_text,
    rag_external_ai_disclosure,
    retention_plain_language,
)
from bot import Main, User_Data
from bot.Accessibility import default_preferences


class PrivacyCommunicationTests(unittest.TestCase):
    def test_summary_lists_cover_both_languages(self):
        for language in ("english", "thai"):
            fields = privacy_summary_embed_fields(language)
            self.assertGreaterEqual(len(fields), 4)
            self.assertTrue(rag_external_ai_disclosure(language))
            self.assertTrue(public_response_confirm_text(language))
            self.assertTrue(public_ranking_confirm_text(language))
            self.assertTrue(deletion_consequences_text(language))
            self.assertTrue(retention_plain_language(language))

    def test_export_preview_omits_raw_state_dump(self):
        preview = export_preview_summary(
            {
                "account": {
                    "state": {
                        "completed_lessons": [1, 2],
                        "portfolio_holdings": {"SIMVALUE": {"quantity": 1}},
                        "secret_field": "should-not-appear",
                    }
                },
                "beta_feedback": [{}],
                "rag_answer_feedback": [{}, {}],
                "interaction_errors": [],
            },
            "english",
        )
        self.assertIn("Completed lessons: 2", preview)
        self.assertIn("Simulated holdings: 1", preview)
        self.assertNotIn("secret_field", preview)
        self.assertNotIn("should-not-appear", preview)

    def test_ranking_defaults_hidden_and_intents_are_least_privilege(self):
        temporary = tempfile.TemporaryDirectory()
        try:
            original = User_Data.CSV_PATH
            User_Data.CSV_PATH = Path(temporary.name) / "users.csv"
            store = User_Data.load_or_create_store()
            token = User_Data.set_active_guild_id(0)
            prefs = User_Data.get_user_preferences(91001, "privacy-user", store)
            self.assertEqual(prefs["ranking_visibility"], "hidden")
            self.assertEqual(prefs["privacy_mode"], "private")
            User_Data.reset_active_guild_id(token)
            User_Data.CSV_PATH = original
        finally:
            temporary.cleanup()
        self.assertTrue(Main.intents.guilds)
        self.assertFalse(Main.intents.members)
        self.assertTrue(Main.intents.guilds)
        self.assertFalse(Main.intents.message_content)
        self.assertFalse(Main.intents.presences)

    def test_privacy_views_construct(self):
        preferences = {**default_preferences(), "experience_level": "beginner"}
        view = Main.PublicParticipationConfirmView(
            1,
            "tester",
            kind="privacy_public",
        )
        onboarding = Main.PrivacyOnboardingContinueView(1, "tester", "english")
        export_view = Main.ExportPreviewConfirmView(1, "tester", "english", 99)
        self.assertTrue(view.children)
        self.assertTrue(onboarding.children)
        self.assertTrue(export_view.children)
        # settings still constructs with new defaults
        Main.AccessibilitySettingsView(1, "tester", preferences)


if __name__ == "__main__":
    unittest.main()
