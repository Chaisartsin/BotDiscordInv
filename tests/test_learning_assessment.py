"""Owner-run contracts for evidence-based lesson assessment."""

from __future__ import annotations

import unittest

from bot.Curriculum import LESSONS
from bot.Learning_Assessment import (
    CAPSTONE_QUESTIONS,
    apply_assessment_result,
    assessment_overview,
    learning_state,
)


def answers(correct: int, total: int = 3) -> list[dict]:
    return [
        {
            "question_id": f"q-{index}",
            "correct": index < correct,
            "applied": index == 0,
            "confidence": "medium",
        }
        for index in range(total)
    ]


class LearningAssessmentContractTests(unittest.TestCase):
    def test_every_lesson_has_a_randomizable_three_to_five_question_bank(self):
        self.assertEqual(len(LESSONS), 45)
        for lesson in LESSONS:
            bank = lesson["question_bank"]
            self.assertGreaterEqual(len(bank), 3)
            self.assertLessEqual(len(bank), 5)
            self.assertTrue(any(question["applied"] for question in bank))

    def test_strong_practice_with_application_and_reflection_is_demonstrated(self):
        record, result = apply_assessment_result(
            {},
            answers(3),
            "I changed my mind after comparing the goal with the downside.",
            "2026-08-09",
        )
        self.assertTrue(result["demonstrated"])
        self.assertFalse(result["needs_review"])
        self.assertEqual(result["next_review_on"], "2026-08-12")
        self.assertGreater(
            dict(result["xp_parts"])["reflection"],
            dict(result["xp_parts"])["completed_practice"],
        )
        self.assertGreater(
            dict(result["xp_parts"])["application"],
            dict(result["xp_parts"])["completed_practice"],
        )
        self.assertEqual(learning_state(record, "2026-08-09"), "demonstrated")

    def test_due_review_uses_later_date_and_never_removes_prior_evidence(self):
        first, _ = apply_assessment_result(
            {}, answers(3), "Evidence changed my view.", "2026-08-09"
        )
        self.assertEqual(learning_state(first, "2026-08-12"), "needs_review")
        reviewed, result = apply_assessment_result(
            first, answers(2), "I now check the alternative case.", "2026-08-12"
        )
        self.assertTrue(result["was_due"])
        self.assertFalse(result["needs_review"])
        self.assertTrue(reviewed["delayed_review_passed"])
        self.assertTrue(reviewed["demonstrated_at"])
        self.assertGreaterEqual(result["xp_awarded"], 0)

    def test_weak_attempt_completes_practice_but_marks_review_without_penalty(self):
        record, result = apply_assessment_result(
            {}, answers(1), "The explanation showed what I overlooked.", "2026-08-09"
        )
        self.assertFalse(result["demonstrated"])
        self.assertTrue(result["needs_review"])
        self.assertEqual(learning_state(record, "2026-08-09"), "needs_review")
        second, second_result = apply_assessment_result(
            record, answers(0), "I need to revisit the evidence.", "2026-08-09"
        )
        self.assertGreaterEqual(second_result["xp_awarded"], 0)
        self.assertGreaterEqual(second["sessions"], record["sessions"])

    def test_legacy_completions_are_practiced_not_mastered(self):
        overview = assessment_overview({}, [1], len(LESSONS), "2026-08-09")
        self.assertEqual(overview["states"]["1"], "practiced")
        self.assertEqual(overview["counts"]["practiced"], 1)
        self.assertNotIn("mastered", overview["counts"])

    def test_capstone_contains_five_applied_bilingual_scenarios(self):
        self.assertEqual(len(CAPSTONE_QUESTIONS), 5)
        for question in CAPSTONE_QUESTIONS:
            self.assertTrue(question["applied"])
            self.assertIn("english", question)
            self.assertIn("thai", question)


if __name__ == "__main__":
    unittest.main()
