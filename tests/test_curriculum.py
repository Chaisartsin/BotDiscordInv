"""Owner-run contract checks for the expanded, self-directed curriculum."""

from __future__ import annotations

import unittest

from bot.Curriculum import (
    CURRICULUM_GROUPS,
    LEGACY_COMPLETION_SUCCESSORS,
    LESSONS,
    lesson_numbers_for_group,
)
from bot.Learning_Content import LEARNING_GOALS
from bot.Progression import achievement_catalog


EXPECTED_GROUP_SIZES = {
    "foundation": 7,
    "building_blocks": 8,
    "portfolio_skills": 7,
    "company_evaluation": 9,
    "risk_behavior": 10,
    "advanced_readiness": 4,
}


class CurriculumContractTests(unittest.TestCase):
    def test_all_45_topics_are_grouped_without_discord_menu_overflow(self):
        self.assertEqual(len(LESSONS), 45)
        self.assertEqual(set(CURRICULUM_GROUPS), set(EXPECTED_GROUP_SIZES))
        for group_id, expected_size in EXPECTED_GROUP_SIZES.items():
            lesson_numbers = lesson_numbers_for_group(group_id)
            self.assertEqual(len(lesson_numbers), expected_size)
            self.assertLessEqual(len(lesson_numbers), 25)

    def test_every_lesson_has_complete_bilingual_learning_content(self):
        required = {
            "slug",
            "group",
            "title",
            "title_en",
            "objective",
            "objective_en",
            "body",
            "body_en",
            "why_it_matters",
            "why_it_matters_en",
            "terms",
            "terms_en",
            "question",
            "question_en",
            "options",
            "options_en",
            "explanation",
            "explanation_en",
            "correct",
            "question_bank",
        }
        self.assertEqual(len({lesson["slug"] for lesson in LESSONS}), len(LESSONS))
        for lesson in LESSONS:
            self.assertTrue(required.issubset(lesson))
            self.assertIn(lesson["group"], CURRICULUM_GROUPS)
            self.assertEqual(len(lesson["options"]), 3)
            self.assertEqual(len(lesson["options_en"]), 3)
            self.assertIn(lesson["correct"], (0, 1, 2))
            self.assertEqual(len(lesson["question_bank"]), 4)
            self.assertGreaterEqual(
                sum(bool(question["applied"]) for question in lesson["question_bank"]),
                1,
            )
            for question in lesson["question_bank"]:
                for language in ("english", "thai"):
                    content = question[language]
                    self.assertEqual(len(content["options"]), 3)
                    self.assertEqual(len(content["explanations"]), 3)
                    self.assertIn(content["correct"], (0, 1, 2))
            self.assertTrue(all(str(lesson[field]).strip() for field in required - {"terms", "terms_en", "options", "options_en", "correct"}))

    def test_groups_are_organization_not_unlock_rules(self):
        forbidden_gate_fields = {
            "prerequisite",
            "prerequisites",
            "required_lesson",
            "requires_completion",
            "locked",
            "unlock_after",
        }
        for lesson in LESSONS:
            self.assertTrue(forbidden_gate_fields.isdisjoint(lesson))

    def test_legacy_completion_slots_have_documented_semantic_successors(self):
        self.assertEqual(
            tuple(lesson["slug"] for lesson in LESSONS[:7]),
            LEGACY_COMPLETION_SUCCESSORS,
        )

    def test_optional_goal_markers_only_reference_valid_lessons(self):
        valid_numbers = set(range(1, len(LESSONS) + 1))
        for goal in LEARNING_GOALS.values():
            self.assertTrue(set(goal["lessons"]))
            self.assertTrue(set(goal["lessons"]).issubset(valid_numbers))

    def test_course_completion_badge_tracks_the_full_active_catalog(self):
        badges = achievement_catalog({"lesson_progress": 7})
        graduate = next(
            badge for badge in badges if badge["id"] == "foundation_graduate"
        )
        self.assertEqual(graduate["target"], len(LESSONS))
        self.assertFalse(graduate["unlocked"])


if __name__ == "__main__":
    unittest.main()
