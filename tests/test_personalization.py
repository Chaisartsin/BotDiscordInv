"""Owner-run contracts for experience and reading personalization."""

from __future__ import annotations

import unittest

from bot.Personalization import (
    assessment_prompt_prefix,
    compact_text,
    experience_label,
    formula_explanation,
    personalization_note,
    personalization_policy,
    reading_label,
)


class PersonalizationPolicyTests(unittest.TestCase):
    def test_modes_change_depth_without_locking_or_recommending(self):
        beginner = personalization_policy("beginner", "simple")
        familiar = personalization_policy("familiar", "standard")
        experienced = personalization_policy("experienced", "standard")

        self.assertLess(beginner.metric_limit, familiar.metric_limit)
        self.assertLess(familiar.metric_limit, experienced.metric_limit)
        self.assertLess(beginner.rag_token_limit, experienced.rag_token_limit)
        self.assertTrue(beginner.requires_complex_confirmation)
        self.assertFalse(familiar.requires_complex_confirmation)
        for policy in (beginner, familiar, experienced):
            self.assertFalse(policy.locks_features)
            self.assertFalse(policy.makes_recommendations)
            self.assertFalse(policy.short_selling_enabled)

    def test_reading_style_is_independent_from_scenario_difficulty(self):
        simple = personalization_policy("experienced", "simple")
        standard = personalization_policy("experienced", "standard")
        self.assertEqual(simple.scenario_difficulty(2), standard.scenario_difficulty(2))
        self.assertTrue(simple.define_terms)
        self.assertFalse(standard.define_terms)

    def test_scenario_difficulty_and_assessment_depth_progress(self):
        beginner = personalization_policy("beginner", "standard")
        familiar = personalization_policy("familiar", "standard")
        experienced = personalization_policy("experienced", "standard")
        self.assertEqual(beginner.scenario_difficulty(5), 2)
        self.assertEqual(familiar.scenario_difficulty(2), 3)
        self.assertEqual(experienced.scenario_difficulty(2), 4)
        self.assertEqual(beginner.lesson_question_count, 3)
        self.assertEqual(experienced.lesson_question_count, 4)

    def test_copy_is_bilingual_and_mode_specific(self):
        beginner = personalization_policy("beginner", "simple")
        experienced = personalization_policy("experienced", "standard")
        for language in ("english", "thai"):
            self.assertTrue(experience_label("familiar", language))
            self.assertTrue(reading_label("simple", language))
            self.assertNotEqual(
                personalization_note(beginner, language),
                personalization_note(experienced, language),
            )
            self.assertTrue(formula_explanation("win_rate", beginner, language))
            self.assertTrue(assessment_prompt_prefix(experienced, language))

    def test_beginner_copy_is_compacted(self):
        text = "First paragraph with the core point.\nSecond paragraph with an example.\nThird paragraph with advanced detail."
        compact = compact_text(text, personalization_policy("beginner", "simple"))
        self.assertIn("First paragraph", compact)
        self.assertNotIn("Third paragraph", compact)


if __name__ == "__main__":
    unittest.main()
