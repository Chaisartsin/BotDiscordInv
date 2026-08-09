"""Owner-run contracts for complete independent English and Thai content."""

from __future__ import annotations

import unittest

from bot.Localization import Translator, catalog_report
from bot.Localization_Audit import developer_localization_report
from bot.Progression import achievement_catalog, mission_snapshot


class LocalizationCompletenessTests(unittest.TestCase):
    def test_central_catalog_has_language_placeholder_and_length_parity(self):
        report = catalog_report()
        self.assertEqual(report["missing"], [])
        self.assertEqual(report["placeholder_mismatches"], [])
        self.assertEqual(report["length_violations"], [])

    def test_all_structured_learning_content_is_bilingual_and_within_limits(self):
        report = developer_localization_report()
        self.assertTrue(report["ok"], report["findings"])
        self.assertEqual(report["lesson_count"], 45)
        self.assertEqual(report["asset_count"], 21)
        self.assertGreater(report["market_event_count"], 0)

    def test_development_missing_translation_is_visible_and_never_cross_falls_back(self):
        translator = Translator(
            {"example": {"english": "English only"}},
            development=True,
        )
        thai = translator.text("example", "thai")
        self.assertIn("MISSING", thai)
        self.assertNotIn("English only", thai)
        self.assertIn("example:thai", translator.missing_requests)

    def test_production_missing_translation_raises_instead_of_leaking_language(self):
        translator = Translator(
            {"example": {"english": "English only"}},
            development=False,
        )
        with self.assertRaises(KeyError):
            translator.text("example", "thai")

    def test_missions_and_achievements_are_independent_in_each_language(self):
        row = {
            "mission_date": "2026-08-09",
            "mission_lesson": 0,
            "mission_practice": 0,
            "mission_question": 0,
            "mission_bonus_claimed": 0,
            "mission_days_completed": 0,
            "lesson_progress": 1,
        }
        english_missions = mission_snapshot(row, "english")
        thai_missions = mission_snapshot(row, "thai")
        self.assertNotEqual(
            english_missions["missions"][0]["title"],
            thai_missions["missions"][0]["title"],
        )
        english_badges = achievement_catalog(row, language="english")
        thai_badges = achievement_catalog(row, language="thai")
        self.assertNotEqual(english_badges[0]["title"], thai_badges[0]["title"])


if __name__ == "__main__":
    unittest.main()
